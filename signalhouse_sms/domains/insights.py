"""Insights domain for the SignalHouse SDK."""

from __future__ import annotations

from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from ..client import SignalHouseSDK


class Insights:
    """AI Insights reads under /insights: reports, replies, the AI read of one message, and calls.

    Rates in every response are percentages, unrounded. ``responseRate`` is
    replies per 100 sends, so it goes above 100 when replies outnumber sends.
    Text with emphasis is ``{text, highlights}``, each highlight a
    ``{start, end}`` range counted in Unicode code points (end exclusive), so
    ``text[start:end]`` slices it in Python. The routes return 404 until AI
    Insights is enabled on the API.
    """

    def __init__(self, sdk: SignalHouseSDK) -> None:
        self._sdk = sdk

    def get_insight_report(
        self,
        *,
        level: str,
        group_id: str | None = None,
        id: str | None = None,
        window_days: int | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        date_bounds: str | None = None,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Get the AI Insights report for one campaign, brand, subgroup or the whole account.

        Allowed roles: api, admin, developer, billing, user.

        The report covers 1, 7 or 30 days: the last ones, or your own dates with
        ``start_date`` and ``end_date``. ``status`` is ``ready`` with figures,
        ``collecting`` while the scope has too little traffic or history, and
        ``disabled`` when AI Insights are off for the group. Without ``start_date``
        and ``end_date``, figures come from the hourly report (UTC days);
        ``generatedAt`` says when they were computed. With them, figures are read
        for your own dates and kept for 1 minute; if they are not read within 3
        seconds, the server is too busy to read them, or the read fails, the hourly
        report comes back instead, with its own window and UTC trend days. With no
        hourly report yet, a ``collecting`` report comes back on your dates.

        Args:
            level: What the report covers: "account", "subgroup", "brand" or "campaign" (required).
            group_id: The Group ID.
            id: The subgroup, brand or campaign ID. Required below the account level; leave it out for account.
            window_days: The period in days: 1, 7 or 30. Omitted: 7. With start_date and end_date, the length they must span, give or take an hour: send 1 or 30 for a range of that length.
            start_date: Start of the period on your own dates (ISO-8601 date or timestamp), not in the future. Send it with end_date, or neither. A date names a whole UTC day; for your own day, send timestamps with your UTC offset and date_bounds "exact".
            end_date: End of the period, inclusive (ISO-8601 date or timestamp): no later than the end of today, and in "exact" mode not a midnight (end at 23:59:59.999). In "exact" mode its UTC offset sets the days of the daily trend.
            date_bounds: "day" widens each date to its whole UTC day; "exact" uses each timestamp as sent. Omitted: "day". Only with start_date and end_date.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header; a retry with the same key and request replays the first response.

        Returns:
            Standardized response dict; data is the report: level, id, name, registrationType,
            window, generatedAt, nextRefreshAt, status, collecting, outlook, confidence, volume,
            metrics, sentimentSeries, lead, summary, working, hurting, drivers, recommendations,
            templates and campaignsToWatch.

        Raises:
            SignalHouseValidationError: If level is missing.
        """
        self._sdk._require({"level": level})
        query_string = self._sdk._get_query_string({
            "groupId": group_id,
            "level": level,
            "id": id,
            "windowDays": window_days,
            "startDate": start_date,
            "endDate": end_date,
            "dateBounds": date_bounds,
        })
        return self._sdk._request(
            f"/insights{query_string}",
            method="GET",
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )

    def get_reply_insights(
        self,
        *,
        group_id: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        date_bounds: str | None = None,
        subgroup_id: str | list[str] | None = None,
        brand_id: str | list[str] | None = None,
        campaign_id: str | list[str] | None = None,
        phone_number: str | list[str] | None = None,
        carrier: str | list[str] | None = None,
        channel: str | list[str] | None = None,
        region: str | list[str] | None = None,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Get what the replies in a date range were about, with the same filters as messages.get_analytics.

        Allowed roles: api, admin, developer, billing, user.

        Returns counts, reply sentiment, themes by intent and up to 3 notable
        items, read live on every request. The range is at most 31 days.
        ``status`` is ``ready`` from 200 scored replies, ``collecting`` below
        that, and ``disabled`` when AI Insights are off for the group.

        Args:
            group_id: The Group ID.
            start_date: Start of the range (ISO-8601 date or timestamp). Required by the API.
            end_date: End of the range (ISO-8601 date or timestamp). Required by the API.
            date_bounds: "day" widens each date to its whole UTC day; "exact" uses each timestamp as sent. Omitted: "day".
            subgroup_id: Filter by subgroup; a single value, a list, or a comma-separated string.
            brand_id: Filter by brand; a single value, a list, or a comma-separated string.
            campaign_id: Filter by campaign; a single value, a list, or a comma-separated string.
            phone_number: Filter by your sending number; a single value, a list, or a comma-separated string.
            carrier: Filter replies by carrier; pass a list for several. A comma is read as part of the carrier name.
            channel: Filter by channel: tenDLC, virtualLongCode, alphanumeric, tollFree, shortCode or p2p; single value or list.
            region: Filter by region, as on messages.get_analytics; single value or list.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header; a retry with the same key and request replays the first response.

        Returns:
            Standardized response dict; data is the summary: range, generatedAt, status, scope,
            replies, responses, optOuts, scoredReplies, sentiment, themes and notable.
        """
        query_string = self._sdk._get_query_string({
            "groupId": group_id,
            "startDate": start_date,
            "endDate": end_date,
            "dateBounds": date_bounds,
            "subgroupId": subgroup_id,
            "brandId": brand_id,
            "campaignId": campaign_id,
            "phoneNumber": phone_number,
            "carrier": carrier,
            "channel": channel,
            "region": region,
        })
        return self._sdk._request(
            f"/insights/replies{query_string}",
            method="GET",
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )

    def get_message_insight(
        self,
        *,
        id: str,
        group_id: str | None = None,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Get the AI read of one message, made live on every request.

        Allowed roles: api, admin, developer, billing, user.

        A reply gets its intent and, when matched, the message it answered; a
        sent message gets its template's figures for the last 7 days and the
        traits that work for or against it. ``status`` is ``ready`` or ``disabled``.

        Args:
            id: The message's _id (required).
            group_id: The Group ID.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header; a retry with the same key and request replays the first response.

        Returns:
            Standardized response dict; data is the read: messageId, direction, status,
            campaignId, campaignName, registrationType, intent, inReplyTo, template and traits.

        Raises:
            SignalHouseValidationError: If id is missing.
        """
        self._sdk._require({"id": id})
        query_string = self._sdk._get_query_string({
            "groupId": group_id,
            "id": id,
        })
        return self._sdk._request(
            f"/insights/message{query_string}",
            method="GET",
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )

    def get_voice_insights(
        self,
        *,
        group_id: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        previous_start_date: str | None = None,
        previous_end_date: str | None = None,
        direction: str | None = None,
        call_source: str | None = None,
        subgroup_id: str | None = None,
        number: str | None = None,
        carrier: str | None = None,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Get what needs attention on a group's calls in a period, against the period before it.

        Allowed roles: api, admin, developer, billing, user.

        Returns alerts, worst first, and a short AI summary of them. ``status`` is
        ``ready``, ``collecting`` while the period has fewer than ``minCalls`` calls,
        or ``disabled`` when voice insights are off for the group.

        Args:
            group_id: The Group ID.
            start_date: Start of the period (ISO-8601 date or timestamp). Required by the API. A timestamp is used as sent; a date names its whole UTC day.
            end_date: End of the period, inclusive (ISO-8601 date or timestamp). Required by the API.
            previous_start_date: Start of the period to compare with. Send it with previous_end_date, or neither. Omitted: the same length of time just before start_date.
            previous_end_date: End of the period to compare with, inclusive; before start_date.
            direction: Only "INBOUND" or "OUTBOUND" calls. Omitted: both.
            call_source: Filter by call source, a comma-separated list like "AI_VOICE,WEBRTC".
            subgroup_id: Filter by subgroup.
            number: Filter by phone number: matches part of either side of the call.
            carrier: Filter by carrier.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header; a retry with the same key and request replays the first response.

        Returns:
            Standardized response dict; data is the read: status, groupId, range, generatedAt,
            totalCalls, minCalls, compared, summary and alerts.
        """
        query_string = self._sdk._get_query_string({
            "groupId": group_id,
            "startDate": start_date,
            "endDate": end_date,
            "previousStartDate": previous_start_date,
            "previousEndDate": previous_end_date,
            "direction": direction,
            "callSource": call_source,
            "subgroupId": subgroup_id,
            "number": number,
            "carrier": carrier,
        })
        return self._sdk._request(
            f"/insights/voice{query_string}",
            method="GET",
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )
