"""Tests how far ahead of the last count a token may be: 64 counts, or 100 for
COUNTER_SYNC.

The limit depends on the token type, which the hashing level does not know. So hashing
finds the count of a token up to the highest limit, and the decoder then rejects the
tokens that are beyond the limit of their own type.
"""

import pytest

from openpaygo import TokenType, decode_token, generate_token
from openpaygo.token_hashing import OpenPAYGOTokenHashing

KEY = "bc41ec9530f6dac86b1a29ab82edc5fb"
STARTING_CODE = 516959010


@pytest.mark.parametrize(
    "token_type, value, token_count, jump, accepted",
    [
        pytest.param(TokenType.ADD_TIME, 5, 200, 64, True, id="ADD_TIME-64"),
        pytest.param(TokenType.ADD_TIME, 5, 200, 65, False, id="ADD_TIME-65"),
        pytest.param(TokenType.SET_TIME, 5, 201, 64, True, id="SET_TIME-64"),
        pytest.param(TokenType.SET_TIME, 5, 201, 65, False, id="SET_TIME-65"),
        pytest.param(TokenType.DISABLE_PAYG, None, 201, 64, True, id="DISABLE_PAYG-64"),
        pytest.param(
            TokenType.DISABLE_PAYG, None, 201, 65, False, id="DISABLE_PAYG-65"
        ),
        pytest.param(TokenType.COUNTER_SYNC, None, 201, 65, True, id="COUNTER_SYNC-65"),
        pytest.param(
            TokenType.COUNTER_SYNC, None, 201, 100, True, id="COUNTER_SYNC-100"
        ),
        pytest.param(
            TokenType.COUNTER_SYNC, None, 201, 101, False, id="COUNTER_SYNC-101"
        ),
    ],
)
def test_token_jump_limit(token_type, value, token_count, jump, accepted):
    # The previous count for this type is 2 lower, as its counts are all odd or all even
    new_count, token = generate_token(
        secret_key=KEY,
        starting_code=STARTING_CODE,
        count=token_count - 2,
        token_type=token_type,
        value=value,
    )
    assert new_count == token_count

    # Hashing finds the token however far ahead it is, given a high enough max_count
    _, counts, _ = OpenPAYGOTokenHashing.decode(
        starting_code=STARTING_CODE,
        key=OpenPAYGOTokenHashing.load_secret_key_from_hex(KEY),
        token=token,
        max_count=token_count,
    )
    assert list(counts) == [token_count]

    # The decoder only accepts it within the limit of its type
    _, decoded_type, decoded_count, _ = decode_token(
        token=token,
        secret_key=KEY,
        starting_code=STARTING_CODE,
        count=token_count - jump,
        used_counts=[],
    )
    if accepted:
        assert (decoded_type, decoded_count) == (token_type, token_count)
    else:
        assert (decoded_type, decoded_count) == (TokenType.INVALID, None)
