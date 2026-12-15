"""Unit tests for the token algorithm: token <-> payload + count.

No token types or other conventions are involved here. The test cases are in
test_token_hashing.jsonl.
"""

import json
from pathlib import Path

import pytest

from openpaygo.token_hashing import OpenPAYGOTokenHashing

with open(Path(__file__).with_suffix(".jsonl")) as f:
    test_cases = [json.loads(line) for line in f]


@pytest.mark.parametrize("case", test_cases)
def test_encode(case):
    token = OpenPAYGOTokenHashing.encode(
        starting_code=case["starting_code"],
        key=OpenPAYGOTokenHashing.load_secret_key_from_hex(case["key"]),
        payload=case["payload"],
        count=case["count"],
        restricted_digit_set=case["restricted_digit_set"],
        extended_token=case["extended_token"],
    )

    assert token == case["token"]


@pytest.mark.parametrize("case", test_cases)
def test_decode(case):
    payload, counts, extended_token = OpenPAYGOTokenHashing.decode(
        starting_code=case["starting_code"],
        key=OpenPAYGOTokenHashing.load_secret_key_from_hex(case["key"]),
        token=case["token"],
        max_count=case["count"],
        restricted_digit_set=case["restricted_digit_set"],
    )

    assert payload == case["payload"]
    assert list(counts) == [case["count"]]
    # The token format is detected from the token
    assert extended_token == case["extended_token"]
