"""Public city data only. No room information enters an HTTP request."""
from datetime import datetime
import json
from math import isfinite
import os
from pathlib import Path
import tempfile
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

LA = ZoneInfo("America/Los_Angeles")
FORECAST = ("https://api.open-meteo.com/v1/forecast?latitude=34.05&longitude=-118.24"
            "&current=temperature_2m,cloud_cover,precipitation,wind_speed_10m"
            "&daily=sunrise,sunset&forecast_days=1&timezone=America%2FLos_Angeles"
            "&timeformat=unixtime&temperature_unit=fahrenheit&wind_speed_unit=mph"
            "&precipitation_unit=inch")


def _get(url):
    with urlopen(Request(url, headers={"User-Agent": "LivingRoomArt/1.0"}), timeout=6) as r:
        data = r.read(65537)
        if len(data) > 65536:
            raise ValueError("Oversized city response")
        return data.decode("utf-8")


def _weather(data, now):
    c = data["current"]
    stamp = float(c["time"])
    if not -900 <= now.timestamp() - stamp <= 3600:
        raise ValueError("Old observation")
    temp, clouds, rain, wind = (float(c[k]) for k in
                                ("temperature_2m", "cloud_cover", "precipitation", "wind_speed_10m"))
    if not all(map(isfinite, (temp, clouds, rain, wind))) or not 0 <= clouds <= 100:
        raise ValueError("Invalid observation")
    solar = [datetime.fromtimestamp(data["daily"][k][0], LA) for k in ("sunrise", "sunset")]
    if any(t.date() != now.date() for t in solar):
        raise ValueError("Wrong day")
    return {"weather": f"{temp:g} F, {clouds:g}% cloud cover, {rain:g} in precipitation, {wind:g} mph wind",
            "light": f"sunrise {solar[0]:%H:%M}, sunset {solar[1]:%H:%M}",
            "weather_source": "Open-Meteo"}


def conditions(home, now):
    """Return raw LA observations and solar times, or omit missing context."""
    now = now.astimezone(LA)
    path = Path(home) / "city-weather.json"
    try:
        cached = json.loads(path.read_text())
        if (cached["day"] == now.date().isoformat() and
                0 <= now.timestamp() - cached["at"] < 900):
            return _weather(cached["data"], now)
    except (OSError, TypeError, KeyError, ValueError, IndexError, OverflowError):
        pass
    try:
        data = json.loads(_get(FORECAST))
        result = _weather(data, now)
    except Exception:
        # A timeout, malformed response or stale observation must not block art.
        return {"light": "", "weather": "", "weather_source": ""}
    try:
        with tempfile.NamedTemporaryFile(dir=home, mode="w", delete=False) as f:
            try:
                json.dump({"day": now.date().isoformat(), "at": now.timestamp(),
                           "data": data}, f)
                f.flush()
                os.replace(f.name, path)
            finally:
                Path(f.name).unlink(missing_ok=True)
    except OSError:
        pass
    return result
