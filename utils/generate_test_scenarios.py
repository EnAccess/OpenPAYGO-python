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
    """A device and the steps to apply to it. Tokens are standard ("normal") ones,
    unless `extended_token` is set."""

    def __init__(
        self, starting_code, key, restricted_digit_set=False, extended_token=False
    ):
        self.extended_token = extended_token
        self.device = {
            "starting_code": starting_code,
            "key": key,
            "starting_count": 1,
            "restricted_digit_set": restricted_digit_set,
            "time_divider": 1,
        }
        self.steps = []

    def add_time(self, count, days):
        assert count % 2 == 0, "ADD_TIME tokens have even counts"
        return self._token(days, count)

    def set_time(self, count, days):
        assert count % 2 == 1, "SET_TIME tokens have odd counts"
        return self._token(days, count)

    def disable_payg(self, count):
        assert not self.extended_token, "Extended tokens cannot disable PAYG"
        # At an odd count as issued by the encoder, at an even one for older servers
        return self._token(OpenPAYGOTokenSemantics.PAYG_DISABLE_VALUE, count)

    def enter(
        self,
        step,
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
        self._add_step(step, description, action, count, days_remaining)

    def wait(self, step, hours, count, days_remaining, description=""):
        self._add_step(step, description, {"wait_hours": hours}, count, days_remaining)

    def write(self, filename):
        with open(TEST_DIR / filename, "w") as outfile:
            for line in [{"device": self.device}, *self.steps]:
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

    def _add_step(self, step, description, action, count, days_remaining):
        self.steps.append(
            {
                "step": step,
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
    s = Scenario(starting_code=123456789, key="a29ab82edc5fbbc41ec9530f6dac86b1")

    # Not 123456789: that is the starting code, which is the token for count 0
    s.enter("S1", "987654321", INVALID, 1, 0, "Invalid token")

    add_1_day = s.add_time(2, days=1)
    s.enter("S2A", add_1_day, ACCEPTED, 2, 1, "Add 1 day")
    s.enter("S2B", add_1_day, ALREADY_USED, 2, 1, "Same token again: no days added")
    s.enter("S3", s.add_time(4, 29), ACCEPTED, 4, 30, "Add 29 days, 30 in total")
    s.enter("S4", s.set_time(5, 7), ACCEPTED, 5, 7, "Set 7 days, which removes 23")
    s.enter("S5", s.disable_payg(7), ACCEPTED, 7, FOREVER, "Disable PAYG")
    s.enter("S6", s.set_time(9, 0), ACCEPTED, 9, 0, "Set 0 days: enables PAYG again")
    s.enter(
        "S7",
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
    s.enter("S8A", ninth, ACCEPTED, 38, 2, "The last of 9 Add Time tokens of 1 day")
    s.enter(
        "S8B",
        first,
        ALREADY_USED,
        38,
        2,
        "The 1st of them: refused, as it is 16 counts behind the last one",
    )
    s.enter("S8C", fifth, ACCEPTED, 38, 3, "The 5th of them")
    s.enter("S8D", fourth, ACCEPTED, 38, 4, "The 4th of them")
    s.enter("S8E", third, ACCEPTED, 38, 5, "The 3rd of them")
    s.enter("S8F", second, ACCEPTED, 38, 6, "The 2nd of them")

    s.enter("S9A", s.set_time(41, 0), ACCEPTED, 41, 0, "Set 0 days")
    s.enter(
        "S9B",
        s.add_time(40, 1),
        ALREADY_USED,
        41,
        0,
        "Add Time token from before the Set Time token: refused",
    )

    s.enter("S10A", s.add_time(44, 1), ACCEPTED, 44, 1, "Add 1 day")
    s.enter(
        "S10B",
        s.set_time(43, 1),
        ALREADY_USED,
        44,
        1,
        "Set Time token from before the Add Time token: refused",
    )
    return s


def full_scenario():
    """The full test procedure: G are the core tests, U the unordered entry tests."""
    s = Scenario(starting_code=516959010, key="bc41ec9530f6dac86b1a29ab82edc5fb")

    s.enter("G1", "123456789", INVALID, 1, 0, "Invalid token")

    set_1_day, add_1_day = s.set_time(3, days=1), s.add_time(4, days=1)
    s.enter("G2", set_1_day, ACCEPTED, 3, 1, "Set 1 day")
    s.enter("G3", add_1_day, ACCEPTED, 4, 2, "Add 1 day")
    s.enter("G4A", add_1_day, ALREADY_USED, 4, 2, "Same Add Time token again")
    s.enter("G4B", set_1_day, ALREADY_USED, 4, 2, "Older Set Time token again")
    s.enter("G5", s.set_time(5, 30), ACCEPTED, 5, 30, "Set 30 days: not added")
    s.enter("G6", s.set_time(7, 0), ACCEPTED, 7, 0, "Set 0 days: inactive immediately")

    maximum = "Add the maximum number of days, 3 times in a row"
    s.enter("G7A", s.add_time(8, 995), ACCEPTED, 8, 995, maximum)
    s.enter("G7B", s.add_time(10, 995), ACCEPTED, 10, 1990, maximum)
    s.enter("G7C", s.add_time(12, 995), ACCEPTED, 12, 2985, maximum)

    for i in range(1, 21 + 1):
        count = 13 + 30 * i
        s.enter(
            "G8" + chr(ord("A") + i - 1),
            s.set_time(count, days=i),
            ACCEPTED,
            count,
            i,
            f"Set Time token of {i} day(s) with a count 30 higher than the last token",
            max_runtime_seconds=5,
        )

    s.enter("G9", s.disable_payg(645), ACCEPTED, 645, FOREVER, "Disable PAYG")
    s.enter("G10", s.set_time(647, 0), ACCEPTED, 647, 0, "Set 0 days: locks again")
    s.enter("G11A", s.disable_payg(649), ACCEPTED, 649, FOREVER, "Disable PAYG")
    s.enter(
        "G11B",
        s.add_time(650, 0),
        ACCEPTED,
        650,
        FOREVER,
        "Add 0 days: does not lock again (optional)",
    )

    s.enter("G12A", s.set_time(651, 0), ACCEPTED, 651, 0, "Set 0 days")
    s.wait("G12B", 48, 651, 0, "Wait 48 hours")
    s.enter(
        "G12C",
        s.add_time(652, 1),
        ACCEPTED,
        652,
        1,
        "Add 1 day: the 2 days late are not subtracted",
    )

    s.enter("U1A", s.set_time(653, 60), ACCEPTED, 653, 60, "Set 60 days")
    s.enter("U1B", s.add_time(658, 1), ACCEPTED, 658, 61, "3rd Add Time token: 1 day")
    s.enter("U1C", s.add_time(654, 10), ACCEPTED, 658, 71, "1st one: 10 days")
    s.enter("U1D", s.add_time(656, 5), ACCEPTED, 658, 76, "2nd one: 5 days")

    s.enter("U2A", s.set_time(661, 10), ACCEPTED, 661, 10, "Set 10 days")
    s.enter(
        "U2B",
        s.add_time(660, 5),
        ALREADY_USED,
        661,
        10,
        "Add Time token from before the Set Time token: refused",
    )
    s.enter(
        "U2C",
        s.add_time(662, 3),
        ACCEPTED,
        662,
        13,
        "Add Time token from after the Set Time token: adds 3 days",
    )

    s.enter(
        "U3A",
        s.disable_payg(666),
        ACCEPTED,
        666,
        FOREVER,
        "Disable PAYG, with an even count",
    )
    s.enter(
        "U3B",
        s.add_time(664, 1),
        ALREADY_USED,
        666,
        FOREVER,
        "Add Time token from before the Disable PAYG token: refused",
    )
    return s


def extended_replay_scenario():
    """Each token is entered twice, and should only add its days once. 998 and 999 are
    reserved values on standard tokens, but just a number of days on extended ones."""
    s = Scenario(
        starting_code=516959010,
        key="bc41ec9530f6dac86b1a29ab82edc5fb",
        extended_token=True,
    )
    again = "Same token again: no days added"

    add_998_days = s.add_time(2, days=998)
    s.enter("R1A", add_998_days, ACCEPTED, 2, 998, "Add 998 days")
    s.enter("R1B", add_998_days, ALREADY_USED, 2, 998, again)

    add_1000_days = s.add_time(4, days=1000)
    s.enter("R2A", add_1000_days, ACCEPTED, 4, 1998, "Add 1000 days")
    s.enter("R2B", add_1000_days, ALREADY_USED, 4, 1998, again)

    add_999_days = s.add_time(6, days=999)
    s.enter("R3A", add_999_days, ACCEPTED, 6, 2997, "Add 999 days")
    # This is a bug!! It should be ALREADY_USED, with 2997 days remaining. See
    # https://github.com/EnAccess/OpenPAYGO-python/issues/40
    s.enter(
        "R3B",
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
