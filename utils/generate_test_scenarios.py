"""Generates the test/test_scenario_*.jsonl files: tokens entered one after the other
into the same device, and the state the device should be in after each of them.

The server simulator issues the tokens and keeps track of their count. The expected
results are written by hand, including the count of the device, so that they do not just
confirm what the device simulator already does.

Run it from the root of the repository:

    uv run python -m utils.generate_test_scenarios
"""

import json
from pathlib import Path

from test.simulators import SingleDeviceServerSimulator

TEST_DIR = Path(__file__).parent.parent / "test"

ACCEPTED = "ACCEPTED"
ALREADY_USED = "ALREADY_USED"
INVALID = "INVALID"

# The days remaining of a device with PAYG disabled, which is active forever
FOREVER = None


class Scenario(object):
    """A device and the tokens to enter into it. Tokens are standard ("normal") ones,
    unless `extended_token` is set."""

    def __init__(
        self,
        test_description,
        starting_code,
        key,
        restricted_digit_set=False,
        extended_token=False,
    ):
        self.test_description = test_description
        self.test_parameters = {"starting_count": 1}
        self.token_parameters = {
            "starting_code": starting_code,
            "key": key,
            "restricted_digit_set": restricted_digit_set,
            "extended_token": extended_token,
            "time_divider": 1,
        }
        self.server = SingleDeviceServerSimulator(
            starting_code,
            bytes.fromhex(key),
            starting_count=self.test_parameters["starting_count"],
            restricted_digit_set=restricted_digit_set,
            time_divider=self.token_parameters["time_divider"],
            extended_token=extended_token,
        )
        self.lines = []

    # Tokens, issued one after the other: the server keeps track of the count

    def add_time(self, days):
        return self.server.generate_add_time_token(days)

    def set_time(self, days):
        return self.server.generate_set_time_token(days)

    def disable_payg(self):
        assert not self.token_parameters[
            "extended_token"
        ], "Extended tokens cannot disable PAYG"
        return self.server.generate_payg_disable_token()

    # Lines of the scenario

    def enter(
        self,
        token,
        expected_result,
        expected_count,
        expected_days_remaining,
        description="",
        max_runtime_seconds=None,
    ):
        """Enters `token` into the device. The `expected_` parameters are how the device
        should respond, and the state it should be in afterwards."""
        action = {"token": token, "expected_result": expected_result}
        if max_runtime_seconds is not None:
            action["max_runtime_seconds"] = max_runtime_seconds
        self._add_line(description, action, expected_count, expected_days_remaining)

    def wait(self, hours, expected_count, expected_days_remaining, description=""):
        """Lets `hours` pass without entering a token."""
        action = {"wait_hours": hours}
        self._add_line(description, action, expected_count, expected_days_remaining)

    def write(self, filename):
        header = {
            "test_description": self.test_description,
            "test_parameters": self.test_parameters,
            "token_parameters": self.token_parameters,
        }
        with open(TEST_DIR / filename, "w") as outfile:
            for line in [header, *self.lines]:
                outfile.write(json.dumps(line) + "\n")

    def _add_line(self, description, action, expected_count, expected_days_remaining):
        self.lines.append(
            {
                "description": description,
                **action,
                "expected_count": expected_count,
                "expected_days_remaining": expected_days_remaining,
            }
        )


def simple_scenario():
    # ------ IMPORTANT WARNING --------
    # DO NOT USE THIS KEY IN PRODUCTION
    # IT IS JUST AN EXAMPLE
    # ---------------------------------
    s = Scenario(
        "A short run through the common cases",
        starting_code=123456789,
        key="a29ab82edc5fbbc41ec9530f6dac86b1",
    )

    # Not 123456789: that is the starting code, which is the token for count 0
    s.enter("987654321", INVALID, 1, 0, "Invalid token")

    add_1_day = s.add_time(1)
    s.enter(add_1_day, ACCEPTED, 2, 1, "Add 1 day")
    s.enter(add_1_day, ALREADY_USED, 2, 1, "Same token again: no days added")
    s.enter(s.add_time(29), ACCEPTED, 4, 30, "Add 29 days, 30 in total")
    s.enter(s.set_time(7), ACCEPTED, 5, 7, "Set 7 days, which removes 23")
    s.enter(s.disable_payg(), ACCEPTED, 7, FOREVER, "Disable PAYG")
    s.enter(s.set_time(0), ACCEPTED, 9, 0, "Set 0 days: enables PAYG again")
    for _ in range(5):
        s.set_time(1)
    s.enter(
        s.set_time(1),
        ACCEPTED,
        21,
        1,
        "Set 1 day, after 5 tokens that were issued but never entered",
    )

    # 9 ADD_TIME tokens of 1 day, entered out of order
    first, second, third, fourth, fifth, _, _, _, ninth = [
        s.add_time(1) for _ in range(9)
    ]
    s.enter(ninth, ACCEPTED, 38, 2, "The last of 9 Add Time tokens of 1 day")
    s.enter(
        first,
        ALREADY_USED,
        38,
        2,
        "The 1st of them: refused, as it is 16 counts behind the last one",
    )
    s.enter(fifth, ACCEPTED, 38, 3, "The 5th of them")
    s.enter(fourth, ACCEPTED, 38, 4, "The 4th of them")
    s.enter(third, ACCEPTED, 38, 5, "The 3rd of them")
    s.enter(second, ACCEPTED, 38, 6, "The 2nd of them")

    add_1_day, set_0_days = s.add_time(1), s.set_time(0)
    s.enter(set_0_days, ACCEPTED, 41, 0, "Set 0 days")
    s.enter(
        add_1_day,
        ALREADY_USED,
        41,
        0,
        "Add Time token from before the Set Time token: refused",
    )

    set_1_day, add_1_day = s.set_time(1), s.add_time(1)
    s.enter(add_1_day, ACCEPTED, 44, 1, "Add 1 day")
    s.enter(
        set_1_day,
        ALREADY_USED,
        44,
        1,
        "Set Time token from before the Add Time token: refused",
    )
    return s


def full_scenario():
    s = Scenario(
        "The full test procedure: the core tests, then the unordered entry tests",
        starting_code=516959010,
        key="bc41ec9530f6dac86b1a29ab82edc5fb",
    )

    s.enter("123456789", INVALID, 1, 0, "Invalid token")

    set_1_day, add_1_day = s.set_time(1), s.add_time(1)
    s.enter(set_1_day, ACCEPTED, 3, 1, "Set 1 day")
    s.enter(add_1_day, ACCEPTED, 4, 2, "Add 1 day")
    s.enter(add_1_day, ALREADY_USED, 4, 2, "Same Add Time token again")
    s.enter(set_1_day, ALREADY_USED, 4, 2, "Older Set Time token again")
    s.enter(s.set_time(30), ACCEPTED, 5, 30, "Set 30 days: not added")
    s.enter(s.set_time(0), ACCEPTED, 7, 0, "Set 0 days: inactive immediately")

    maximum = "Add the maximum number of days, 3 times in a row"
    s.enter(s.add_time(995), ACCEPTED, 8, 995, maximum)
    s.enter(s.add_time(995), ACCEPTED, 10, 1990, maximum)
    s.enter(s.add_time(995), ACCEPTED, 12, 2985, maximum)

    for i in range(1, 21 + 1):
        # 29 tokens that are issued but never entered. The types alternate, as the count
        # goes up by 2 between tokens of the same type
        for unused in range(29):
            if unused % 2 == 0:
                s.add_time(1)
            else:
                s.set_time(1)

        expected_count = 13 + 30 * i
        s.enter(
            s.set_time(i),
            ACCEPTED,
            expected_count,
            i,
            f"Set Time token of {i} day(s) with a count 30 higher than the last token",
            max_runtime_seconds=5,
        )

    s.enter(s.disable_payg(), ACCEPTED, 645, FOREVER, "Disable PAYG")
    s.enter(s.set_time(0), ACCEPTED, 647, 0, "Set 0 days: locks again")
    s.enter(s.disable_payg(), ACCEPTED, 649, FOREVER, "Disable PAYG")
    s.enter(
        s.add_time(0),
        ACCEPTED,
        650,
        FOREVER,
        "Add 0 days: does not lock again (optional)",
    )

    s.enter(s.set_time(0), ACCEPTED, 651, 0, "Set 0 days")
    s.wait(48, 651, 0, "Wait 48 hours")
    s.enter(
        s.add_time(1),
        ACCEPTED,
        652,
        1,
        "Add 1 day: the 2 days late are not subtracted",
    )

    s.enter(s.set_time(60), ACCEPTED, 653, 60, "Set 60 days")
    first, second, third = s.add_time(10), s.add_time(5), s.add_time(1)
    s.enter(third, ACCEPTED, 658, 61, "3rd Add Time token: 1 day")
    s.enter(first, ACCEPTED, 658, 71, "1st one: 10 days")
    s.enter(second, ACCEPTED, 658, 76, "2nd one: 5 days")

    before, set_10_days, after = s.add_time(5), s.set_time(10), s.add_time(3)
    s.enter(set_10_days, ACCEPTED, 661, 10, "Set 10 days")
    s.enter(
        before,
        ALREADY_USED,
        661,
        10,
        "Add Time token from before the Set Time token: refused",
    )
    s.enter(
        after,
        ACCEPTED,
        662,
        13,
        "Add Time token from after the Set Time token: adds 3 days",
    )

    before, disable_payg = s.add_time(1), s.disable_payg()
    s.enter(disable_payg, ACCEPTED, 665, FOREVER, "Disable PAYG")
    s.enter(
        before,
        ALREADY_USED,
        665,
        FOREVER,
        "Add Time token from before the Disable PAYG token: refused",
    )
    return s


def extended_replay_scenario():
    s = Scenario(
        "Extended tokens entered twice: each should only add its days once, including "
        "998 and 999, which are reserved values on standard tokens only",
        starting_code=516959010,
        key="bc41ec9530f6dac86b1a29ab82edc5fb",
        extended_token=True,
    )
    again = "Same token again: no days added"

    add_998_days = s.add_time(998)
    s.enter(add_998_days, ACCEPTED, 2, 998, "Add 998 days")
    s.enter(add_998_days, ALREADY_USED, 2, 998, again)

    add_1000_days = s.add_time(1000)
    s.enter(add_1000_days, ACCEPTED, 4, 1998, "Add 1000 days")
    s.enter(add_1000_days, ALREADY_USED, 4, 1998, again)

    add_999_days = s.add_time(999)
    s.enter(add_999_days, ACCEPTED, 6, 2997, "Add 999 days")
    # This is a bug!! It should be ALREADY_USED, with 2997 days remaining. See
    # https://github.com/EnAccess/OpenPAYGO-python/issues/40
    s.enter(
        add_999_days,
        ACCEPTED,
        6,
        3996,
        "BUG: same token again, should be ALREADY_USED with 2997 days remaining",
    )
    return s


if __name__ == "__main__":
    simple_scenario().write("test_scenario_normal_simple.jsonl")
    full_scenario().write("test_scenario_normal_full.jsonl")
    extended_replay_scenario().write("test_scenario_extended_replay.jsonl")
