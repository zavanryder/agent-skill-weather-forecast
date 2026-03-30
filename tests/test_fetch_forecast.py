import importlib.util
import io
import json
import pathlib
import unittest
import urllib.error
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock


MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "skills" / "weather-forecast" / "scripts" / "fetch_forecast.py"


def load_fetch_forecast_module():
    spec = importlib.util.spec_from_file_location("fetch_forecast", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load fetch_forecast module.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DummyResponse(io.StringIO):
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


class FetchForecastTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_fetch_forecast_module()

    def test_main_normalizes_days_for_request_and_output(self):
        args = Namespace(city="Seattle", days=30, units="english", country=None, state=None)
        geocode_result = [
            {
                "name": "Seattle",
                "admin1": "Washington",
                "country": "United States",
                "country_code": "US",
                "timezone": "America/Los_Angeles",
                "latitude": 47.6062,
                "longitude": -122.3321,
            }
        ]
        forecast_result = {
            "daily": {
                "time": ["2026-03-30"],
                "weathercode": [3],
                "temperature_2m_max": [54.0],
                "temperature_2m_min": [42.0],
                "precipitation_sum": [0.0],
                "precipitation_probability_max": [15],
            }
        }

        stdout = io.StringIO()
        with (
            mock.patch.object(self.module.argparse.ArgumentParser, "parse_args", return_value=args),
            mock.patch.object(self.module, "geocode", return_value=geocode_result),
            mock.patch.object(self.module, "forecast", return_value=forecast_result) as forecast_mock,
            redirect_stdout(stdout),
        ):
            self.module.main()

        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["forecast_days"], 16)
        self.assertEqual(forecast_mock.call_args.args[2], 16)

    def test_main_returns_structured_geocode_error(self):
        args = Namespace(city="Seattle", days=3, units="english", country=None, state=None)
        stderr = io.StringIO()

        with (
            mock.patch.object(self.module.argparse.ArgumentParser, "parse_args", return_value=args),
            mock.patch.object(self.module, "geocode", side_effect=urllib.error.URLError("dns failure")),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                self.module.main()

        self.assertEqual(ctx.exception.code, 2)
        payload = json.loads(stderr.getvalue())
        self.assertEqual(payload["error"], "Geocoding request failed")
        self.assertEqual(payload["stage"], "geocode")
        self.assertIn("dns failure", payload["detail"])

    def test_main_returns_structured_forecast_http_error(self):
        args = Namespace(city="Seattle", days=3, units="english", country=None, state=None)
        geocode_result = [
            {
                "name": "Seattle",
                "admin1": "Washington",
                "country": "United States",
                "country_code": "US",
                "timezone": "America/Los_Angeles",
                "latitude": 47.6062,
                "longitude": -122.3321,
            }
        ]
        stderr = io.StringIO()
        http_error = urllib.error.HTTPError(
            url="https://api.open-meteo.com/v1/forecast",
            code=503,
            msg="Service Unavailable",
            hdrs=None,
            fp=None,
        )

        with (
            mock.patch.object(self.module.argparse.ArgumentParser, "parse_args", return_value=args),
            mock.patch.object(self.module, "geocode", return_value=geocode_result),
            mock.patch.object(self.module, "forecast", side_effect=http_error),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                self.module.main()

        self.assertEqual(ctx.exception.code, 2)
        payload = json.loads(stderr.getvalue())
        self.assertEqual(payload["error"], "Forecast request failed")
        self.assertEqual(payload["stage"], "forecast")
        self.assertEqual(payload["location"], "Seattle")
        self.assertEqual(payload["detail"], "HTTP 503")

    def test_main_returns_structured_forecast_json_decode_error(self):
        args = Namespace(city="Seattle", days=3, units="english", country=None, state=None)
        geocode_result = [
            {
                "name": "Seattle",
                "admin1": "Washington",
                "country": "United States",
                "country_code": "US",
                "timezone": "America/Los_Angeles",
                "latitude": 47.6062,
                "longitude": -122.3321,
            }
        ]
        stderr = io.StringIO()

        with (
            mock.patch.object(self.module.argparse.ArgumentParser, "parse_args", return_value=args),
            mock.patch.object(self.module, "geocode", return_value=geocode_result),
            mock.patch.object(
                self.module,
                "forecast",
                side_effect=json.JSONDecodeError("Expecting value", "not-json", 0),
            ),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                self.module.main()

        self.assertEqual(ctx.exception.code, 2)
        payload = json.loads(stderr.getvalue())
        self.assertEqual(payload["error"], "Forecast response was not valid JSON")
        self.assertEqual(payload["stage"], "forecast")
        self.assertEqual(payload["location"], "Seattle")

    def test_main_returns_ambiguous_location_error(self):
        args = Namespace(city="Springfield", days=3, units="english", country=None, state=None)
        geocode_result = [
            {
                "name": "Springfield",
                "admin1": "Illinois",
                "country": "United States",
                "country_code": "US",
                "latitude": 39.7817,
                "longitude": -89.6501,
            },
            {
                "name": "Springfield",
                "admin1": "Missouri",
                "country": "United States",
                "country_code": "US",
                "latitude": 37.2089,
                "longitude": -93.2923,
            },
        ]
        stderr = io.StringIO()

        with (
            mock.patch.object(self.module.argparse.ArgumentParser, "parse_args", return_value=args),
            mock.patch.object(self.module, "geocode", return_value=geocode_result),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                self.module.main()

        self.assertEqual(ctx.exception.code, 1)
        payload = json.loads(stderr.getvalue())
        self.assertEqual(payload["error"], "Ambiguous location")
        self.assertEqual(len(payload["candidates"]), 2)

    def test_main_rejects_invalid_country_code(self):
        args = Namespace(city="Seattle", days=3, units="english", country="USA", state=None)
        stderr = io.StringIO()

        with (
            mock.patch.object(self.module.argparse.ArgumentParser, "parse_args", return_value=args),
            mock.patch.object(self.module, "geocode") as geocode_mock,
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                self.module.main()

        self.assertEqual(ctx.exception.code, 1)
        geocode_mock.assert_not_called()
        payload = json.loads(stderr.getvalue())
        self.assertEqual(payload["error"], "Invalid country code")

    def test_geocode_accepts_state_abbreviation(self):
        geocode_payload = {
            "results": [
                {
                    "name": "Springfield",
                    "admin1": "Illinois",
                    "country": "United States",
                    "country_code": "US",
                    "latitude": 39.7817,
                    "longitude": -89.6501,
                },
                {
                    "name": "Springfield",
                    "admin1": "Missouri",
                    "country": "United States",
                    "country_code": "US",
                    "latitude": 37.2089,
                    "longitude": -93.2923,
                },
            ]
        }

        with mock.patch.object(
            self.module.urllib.request,
            "urlopen",
            return_value=DummyResponse(json.dumps(geocode_payload)),
        ) as urlopen_mock:
            results = self.module.geocode("Springfield", country="US", state="IL")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["admin1"], "Illinois")
        request_url = urlopen_mock.call_args.args[0]
        self.assertIn("countryCode=US", request_url)

    def test_geocode_state_filter_returns_empty_when_no_match(self):
        geocode_payload = {
            "results": [
                {
                    "name": "Springfield",
                    "admin1": "Missouri",
                    "country": "United States",
                    "country_code": "US",
                    "latitude": 37.2089,
                    "longitude": -93.2923,
                }
            ]
        }

        with mock.patch.object(
            self.module.urllib.request,
            "urlopen",
            return_value=DummyResponse(json.dumps(geocode_payload)),
        ):
            results = self.module.geocode("Springfield", country="US", state="IL")

        self.assertEqual(results, [])


if __name__ == "__main__":
    unittest.main()
