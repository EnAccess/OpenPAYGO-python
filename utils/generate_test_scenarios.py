"""Generates the test/test_scenario_*.jsonl files: tokens entered one after the other
into the same device, and the state the device should be in after each of them.

Only the tokens come from the library. The counts and expected states are written by
hand, so that they do not just confirm what the device simulator already does.
"""

import json
from pathlib import Path

from openpaygo.token_hashing import OpenPAYGOTokenHashing
from openpaygo.token_semantics import OpenPAYGOTokenSemantics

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
        self.extended_token = extended_token
        self.device = {
            "starting_code": starting_code,
            "key": key,
            "starting_count": 1,
            "restricted_digit_set": restricted_digit_set,
            "time_divider": 1,
        }
        self.lines = []

    def add_time(self, count, days):
        assert count % 2 == 0, "ADD_TIME tokens have even counts"
        return self._token(days, count)

    def set_time(self, count, days):
        assert count % 2 == 1, "SET_TIME tokens have odd counts"
        return self._token(days, count)

    def disable_payg(self, count):
        assert not self.extended_token, "Extended tokens cannot disable PAYG"
        assert count % 2 == 1, "DISABLE_PAYG tokens have odd counts"
        return self._token(OpenPAYGOTokenSemantics.PAYG_DISABLE_VALUE, count)

    def enter(
        self,
        token,
        result,
        count,
        days_remaining,
        description="",
        max_runtime_seconds=None,
    ):
        """`count` and `days_remaining` are those of the device afterwards."""
        action = {"token": token, "expected_result": result}
        if max_runtime_seconds is not None:
            action["max_runtime_seconds"] = max_runtime_seconds
        self._add_line(description, action, count, days_remaining)

    def wait(self, hours, count, days_remaining, description=""):
        self._add_line(description, {"wait_hours": hours}, count, days_remaining)

    def write(self, filename):
        header = {"test_description": self.test_description, "device": self.device}
        with open(TEST_DIR / filename, "w") as outfile:
            for line in [header, *self.lines]:
                outfile.write(json.dumps(line) + "\n")

    def _token(self, payload, count):
        return OpenPAYGOTokenHashing.encode(
            self.device["starting_code"],
            OpenPAYGOTokenHashing.load_secret_key_from_hex(self.device["key"]),
            payload,
            count,
            self.device["restricted_digit_set"],
            self.extended_token,
        )

    def _add_line(self, description, action, count, days_remaining):
        self.lines.append(
            {
                "description": description,
                **action,
                "expected_count": count,
                "expected_days_remaining": days_remaining,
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

    add_1_day = s.add_time(2, days=1)
    s.enter(add_1_day, ACCEPTED, 2, 1, "Add 1 day")
    s.enter(add_1_day, ALREADY_USED, 2, 1, "Same token again: no days added")
    s.enter(s.add_time(4, 29), ACCEPTED, 4, 30, "Add 29 days, 30 in total")
    s.enter(s.set_time(5, 7), ACCEPTED, 5, 7, "Set 7 days, which removes 23")
    s.enter(s.disable_payg(7), ACCEPTED, 7, FOREVER, "Disable PAYG")
    s.enter(s.set_time(9, 0), ACCEPTED, 9, 0, "Set 0 days: enables PAYG again")
    s.enter(
        s.set_time(21, 1),
        ACCEPTED,
        21,
        1,
        "Set 1 day, after 5 tokens that were issued but never entered",
    )

    # 9 ADD_TIME tokens of 1 day, entered out of order
    first, second, third, fourth, fifth, _, _, _, ninth = [
        s.add_time(count, days=1) for count in range(22, 39, 2)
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

    s.enter(s.set_time(41, 0), ACCEPTED, 41, 0, "Set 0 days")
    s.enter(
        s.add_time(40, 1),
        ALREADY_USED,
        41,
        0,
        "Add Time token from before the Set Time token: refused",
    )

    s.enter(s.add_time(44, 1), ACCEPTED, 44, 1, "Add 1 day")
    s.enter(
        s.set_time(43, 1),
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

    set_1_day, add_1_day = s.set_time(3, days=1), s.add_time(4, days=1)
    s.enter(set_1_day, ACCEPTED, 3, 1, "Set 1 day")
    s.enter(add_1_day, ACCEPTED, 4, 2, "Add 1 day")
    s.enter(add_1_day, ALREADY_USED, 4, 2, "Same Add Time token again")
    s.enter(set_1_day, ALREADY_USED, 4, 2, "Older Set Time token again")
    s.enter(s.set_time(5, 30), ACCEPTED, 5, 30, "Set 30 days: not added")
    s.enter(s.set_time(7, 0), ACCEPTED, 7, 0, "Set 0 days: inactive immediately")

    maximum = "Add the maximum number of days, 3 times in a row"
    s.enter(s.add_time(8, 995), ACCEPTED, 8, 995, maximum)
    s.enter(s.add_time(10, 995), ACCEPTED, 10, 1990, maximum)
    s.enter(s.add_time(12, 995), ACCEPTED, 12, 2985, maximum)

    for i in range(1, 21 + 1):
        count = 13 + 30 * i
        s.enter(
            s.set_time(count, days=i),
            ACCEPTED,
            count,
            i,
            f"Set Time token of {i} day(s) with a count 30 higher than the last token",
            max_runtime_seconds=5,
        )

    s.enter(s.disable_payg(645), ACCEPTED, 645, FOREVER, "Disable PAYG")
    s.enter(s.set_time(647, 0), ACCEPTED, 647, 0, "Set 0 days: locks again")
    s.enter(s.disable_payg(649), ACCEPTED, 649, FOREVER, "Disable PAYG")
    s.enter(
        s.add_time(650, 0),
        ACCEPTED,
        650,
        FOREVER,
        "Add 0 days: does not lock again (optional)",
    )

    s.enter(s.set_time(651, 0), ACCEPTED, 651, 0, "Set 0 days")
    s.wait(48, 651, 0, "Wait 48 hours")
    s.enter(
        s.add_time(652, 1),
        ACCEPTED,
        652,
        1,
        "Add 1 day: the 2 days late are not subtracted",
    )

    s.enter(s.set_time(653, 60), ACCEPTED, 653, 60, "Set 60 days")
    s.enter(s.add_time(658, 1), ACCEPTED, 658, 61, "3rd Add Time token: 1 day")
    s.enter(s.add_time(654, 10), ACCEPTED, 658, 71, "1st one: 10 days")
    s.enter(s.add_time(656, 5), ACCEPTED, 658, 76, "2nd one: 5 days")

    s.enter(s.set_time(661, 10), ACCEPTED, 661, 10, "Set 10 days")
    s.enter(
        s.add_time(660, 5),
        ALREADY_USED,
        661,
        10,
        "Add Time token from before the Set Time token: refused",
    )
    s.enter(
        s.add_time(662, 3),
        ACCEPTED,
        662,
        13,
        "Add Time token from after the Set Time token: adds 3 days",
    )

    s.enter(
        s.disable_payg(665),
        ACCEPTED,
        665,
        FOREVER,
        "Disable PAYG",
    )
    s.enter(
        s.add_time(664, 1),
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

    add_998_days = s.add_time(2, days=998)
    s.enter(add_998_days, ACCEPTED, 2, 998, "Add 998 days")
    s.enter(add_998_days, ALREADY_USED, 2, 998, again)

    add_1000_days = s.add_time(4, days=1000)
    s.enter(add_1000_days, ACCEPTED, 4, 1998, "Add 1000 days")
    s.enter(add_1000_days, ALREADY_USED, 4, 1998, again)

    add_999_days = s.add_time(6, days=999)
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
