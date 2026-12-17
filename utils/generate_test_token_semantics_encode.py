"""Generates test/test_token_semantics_encode.jsonl: token type + value + last count ->
payload + new count.

The payloads and new counts come from the library itself, so regenerating them after
changing the conventions hides regressions: existing rows should not change.
"""

import json
from pathlib import Path

from openpaygo import TokenType
from openpaygo.token_semantics import OpenPAYGOTokenSemantics

TEST_DIR = Path(__file__).parent.parent / "test"
OUTPUT_FILE = TEST_DIR / "test_token_semantics_encode.jsonl"

TOKEN_TYPES = {
    "ADD_TIME": TokenType.ADD_TIME,
    "SET_TIME": TokenType.SET_TIME,
    "DISABLE_PAYG": TokenType.DISABLE_PAYG,
    "COUNTER_SYNC": TokenType.COUNTER_SYNC,
}

# Values of ADD_TIME and SET_TIME by `extended_token`, the other types have none
TIME_VALUES = {
    False: [0, 1, 2, 500, 995],
    True: [0, 1, 995, 998, 999, 1000, 999999],
}
LAST_COUNTS = [0, 1, 10, 11]


def generate_case(token_type, value, last_count, extended_token):
    payload, new_count = OpenPAYGOTokenSemantics.get_payload_and_count(
        TOKEN_TYPES[token_type], value, last_count, extended_token=extended_token
    )
    return {
        "extended_token": extended_token,
        "token_type": token_type,
        "value": value,
        "last_count": last_count,
        "payload": payload,
        "new_count": new_count,
    }


def generate_cases():
    return [
        generate_case(token_type, value, last_count, extended_token)
        for extended_token in [False, True]
        for last_count in LAST_COUNTS
        for token_type in TOKEN_TYPES
        for value in (
            TIME_VALUES[extended_token]
            if token_type in ["ADD_TIME", "SET_TIME"]
            else [None]
        )
    ]


if __name__ == "__main__":
    with open(OUTPUT_FILE, "w") as outfile:
        for case in generate_cases():
            outfile.write(json.dumps(case) + "\n")
