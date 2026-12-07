"""sdk.voice.webhooks sends each request to the right path, method, body and query string."""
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

from signalhouse_sms import SignalHouseSDK, SignalHouseValidationError  # noqa: E402

ENDPOINT_ID = "11111111-1111-4111-8111-111111111111"
BASE = "/voice/api/v1/webhooks"


class CaptureSession:
    """Record each request and answer 200 with an empty JSON body."""

    def __init__(self):
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        return types.SimpleNamespace(status_code=200, json=lambda: {}, text="{}")


class VoiceWebhooksTests(unittest.TestCase):
    def setUp(self):
        self.sdk = SignalHouseSDK(api_key="test", base_url="https://example.invalid")
        self.session = self.sdk._session = CaptureSession()
        self.webhooks = self.sdk.voice.webhooks

    def sent(self):
        return [
            (call["method"], call["url"].replace("https://example.invalid", ""), call.get("json"))
            for call in self.session.calls
        ]

    def test_reachable_as_sdk_voice_webhooks(self):
        self.assertTrue(callable(self.sdk.voice.webhooks.create_endpoint))
        self.assertTrue(callable(self.sdk.voice.webhooks.list_deliveries))

    def test_endpoints_map_to_the_webhooks_routes(self):
        endpoint = {"name": "Call log", "url": "https://hooks.example.com/voice", "eventTypes": ["call.completed", "call.missed"]}
        self.webhooks.create_endpoint(endpoint)
        self.webhooks.list_endpoints()
        self.webhooks.get_endpoint(ENDPOINT_ID)
        self.webhooks.update_endpoint(ENDPOINT_ID, {"enabled": False})
        self.webhooks.rotate_endpoint_secret(ENDPOINT_ID)
        self.webhooks.delete_endpoint(ENDPOINT_ID)
        self.assertEqual(self.sent(), [
            ("POST", f"{BASE}/endpoints", endpoint),
            ("GET", f"{BASE}/endpoints", None),
            ("GET", f"{BASE}/endpoints/{ENDPOINT_ID}", None),
            ("PUT", f"{BASE}/endpoints/{ENDPOINT_ID}", {"enabled": False}),
            # An empty JSON body: the Voice service rejects a JSON request with no body.
            ("POST", f"{BASE}/endpoints/{ENDPOINT_ID}/rotate-secret", {}),
            ("DELETE", f"{BASE}/endpoints/{ENDPOINT_ID}", None),
        ])

    def test_endpoint_ids_are_url_encoded(self):
        self.webhooks.get_endpoint("a/b")
        self.assertEqual(self.sent()[-1][1], f"{BASE}/endpoints/a%2Fb")

    def test_per_call_token_and_idempotency_key_pass_through(self):
        self.webhooks.delete_endpoint(ENDPOINT_ID, token="t", idempotency_key="k1")
        sent_headers = self.session.calls[-1]["headers"]
        self.assertEqual(sent_headers["Authorization"], "Bearer t")
        self.assertEqual(sent_headers["Idempotency-Key"], "k1")

    def test_deliveries_send_their_filters_as_snake_case_query_parameters(self):
        self.webhooks.list_deliveries()
        self.webhooks.list_deliveries(endpoint_id=ENDPOINT_ID, event_id="evt-1", page=2, limit=50)
        self.webhooks.list_deliveries(endpoint_id="", event_id="", limit=5)
        self.assertEqual([path for _, path, _ in self.sent()], [
            f"{BASE}/deliveries",
            f"{BASE}/deliveries?endpoint_id={ENDPOINT_ID}&event_id=evt-1&page=2&limit=50",
            f"{BASE}/deliveries?limit=5",
        ])
        self.assertTrue(all(method == "GET" for method, _, _ in self.sent()))

    def test_endpoints_require_their_parameters(self):
        with self.assertRaisesRegex(SignalHouseValidationError, "endpointData"):
            self.webhooks.create_endpoint(None)
        with self.assertRaisesRegex(SignalHouseValidationError, "id"):
            self.webhooks.get_endpoint(None)
        with self.assertRaisesRegex(SignalHouseValidationError, "endpointData"):
            self.webhooks.update_endpoint(ENDPOINT_ID, None)
        with self.assertRaisesRegex(SignalHouseValidationError, "id"):
            self.webhooks.delete_endpoint("")
        with self.assertRaisesRegex(SignalHouseValidationError, "id"):
            self.webhooks.rotate_endpoint_secret(None)
        self.assertEqual(self.session.calls, [])


if __name__ == "__main__":
    unittest.main()
