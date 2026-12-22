"""Tests that token types still work as plain ints."""

import json

from openpaygo import TokenType, decode_token, generate_token

KEY = "bc41ec9530f6dac86b1a29ab82edc5fb"


def test_token_types_are_ints():
    assert TokenType.ADD_TIME == 1
    assert TokenType(1) is TokenType.ADD_TIME
    assert json.dumps(TokenType.ADD_TIME) == "1"


def test_token_type_can_be_given_as_int():
    by_int = generate_token(secret_key=KEY, count=1, value=5, token_type=2)
    by_name = generate_token(
        secret_key=KEY, count=1, value=5, token_type=TokenType.SET_TIME
    )
    assert by_int == by_name

    _, token_type, _, _ = decode_token(token=by_int[1], secret_key=KEY, count=1)
    assert token_type == 2
    assert token_type is TokenType.SET_TIME
