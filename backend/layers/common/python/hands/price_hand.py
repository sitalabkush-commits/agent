"""Price lookup — stocks (Alpha Vantage) and crypto (CoinGecko, free)."""
from __future__ import annotations

import requests

from common import errors, secrets


def lookup(args: dict, ctx) -> dict:
    symbol = args["symbol"].upper()
    kind = args["kind"]

    if kind == "crypto":
        return _crypto(symbol)
    return _stock(symbol)


def _crypto(symbol: str) -> dict:
    # Map common tickers to CoinGecko ids
    ids = {
        "BTC": "bitcoin", "ETH": "ethereum", "USDT": "tether", "BNB": "binancecoin",
        "SOL": "solana", "XRP": "ripple", "ADA": "cardano", "DOGE": "dogecoin",
        "MATIC": "matic-network", "DOT": "polkadot", "USDC": "usd-coin",
    }
    cid = ids.get(symbol, symbol.lower())
    r = requests.get(
        "https://api.coingecko.com/api/v3/simple/price",
        params={"ids": cid, "vs_currencies": "inr,usd"},
        timeout=15,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"coingecko: {r.status_code}")
    data = r.json().get(cid)
    if not data:
        raise errors.NotFound(f"crypto symbol not found: {symbol}")
    return {
        "symbol": symbol,
        "kind": "crypto",
        "inr": data.get("inr"),
        "usd": data.get("usd"),
    }


def _stock(symbol: str) -> dict:
    key = secrets.get_secret("prices")["alphavantage_key"]
    r = requests.get(
        "https://www.alphavantage.co/query",
        params={"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": key},
        timeout=15,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"alphavantage: {r.status_code}")
    q = r.json().get("Global Quote", {})
    if not q.get("05. price"):
        raise errors.NotFound(f"stock symbol not found: {symbol}")
    return {
        "symbol": symbol,
        "kind": "stock",
        "price": float(q["05. price"]),
        "change": float(q.get("09. change", 0)),
        "change_pct": q.get("10. change percent", ""),
        "currency": "USD",
    }
