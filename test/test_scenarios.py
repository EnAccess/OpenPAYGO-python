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
        header, *steps = [json.loads(line) for line in f]
    assert steps

    clock = FakeClock()
    monkeypatch.setattr(device_simulator, "datetime", clock)
    config = header["device"]
    device = device_simulator.DeviceSimulator(
        config["starting_code"],
        bytes.fromhex(config["key"]),
        starting_count=config["starting_count"],
        restricted_digit_set=config["restricted_digit_set"],
        waiting_period_enabled=False,
        time_divider=config["time_divider"],
    )

    for step in steps:
        message = f"Step {step['step']}: {step['description']}"
        expected = {
            key: step[key] for key in ("expected_count", "expected_days_remaining")
        }
        actual = {}
        if "wait_hours" in step:
            clock.wait(step["wait_hours"])
        else:
            expected["expected_result"] = step["expected_result"]
            # Measured in real time, which the fake clock does not affect
            start = time.perf_counter()
            result = device.enter_token(step["token"])
            runtime = time.perf_counter() - start
            actual["expected_result"] = RESULTS[result]
            if "max_runtime_seconds" in step:
                assert runtime <= step["max_runtime_seconds"], message
        actual["expected_count"] = device.count
        actual["expected_days_remaining"] = get_days_remaining(device, clock)
        assert actual == expected, message
