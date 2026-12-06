"""Runnable example: autonomous HTTP 402 budget-cap guardrails, Idempotency-Key retries, and HTTP 403 self-recovery.

Uses an offline httpx.MockTransport simulation; does not contact a live hosted endpoint or move real funds.
"""
from __future__ import annotations

from dataclasses import dataclass
import json

import httpx

from distill_mcp_sdk import (
    ApiComplianceError,
    DistillMcpClient,
    PaymentChallengeError,
    generate_clean_and_leaky_vintages,
    generate_synthetic_observations,
)


@dataclass
class LocalAgentBudgetGuard:
    """Tracks client-side daily spend limits before signing DistillMCP payment receipts."""

    daily_cap_usd_micros: int
    spent_today_usd_micros: int = 0
    counter: int = 0

    def approve_and_mint(self, challenge) -> str:
        cost = challenge.call_price_usd_micros
        if self.spent_today_usd_micros + cost > self.daily_cap_usd_micros:
            raise PaymentChallengeError(challenge)
        self.counter += 1
        self.spent_today_usd_micros += cost
        return f"v1.mock-receipt-{self.counter}.{cost}"


def build_offline_gateway_transport() -> tuple[httpx.MockTransport, dict[str, int]]:
    state = {"server_charges": 0, "idempotent_replays": 0}
    seen_idem: dict[str, dict] = {}

    def _handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8")) if request.content else {}
        source_id = str(body.get("source_id", ""))

        if request.url.path == "/v1/transport/compliant-series" and source_id == "restricted_vendor_feed":
            return httpx.Response(
                403,
                json={
                    "error": "RESTRICTED_DATA_SOURCE_PROHIBITED",
                    "detail": "Restricted third-party feed blocked; use verified public-domain or caller BYOD sources.",
                },
            )

        if request.url.path == "/v1/analysis/point-in-time":
            if source_id == "byod_ephemeral" and not body.get("caller_rights_attested", False):
                return httpx.Response(
                    403,
                    json={
                        "error": "CALLER_RIGHTS_ATTESTATION_REQUIRED",
                        "detail": "Set caller_rights_attested=true to confirm independent upstream rights.",
                    },
                )
            return httpx.Response(
                200,
                json={
                    "schema_version": "distill-mcp/v1",
                    "audit_status": "PASS",
                    "as_of_ms": int(body["as_of_ms"]),
                    "total_records_submitted": len(body["records"]),
                    "causally_visible_records": len(body["records"]),
                    "future_records_masked": 0,
                    "violations": [],
                    "series_summaries": {},
                    "snapshot_sha256": "0" * 64,
                    "compliance_attestation": {
                        "legal_classification": "non-advisory-statistical-analysis",
                        "data_retention": "ephemeral-no-training",
                        "source_license_class": "public_domain",
                        "attribution": "Offline mock response",
                        "advisory_signals_present": False,
                    },
                },
            )

        if request.url.path == "/v1/analysis/multimodal-distill":
            idem = request.headers.get("Idempotency-Key")
            if idem and idem in seen_idem:
                state["idempotent_replays"] += 1
                return httpx.Response(200, headers={"X-Idempotent-Replay": "true"}, json=seen_idem[idem])

            n_obs = len(body.get("observations", []))
            if n_obs > 64 and "X-Agent-Payment-Receipt" not in request.headers:
                return httpx.Response(
                    402,
                    json={
                        "protocol": "x402-compatible/v1",
                        "error": "payment_or_plan_upgrade_required",
                        "code": "PAYLOAD_EXCEEDS_PLAN_LIMIT",
                        "endpoint": "/v1/analysis/multimodal-distill",
                        "current_plan": "free_sandbox",
                        "required_plan": "agent_metered",
                        "call_price_usd_micros": 5000,
                        "estimated_llm_tokens_saved": n_obs * 42 - 180,
                        "estimated_llm_cost_saved_usd_micros": 13000,
                        "roi_multiple": 2.6,
                        "payment_methods": [],
                        "sandbox_hint": "Reduce batch size <= 64 observations for zero-cost sandbox processing.",
                    },
                )

            if n_obs > 64:
                state["server_charges"] += 1
            rep = {
                "schema_version": "distill-mcp/v1",
                "status": "PASS",
                "as_of_ms": int(body["as_of_ms"]),
                "observations_processed": n_obs,
                "horizon_band_weights": {
                    "band_ultra_short": 0.25,
                    "band_short": 0.25,
                    "band_medium": 0.25,
                    "band_long": 0.25,
                },
                "state_probabilities": {
                    "state_s1_compressed": 0.25,
                    "state_s2_trending": 0.25,
                    "state_s3_dispersed": 0.25,
                    "state_s4_transitional": 0.25,
                },
                "state_entropy": 2.0,
                "cross_modal_coherence": 0.5,
                "summary_norm": 1.0,
                "summary_digest_sha256": "f" * 64,
                "raw_estimated_llm_tokens": n_obs * 42,
                "distilled_response_tokens": 180,
                "token_compression_ratio": round((n_obs * 42) / 180.0, 2),
                "compute_latency_ms": 1.0,
                "compliance_attestation": {
                    "legal_classification": "non-advisory-statistical-analysis",
                    "data_retention": "ephemeral-no-training",
                    "source_license_class": "synthetic_benchmark",
                    "attribution": "Offline mock simulation response",
                    "advisory_signals_present": False,
                },
            }
            if idem:
                seen_idem[idem] = rep
            return httpx.Response(200, json=rep)

        return httpx.Response(404, json={"error": "NOT_FOUND", "detail": request.url.path})

    return httpx.MockTransport(_handler), state


def main() -> None:
    print("Note: Offline httpx.MockTransport simulation; does not contact a hosted server or charge real funds.")

    transport, server_state = build_offline_gateway_transport()
    budget = LocalAgentBudgetGuard(daily_cap_usd_micros=10_000)

    with DistillMcpClient(
        base_url="https://api.distillmcp.dev",
        on_payment_required=budget.approve_and_mint,
        transport=transport,
    ) as client:
        # 1. Self-correction when HTTP 403 CompliancePolicyGate rejects restricted source or missing BYOD attestation
        try:
            client.transport_compliant_series({
                "source_id": "restricted_vendor_feed",
                "series_id": "DEMO",
                "start_ms": 1000,
                "end_ms": 2000,
                "as_of_ms": 3000,
            })
        except ApiComplianceError as exc:
            print(f"[Compliance 403 Blocked] {exc.code}: {exc.detail}")

        as_of_ms, clean_records, _leaky = generate_clean_and_leaky_vintages()
        try:
            client.audit_point_in_time({
                "source_id": "byod_ephemeral",
                "caller_rights_attested": False,
                "as_of_ms": as_of_ms,
                "records": [r.model_dump() for r in clean_records],
            })
        except ApiComplianceError as exc:
            print(f"[BYOD Attestation Blocked] {exc.code} -> switching to attested source")

        recovered = client.audit_point_in_time({
            "source_id": "us_treasury_fiscal",
            "as_of_ms": as_of_ms,
            "records": [r.model_dump() for r in clean_records],
        })
        print(f"[Self-Recovered Audit] status={recovered.audit_status}")

        # 2. Idempotent retry prevents double charging, and budget cap triggers safe <=64 sandbox fallback
        batch_128 = generate_synthetic_observations(count=128)
        payload_128 = {
            "source_id": "synthetic_benchmark",
            "as_of_ms": batch_128[-1].received_ms,
            "observations": batch_128,
        }
        client.distill_multimodal_stream(payload_128, idempotency_key="job-001")
        client.distill_multimodal_stream(payload_128, idempotency_key="job-001")  # safe replay, no duplicate charge
        client.distill_multimodal_stream(payload_128, idempotency_key="job-002")  # reaches 10,000 micro daily cap

        try:
            client.distill_multimodal_stream(payload_128, idempotency_key="job-003")
        except PaymentChallengeError as exc:
            print(f"[Budget Cap Reached -> Sandbox Fallback] code={exc.challenge.code} | {exc.challenge.sandbox_hint}")
            fallback = client.distill_multimodal_stream({
                "source_id": "synthetic_benchmark",
                "as_of_ms": batch_128[63].received_ms,
                "observations": batch_128[:64],
            })
            print(f"[Fallback Succeeded] processed={fallback.observations_processed} (zero additional charge)")

    print(
        f"Summary: server_charges={server_state['server_charges']} "
        f"idempotent_replays={server_state['idempotent_replays']} "
        f"budget_spent_micros={budget.spent_today_usd_micros}/{budget.daily_cap_usd_micros}"
    )
    assert server_state["server_charges"] == 2
    assert server_state["idempotent_replays"] == 1
    assert budget.spent_today_usd_micros == 10_000


if __name__ == "__main__":
    main()
