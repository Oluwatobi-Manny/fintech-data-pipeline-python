import json
from decimal import Decimal
from unittest.mock import Mock, call

import pytest
import requests

import fintech_pipeline.prices as prices_module
from fintech_pipeline.prices import (
    PriceFetchError,
    fetch_prices,
    fetch_spot_price,
    fetch_with_retry,
    main,
    parse_args,
    save_prices,
)


# Fetch spot price
def test_fetch_spot_price_returns_decimal(monkeypatch):
    response = Mock()
    response.json.return_value = {
        "data": {
            "amount": "950000.90",
            "base": "BTC",
            "currency": "USD"
        }
    }
    get_mock = Mock(return_value=response)
    monkeypatch.setattr(prices_module.requests, "get", get_mock)

    result = fetch_spot_price("btc", "usd")

    assert result == Decimal("950000.90")
    assert isinstance(result, Decimal)

    get_mock.assert_called_once_with("https://api.coinbase.com/v2/prices/BTC-USD/spot", timeout = 10)
    response.raise_for_status.assert_called_once()

# TImeout and connection errors
def test_fetch_spot_price_handles_timeout(monkeypatch):
    monkeypatch.setattr(prices_module.requests, "get", Mock(side_effect=requests.exceptions.Timeout))

    with pytest.raises(PriceFetchError) as error:
        fetch_spot_price("BTC", "USD")

    assert "timed out" in str(error.value).lower()
    assert error.value.retryable is True

def test_fetch_spot_price_handles_connection_error(monkeypatch):
    monkeypatch.setattr(prices_module.requests, "get", Mock(side_effect=requests.exceptions.ConnectionError("Netwrk unavailable")))

    with pytest.raises(PriceFetchError) as error:
            fetch_spot_price("BTC", "USD")
    
    assert "connection failed" in str(error.value).lower()
    assert error.value.retryable is True

# HTTP errors
@pytest.mark.parametrize(
    ("status_code", "expected_retryable"),
    [
        (429, True),
        (500, True),
        (502, True),
        (503, True),
        (400, False),
        (401, False),
        (403, False),
        (404, False)
    ]
)
def test_fetch_spot_price_handles_http_errors(monkeypatch, status_code, expected_retryable):
    response = Mock()
    response.status_code = status_code

    response.raise_for_status.side_effect = requests.exceptions.HTTPError(f"HTTP {status_code}")

    monkeypatch.setattr(prices_module.requests, "get", Mock(return_value=response))

    with pytest.raises(PriceFetchError) as error:
        fetch_spot_price("BTC", "USD")

    assert error.value.retryable is expected_retryable
    assert str(status_code) in str(error.value)

# Invalid API responses
@pytest.mark.parametrize(
    "response_data",
    [
        {},
        {"data": {}},
        {"data": {"amount": "invalid"}},
        {"data": {"amount": "NaN"}},
        {"data": {"amount": "0"}},
        {"data": {"amount": "-100"}},
    ]
)
def test_fetch_spot_price_rejects_invalid_responses(monkeypatch, response_data):
    response = Mock()
    response.json.return_value = response_data

    monkeypatch.setattr(prices_module.requests, "get", Mock(return_value=response))

    with pytest.raises(PriceFetchError):
        fetch_spot_price("BTC", "USD")

# Retry logic
def test_fetch_with_retry_succeeds_after_two_failures(monkeypatch):
    ok_response = Mock()
    ok_response.raise_for_status.return_value = None
    ok_response.json.return_value = {"data": {"amount": "950000.90", "base": "BTC", "currency": "USD"}}
    
    monkeypatch.setattr(prices_module.requests, "get", Mock(side_effect= [
        PriceFetchError("Timeout", retryable=True),
        PriceFetchError("Connection Failed", retryable= True),
        ok_response
    ]
    ))

    sleep_mock = Mock()
    monkeypatch.setattr(prices_module.time, "sleep", sleep_mock)

    result = fetch_with_retry("BTC", "USD")
    assert result == Decimal("950000.90")

    assert sleep_mock.call_args_list == [
        call(1),
        call(2)
    ]

def test_fetch_with_retry_stops_after_max_retries(monkeypatch):
    fetch_mock = Mock(
        side_effect=PriceFetchError("Temporary failure",
        retryable=True)
    )

    monkeypatch.setattr(prices_module, "fetch_spot_price", fetch_mock)
    sleep_mock = Mock()
    monkeypatch.setattr(prices_module.time, "sleep", sleep_mock)

    with pytest.raises(PriceFetchError):
        fetch_with_retry("BTC", "USD", max_retries=3)

    assert fetch_mock.call_count == 4
    assert sleep_mock.call_args_list == [
        call(1),
        call(2),
        call(4)
    ]

def test_fetch_with_retry_does_not_retry_non_retryable_error(monkeypatch):
    fetch_mock = Mock(
        side_effect=PriceFetchError("Coinbase returned HTTP 404",
        retryable=False)
    )
    monkeypatch.setattr(prices_module, "fetch_spot_price", fetch_mock)
    
    sleep_mock = Mock()
    monkeypatch.setattr(prices_module.time, "sleep", sleep_mock)

    with pytest.raises(PriceFetchError):
        fetch_with_retry("BTC", "USD")

    fetch_mock.assert_called_once()
    sleep_mock.assert_not_called()

# Save prices
def test_save_prices_creates_json_file(tmp_path):
    output_path = tmp_path / "output" / "prices.json"

    prices ={
        "BTC-USD": Decimal("95000.50"),
        "ETH-USD": Decimal("3500.25"),
    }

    save_prices(prices, output_path)

    assert output_path.is_file()

    with output_path.open(encoding = "utf-8") as file:
        result = json.load(file)

    assert result["prices"] == {
        "BTC-USD": "95000.50",
        "ETH-USD": "3500.25"
    }

    assert isinstance(result["prices"]["BTC-USD"], str)
    assert result["fetched_at"].endswith("+00:00")

# Command line
def test_parse_args_defaults():
    args = parse_args([])

    assert args.symbols == ["BTC", "ETH"]
    assert args.currency == "USD"
    assert args.output == prices_module.Path("output/prices.json")

def test_parse_args_normalises_symbols_and_removes_duplicates():
    args = parse_args(["btc", "eth", "BTC", "--currency", "usd"])

    assert args.symbols == ["BTC", "ETH"]
    assert args.currency == "USD"

def test_parse_args_accept_custom_output():
    args = parse_args(["BTC", "--output", "output/custom.json"])

    assert args.output == prices_module.Path("output/custom.json")

def test_parse_args_rejects_invalid_symbol():
    with pytest.raises(SystemExit):
        parse_args(["BTC-USD"])


# Fetch multiple prices
def fake_fetch(symbol, currency):
    if symbol == "BTC":
        return Decimal("95000.50")

    raise PriceFetchError("Coinbase returned HTTP 404", retryable=False)

def test_fetch_prices_returns_prices_and_errors(monkeypatch):
    monkeypatch.setattr(prices_module, "fetch_with_retry", fake_fetch)

    result, errors = fetch_prices(["BTC", "ETH"], "USD")
    assert result =={
        "BTC-USD": Decimal("95000.50")
    }
    assert "ETH-USD" in errors
    assert "404" in errors["ETH-USD"]

# Main Function
def test_main_saves_prices_to_custom_output(tmp_path, monkeypatch):
    output_path = tmp_path / "prices.json"

    monkeypatch.setattr(prices_module, "fetch_prices", lambda symbols, currency:(
        {"BTC-USD": Decimal("95000.50")},
        {}
    ))

    result = main(
        [
            "BTC",
            "--currency",
            "USD",
            "--output",
            str(output_path)
        ]
    )

    assert result == 0
    assert output_path.is_file()

    with output_path.open(encoding = "utf-8") as file:
        saved_data = json.load(file)

    assert saved_data["prices"]["BTC-USD"] == "95000.50"

def test_main_returns_one_when_all_fetches_fail(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    fetch_mock = Mock(return_value=({}, {"BTC-USD": "Timeout"}))
    monkeypatch.setattr(prices_module, "fetch_prices", fetch_mock)
    
    result = main(["BTC"])
    captured = capsys.readouterr()

    fetch_mock.assert_called_once()
    assert result == 1
    assert "No prices fetched" in captured.err
    assert "BTC-USD failed: Timeout" in captured.err

def test_main_returns_one_on_partial_failure(tmp_path, monkeypatch):
    output_path = tmp_path / "prices.json"
    monkeypatch.setattr(
        prices_module,
        "fetch_prices",
        lambda symbols, currency: (
            {"BTC-USD": Decimal("95000.50")},
            {"ETH-USD": "Timeout"},
        ),
    )

    result = main(["BTC", "ETH", "--output", str(output_path)])

    assert result == 1
    assert output_path.is_file()