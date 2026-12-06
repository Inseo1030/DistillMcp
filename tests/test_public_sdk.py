"""Standalone tests for the clean-room Apache-2.0 DistillMCP Public SDK."""
from __future__ import annotations

import json
from pathlib import Path
import runpy

import httpx
import pytest

from distill_mcp_sdk import (
    AgentToolDispatcher,
    ApiComplianceError,
    DistillMcpClient,
    PaymentChallengeError,
    export_anthropic_tools,
    export_openai_function_tools,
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
    for tool_desc in tools["result"]["tools"]:
        assert tool_desc["annotations"]["readOnlyHint"] is True
        assert tool_desc["annotations"]["destructiveHint"] is False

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
    agent_card = json.loads((SDK_ROOT / "schemas" / "agent_card_v1.json").read_text(encoding="utf-8"))
    server_manifest = json.loads((SDK_ROOT / "server.json").read_text(encoding="utf-8"))

    assert "/v1/analysis/multifundamental-dynamics" in openapi["paths"]
    assert "/v1/analysis/multimodal-distill" in openapi["paths"]
    assert "/v1/analysis/agent-consensus" in openapi["paths"]
    assert "/v1/analysis/stream-shaper" in openapi["paths"]
    assert "/v1/analysis/cross-sectional-hygiene" in openapi["paths"]
    assert "/v1/public/benchmark-proof" in openapi["paths"]
    assert "/v1/billing/spend-cap" in openapi["paths"]
    assert "/.well-known/agent-card.json" in openapi["paths"]
    assert "/mcp" in openapi["paths"]
    assert len(mcp_tools) == 11
    for t in mcp_tools:
        assert t["annotations"]["readOnlyHint"] is True
        assert t["annotations"]["destructiveHint"] is False

    assert agent_card["schemaVersion"] == "a2a-agent-card/v1"
    assert len(agent_card["skills"]) == 11
    assert server_manifest["name"] == "io.github.Inseo1030/distill-mcp"
    assert (SDK_ROOT / "llms.txt").is_file()
    assert (SDK_ROOT / "mcp.json").is_file()
    assert (SDK_ROOT / "COMPLIANCE.md").is_file()
    assert (SDK_ROOT / "FUNDING_AND_ROADMAP.md").is_file()
    assert (SDK_ROOT / "examples" / "README.md").is_file()
    funding_yml = SDK_ROOT / ".github" / "FUNDING.yml"
    assert funding_yml.is_file()
    assert "Inseo1030" in funding_yml.read_text(encoding="utf-8")
    mcp_manifest = json.loads((SDK_ROOT / "mcp.json").read_text(encoding="utf-8"))
    assert mcp_manifest["funding"]["github_sponsors"] == "https://github.com/sponsors/Inseo1030"
    assert len(mcp_manifest["tools"]) == 11


def test_local_preview_and_client_for_consensus_shaper_and_panel():
    echo_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 10,
        "method": "tools/call",
        "params": {
            "name": "audit_agent_consensus",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": 1_760_000_010_000,
                "trust_profiles": [
                    {"agent_id": "a1", "source_group": "g1"},
                    {"agent_id": "a2", "source_group": "g2"},
                ],
                "submissions": [
                    {
                        "agent_id": "a1", "logits": [3.0, 0.2, 0.1], "evidence_ids": ["shared"],
                        "observed_ms": 1_760_000_000_000, "published_ms": 1_760_000_001_000,
                        "received_ms": 1_760_000_002_000, "expires_ms": 1_760_000_100_000,
                    },
                    {
                        "agent_id": "a2", "logits": [2.9, 0.2, 0.1], "evidence_ids": ["shared"],
                        "observed_ms": 1_760_000_000_000, "published_ms": 1_760_000_001_000,
                        "received_ms": 1_760_000_002_000, "expires_ms": 1_760_000_100_000,
                    },
                ],
            },
        },
    })
    assert echo_res["result"]["structuredContent"]["consensus_status"] == "ABSTAIN_INSUFFICIENT_INDEPENDENT_GROUPS"

    shaper_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 11,
        "method": "tools/call",
        "params": {
            "name": "compress_stream_burst",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": 1_760_000_001_000,
                "events": [
                    {"event_ms": 1_760_000_000_000, "received_ms": 1_760_000_000_005, "primary_value": 100.0},
                    {"event_ms": 1_760_000_000_020, "received_ms": 1_760_000_000_025, "primary_value": 100.1},
                ],
            },
        },
    })
    assert shaper_res["result"]["structuredContent"]["status"] == "PASS"

    panel_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 12,
        "method": "tools/call",
        "params": {
            "name": "audit_cross_sectional_panel",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": 1_760_000_200_000,
                "top_k": 2,
                "hysteresis_buffer": 2,
                "bars": [
                    {"entity_id": "E1", "period_start_ms": 1_760_000_000_000, "end_ms": 1_760_000_060_000, "received_ms": 1_760_000_060_100, "metric_value": 100.0, "activity_volume": 10.0},
                    {"entity_id": "E1", "period_start_ms": 1_760_000_060_000, "end_ms": 1_760_000_120_000, "received_ms": 1_760_000_120_100, "metric_value": 101.0, "activity_volume": 10.0},
                    {"entity_id": "E2", "period_start_ms": 1_760_000_000_000, "end_ms": 1_760_000_060_000, "received_ms": 1_760_000_060_100, "metric_value": 100.0, "activity_volume": 10.0},
                    {"entity_id": "E2", "period_start_ms": 1_760_000_060_000, "end_ms": 1_760_000_120_000, "received_ms": 1_760_000_120_100, "metric_value": 102.0, "activity_volume": 10.0},
                ],
            },
        },
    })
    assert panel_res["result"]["structuredContent"]["hygiene_status"] == "PASS"

    mf_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 13,
        "method": "tools/call",
        "params": {
            "name": "analyze_multifundamental_dynamics",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": 1_760_040_240_000,
                "dense_matrix": {
                    "factor_ids": ["f0", "f1", "f2"],
                    "row_observed_ms": [1_760_040_000_000, 1_760_040_060_000, 1_760_040_120_000],
                    "row_received_ms": [1_760_040_000_200, 1_760_040_060_200, 1_760_040_120_200],
                    "values": [[1.0, 2.0, 3.0], [1.1, 2.1, 2.9], [1.2, 2.2, 2.8]],
                },
                "factor_series": [
                    {
                        "factor_id": "f3",
                        "records": [
                            {
                                "series_id": "f3",
                                "period_start_ms": 1_760_040_000_000,
                                "observed_ms": 1_760_040_000_000,
                                "published_ms": 1_760_040_000_100,
                                "received_ms": 1_760_040_000_200,
                                "vintage": 1,
                                "value": 10.0,
                            },
                            {
                                "series_id": "f3",
                                "period_start_ms": 1_760_040_060_000,
                                "observed_ms": 1_760_040_060_000,
                                "published_ms": 1_760_040_060_100,
                                "received_ms": 1_760_040_060_200,
                                "vintage": 1,
                                "value": 10.5,
                            },
                        ],
                    }
                ],
                "text_observations": [
                    {
                        "factor_id": "f1",
                        "observed_ms": 1_760_040_060_000,
                        "published_ms": 1_760_040_060_100,
                        "received_ms": 1_760_040_060_200,
                        "text_summary": "Freight lead time expansion across hubs.",
                        "structural_intensity": 0.6,
                    },
                    {
                        "factor_id": "f3",
                        "observed_ms": 1_760_040_300_000,
                        "published_ms": 1_760_040_300_100,
                        "received_ms": 1_760_040_350_000,
                        "text_summary": "Future memo after as_of_ms masked.",
                    },
                ],
            },
        },
    })
    mf_sc = mf_res["result"]["structuredContent"]
    assert len(mf_sc["coupling_weight_matrix"]) == 4
    assert all(len(r) == 4 for r in mf_sc["coupling_weight_matrix"])
    assert len(mf_sc["horizon_weight_matrix"]) == 4
    assert all(len(r) == 4 for r in mf_sc["horizon_weight_matrix"])
    assert mf_sc["future_items_masked"] == 1
    assert mf_sc["text_observations_fused"] == 1

    # MockTransport check for DistillMcpClient.analyze_multifundamental_dynamics
    mf_transport = httpx.MockTransport(lambda req: httpx.Response(200, json=mf_sc))
    with DistillMcpClient(base_url="https://api.distillmcp.dev", transport=mf_transport) as mf_client:
        rep = mf_client.analyze_multifundamental_dynamics({
            "source_id": "synthetic_benchmark",
            "as_of_ms": 1_760_040_240_000,
            "dense_matrix": {
                "factor_ids": ["f0", "f1", "f2"],
                "row_observed_ms": [1_760_040_000_000, 1_760_040_060_000, 1_760_040_120_000],
                "row_received_ms": [1_760_040_000_200, 1_760_040_060_200, 1_760_040_120_200],
                "values": [[1.0, 2.0, 3.0], [1.1, 2.1, 2.9], [1.2, 2.2, 2.8]],
            },
        })
        assert len(rep.coupling_weight_matrix) == 4


def test_agent_tools_openai_anthropic_exports_and_dispatcher():
    oai = export_openai_function_tools()
    ant = export_anthropic_tools(["audit_point_in_time", "distill_multimodal_stream"])
    assert len(oai) == 9
    assert len(ant) == 2
    assert oai[0]["type"] == "function"
    assert "parameters" in oai[0]["function"]
    assert "input_schema" in ant[0]

    dispatcher = AgentToolDispatcher(demo_local=True)
    as_of_ms, clean, _leaky = generate_clean_and_leaky_vintages()
    res_dict = dispatcher.call_tool(
        "audit_point_in_time",
        {"source_id": "us_treasury_fiscal", "as_of_ms": as_of_ms, "records": [r.model_dump() for r in clean]},
    )
    res_json = dispatcher.call_tool(
        "audit_point_in_time",
        json.dumps({"source_id": "us_treasury_fiscal", "as_of_ms": as_of_ms, "records": [r.model_dump() for r in clean]}),
    )
    assert res_dict["audit_status"] == "PASS"
    assert res_json == res_dict


@pytest.mark.parametrize(
    "script_name",
    [
        "multifundamental_matrix_weights_workflow.py",
        "catch_silent_lookahead_leak.py",
        "catch_multi_agent_echo_chamber.py",
        "agent_token_roi_benchmark.py",
        "openai_anthropic_agent_tool_loop.py",
        "autonomous_402_budget_and_compliance_guard.py",
        "event_burst_shaper_and_panel_hygiene.py",
        "walk_forward_purged_splits_pipeline.py",
        "why_distillmcp_vs_raw_api.py",
    ],
)
def test_all_public_examples_run_offline(script_name: str):
    runpy.run_path(str(SDK_ROOT / "examples" / script_name), run_name="__main__")


