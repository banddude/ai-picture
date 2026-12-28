import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from frame.city import LA, FORECAST, conditions


class CityWeather(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.now = datetime(2026, 3, 8, 12, tzinfo=LA)
        self.observation = {
            "current": {"time": self.now.timestamp(), "temperature_2m": 59.7,
                        "wind_speed_10m": 2.9, "precipitation": .08, "cloud_cover": 91},
            "daily": {"sunrise": [self.now.replace(hour=7, minute=8).timestamp()],
                      "sunset": [self.now.replace(hour=18, minute=54).timestamp()]},
        }

    @patch("frame.city._get")
    def test_live_values_local_sun_and_cache(self, fetch):
        fetch.return_value = json.dumps(self.observation)
        result = conditions(self.home, self.now)
        self.assertEqual(result["weather"], "59.7 F, 91% cloud cover, 0.08 in precipitation, 2.9 mph wind")
        self.assertEqual(result["light"], "sunrise 07:08, sunset 18:54")
        self.assertEqual(result["weather_source"], "Open-Meteo")
        self.assertEqual(conditions(self.home, self.now + timedelta(minutes=10)), result)
        fetch.assert_called_once_with(FORECAST)
        fetch.side_effect = TimeoutError()
        self.assertFalse(conditions(self.home, self.now + timedelta(minutes=16))["weather"])

    @patch("frame.city._get")
    def test_stale_or_missing_data_does_not_invent_conditions(self, fetch):
        fetch.return_value = json.dumps(self.observation)
        self.assertFalse(conditions(self.home, self.now + timedelta(hours=2))["weather"])
        fetch.return_value = "{}"
        self.assertFalse(conditions(self.home, self.now)["light"])
        fetch.return_value = "invalid"
        self.assertFalse(conditions(self.home, self.now)["weather"])
