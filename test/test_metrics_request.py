import pytest

from openpaygo import MetricsRequestHandler


def test_condensed_request_with_only_historical_data():
    """`data_order` is only required when there is `data` to order."""
    handler = MetricsRequestHandler(
        serial_number="A111222",
        data_format={
            "historical_data_interval": 60,
            "historical_data_order": ["panel_voltage", "battery_voltage"],
        },
    )
    handler.set_historical_data([{"panel_voltage": 17.5, "battery_voltage": 12.5}])

    request = handler.get_condensed_request_dict()

    assert request["d"] == []
    assert request["hd"] == [[17.5, 12.5]]


def test_condensed_request_requires_data_order():
    handler = MetricsRequestHandler(
        serial_number="A111222",
        data_format={"historical_data_order": ["panel_voltage"]},
    )
    handler.set_data({"token_count": 13})

    with pytest.raises(ValueError, match="contain data_order"):
        handler.get_condensed_request_dict()


def test_condensed_request_requires_historical_data_order():
    handler = MetricsRequestHandler(
        serial_number="A111222",
        data_format={"historical_data_interval": 60, "data_order": ["token_count"]},
    )
    handler.set_historical_data([{"panel_voltage": 17.5}])

    with pytest.raises(ValueError, match="historical_data_order"):
        handler.get_condensed_request_dict()


def test_condensed_request_without_historical_data():
    """`historical_data_order` is only required when there is historical data."""
    handler = MetricsRequestHandler(
        serial_number="A111222", data_format={"data_order": ["token_count"]}
    )
    handler.set_data({"token_count": 13})

    request = handler.get_condensed_request_dict()

    assert request["d"] == [13]
    assert request["hd"] == []
