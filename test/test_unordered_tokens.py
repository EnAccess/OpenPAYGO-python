"""Tests tokens entered twice or out of order. A device without used counts yet, be it
`[]` or None, starts tracking them with the first token it accepts. Older tokens are
allowed by default, and refused if `MAX_UNUSED_OLDER_TOKENS` is 0."""

import pytest

from openpaygo import OpenPAYGOTokenDecoder, TokenType, decode_token, generate_token

KEY = "bc41ec9530f6dac86b1a29ab82edc5fb"

pytestmark = pytest.mark.parametrize("no_used_counts", [[], None])


class NoOlderTokensDecoder(OpenPAYGOTokenDecoder):
    MAX_UNUSED_OLDER_TOKENS = 0


def make_tokens(*token_types):
    """One token per type, as (count, token), issued one after the other."""
    tokens = []
    count = 1
    for token_type in token_types:
        value = None if token_type == TokenType.DISABLE_PAYG else 5
        count, token = generate_token(
            secret_key=KEY, count=count, value=value, token_type=token_type
        )
        tokens.append((count, token))
    return tokens


def enter(token, count, used_counts, decode=decode_token):
    """Enters a token as a device does: the count never goes back."""
    _, token_type, new_count, new_used_counts = decode(
        token=token, secret_key=KEY, count=count, used_counts=used_counts
    )
    if token_type in (TokenType.ALREADY_USED, TokenType.INVALID):
        return token_type, count, used_counts
    return token_type, max(count, new_count), new_used_counts


def test_first_token_starts_tracking(no_used_counts):
    ((token_count, token),) = make_tokens(TokenType.ADD_TIME)
    token_type, count, used_counts = enter(token, 1, no_used_counts)
    assert (token_type, count) == (TokenType.ADD_TIME, token_count)
    assert used_counts == [0, 1, token_count]


@pytest.mark.parametrize("token_type", [TokenType.ADD_TIME, TokenType.SET_TIME])
def test_token_entered_twice_is_already_used(token_type, no_used_counts):
    ((_, token),) = make_tokens(token_type)
    entered_type, count, used_counts = enter(token, 1, no_used_counts)
    assert entered_type == token_type
    assert enter(token, count, used_counts)[0] == TokenType.ALREADY_USED
    # Also if the device does not store its used counts
    assert enter(token, count, no_used_counts)[0] == TokenType.ALREADY_USED


def test_unused_older_add_time_token_is_accepted_once(no_used_counts):
    (older_count, older), (newer_count, newer) = make_tokens(
        TokenType.ADD_TIME, TokenType.ADD_TIME
    )
    _, count, used_counts = enter(newer, 1, no_used_counts)
    token_type, count, used_counts = enter(older, count, used_counts)
    assert token_type == TokenType.ADD_TIME
    assert count == newer_count
    assert used_counts == [0, 1, older_count, newer_count]
    assert enter(older, count, used_counts)[0] == TokenType.ALREADY_USED
    assert enter(newer, count, used_counts)[0] == TokenType.ALREADY_USED


def test_add_time_token_older_than_set_time_is_refused(no_used_counts):
    (_, older), (_, newer) = make_tokens(TokenType.ADD_TIME, TokenType.SET_TIME)
    _, count, used_counts = enter(newer, 1, no_used_counts)
    assert used_counts == list(range(count + 1))
    assert enter(older, count, used_counts)[0] == TokenType.ALREADY_USED


def test_tracking_started_later_refuses_tokens_from_before(no_used_counts):
    (count, before), (_, skipped), (_, newer) = make_tokens(
        TokenType.ADD_TIME, TokenType.ADD_TIME, TokenType.ADD_TIME
    )
    # The device is already at the count of the first token
    _, count, used_counts = enter(newer, count, no_used_counts)
    assert enter(before, count, used_counts)[0] == TokenType.ALREADY_USED
    assert enter(skipped, count, used_counts)[0] == TokenType.ADD_TIME


def test_older_tokens_are_allowed_up_to_the_default_limit(no_used_counts):
    assert OpenPAYGOTokenDecoder.MAX_UNUSED_OLDER_TOKENS == 16
    # ADD_TIME counts are 2 apart, so the first of these is 16 below the last one
    (_, too_old), *older, (_, newest) = make_tokens(*[TokenType.ADD_TIME] * 9)
    _, count, used_counts = enter(newest, 1, no_used_counts)
    assert enter(too_old, count, used_counts)[0] == TokenType.ALREADY_USED
    for _, token in older:
        token_type, count, used_counts = enter(token, count, used_counts)
        assert token_type == TokenType.ADD_TIME


def test_older_tokens_are_refused_if_disabled(no_used_counts):
    decode = NoOlderTokensDecoder.decode_token
    (_, older), (_, newer), (_, newest) = make_tokens(*[TokenType.ADD_TIME] * 3)
    token_type, count, used_counts = enter(newer, 1, no_used_counts, decode)
    assert token_type == TokenType.ADD_TIME
    assert enter(older, count, used_counts, decode)[0] == TokenType.ALREADY_USED
    assert enter(newer, count, used_counts, decode)[0] == TokenType.ALREADY_USED
    # Newer tokens are not affected
    assert enter(newest, count, used_counts, decode)[0] == TokenType.ADD_TIME


@pytest.mark.parametrize("token_type", [TokenType.SET_TIME, TokenType.DISABLE_PAYG])
def test_only_add_time_tokens_after_another_type_are_accepted(
    token_type, no_used_counts
):
    (_, before), (_, other), (_, after) = make_tokens(
        TokenType.ADD_TIME, token_type, TokenType.ADD_TIME
    )
    _, count, used_counts = enter(other, 1, no_used_counts)
    assert enter(before, count, used_counts)[0] == TokenType.ALREADY_USED
    assert enter(after, count, used_counts)[0] == TokenType.ADD_TIME


def test_add_time_token_before_set_time_is_refused_after_newer_add_time(no_used_counts):
    (before_count, before), (_, set_time), (_, after) = make_tokens(
        TokenType.ADD_TIME, TokenType.SET_TIME, TokenType.ADD_TIME
    )
    _, count, used_counts = enter(set_time, 1, no_used_counts)
    _, count, used_counts = enter(after, count, used_counts)
    assert before_count in used_counts
    assert enter(before, count, used_counts)[0] == TokenType.ALREADY_USED
