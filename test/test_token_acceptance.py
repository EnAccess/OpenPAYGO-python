"""Tests the acceptance rules for each token type.

On standard tokens, the payloads 998 and 999 stand for DISABLE_PAYG and COUNTER_SYNC.
On extended tokens they are a number of days like any other, for ADD_TIME and SET_TIME
tokens.
"""

import pytest

from openpaygo import TokenType, decode_token, generate_token
from openpaygo.token_acceptance import OpenPAYGOTokenAcceptance

KEY = "bc41ec9530f6dac86b1a29ab82edc5fb"
LIMITS = {"max_token_jump": 64, "max_unused_older_tokens": 16}


def issue(token_type, value, count):
    return generate_token(
        secret_key=KEY,
        count=count,
        value=value,
        token_type=token_type,
        extended_token=True,
    )


@pytest.mark.parametrize("token_type", [TokenType.ADD_TIME, TokenType.SET_TIME])
@pytest.mark.parametrize("value", [995, 998, 999, 1000])
def test_extended_token_cannot_be_entered_twice(token_type, value):
    new_count, token = issue(token_type, value, count=1)

    decoded_value, decoded_type, count, used_counts = decode_token(
        token=token, secret_key=KEY, count=1
    )
    assert (decoded_value, decoded_type, count) == (value, token_type, new_count)

    _, decoded_type, _, _ = decode_token(
        token=token, secret_key=KEY, count=count, used_counts=used_counts
    )
    assert decoded_type == TokenType.ALREADY_USED


@pytest.mark.parametrize("value", [998, 999])
def test_extended_add_time_token_keeps_older_tokens_usable(value):
    """Only SET_TIME, DISABLE_PAYG and COUNTER_SYNC make older ADD_TIME tokens
    unusable. An extended ADD_TIME token of 998 or 999 days does not."""
    older_count, older_token = issue(TokenType.ADD_TIME, 5, count=1)
    _, newer_token = issue(TokenType.ADD_TIME, value, count=older_count)

    _, _, count, used_counts = decode_token(token=newer_token, secret_key=KEY, count=1)
    _, decoded_type, decoded_count, _ = decode_token(
        token=older_token, secret_key=KEY, count=count, used_counts=used_counts
    )
    assert (decoded_type, decoded_count) == (TokenType.ADD_TIME, older_count)


@pytest.mark.parametrize(
    "token_type, max_count",
    [
        (TokenType.ADD_TIME, 74),
        (TokenType.SET_TIME, 74),
        (TokenType.DISABLE_PAYG, 74),
        (TokenType.COUNTER_SYNC, 110),
    ],
)
def test_get_max_count(token_type, max_count):
    assert (
        OpenPAYGOTokenAcceptance.get_max_count(
            token_type, 10, max_token_jump=64, max_token_jump_counter_sync=100
        )
        == max_count
    )


@pytest.mark.parametrize(
    "token_type, accepted",
    [
        (TokenType.ADD_TIME, False),
        (TokenType.SET_TIME, False),
        (TokenType.DISABLE_PAYG, False),
        # Counter sync tokens may rewind the counter
        (TokenType.COUNTER_SYNC, True),
    ],
)
def test_used_count_is_only_valid_for_counter_sync(token_type, accepted):
    used_counts = list(range(0, 21))
    assert (
        OpenPAYGOTokenAcceptance.count_is_valid(
            15, 20, token_type, used_counts, **LIMITS
        )
        is accepted
    )


@pytest.mark.parametrize(
    "token_type, used_counts",
    [
        (TokenType.ADD_TIME, [10, 14]),
        (TokenType.SET_TIME, list(range(0, 15))),
        (TokenType.DISABLE_PAYG, list(range(0, 15))),
        (TokenType.COUNTER_SYNC, list(range(0, 15))),
    ],
)
def test_update_used_counts(token_type, used_counts):
    assert (
        OpenPAYGOTokenAcceptance.update_used_counts(
            [10], 14, token_type, max_unused_older_tokens=16
        )
        == used_counts
    )
