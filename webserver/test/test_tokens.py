import json
import tomllib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import app

SECRET_KEY = "dac86b1a29ab82edc5fbbc41ec9530f6"
ROOT = Path(__file__).parents[2]
SAMPLES = ROOT / "test" / "test_tokens.jsonl"

client = TestClient(app)


def generate(**kwargs):
    return client.post(
        "/tokens/generate", json={"secret_key": SECRET_KEY, "count": 1, **kwargs}
    )


def decode(**kwargs):
    return client.post(
        "/tokens/decode", json={"secret_key": SECRET_KEY, "count": 1, **kwargs}
    )


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_documentation_is_served(path):
    response = client.get(path)
    assert response.status_code == 200
    assert "OpenPAYGO webserver" in response.text


def test_version_is_the_one_of_the_library():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    schema = client.get("/openapi.json").json()
    assert schema["info"]["version"] == pyproject["project"]["version"]


def test_generate_matches_library_samples():
    samples = [json.loads(line) for line in SAMPLES.read_text().splitlines()]
    tested = 0
    for sample in samples:
        has_value = sample["token_type"] in ("ADD_TIME", "SET_TIME")
        if sample["extended_token"] and not has_value:
            continue
        response = generate(
            secret_key=sample["key"],
            starting_code=sample["starting_code"],
            count=sample["count"],
            token_type=sample["token_type"],
            value=sample["value_raw"] if has_value else None,
            restricted_digit_set=sample["restricted_digit_set"],
            extended_token=sample["extended_token"],
        )
        assert response.status_code == 200, (sample, response.json())
        assert response.json() == {
            "token": sample["token"],
            "updated_count": sample["new_count"],
        }
        tested += 1
    assert tested


@pytest.mark.parametrize(
    "parameters",
    [
        {"token_type": "ADD_TIME", "value": 7},
        {"token_type": "SET_TIME", "value": 0},
        {"token_type": "DISABLE_PAYG"},
        {"token_type": "COUNTER_SYNC"},
        {"value": 5000, "extended_token": True},
        {"value": 1.5, "value_divider": 2},
        {"value": 7, "restricted_digit_set": True},
    ],
)
def test_round_trip(parameters):
    generated = generate(**parameters).json()
    shared = {
        key: parameters[key]
        for key in ("value_divider", "restricted_digit_set")
        if key in parameters
    }
    decoded = decode(token=generated["token"], **shared).json()
    assert decoded["token_type"] == parameters.get("token_type", "ADD_TIME")
    assert decoded["value"] == parameters.get("value")
    assert decoded["updated_count"] == generated["updated_count"]


def test_token_cannot_be_used_twice():
    token = generate(value=7).json()["token"]
    decoded = decode(token=token).json()
    again = decode(
        token=token,
        count=decoded["updated_count"],
        used_counts=decoded["updated_used_counts"],
    )
    assert again.status_code == 200
    assert again.json()["token_type"] == "ALREADY_USED"


def test_invalid_token_is_a_normal_result():
    response = decode(token="123456789")
    assert response.status_code == 200
    assert response.json() == {
        "token_type": "INVALID",
        "value": None,
        "updated_count": None,
        "updated_used_counts": None,
    }


@pytest.mark.parametrize(
    "parameters",
    [
        {},  # ADD_TIME without a value
        {"value": -1},
        {"value": 996},
        {"value": 500, "value_divider": 2},
        {"token_type": "DISABLE_PAYG", "value": 1},
        {"token_type": "DISABLE_PAYG", "extended_token": True},
        {"token_type": "ALREADY_USED"},
        {"value": 1, "count": 65536},
        {"value": 1, "value_divder": 2},  # misspelt
        {"value": 1, "secret_key": "abc"},
    ],
)
def test_generate_refuses(parameters):
    assert generate(**parameters).status_code == 422


@pytest.mark.parametrize("token", ["", "12345678a", "1" * 13, "1" * 21])
def test_decode_refuses(token):
    assert decode(token=token).status_code == 422


def test_errors_do_not_repeat_the_secret_key():
    bad_key = SECRET_KEY + "0"
    responses = [
        generate(),
        generate(value=996),
        generate(secret_key=bad_key, value=1),
        client.post("/tokens/generate", json={"secret_key": SECRET_KEY}),
        client.post("/tokens/generate", content=f'{{"secret_key": "{SECRET_KEY}"'),
    ]
    for response in responses:
        assert response.status_code == 422
        assert SECRET_KEY not in response.text
