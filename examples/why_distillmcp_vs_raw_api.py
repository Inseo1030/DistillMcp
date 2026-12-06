"""Side-by-side offline demonstration: Why agents integrate DistillMCP vs. calling raw third-party APIs directly.

Note: Uses LocalDemoMcpServer static preview fixtures, `compact JSON chars / 4` size estimates,
and offline `httpx.MockTransport` — not hosted production telemetry or live API pricing.
"""
from __future__ import annotations

import json

import httpx

from distill_mcp_sdk import (
    ApiComplianceError,
    DistillMcpClient,
    generate_clean_and_leaky_vintages,
    generate_synthetic_observations,
)
from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer


def _naive_echo_majority(agent_votes: list[dict]) -> tuple[str, float]:
    """What a naive direct-API polling loop does: counts raw votes without evidence deduplication."""
    top_count = sum(1 for v in agent_votes if v["logits"][0] > v["logits"][1])
    return ("MAJORITY_ACCEPTED", top_count / max(1, len(agent_votes)))


def main() -> None:
    print("=== DistillMCP vs. Naive Direct Third-Party API Calls (Offline Preview) ===")
    print("Note: Uses local static preview fixtures (`--demo-local`) and chars/4 token estimates; hosted access is pending.")

    # 1. Silent revision backfill leakage vs. Point-in-Time Firewall
    as_of_ms, _clean, leaky = generate_clean_and_leaky_vintages()
    naive_latest_val = max(leaky, key=lambda r: (r.observed_ms, r.vintage)).value
    pit_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "audit_point_in_time",
            "arguments": {
                "source_id": "us_treasury_fiscal",
                "as_of_ms": as_of_ms,
                "records": [r.model_dump() for r in leaky],
            },
        },
    })["result"]["structuredContent"]
    print(f"[1. Causal Hygiene] Naive direct API reads latest value={naive_latest_val} silently (missed 350ms backfill).")
    print(f"                    DistillMCP `audit_point_in_time` -> {pit_res['audit_status']} (violations={len(pit_res['violations'])})")
    assert pit_res["audit_status"] == "LEAKAGE_DETECTED"

    # 2. Context-window JSON bloat vs. Multimodal Distillation schema compression
    obs = generate_synthetic_observations(count=512)
    raw_json = json.dumps([o.model_dump() for o in obs], separators=(",", ":"))
    naive_est_tokens = len(raw_json) // 4
    distill_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "distill_multimodal_stream",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": obs[-1].received_ms,
                "observations": [o.model_dump() for o in obs],
            },
        },
    })["result"]["structuredContent"]
    print(f"[2. Token Budget  ] Naive raw API JSON dump -> ~{naive_est_tokens} chars/4 estimated input tokens.")
    print(
        f"                    DistillMCP fixture response -> {distill_res['distilled_response_tokens']} tokens "
        f"({distill_res['token_compression_ratio']}x raw/fixture estimate)"
    )
    assert distill_res["token_compression_ratio"] > 100.0

    # 3. Multi-agent echo chamber vs. Independence-aware Consensus Firewall
    t0 = 1_760_040_000_000
    shared_evidence = "e" * 64
    submissions = [
        {
            "agent_id": f"agent_{i}",
            "logits": [4.0, 0.2, 0.1],
            "uncertainty": 0.1,
            "evidence_ids": [shared_evidence],
            "observed_ms": t0,
            "published_ms": t0 + 100,
            "received_ms": t0 + 200,
            "expires_ms": t0 + 60_000,
        }
        for i in range(5)
    ]
    naive_status, naive_share = _naive_echo_majority(submissions)
    consensus_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "audit_agent_consensus",
            "arguments": {
                "source_id": "byod_ephemeral",
                "caller_rights_attested": True,
                "as_of_ms": t0 + 5_000,
                "trust_profiles": [{"agent_id": f"agent_{i}", "source_group": "shared_pool"} for i in range(5)],
                "submissions": submissions,
            },
        },
    })["result"]["structuredContent"]
    print(f"[3. Echo Chamber  ] Naive 5-agent poll -> {naive_status} ({naive_share * 100:.0f}% false unanimity)")
    print(
        f"                    DistillMCP `audit_agent_consensus` -> {consensus_res['consensus_status']} "
        f"(echo_dropped={consensus_res['correlated_echo_dropped']})"
    )
    assert consensus_res["consensus_status"] == "ABSTAIN_INSUFFICIENT_INDEPENDENT_GROUPS"

    # 4. Unchecked third-party feed resale risk vs. Built-in Legal Compliance Gate
    def _mock_gate(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if body.get("source_id") == "restricted_vendor_feed":
            return httpx.Response(
                403,
                json={
                    "error": "RESTRICTED_DATA_SOURCE_PROHIBITED",
                    "detail": "Third-party restricted feed blocked; use public-domain or caller-attested BYOD.",
                },
            )
        return httpx.Response(
            200,
            json={
                "schema_version": "distill-mcp/v1",
                "source_id": body["source_id"],
                "series_id": body["series_id"],
                "license_class": "public_domain",
                "attribution": "Source: U.S. Department of the Treasury (Public Domain).",
                "source_url": "https://api.fiscaldata.treasury.gov/services/api/fiscal_service",
                "as_of_ms": body["as_of_ms"],
                "frames_count": 0,
                "frames": [],
                "batch_sha256": "0" * 64,
                "compliance_attestation": {
                    "legal_classification": "non-advisory-statistical-analysis",
                    "data_retention": "ephemeral-no-training",
                    "source_license_class": "public_domain",
                    "attribution": "Verified public-domain release.",
                    "advisory_signals_present": False,
                },
            },
        )

    with DistillMcpClient(base_url="https://api.distillmcp.dev", transport=httpx.MockTransport(_mock_gate)) as client:
        blocked_code = ""
        try:
            client.transport_compliant_series({
                "source_id": "restricted_vendor_feed",
                "series_id": "TEST",
                "start_ms": t0,
                "end_ms": t0 + 10_000,
                "as_of_ms": t0 + 20_000,
            })
        except ApiComplianceError as exc:
            blocked_code = exc.code

        ok_resp = client.transport_compliant_series({
            "source_id": "us_treasury_fiscal",
            "series_id": "us_tga_balance",
            "start_ms": t0,
            "end_ms": t0 + 10_000,
            "as_of_ms": t0 + 20_000,
        })
    print(f"[4. Compliance    ] Naive agent forwards restricted feed silently -> exposure to licensing/advisory risk.")
    print(
        f"                    DistillMCP blocks with HTTP 403 ({blocked_code}) -> self-corrects to `{ok_resp.source_id}` "
        f"({ok_resp.compliance_attestation.data_retention})"
    )
    assert blocked_code == "RESTRICTED_DATA_SOURCE_PROHIBITED"
    assert ok_resp.compliance_attestation.advisory_signals_present is False

    # ------------------------------------------------------------------
    # 5. Output Matrix Weights vs Raw Unstructured Numeric + Text Feeds
    # ------------------------------------------------------------------
    mf_rpc = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 20,
        "method": "tools/call",
        "params": {
            "name": "analyze_multifundamental_dynamics",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": t0 + 180_000,
                "dense_matrix": {
                    "factor_ids": ["rate_spread", "throughput_idx", "inventory_ratio"],
                    "row_observed_ms": [t0, t0 + 60_000, t0 + 120_000],
                    "row_received_ms": [t0 + 200, t0 + 60_200, t0 + 120_200],
                    "values": [[1.0, 2.0, 3.0], [1.1, 2.2, 2.9], [1.2, 2.3, 2.8]],
                },
                "text_observations": [
                    {
                        "factor_id": "throughput_idx",
                        "observed_ms": t0 + 90_000,
                        "published_ms": t0 + 90_100,
                        "received_ms": t0 + 90_200,
                        "text_summary": "Port crane dwell times increased sequentially.",
                        "structural_intensity": 0.65,
                    }
                ],
            },
        },
    })["result"]["structuredContent"]
    dims = f"{len(mf_rpc['coupling_weight_matrix'])}x{len(mf_rpc['coupling_weight_matrix'][0])}"
    print(f"[5. Matrix Weights] Naive raw API + LLM returns unstructured prose with future-leak risk.")
    print(
        f"                    DistillMCP emits typed `{dims}` coupling + `{len(mf_rpc['horizon_weight_matrix'])}x4` "
        f"horizon weight matrices (sha={mf_rpc['weights_sha256'][:12]}...)"
    )
    assert dims == "3x3"
    assert mf_rpc["text_observations_fused"] == 1


if __name__ == "__main__":
    main()
