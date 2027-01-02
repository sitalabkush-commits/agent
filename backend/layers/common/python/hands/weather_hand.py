"""Weather hand — OpenWeatherMap current weather."""
from __future__ import annotations

import requests

from common import errors, secrets

_BASE = "https://api.openweathermap.org/data/2.5/weather"


def current(args: dict, ctx) -> dict:
    key = secrets.get_secret("weather")["api_key"]
    q = args["city"]
    if args.get("country"):
        q = f"{q},{args['country']}"

    r = requests.get(_BASE, params={"q": q, "appid": key, "units": "metric"}, timeout=15)
    if r.status_code == 404:
        raise errors.NotFound(f"city not found: {q}")
    if r.status_code != 200:
        raise errors.HandFailure(f"weather: {r.status_code} {r.text[:200]}")

    data = r.json()
    main = data.get("main", {})
    weather = (data.get("weather") or [{}])[0]
    return {
        "city": data.get("name"),
        "country": data.get("sys", {}).get("country"),
        "temp_c": main.get("temp"),
        "feels_like_c": main.get("feels_like"),
        "humidity_pct": main.get("humidity"),
        "condition": weather.get("main"),
        "description": weather.get("description"),
        "wind_mps": data.get("wind", {}).get("speed"),
    }
