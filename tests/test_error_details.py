"""Error responses expose the API body's details field without changing error."""
from pathlib import Path
import sys
import types
import unittest

SDK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SDK_ROOT))

try:
    import requests  # noqa: F401
except ImportError:
    stub = types.ModuleType("requests")
    stub.Session = type("Session", (), {"__init__": lambda self: setattr(self, "headers", {})})
    stub.exceptions = types.SimpleNamespace(RequestException=OSError, JSONDecodeError=ValueError)
    sys.modules["requests"] = stub

from signalhouse_sms import SignalHouseSDK  # noqa: E402


class FixedSession:
    """Answer every request with one status and JSON body."""

    def __init__(self, status, body):
        self.status = status
        self.body = body

    def request(self, **kwargs):
        return types.SimpleNamespace(status_code=self.status, json=lambda: self.body, text="")


class ErrorDetails(unittest.TestCase):
    def call(self, status, body):
        sdk = SignalHouseSDK(api_key="test", base_url="https://example.invalid")
        sdk._session = FixedSession(status, body)
        return sdk._request("/x")

    def test_429_connector_cap_exceeded(self):
        body = {
            "error": "Connector cap exceeded",
            "details": {"code": "CONNECTOR_CAP_EXCEEDED", "cap": "hourly", "limit": 100, "retryAfterSeconds": 1800},
        }
        res = self.call(429, body)
        self.assertFalse(res["success"])
        self.assertEqual(res["status"], 429)
        self.assertEqual(res["error"], body)
        self.assertEqual(res["details"]["code"], "CONNECTOR_CAP_EXCEEDED")
        self.assertEqual(res["details"]["retryAfterSeconds"], 1800)

    def test_503_connector_cap_unavailable(self):
        body = {"error": "Cap check unavailable", "details": {"code": "CONNECTOR_CAP_UNAVAILABLE", "retryAfterSeconds": 30}}
        res = self.call(503, body)
        self.assertEqual(res["status"], 503)
        self.assertEqual(res["details"]["code"], "CONNECTOR_CAP_UNAVAILABLE")
        self.assertEqual(res["details"]["retryAfterSeconds"], 30)

    def test_no_details_key_when_body_has_none(self):
        res = self.call(400, {"error": "Bad thing"})
        self.assertEqual(res["error"], {"error": "Bad thing"})
        self.assertNotIn("details", res)

    def test_message_still_wins_for_error(self):
        res = self.call(400, {"message": "Nope", "details": [{"field": "a"}]})
        self.assertEqual(res["error"], "Nope")
        self.assertEqual(res["details"], [{"field": "a"}])


if __name__ == "__main__":
    unittest.main()
