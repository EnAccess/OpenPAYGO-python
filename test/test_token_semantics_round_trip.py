"""Tests that `get_payload_and_count` and `get_token_type_and_value` are the reverse of
each other, in both directions."""

import pytest

from openpaygo import TokenType
from openpaygo.token_semantics import OpenPAYGOTokenSemantics


@pytest.mark.parametrize("value_divider", [1, 2, 24])
@pytest.mark.parametrize(
    "token_type, value, count, extended_token",
    [
        (TokenType.ADD_TIME, 5, 2, False),
        (TokenType.ADD_TIME, 5000, 2, True),
        (TokenType.SET_TIME, 0, 3, False),
        (TokenType.SET_TIME, 5, 3, False),
        (TokenType.SET_TIME, 5000, 3, True),
        (TokenType.DISABLE_PAYG, None, 3, False),
        (TokenType.COUNTER_SYNC, None, 3, False),
    ],
)
def test_encode_then_decode(token_type, value, count, extended_token, value_divider):
    payload, new_count = OpenPAYGOTokenSemantics.get_payload_and_count(
        token_type,
        value,
        last_count=count - 1,
        value_divider=value_divider,
        extended_token=extended_token,
    )
    decoded_type, decoded_value = OpenPAYGOTokenSemantics.get_token_type_and_value(
        payload,
        new_count,
        value_divider=value_divider,
        extended_token=extended_token,
    )
    assert (decoded_type, decoded_value, new_count) == (token_type, value, count)


@pytest.mark.parametrize("value_divider", [1, 2, 24])
@pytest.mark.parametrize(
    "payload, count, extended_token",
    [
        (5, 2, False),
        (995, 2, False),
        (999999, 2, True),
        (0, 3, False),
        (995, 3, False),
        (999999, 3, True),
        (998, 3, False),  # DISABLE_PAYG
        (999, 3, False),  # COUNTER_SYNC
    ],
)
def test_decode_then_encode(payload, count, extended_token, value_divider):
    token_type, value = OpenPAYGOTokenSemantics.get_token_type_and_value(
        payload,
        count,
        value_divider=value_divider,
        extended_token=extended_token,
    )
    encoded_payload, new_count = OpenPAYGOTokenSemantics.get_payload_and_count(
        token_type,
        value,
        last_count=count - 1,
        value_divider=value_divider,
        extended_token=extended_token,
    )
    assert (encoded_payload, new_count) == (payload, count)
