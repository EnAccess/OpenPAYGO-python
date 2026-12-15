"""Generates test/test_token_hashing.jsonl: token <-> payload + count.

The tokens come from the library itself, so regenerating them after changing the
algorithm hides regressions: existing rows should not change.
"""

import json
from pathlib import Path

from openpaygo.token_hashing import OpenPAYGOTokenHashing

OUTPUT_FILE = Path(__file__).parent.parent / "test" / "test_token_hashing.jsonl"

DEVICES = [
    {"starting_code": 516959010, "key": "bc41ec9530f6dac86b1a29ab82edc5fb"},
    {"starting_code": 432435255, "key": "dac86b1a29ab82edc5fbbc41ec9530f6"},
]

# Payloads by `extended_token`
PAYLOADS = {
    False: [0, 1, 500, 998, 999],
    True: [0, 1, 999, 1000, 999999],
}
COUNTS = [1, 2, 3, 25, 100]


def generate_cases():
    return [
        {
            **device,
            "restricted_digit_set": restricted_digit_set,
            "extended_token": extended_token,
            "token": OpenPAYGOTokenHashing.encode(
                starting_code=device["starting_code"],
                key=OpenPAYGOTokenHashing.load_secret_key_from_hex(device["key"]),
                payload=payload,
                count=count,
                restricted_digit_set=restricted_digit_set,
                extended_token=extended_token,
            ),
            "payload": payload,
            "count": count,
        }
        for device in DEVICES
        for extended_token in [False, True]
        for restricted_digit_set in [False, True]
        for count in COUNTS
        for payload in PAYLOADS[extended_token]
    ]


if __name__ == "__main__":
    with open(OUTPUT_FILE, "w") as outfile:
        for case in generate_cases():
            outfile.write(json.dumps(case) + "\n")
