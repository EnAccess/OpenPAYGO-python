"""Tests that `decode_token` returns the value that was passed to `generate_token`. That
is None for DISABLE_PAYG and COUNTER_SYNC, which have no value."""

import pytest

from openpaygo import TokenType, decode_token, generate_token

KEY = "bc41ec9530f6dac86b1a29ab82edc5fb"


@pytest.mark.parametrize("restricted_digit_set", [False, True])
@pytest.mark.parametrize("value_divider", [1, 2])
@pytest.mark.parametrize(
    "token_type, value",
    [
        pytest.param(TokenType.ADD_TIME, 5, id="ADD_TIME"),
        pytest.param(TokenType.SET_TIME, 5, id="SET_TIME"),
        pytest.param(TokenType.SET_TIME, 0, id="SET_TIME-0"),
        pytest.param(TokenType.DISABLE_PAYG, None, id="DISABLE_PAYG"),
        pytest.param(TokenType.COUNTER_SYNC, None, id="COUNTER_SYNC"),
    ],
)
def test_decoded_value_is_generated_value(
    token_type, value, value_divider, restricted_digit_set
):
    new_count, token = generate_token(
        secret_key=KEY,
        count=1,
        token_type=token_type,
        value=value,
        value_divider=value_divider,
        restricted_digit_set=restricted_digit_set,
    )
    decoded_value, decoded_type, decoded_count, _ = decode_token(
        token=token,
        secret_key=KEY,
        count=1,
        value_divider=value_divider,
        restricted_digit_set=restricted_digit_set,
    )
    assert (decoded_value, decoded_type, decoded_count) == (
        value,
        token_type,
        new_count,
    )
