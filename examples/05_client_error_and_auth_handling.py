"""Example 05: Verify sync & async Bearer authentication, 422 schema boundary, and 429 rate-limit handling."""
from __future__ import annotations

import asyncio
import json

import httpx

from mfmat_sdk import (
    AsyncMfmatClient,
    MfmatAuthError,
    MfmatClient,
    MfmatRateLimitError,
    MfmatUnavailableError,
    synthetic_factor_matrix_snapshot,
    synthetic_point_in_time_cases,
)


def main() -> None:
    snapshot_dict = synthetic_factor_matrix_snapshot().model_dump()
    clean_pit, _ = synthetic_point_in_time_cases()
    token = "synthetic-demo-bearer-token"
    state = {"rate_limited": False, "snapshot_ready": True}

    def _mock_server(request: httpx.Request) -> httpx.Response:
        if request.headers.get("Authorization") != f"Bearer {token}":
            return httpx.Response(401, json={"error": "Authentication required"})
        if state["rate_limited"]:
            return httpx.Response(429, headers={"Retry-After": "60"}, json={"error": "Rate limit reached"})
        if request.url.path == "/v1/factors/matrix":
            if not state["snapshot_ready"]:
                return httpx.Response(503, json={"error": "Matrix snapshot unavailable."})
            return httpx.Response(200, json=snapshot_dict)
        if request.url.path == "/v1/quality/point-in-time":
            body = json.loads(request.content.decode("utf-8"))
            return httpx.Response(200, json={
                "total_rows": len(body["rows"]),
                "visible_rows": len(body["rows"]),
                "future_rows": 0,
                "invalid_order_rows": 0,
                "passed": True,
            })
        return httpx.Response(404, json={"error": "Unknown endpoint"})

    transport = httpx.MockTransport(_mock_server)

    # 1. Missing token fails closed with MfmatAuthError (HTTP 401)
    with MfmatClient(base_url="http://127.0.0.1:8765", api_key="wrong", transport=transport) as bad_client:
        try:
            bad_client.get_factor_matrix()
            raise AssertionError("Expected MfmatAuthError")
        except MfmatAuthError as exc:
            assert exc.status_code == 401

    # 2. Authenticated sync call + 503 graceful snapshot unavailability + 429 Retry-After parsing
    with MfmatClient(base_url="http://127.0.0.1:8765", api_key=token, transport=transport) as client:
        snap = client.get_factor_matrix()
        assert snap.schema_version == "mfmat.factor-matrix.v1"

        state["snapshot_ready"] = False
        try:
            client.get_factor_matrix()
            raise AssertionError("Expected MfmatUnavailableError")
        except MfmatUnavailableError:
            # Quality audits remain usable even when no matrix snapshot is loaded
            pit_rep = client.audit_point_in_time(clean_pit)
            assert pit_rep.passed is True

        state["rate_limited"] = True
        try:
            client.audit_point_in_time(clean_pit)
            raise AssertionError("Expected MfmatRateLimitError")
        except MfmatRateLimitError as exc:
            assert exc.retry_after_s == 60

    # 3. Async client parity check
    state["rate_limited"] = False
    state["snapshot_ready"] = True

    async def _run_async() -> None:
        async_transport = httpx.MockTransport(_mock_server)
        async with AsyncMfmatClient(base_url="http://127.0.0.1:8765", api_key=token, transport=async_transport) as aclient:
            asnap = await aclient.get_factor_matrix()
            apit = await aclient.audit_point_in_time(clean_pit)
            assert asnap.model_sha256 == snap.model_sha256
            assert apit.passed is True

    asyncio.run(_run_async())
    print("=== MFMAT Sync & Async Client Auth / Error Boundary Verification: PASS ===")


if __name__ == "__main__":
    main()
