"""Request-contract coverage for the customer CNP campaign method."""
from pathlib import Path
import sys
import types
import unittest
from urllib.parse import parse_qs, urlsplit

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

# Placeholder credential for the request-capturing transport.
TEST_KEY = "test"

class CaptureSession:
    """Record each request and answer 200 with an empty JSON body."""

    def __init__(self):
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        return types.SimpleNamespace(status_code=200, json=lambda: {}, text="{}")

class CnpCampaignsContracts(unittest.TestCase):
    def setUp(self):
        self.sdk = SignalHouseSDK(api_key=TEST_KEY, base_url="https://example.invalid")
        self.session = self.sdk._session = CaptureSession()

    def last(self):
        """Return (path, query dict, request kwargs) of the last captured request."""
        call = self.session.calls[-1]
        parts = urlsplit(call["url"])
        return parts.path, parse_qs(parts.query), call

    def test_customer_list_reads_the_group_page(self):
        self.sdk.campaigns.get_group_cnp_campaigns(group_id="G0000001", page=2, limit=50)
        path, query, call = self.last()
        self.assertEqual((path, call["method"], call["json"]), ("/campaign/cnp/group/G0000001", "GET", None))
        self.assertEqual(query, {"page": ["2"], "limit": ["50"]})

    def test_customer_list_encodes_the_group_and_sends_no_query_without_paging(self):
        self.sdk.campaigns.get_group_cnp_campaigns(group_id="G/1")
        self.assertEqual(self.session.calls[-1]["url"], "https://example.invalid/campaign/cnp/group/G%2F1")

    def test_missing_group_fails_before_sending(self):
        with self.assertRaisesRegex(SignalHouseValidationError, ": groupId$"):
            self.sdk.campaigns.get_group_cnp_campaigns(group_id="")
        self.assertEqual(self.session.calls, [])

if __name__ == "__main__":
    unittest.main()
