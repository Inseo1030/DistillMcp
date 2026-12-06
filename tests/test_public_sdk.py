"""Standalone tests for the clean-room Apache-2.0 DistillMCP Public SDK."""
from __future__ import annotations

import json
from pathlib import Path

import httpx

from distill_mcp_sdk import (
    ApiComplianceError,
    DistillMcpClient,
    PaymentChallengeError,
    generate_clean_and_leaky_vintages,
    generate_synthetic_observations,
)
from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer

SDK_ROOT = Path(__file__).resolve().parent.parent


def test_local_demo_mcp_tools_and_leak_detection():
    init = LocalDemoMcpServer.handle_rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init["result"]["serverInfo"]["name"] == "distill-mcp-local-preview"

    tools = LocalDemoMcpServer.handle_rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
    names = {t["name"] for t in tools["result"]["tools"]}
    assert {"audit_point_in_time", "build_purged_splits", "distill_multimodal_stream", "analyze_execution_friction"} <= names

    as_of_ms, clean, leaky = generate_clean_and_leaky_vintages()
    res_leak = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "audit_point_in_time",
            "arguments": {"source_id": "us_treasury_fiscal", "as_of_ms": as_of_ms, "records": [r.model_dump() for r in leaky]},
        },
    })
    assert res_leak["result"]["structuredContent"]["audit_status"] == "LEAKAGE_DETECTED"
    assert len(res_leak["result"]["structuredContent"]["violations"]) >= 1
    res_clean = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {
            "name": "audit_point_in_time",
            "arguments": {"source_id": "us_treasury_fiscal", "as_of_ms": as_of_ms, "records": [r.model_dump() for r in clean]},
        },
    })
    assert res_clean["result"]["structuredContent"]["audit_status"] == "PASS"


def test_client_x402_autonomous_payment_retry_flow():
    calls = {"count": 0}

    def _handler(request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if request.url.path == "/v1/analysis/multimodal-distill":
            if "X-Agent-Payment-Receipt" not in request.headers:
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
                        "estimated_llm_tokens_saved": 10000,
                        "estimated_llm_cost_saved_usd_micros": 25000,
                        "roi_multiple": 5.0,
                        "payment_methods": [],
                        "sandbox_hint": "Reduce batch size <= 64",
                    },
                )
            return httpx.Response(
                200,
                json={
                    "schema_version": "distill-mcp/v1",
                    "status": "PASS",
                    "as_of_ms": 1760000300000,
                    "observations_processed": 128,
                    "horizon_band_weights": {"band_0": 0.25, "band_1": 0.25, "band_2": 0.25, "band_3": 0.25},
                    "state_probabilities": {"state_0": 1.0},
                    "state_entropy": 0.0,
                    "cross_modal_coherence": 0.5,
                    "summary_norm": 4.0,
                    "summary_digest_sha256": "a" * 64,
                    "raw_estimated_llm_tokens": 5500,
                    "distilled_response_tokens": 180,
                    "token_compression_ratio": 30.55,
                    "compute_latency_ms": 2.1,
                    "compliance_attestation": {
                        "legal_classification": "non-advisory-statistical-analysis",
                        "data_retention": "ephemeral-no-training",
                        "source_license_class": "synthetic_benchmark",
                        "attribution": "Synthetic",
                        "advisory_signals_present": False,
                    },
                },
            )
        return httpx.Response(403, json={"error": "RESTRICTED_DATA_SOURCE_PROHIBITED", "detail": "Blocked"})

    transport = httpx.MockTransport(_handler)
    obs = generate_synthetic_observations(count=128)

    # Without callback: raises typed PaymentChallengeError with ROI metadata
    with DistillMcpClient(base_url="https://api.distillmcp.dev", transport=transport) as c_no_pay:
        try:
            c_no_pay.distill_multimodal_stream({
                "source_id": "synthetic_benchmark",
                "as_of_ms": obs[-1].received_ms,
                "observations": [o.model_dump() for o in obs],
            })
            raise AssertionError("expected PaymentChallengeError")
        except PaymentChallengeError as exc:
            assert exc.challenge.roi_multiple == 5.0

    # With autonomous payment callback: retries with receipt and succeeds
    with DistillMcpClient(
        base_url="https://api.distillmcp.dev",
        on_payment_required=lambda ch: f"v1.mock.{ch.call_price_usd_micros}",
        transport=transport,
    ) as c_pay:
        rep = c_pay.distill_multimodal_stream({
            "source_id": "synthetic_benchmark",
            "as_of_ms": obs[-1].received_ms,
            "observations": [o.model_dump() for o in obs],
        })
        assert rep.token_compression_ratio > 30.0
        assert calls["count"] == 3

        try:
            c_pay.transport_compliant_series({
                "source_id": "restricted_source",
                "series_id": "X",
                "start_ms": 1000,
                "end_ms": 2000,
                "as_of_ms": 3000,
            })
            raise AssertionError("expected ApiComplianceError")
        except ApiComplianceError as exc:
            assert exc.status_code == 403


def test_exported_schemas_and_manifests_present():
    openapi = json.loads((SDK_ROOT / "schemas" / "openapi_v1.json").read_text(encoding="utf-8"))
    mcp_tools = json.loads((SDK_ROOT / "schemas" / "mcp_tools_v1.json").read_text(encoding="utf-8"))
    assert "/v1/analysis/multimodal-distill" in openapi["paths"]
    assert "/mcp" in openapi["paths"]
    assert len(mcp_tools) == 7
    assert (SDK_ROOT / "llms.txt").is_file()
    assert (SDK_ROOT / "mcp.json").is_file()
    assert (SDK_ROOT / "COMPLIANCE.md").is_file()
    funding_yml = SDK_ROOT / ".github" / "FUNDING.yml"
    assert funding_yml.is_file()
    assert "Inseo1030" in funding_yml.read_text(encoding="utf-8")
    mcp_manifest = json.loads((SDK_ROOT / "mcp.json").read_text(encoding="utf-8"))
    assert mcp_manifest["funding"]["github_sponsors"] == "https://github.com/sponsors/Inseo1030"
