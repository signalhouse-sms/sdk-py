"""Request-contract coverage for the insights reads."""
import importlib.util
from pathlib import Path
import unittest
from urllib.parse import parse_qsl, urlencode, urlsplit


def load_domain(name):
    """Load a domain without constructing an authenticated network client."""
    path = Path(__file__).resolve().parents[1] / "signalhouse_sms" / "domains" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CaptureClient:
    """Capture serialized requests without sending them."""

    def __init__(self):
        self.calls = []

    def _require(self, values):
        missing = [key for key, value in values.items() if value is None or value == ""]
        if missing:
            raise ValueError(f"Missing required parameter: {missing[0]}")

    def _request(self, path, **kwargs):
        self.calls.append((path, kwargs))
        return {"success": True}

    def _get_query_string(self, values):
        """Serialize the params the way the SDK does: lists become repeated keys."""
        return "?" + urlencode({key: value for key, value in values.items() if value is not None}, doseq=True)


class InsightsContracts(unittest.TestCase):
    def setUp(self):
        self.client = CaptureClient()
        self.domain = load_domain("insights").Insights(self.client)

    def test_report_reads_insights_with_level_id_and_window(self):
        self.domain.get_insight_report(group_id="G0000001", level="campaign", id="CABC123", window_days=30, token="session")
        path, request = self.client.calls[-1]
        parts = urlsplit(path)
        self.assertEqual(parts.path, "/insights")
        self.assertEqual(parse_qsl(parts.query), [("groupId", "G0000001"), ("level", "campaign"), ("id", "CABC123"), ("windowDays", "30")])
        self.assertEqual(request["method"], "GET")
        self.assertEqual(request["token"], "session")

    def test_report_sends_the_viewers_dates_and_date_bounds(self):
        self.domain.get_insight_report(group_id="G0000001", level="account", window_days=7, start_date="2026-12-01T00:00:00-05:00", end_date="2026-12-07T23:59:59.999-05:00", date_bounds="exact")
        path, _ = self.client.calls[-1]
        self.assertEqual(parse_qsl(urlsplit(path).query), [("groupId", "G0000001"), ("level", "account"), ("windowDays", "7"), ("startDate", "2026-12-01T00:00:00-05:00"), ("endDate", "2026-12-07T23:59:59.999-05:00"), ("dateBounds", "exact")])

    def test_report_leaves_out_what_is_not_given_and_needs_level(self):
        self.domain.get_insight_report(group_id="G0000001", level="account")
        self.assertEqual(self.client.calls[-1][0], "/insights?groupId=G0000001&level=account")
        with self.assertRaisesRegex(ValueError, "level"):
            self.domain.get_insight_report(group_id="G0000001", level=None)
        self.assertEqual(len(self.client.calls), 1)

    def test_replies_send_every_filter_and_each_carrier_as_its_own_key(self):
        self.domain.get_reply_insights(
            group_id="G0000001",
            start_date="2026-12-01",
            end_date="2026-12-07",
            date_bounds="exact",
            subgroup_id="S0000001",
            brand_id="BABC123",
            campaign_id=["CABC123", "CDEF456"],
            phone_number="+15555550100",
            carrier=["AT&T Wireless", "Carrier, Inc."],
            channel=["tenDLC", "tollFree"],
            region="US",
            token="session",
        )
        path, request = self.client.calls[-1]
        parts = urlsplit(path)
        query = parse_qsl(parts.query)
        self.assertEqual(parts.path, "/insights/replies")
        self.assertEqual(request["method"], "GET")
        self.assertEqual(request["token"], "session")
        self.assertEqual([value for key, value in query if key == "carrier"], ["AT&T Wireless", "Carrier, Inc."])
        self.assertEqual([value for key, value in query if key == "campaignId"], ["CABC123", "CDEF456"])
        self.assertEqual([value for key, value in query if key == "channel"], ["tenDLC", "tollFree"])
        self.assertEqual(
            {key: value for key, value in query if key not in ("carrier", "campaignId", "channel")},
            {
                "groupId": "G0000001",
                "startDate": "2026-12-01",
                "endDate": "2026-12-07",
                "dateBounds": "exact",
                "subgroupId": "S0000001",
                "brandId": "BABC123",
                "phoneNumber": "+15555550100",
                "region": "US",
            },
        )

    def test_message_reads_insights_message_and_needs_id(self):
        self.domain.get_message_insight(group_id="G0000001", id="6750f1c2a1b2c3d4e5f60718", token="session")
        path, request = self.client.calls[-1]
        self.assertEqual(path, "/insights/message?groupId=G0000001&id=6750f1c2a1b2c3d4e5f60718")
        self.assertEqual(request["method"], "GET")
        self.assertEqual(request["token"], "session")
        with self.assertRaisesRegex(ValueError, "id"):
            self.domain.get_message_insight(group_id="G0000001", id="")
        self.assertEqual(len(self.client.calls), 1)

    def test_voice_reads_insights_voice(self):
        self.domain.get_voice_insights(
            group_id="G0000001",
            start_date="2026-12-08",
            end_date="2026-12-14",
            previous_start_date="2026-12-01",
            previous_end_date="2026-12-07",
            direction="OUTBOUND",
            call_source="AI_VOICE",
            subgroup_id="S0000001",
            number="15555550100",
            carrier="Verizon",
            token="session",
        )
        path, request = self.client.calls[-1]
        self.assertEqual(
            path,
            "/insights/voice?groupId=G0000001&startDate=2026-12-08&endDate=2026-12-14"
            "&previousStartDate=2026-12-01&previousEndDate=2026-12-07&direction=OUTBOUND&callSource=AI_VOICE"
            "&subgroupId=S0000001&number=15555550100&carrier=Verizon",
        )
        self.assertEqual(request["method"], "GET")
        self.assertEqual(request["token"], "session")


if __name__ == "__main__":
    unittest.main()
