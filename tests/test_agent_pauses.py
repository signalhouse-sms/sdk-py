"""Request-contract coverage for the expected subgroup on the agent pause and resume calls."""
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

# Placeholder credential for the request-capturing transport.
TEST_KEY = "test"
CONVERSATION = ("sms", "14195550100", "19185550111")
URL = "https://example.invalid/agent/pauses/sms/14195550100/19185550111"


class AgentPauseContracts(unittest.TestCase):
    def setUp(self):
        self.sdk = SignalHouseSDK(api_key=TEST_KEY, base_url="https://example.invalid")
        self.calls = []

        def request(**kwargs):
            self.calls.append(kwargs)
            return types.SimpleNamespace(status_code=200, json=lambda: {}, text="{}")

        self.sdk._session = types.SimpleNamespace(request=request)

    def last(self):
        """Return (method, url, JSON body) of the last captured request."""
        call = self.calls[-1]
        return call["method"], call["url"], call.get("json")

    def test_resume_sends_expected_subgroup_in_the_query(self):
        self.sdk.agents.resume_agent_conversation(*CONVERSATION, expected_subgroup_id="S0000001")
        self.assertEqual(self.last(), ("DELETE", f"{URL}?expectedSubgroupId=S0000001", None))

    def test_resume_without_expected_subgroup_is_unchanged(self):
        self.sdk.agents.resume_agent_conversation(*CONVERSATION)
        self.assertEqual(self.last(), ("DELETE", URL, None))

    def test_resume_sends_an_empty_expected_subgroup_so_the_api_refuses_it(self):
        self.sdk.agents.resume_agent_conversation(*CONVERSATION, expected_subgroup_id="")
        self.assertEqual(self.last(), ("DELETE", f"{URL}?expectedSubgroupId=", None))

    def test_resume_refuses_an_expected_subgroup_that_is_not_a_string(self):
        for value in ([], ["S0000001"], 1):
            with self.subTest(value=value), self.assertRaises(SignalHouseValidationError):
                self.sdk.agents.resume_agent_conversation(*CONVERSATION, expected_subgroup_id=value)
        self.assertEqual(self.calls, [])

    def test_pause_sends_expected_subgroup_in_the_body(self):
        pause_data = {"reason": "human_reply", "expectedSubgroupId": "S0000001"}
        self.sdk.agents.pause_agent_conversation(*CONVERSATION, pause_data)
        self.assertEqual(self.last(), ("PUT", URL, pause_data))

        self.sdk.agents.pause_agent_conversation(*CONVERSATION)
        self.assertEqual(self.last(), ("PUT", URL, {}))


if __name__ == "__main__":
    unittest.main()
