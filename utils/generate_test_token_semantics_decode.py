"""Generates test/test_token_semantics_decode.jsonl: payload + count -> token type +
value.

The token types and values come from the library itself, so regenerating them after
changing the conventions hides regressions: existing rows should not change.
"""

import json
from pathlib import Path

from openpaygo import TokenType
from openpaygo.token_semantics import OpenPAYGOTokenSemantics

TEST_DIR = Path(__file__).parent.parent / "test"
OUTPUT_FILE = TEST_DIR / "test_token_semantics_decode.jsonl"

# Payloads by `extended_token`
PAYLOADS = {
    False: [0, 1, 2, 500, 995, 996, 997, 998, 999],
    True: [0, 1, 995, 998, 999, 1000, 999999],
}
COUNTS = [1, 2, 11, 12]

TOKEN_TYPE_NAMES = {
    TokenType.ADD_TIME: "ADD_TIME",
    TokenType.SET_TIME: "SET_TIME",
    TokenType.DISABLE_PAYG: "DISABLE_PAYG",
    TokenType.COUNTER_SYNC: "COUNTER_SYNC",
}


def generate_case(payload, count, extended_token):
    token_type, value = OpenPAYGOTokenSemantics.get_token_type_and_value(
        payload, count, extended_token
    )
    return {
        "extended_token": extended_token,
        "payload": payload,
        "count": count,
        "token_type": TOKEN_TYPE_NAMES[token_type],
        "value": value,
    }


def generate_cases():
    return [
        generate_case(payload, count, extended_token)
        for extended_token in [False, True]
        for count in COUNTS
        for payload in PAYLOADS[extended_token]
    ]


if __name__ == "__main__":
    with open(OUTPUT_FILE, "w") as outfile:
        for case in generate_cases():
            outfile.write(json.dumps(case) + "\n")
