"""Integration tests that enter a series of tokens into the same device and check its
state after each one.

Each test_scenario_*.jsonl file is a scenario. See the README for the format.
"""

import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from test.simulators import device_simulator

SCENARIO_FILES = sorted(Path(__file__).parent.glob("test_scenario_*.jsonl"))

RESULTS = {1: "ACCEPTED", -1: "INVALID", -2: "ALREADY_USED"}


class FakeClock(object):
    """Replaces `datetime` in the device simulator. Time only passes in `wait`."""

    def __init__(self):
        self.time = datetime(2025, 1, 1)

    def now(self):
        return self.time

    def wait(self, hours):
        self.time += timedelta(hours=hours)


def get_days_remaining(device, clock):
    """Not rounded, unlike `device.get_days_remaining`. None if PAYG is disabled."""
    if not device.payg_enabled:
        return None
    return max(device.expiration_date - clock.now(), timedelta(0)) / timedelta(days=1)


def test_scenarios_are_found():
    assert SCENARIO_FILES


@pytest.mark.parametrize("file", SCENARIO_FILES, ids=lambda file: file.stem)
def test_scenario(file, monkeypatch):
    with open(file) as f:
        header, *lines = [json.loads(line) for line in f]
    assert lines

    clock = FakeClock()
    monkeypatch.setattr(device_simulator, "datetime", clock)
    test_parameters = header["test_parameters"]
    token_parameters = header["token_parameters"]

    device = device_simulator.DeviceSimulator(
        token_parameters["starting_code"],
        bytes.fromhex(token_parameters["key"]),
        starting_count=test_parameters["starting_count"],
        restricted_digit_set=token_parameters["restricted_digit_set"],
        waiting_period_enabled=False,
        time_divider=token_parameters["time_divider"],
    )

    for line_number, line in enumerate(lines, start=2):
        message = f"Line {line_number}: {line['description']}"
        expected = {
            key: line[key] for key in ("expected_count", "expected_days_remaining")
        }
        actual = {}
        if "wait_hours" in line:
            clock.wait(line["wait_hours"])
        else:
            expected["expected_result"] = line["expected_result"]
            # Measured in real time, which the fake clock does not affect
            start = time.perf_counter()
            result = device.enter_token(line["token"])
            runtime = time.perf_counter() - start
            actual["expected_result"] = RESULTS[result]
            if "max_runtime_seconds" in line:
                assert runtime <= line["max_runtime_seconds"], message
        actual["expected_count"] = device.count
        actual["expected_days_remaining"] = get_days_remaining(device, clock)
        assert actual == expected, message
