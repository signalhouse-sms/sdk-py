"""Request-contract coverage for max_queue_seconds on the send methods."""
import importlib.util
from pathlib import Path
import unittest


def load_messages():
    """Load the messages domain without constructing an authenticated network client."""
    path = Path(__file__).resolve().parents[1] / "signalhouse_sms" / "domains" / "messages.py"
    spec = importlib.util.spec_from_file_location("messages", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CaptureClient:
    """Capture requests without sending them."""

    def __init__(self):
        self.sent = None

    def _require(self, values):
        pass

    def _request(self, path, **kwargs):
        self.sent = kwargs["body"]

    def _multipart_request(self, path, **kwargs):
        self.sent = kwargs["form_data"]


class MaxQueueSecondsTest(unittest.TestCase):
    def test_on_the_wire_only_when_set(self):
        client = CaptureClient()
        messages = load_messages()
        domain = next(v for k, v in vars(messages).items() if k.startswith("Message") and isinstance(v, type))(client)
        for name, expected in (("send_sms", 120), ("send_mms", "120"), ("send_group_message", "120")):
            send = getattr(domain, name)
            send("15550000001", ["15550000002"], "hi", max_queue_seconds=120)
            self.assertEqual(client.sent["maxQueueSeconds"], expected)
            send("15550000001", ["15550000002"], "hi")
            self.assertNotIn("maxQueueSeconds", client.sent)


if __name__ == "__main__":
    unittest.main()
