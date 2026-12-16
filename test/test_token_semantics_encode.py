"""Unit tests for encoding the token conventions: token type + value + last count ->
payload + new count.

No tokens or secret keys are involved here. The test cases are in
test_token_semantics_encode.jsonl.
"""

import json
from pathlib import Path

import pytest

from openpaygo import TokenType
from openpaygo.token_semantics import OpenPAYGOTokenSemantics

with open(Path(__file__).with_suffix(".jsonl")) as f:
    test_cases = [json.loads(line) for line in f]


@pytest.mark.parametrize("case", test_cases)
def test_get_payload_and_count(case):
    payload, new_count = OpenPAYGOTokenSemantics.get_payload_and_count(
        getattr(TokenType, case["token_type"]),
        case["value"],
        case["last_count"],
        extended_token=case["extended_token"],
    )

    assert payload == case["payload"]
    assert new_count == case["new_count"]


@pytest.mark.parametrize("token_type", [TokenType.ADD_TIME, TokenType.SET_TIME])
@pytest.mark.parametrize(
    "value, extended_token",
    [(996, False), (998, False), (999, False), (1000000, True)],
)
def test_too_high_value_is_refused(token_type, value, extended_token):
    with pytest.raises(ValueError, match="too high"):
        OpenPAYGOTokenSemantics.get_payload_and_count(
            token_type, value, last_count=1, extended_token=extended_token
        )


@pytest.mark.parametrize("token_type", ["ADD_TIME", "SET_TIME"])
def test_missing_value_is_refused(token_type):
    with pytest.raises(ValueError, match=f"value is required for .* {token_type}"):
        OpenPAYGOTokenSemantics.get_payload_and_count(
            getattr(TokenType, token_type), last_count=1
        )
