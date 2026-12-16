"""Tests that `get_token_type_and_value` is the reverse of `get_payload_and_count`."""

import pytest

from openpaygo.token_semantics import OpenPAYGOTokenSemantics, TokenType


@pytest.mark.parametrize("last_count", [1, 2])
@pytest.mark.parametrize("value_divider", [1, 2, 24])
@pytest.mark.parametrize(
    "token_type, value, extended_token",
    [
        pytest.param(TokenType.ADD_TIME, 5, False, id="ADD_TIME"),
        pytest.param(TokenType.ADD_TIME, 5000, True, id="ADD_TIME-extended"),
        pytest.param(TokenType.SET_TIME, 5, False, id="SET_TIME"),
        pytest.param(TokenType.SET_TIME, 0, False, id="SET_TIME-0"),
        pytest.param(TokenType.SET_TIME, 5000, True, id="SET_TIME-extended"),
        pytest.param(TokenType.DISABLE_PAYG, None, False, id="DISABLE_PAYG"),
        pytest.param(TokenType.COUNTER_SYNC, None, False, id="COUNTER_SYNC"),
    ],
)
def test_round_trip(token_type, value, extended_token, value_divider, last_count):
    payload, count = OpenPAYGOTokenSemantics.get_payload_and_count(
        token_type,
        value,
        last_count,
        value_divider=value_divider,
        extended_token=extended_token,
    )
    assert OpenPAYGOTokenSemantics.get_token_type_and_value(
        payload,
        count,
        value_divider=value_divider,
        extended_token=extended_token,
    ) == (token_type, value)
