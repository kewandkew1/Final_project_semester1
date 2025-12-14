import time
import requests

BASE_SPOT = "https://api.binance.com"
BASE_FUTURES = "https://fapi.binance.com"


def _safe_get(url, params=None, retries=3, timeout=8):
    for _ in range(retries):
        try:
            r = requests.get(url, params=params, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception:
            time.sleep(0.3)
    return None


def get_price(symbol):
    return _safe_get(
        f"{BASE_SPOT}/api/v3/ticker/price",
        {"symbol": symbol}
    )


def get_24hr(symbol):
    return _safe_get(
        f"{BASE_SPOT}/api/v3/ticker/24hr",
        {"symbol": symbol}
    )


def get_klines(symbol: str, interval: str = "1h", limit: int = 120):
    url = f"{BASE_SPOT}/api/v3/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    try:
        r = requests.get(url, params=params, timeout=8)
        r.raise_for_status()
        return r.json()
    except Exception:
        return None


def get_orderbook(symbol, limit=10):
    return _safe_get(
        f"{BASE_SPOT}/api/v3/depth",
        {
            "symbol": symbol,
            "limit": limit
        }
    )


def get_funding_rate(symbol, limit=1):
    data = _safe_get(
        f"{BASE_FUTURES}/fapi/v1/fundingRate",
        {
            "symbol": symbol,
            "limit": limit
        }
    )
    if isinstance(data, list) and data:
        return data[0]
    return None


def get_open_interest(symbol):
    return _safe_get(
        f"{BASE_FUTURES}/fapi/v1/openInterest",
        {"symbol": symbol}
    )


def get_mark_price(symbol):
    return _safe_get(
        f"{BASE_FUTURES}/fapi/v1/premiumIndex",
        {"symbol": symbol}
    )
