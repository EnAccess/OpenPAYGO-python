"""Unit tests for decoding the token conventions: payload + count -> token type +
value.

No tokens or secret keys are involved here. The test cases are in
test_token_semantics_decode.jsonl.
"""

import json
from pathlib import Path

import pytest

from openpaygo import TokenType
from openpaygo.token_semantics import OpenPAYGOTokenSemantics

with open(Path(__file__).with_suffix(".jsonl")) as f:
    test_cases = [json.loads(line) for line in f]


@pytest.mark.parametrize("case", test_cases)
def test_get_token_type_and_value(case):
    token_type, value = OpenPAYGOTokenSemantics.get_token_type_and_value(
        case["payload"], case["count"], case["extended_token"]
    )

    assert token_type == getattr(TokenType, case["token_type"])
    assert value == case["value"]
