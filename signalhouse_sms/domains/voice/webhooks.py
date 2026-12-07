"""Voice Webhooks — the endpoints the Voice service sends call, recording and conference events to.

Events cover every call on the account, however the number is routed (softphone,
forwarding, call flows, programmable call control). Each delivery is signed exactly
like the messaging API's webhooks (``X-SignalHouse-Signature-V1``: HMAC-SHA256 over
``<timestamp>.<raw body>``, keyed with the endpoint's signing secret), so the same
verifier checks it. Wraps the Voice service's ``/voice/api/v1/webhooks`` surface.
Accessed via ``sdk.voice.webhooks``.
"""

from __future__ import annotations

from typing import Any, TYPE_CHECKING
from urllib.parse import quote

if TYPE_CHECKING:
    from ...client import SignalHouseSDK


class Webhooks:
    """Voice webhook endpoints and their deliveries. Accessed via ``sdk.voice.webhooks``."""

    def __init__(self, sdk: SignalHouseSDK) -> None:
        self._sdk = sdk

    def create_endpoint(
        self,
        endpoint_data: dict[str, Any],
        *,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Register an endpoint. The response includes its signing secret, shown
        only here and on ``rotate_endpoint_secret``.
        ``POST /voice/api/v1/webhooks/endpoints``.

        Allowed roles: api, admin, developer.

        Returns ``{ success, data: { id, name, url, failoverUrl, eventTypes,
        enabled, timeoutSeconds, signingSecret, createdAt, updatedAt } }`` (201).

        Args:
            endpoint_data: ``{"name", "url", "failoverUrl"?, "eventTypes",
                "timeoutSeconds"?}`` (camelCase, as the API expects). ``name`` is
                a label, 1-255 characters; ``url`` a public http(s) URL to send
                events to; ``failoverUrl`` is tried when ``url`` doesn't accept an
                event, and a delivery there counts as delivered. ``eventTypes``
                lists the events to send, e.g. ``["call.completed",
                "call.missed", "recording.ready"]``. Call events: call.ringing,
                call.answered, call.completed, call.failed, call.busy,
                call.no_answer, call.canceled, call.missed. Also gather.ended,
                recording.ready, recording.completed, transcription.completed,
                conference.created, conference.participant.joined,
                conference.participant.left, conference.ended.
                ``timeoutSeconds`` is how long to wait for a response (1-60,
                default 30; at most 10 are used per attempt).
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.

        Raises:
            SignalHouseValidationError: If endpoint_data is missing.
        """
        self._sdk._require({"endpointData": endpoint_data})
        return self._sdk._request(
            "/voice/api/v1/webhooks/endpoints",
            method="POST",
            body=endpoint_data,
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )

    def list_endpoints(
        self,
        *,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """List the account's endpoints (without signing secrets).
        ``GET /voice/api/v1/webhooks/endpoints``.

        Allowed roles: api, admin, developer, billing, user.

        Returns ``{ success, data: [{ id, name, url, failoverUrl, eventTypes,
        enabled, timeoutSeconds, deliveryCount, createdAt, updatedAt }] }``.

        Args:
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.
        """
        return self._sdk._request(
            "/voice/api/v1/webhooks/endpoints", method="GET", token=token, headers=headers, idempotency_key=idempotency_key,
        )

    def get_endpoint(
        self,
        id: str,
        *,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Get one endpoint and its 20 most recent delivery attempts (without its
        signing secret). ``GET /voice/api/v1/webhooks/endpoints/:id``.

        Allowed roles: api, admin, developer, billing, user.

        Returns ``{ success, data: { ...endpoint, deliveries: [{ id, eventId,
        attempt, responseStatus, deliveredAt }] } }``.

        Args:
            id: The endpoint ID.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.

        Raises:
            SignalHouseValidationError: If id is missing.
        """
        self._sdk._require({"id": id})
        safe_id = quote(str(id), safe="")
        return self._sdk._request(
            f"/voice/api/v1/webhooks/endpoints/{safe_id}", method="GET", token=token, headers=headers, idempotency_key=idempotency_key,
        )

    def update_endpoint(
        self,
        id: str,
        endpoint_data: dict[str, Any],
        *,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Change an endpoint. Only the fields given change.
        ``PUT /voice/api/v1/webhooks/endpoints/:id``.

        Allowed roles: api, admin, developer.

        Returns ``{ success, data: { ...endpoint } }``.

        Args:
            id: The endpoint ID.
            endpoint_data: Any of ``{"name", "url", "failoverUrl", "eventTypes",
                "enabled", "timeoutSeconds"}`` (camelCase, as the API expects).
                ``failoverUrl`` set to ``None`` removes it; ``eventTypes``
                replaces the list; ``enabled: False`` stops deliveries without
                deleting the endpoint; ``timeoutSeconds`` is 1-60.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.

        Raises:
            SignalHouseValidationError: If id or endpoint_data is missing.
        """
        self._sdk._require({"id": id, "endpointData": endpoint_data})
        safe_id = quote(str(id), safe="")
        return self._sdk._request(
            f"/voice/api/v1/webhooks/endpoints/{safe_id}",
            method="PUT",
            body=endpoint_data,
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )

    def delete_endpoint(
        self,
        id: str,
        *,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Delete an endpoint and its delivery history.
        ``DELETE /voice/api/v1/webhooks/endpoints/:id``.

        Allowed roles: api, admin, developer.

        Returns ``{ success, data: { deleted: true } }``.

        Args:
            id: The endpoint ID.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.

        Raises:
            SignalHouseValidationError: If id is missing.
        """
        self._sdk._require({"id": id})
        safe_id = quote(str(id), safe="")
        return self._sdk._request(
            f"/voice/api/v1/webhooks/endpoints/{safe_id}", method="DELETE", token=token, headers=headers, idempotency_key=idempotency_key,
        )

    def rotate_endpoint_secret(
        self,
        id: str,
        *,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Replace an endpoint's signing secret. The old secret stops working
        immediately. ``POST /voice/api/v1/webhooks/endpoints/:id/rotate-secret``.

        Sends an empty JSON body: the SDK always declares JSON, and the Voice
        service rejects a JSON request with no body at all.

        Allowed roles: api, admin, developer.

        Returns ``{ success, data: { id, name, signingSecret } }``.

        Args:
            id: The endpoint ID.
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.

        Raises:
            SignalHouseValidationError: If id is missing.
        """
        self._sdk._require({"id": id})
        safe_id = quote(str(id), safe="")
        return self._sdk._request(
            f"/voice/api/v1/webhooks/endpoints/{safe_id}/rotate-secret",
            method="POST",
            body={},
            token=token,
            headers=headers,
            idempotency_key=idempotency_key,
        )

    def list_deliveries(
        self,
        *,
        endpoint_id: str | None = None,
        event_id: str | None = None,
        page: int | None = None,
        limit: int | None = None,
        token: str | None = None,
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """List delivery attempts, newest first: the request sent and the
        response received. ``GET /voice/api/v1/webhooks/deliveries``.

        Allowed roles: api, admin, developer, billing, user.

        Returns ``{ success, data: [{ id, webhookEndpointId, eventId, attempt,
        requestHeaders, requestBody, responseStatus, responseBody, deliveredAt,
        webhookEndpoint }], page, limit, total }``.

        Args:
            endpoint_id: Only deliveries to this endpoint. Serialized as ``endpoint_id``.
            event_id: Only attempts for this event (the ``meta.event_id`` of a
                delivery). Serialized as ``event_id``.
            page: Page number, from 1.
            limit: Page size, 1-100 (default 20).
            token: Optional bearer token for authentication.
            headers: Additional headers to include in the request.
            idempotency_key: Sent as the Idempotency-Key header, but the Voice service ignores it: a retry is a new request.
        """
        query_string = self._sdk._get_query_string({
            "endpoint_id": endpoint_id or None,
            "event_id": event_id or None,
            "page": page,
            "limit": limit,
        })
        return self._sdk._request(
            f"/voice/api/v1/webhooks/deliveries{query_string}", method="GET", token=token, headers=headers, idempotency_key=idempotency_key,
        )
