"""Tests that the device simulator takes every token format."""

import pytest

from openpaygo import TokenType, generate_token
from test.simulators import DeviceSimulator

KEY = "bc41ec9530f6dac86b1a29ab82edc5fb"
STARTING_CODE = 516959010


@pytest.mark.parametrize("restricted_digit_set", [False, True])
@pytest.mark.parametrize(
    "extended_token, days",
    [
        (False, 5),
        (True, 5),
        (True, 998),  # Disables PAYG on a standard token only
        (True, 100000),
    ],
)
def test_token_formats(extended_token, days, restricted_digit_set):
    device = DeviceSimulator(
        STARTING_CODE,
        bytes.fromhex(KEY),
        restricted_digit_set=restricted_digit_set,
        waiting_period_enabled=False,
    )
    count = 1
    expected_days = 0
    for token_type in [TokenType.ADD_TIME, TokenType.ADD_TIME, TokenType.SET_TIME]:
        count, token = generate_token(
            secret_key=KEY,
            starting_code=STARTING_CODE,
            count=count,
            value=days,
            token_type=token_type,
            restricted_digit_set=restricted_digit_set,
            extended_token=extended_token,
        )
        is_add_time = token_type == TokenType.ADD_TIME
        expected_days = expected_days + days if is_add_time else days
        for expected_result in [1, -2]:  # Accepted, then already used
            assert device.enter_token(token) == expected_result
            assert device.count == count
            assert device.get_days_remaining() == expected_days
