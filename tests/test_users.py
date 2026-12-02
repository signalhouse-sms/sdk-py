"""Request-contract coverage for the users domain list filters and filter options."""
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

from signalhouse_sms import SignalHouseSDK  # noqa: E402

# Placeholder credential for the request-capturing transport.
TEST_KEY = "test"


class CaptureSession:
    """Record each request and answer 200 with an empty JSON body."""

    def __init__(self):
        self.calls = []

    def request(self, **kwargs):
        self.calls.append(kwargs)
        return types.SimpleNamespace(status_code=200, json=lambda: {}, text="{}")


class UsersContracts(unittest.TestCase):
    def setUp(self):
        self.sdk = SignalHouseSDK(api_key=TEST_KEY, base_url="https://example.invalid", enable_admin=True)
        self.session = self.sdk._session = CaptureSession()

    def last(self):
        """Return (path, query dict, request kwargs) of the last captured request."""
        call = self.session.calls[-1]
        parts = urlsplit(call["url"])
        return parts.path, parse_qs(parts.query), call

    def test_admin_get_users_sends_list_filters(self):
        self.sdk.users.admin.get_users(group_ids=["G1", "G2"], subgroup_ids=["S1"], status=["active", "inactive"])
        path, query, call = self.last()
        self.assertEqual((path, call["method"]), ("/user", "GET"))
        self.assertEqual(query, {"groupIds": ["G1", "G2"], "subgroupIds": ["S1"], "status": ["active", "inactive"]})

    def test_admin_get_users_without_filters_is_unchanged(self):
        self.sdk.users.admin.get_users(email="a@b.co")
        path, query, _ = self.last()
        self.assertEqual((path, query), ("/user", {"email": ["a@b.co"]}))

    def test_get_users_sends_list_filters(self):
        self.sdk.users.get_users(group_ids=["G1"], subgroup_ids="S1", status="active")
        path, query, _ = self.last()
        self.assertEqual(path, "/user")
        self.assertEqual(query, {"groupIds": ["G1"], "subgroupIds": ["S1"], "status": ["active"]})

    def test_get_user_filter_options(self):
        self.sdk.users.admin.get_user_filter_options(search="acme", limit=50)
        path, query, call = self.last()
        self.assertEqual((path, call["method"]), ("/user/filter-options", "GET"))
        self.assertEqual(query, {"search": ["acme"], "limit": ["50"]})

        self.sdk.users.admin.get_user_filter_options()
        self.assertEqual(self.session.calls[-1]["url"], "https://example.invalid/user/filter-options")


if __name__ == "__main__":
    unittest.main()
