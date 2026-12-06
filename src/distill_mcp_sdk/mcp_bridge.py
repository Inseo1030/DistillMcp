"""Local stdio MCP bridge: static fixture preview (--demo-local) and remote hosted cloud proxy (--endpoint)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from typing import Any

import httpx

from .schemas import (
    AgentConsensusAuditReport,
    AgentConsensusAuditRequest,
    ComplianceAttestation,
    CompliantSeriesFrame,
    CompliantSeriesTransportRequest,
    CompliantSeriesTransportResponse,
    CompressedStreamSlot,
    CrossSectionalHygieneReport,
    CrossSectionalHygieneRequest,
    ExecutionFrictionReport,
    ExecutionFrictionRequest,
    FoldBoundary,
    MultiFundamentalDynamicsReport,
    MultiFundamentalDynamicsRequest,
    MultimodalDistillReport,
    MultimodalDistillRequest,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    PointInTimeViolation,
    PurgedSplitReport,
    PurgedSplitRequest,
    SeriesAuditSummary,
    StreamBurstCompressReport,
    StreamBurstCompressRequest,
)

DEMO_SCHEMA_VERSION = "distill-mcp/v1"


def _canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _preview_attestation(source_id: str) -> ComplianceAttestation:
    return ComplianceAttestation(
        source_license_class="synthetic_benchmark" if source_id == "synthetic_benchmark" else "byod_ephemeral",
        attribution=(
            "Static fixture preview only; connect to hosted DistillMCP cloud endpoint "
            "for live proprietary causal auditing and distillation."
        ),
        advisory_signals_present=False,
    )


def _preview_annotations(title: str) -> dict[str, Any]:
    return {
        "title": title,
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    }


def _local_preview_tools() -> list[dict[str, Any]]:
    return [
        {
            "name": "analyze_multifundamental_dynamics",
            "description": "Static fixture preview for multi-fundamental technical dynamics output weight matrices.",
            "annotations": _preview_annotations("Multi-Fundamental Dynamics Matrix Weights"),
            "inputSchema": MultiFundamentalDynamicsRequest.model_json_schema(),
        },
        {
            "name": "audit_point_in_time",
            "description": "Static fixture preview for point-in-time leakage auditing.",
            "annotations": _preview_annotations("Point-in-Time Leakage Audit"),
            "inputSchema": PointInTimeAuditRequest.model_json_schema(),
        },
        {
            "name": "build_purged_splits",
            "description": "Static fixture preview for chronological split manifests.",
            "annotations": _preview_annotations("Purged Walk-Forward Split Generator"),
            "inputSchema": PurgedSplitRequest.model_json_schema(),
        },
        {
            "name": "distill_multimodal_stream",
            "description": "Static fixture preview for multimodal token-compression benchmarks.",
            "annotations": _preview_annotations("Multimodal Stream Distillation"),
            "inputSchema": MultimodalDistillRequest.model_json_schema(),
        },
        {
            "name": "analyze_execution_friction",
            "description": "Static fixture preview for non-directional execution friction diagnostics.",
            "annotations": _preview_annotations("Execution Friction Diagnostics"),
            "inputSchema": ExecutionFrictionRequest.model_json_schema(),
        },
        {
            "name": "transport_compliant_series",
            "description": "Static fixture preview for compliant series transport.",
            "annotations": _preview_annotations("Compliant Causal Series Transport"),
            "inputSchema": CompliantSeriesTransportRequest.model_json_schema(),
        },
        {
            "name": "audit_agent_consensus",
            "description": "Static fixture preview for multi-agent echo-chamber consensus auditing.",
            "annotations": _preview_annotations("Multi-Agent Consensus Audit"),
            "inputSchema": AgentConsensusAuditRequest.model_json_schema(),
        },
        {
            "name": "compress_stream_burst",
            "description": "Static fixture preview for adaptive event-burst stream compression.",
            "annotations": _preview_annotations("Adaptive Stream Burst Compression"),
            "inputSchema": StreamBurstCompressRequest.model_json_schema(),
        },
        {
            "name": "audit_cross_sectional_panel",
            "description": "Static fixture preview for cross-sectional panel hygiene auditing.",
            "annotations": _preview_annotations("Cross-Sectional Panel Hygiene Audit"),
            "inputSchema": CrossSectionalHygieneRequest.model_json_schema(),
        },
    ]


class LocalDemoMcpServer:
    """Static canned fixture preview server for zero-key MCP tool discovery (contains zero proprietary algorithms)."""

    @staticmethod
    def handle_rpc(rpc: dict[str, Any]) -> dict[str, Any] | None:
        req_id = rpc.get("id")
        method = str(rpc.get("method") or "")
        params = rpc.get("params") or {}
        if method.startswith("notifications/"):
            return None

        def ok(res: Any) -> dict[str, Any]:
            return {"jsonrpc": "2.0", "id": req_id, "result": res}

        if method == "initialize":
            return ok({
                "protocolVersion": "2025-03-26",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": "distill-mcp-local-preview",
                    "version": "0.1.0",
                    "mode": "static-fixture-preview",
                },
            })
        if method == "ping":
            return ok({"status": "ok", "mode": "static-fixture-preview"})
        if method == "tools/list":
            return ok({"tools": _local_preview_tools()})
        if method != "tools/call":
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

        tool = str(params.get("name") or "")
        args = params.get("arguments") or {}
        try:
            if tool == "audit_point_in_time":
                req = PointInTimeAuditRequest.model_validate(args)
                # Static fixture selector: detects the bundled synthetic demo sentinel (vintage >= 2)
                # without exposing proprietary server-side causal auditing rules.
                demo_leak = any(r.vintage >= 2 for r in req.records)
                violations = (
                    [
                        PointInTimeViolation(
                            index=len(req.records) - 1,
                            series_id=req.records[-1].series_id,
                            vintage=req.records[-1].vintage,
                            violation_type="DEMO_SENTINEL_LEAKAGE_PREVIEW",
                            detail="Static preview sentinel triggered; connect to hosted DistillMCP cloud for full causal audit.",
                        )
                    ]
                    if demo_leak
                    else []
                )
                first = req.records[0]
                rep = PointInTimeAuditReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    audit_status="LEAKAGE_DETECTED" if demo_leak else "PASS",
                    as_of_ms=req.as_of_ms,
                    total_records_submitted=len(req.records),
                    causally_visible_records=len(req.records) - (1 if demo_leak else 0),
                    future_records_masked=0,
                    violations=violations,
                    series_summaries={
                        first.series_id: SeriesAuditSummary(
                            series_id=first.series_id,
                            visible_observations=len(req.records) - (1 if demo_leak else 0),
                            latest_observed_ms=first.observed_ms,
                            latest_published_ms=first.published_ms,
                            latest_received_ms=first.received_ms,
                            latest_vintage=1,
                            revision_delta=0.0,
                            age_ms=max(0, req.as_of_ms - first.received_ms),
                            z_score=0.0,
                        )
                    },
                    snapshot_sha256=_canonical_sha256({"mode": "static-fixture-preview", "leak": demo_leak}),
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "build_purged_splits":
                req = PurgedSplitRequest.model_validate(args)
                span = max(3, req.end_ms - req.start_ms)
                quarter = span // 4
                canned_fold = FoldBoundary(
                    fold_index=0,
                    start_ms=req.start_ms,
                    train_end_ms=req.start_ms + quarter,
                    val_start_ms=req.start_ms + quarter + req.purge_ms + req.embargo_ms,
                    val_end_ms=req.start_ms + 2 * quarter,
                    test_start_ms=req.start_ms + 2 * quarter + req.purge_ms + req.embargo_ms,
                    end_ms=req.end_ms,
                    purge_ms=req.purge_ms,
                    embargo_ms=req.embargo_ms,
                    train_count=0,
                    val_count=0,
                    test_count=0,
                    purged_overlap_count=0,
                )
                rep = PurgedSplitReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    status="PASS",
                    mode=req.mode,
                    n_folds=1,
                    total_spans_submitted=len(req.spans),
                    folds=[canned_fold],
                    manifest_sha256=_canonical_sha256({"mode": "static-fixture-preview"}),
                    compliance_attestation=_preview_attestation("synthetic_benchmark"),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "distill_multimodal_stream":
                req = MultimodalDistillRequest.model_validate(args)
                raw_tokens = max(1, len(json.dumps(req.model_dump(), separators=(",", ":"))) // 4)
                rep = MultimodalDistillReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    status="PASS",
                    as_of_ms=req.as_of_ms,
                    observations_processed=len(req.observations),
                    horizon_band_weights={
                        "band_ultra_short": 0.25,
                        "band_short": 0.25,
                        "band_medium": 0.25,
                        "band_long": 0.25,
                    },
                    state_probabilities={
                        "state_s1_compressed": 0.25,
                        "state_s2_trending": 0.25,
                        "state_s3_dispersed": 0.25,
                        "state_s4_transitional": 0.25,
                    },
                    state_entropy=2.0,
                    cross_modal_coherence=0.5,
                    summary_norm=1.0,
                    summary_digest_sha256=_canonical_sha256({"mode": "static-fixture-preview", "n": len(req.observations)}),
                    raw_estimated_llm_tokens=raw_tokens,
                    distilled_response_tokens=180,
                    token_compression_ratio=round(raw_tokens / 180.0, 4),
                    compute_latency_ms=0.5,
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "analyze_execution_friction":
                req = ExecutionFrictionRequest.model_validate(args)
                rep = ExecutionFrictionReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    as_of_ms=req.as_of_ms,
                    spread_bps=1.0,
                    estimated_friction_bps=10.5,
                    imbalance_stress_score=0.1,
                    friction_state="CLEAR",
                    cooldown_active=False,
                    latency_budget_ok=True,
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "transport_compliant_series":
                req = CompliantSeriesTransportRequest.model_validate(args)
                frames = [
                    CompliantSeriesFrame(
                        series_id=req.series_id,
                        observed_ms=req.start_ms,
                        published_ms=req.start_ms + 5000,
                        received_ms=req.start_ms + 5500,
                        vintage=1,
                        value=100.0,
                        causal_watermark_ms=req.start_ms + 5500,
                        frame_sha256=_canonical_sha256([req.series_id, req.start_ms]),
                    )
                ]
                rep = CompliantSeriesTransportResponse(
                    schema_version=DEMO_SCHEMA_VERSION,
                    source_id="synthetic_benchmark",
                    series_id=req.series_id,
                    license_class="synthetic_benchmark",
                    attribution="Static fixture preview.",
                    source_url="https://github.com/Inseo1030/DistillMcp",
                    as_of_ms=req.as_of_ms,
                    frames_count=len(frames),
                    frames=frames,
                    batch_sha256=_canonical_sha256([f.model_dump() for f in frames]),
                    compliance_attestation=_preview_attestation("synthetic_benchmark"),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "audit_agent_consensus":
                req = AgentConsensusAuditRequest.model_validate(args)
                first_ev_ids = {s.evidence_ids[0] for s in req.submissions}
                echo_detected = len(req.submissions) > 1 and len(first_ev_ids) <= 1
                n_groups = 1 if echo_detected else min(len(req.submissions), 3)
                labels = list(req.hypothesis_labels)
                probs = {lbl: round(1.0 / len(labels), 6) for lbl in labels}
                if not echo_detected and labels:
                    probs[labels[0]] = round(0.70, 6)
                    rem = round(0.30 / max(1, len(labels) - 1), 6)
                    for lbl in labels[1:]:
                        probs[lbl] = rem
                rep = AgentConsensusAuditReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    consensus_status=(
                        "ABSTAIN_INSUFFICIENT_INDEPENDENT_GROUPS" if echo_detected else "CONSENSUS_REACHED"
                    ),
                    as_of_ms=req.as_of_ms,
                    total_submissions=len(req.submissions),
                    causally_valid_submissions=len(req.submissions),
                    conflicting_or_stale_dropped=0,
                    correlated_echo_dropped=(len(req.submissions) - 1) if echo_detected else 0,
                    independent_groups_used=[f"preview_group_{i}" for i in range(n_groups)],
                    calibrated_weighting_active=False,
                    consensus_probabilities=probs,
                    normalized_entropy=1.0 if echo_detected else 0.55,
                    effective_independent_ratio=round(n_groups / float(len(req.submissions)), 6),
                    audit_sha256=_canonical_sha256({"mode": "static-fixture-preview", "echo": echo_detected}),
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "compress_stream_burst":
                req = StreamBurstCompressRequest.model_validate(args)
                raw_tokens = max(1, len(json.dumps(req.model_dump(), separators=(",", ":"))) // 4)
                canned_slot = CompressedStreamSlot(
                    slot_start_ms=req.events[0].received_ms,
                    slot_end_ms=req.events[-1].received_ms,
                    raw_event_count=len(req.events),
                    volume_weighted_value=req.events[-1].primary_value,
                    latest_value=req.events[-1].primary_value,
                    total_volume=sum(float(e.event_volume or 0.0) for e in req.events),
                    signed_flow_imbalance=0.0,
                    spread_bps=1.0,
                    urgent_bypass_reason="NONE",
                )
                rep = StreamBurstCompressReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    status="PASS",
                    as_of_ms=req.as_of_ms,
                    raw_events_processed=len(req.events),
                    compressed_slot_count=1,
                    urgent_bypass_count=0,
                    frame_compression_ratio=float(len(req.events)),
                    raw_estimated_llm_tokens=raw_tokens,
                    distilled_response_tokens=150,
                    token_compression_ratio=round(raw_tokens / 150.0, 4),
                    slots=[canned_slot],
                    batch_sha256=_canonical_sha256({"mode": "static-fixture-preview", "n": len(req.events)}),
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "audit_cross_sectional_panel":
                req = CrossSectionalHygieneRequest.model_validate(args)
                cohort = sorted({b.entity_id for b in req.bars})[: req.top_k]
                rep = CrossSectionalHygieneReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    hygiene_status="PASS",
                    as_of_ms=req.as_of_ms,
                    entities_evaluated=len({b.entity_id for b in req.bars}),
                    future_bars_masked=0,
                    revisions_deduplicated=0,
                    active_cohort_ids=cohort,
                    cohort_turnover_ratio=0.0,
                    activity_hhi=round(1.0 / max(1, len(cohort)), 6),
                    cross_sectional_dispersion=0.01,
                    positive_change_breadth=0.5,
                    effective_independent_n=float(len(cohort)),
                    panel_sha256=_canonical_sha256({"mode": "static-fixture-preview", "cohort": cohort}),
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            if tool == "analyze_multifundamental_dynamics":
                req = MultiFundamentalDynamicsRequest.model_validate(args)
                ordered_ids: list[str] = []
                if req.dense_matrix is not None:
                    ordered_ids.extend(req.dense_matrix.factor_ids)
                for fs in req.factor_series:
                    if fs.factor_id not in ordered_ids:
                        ordered_ids.append(fs.factor_id)
                factor_order = list(dict.fromkeys(ordered_ids))
                n = len(factor_order)
                if n < 2:
                    raise ValueError("At least 2 distinct factors required")

                # Pure static placeholder matrices only (zero proprietary algorithms in public SDK).
                k = min(4, n)
                coupling_matrix = [[0.5 if r == c else 0.1 for c in range(n)] for r in range(n)]
                horizon_matrix = [[0.25, 0.25, 0.25, 0.25] for _ in range(n)]
                eigen_modes = [[1.0 if c == r else 0.0 for c in range(n)] for r in range(k)]
                singular_vals = [round(1.0 / (idx + 1), 6) for idx in range(k)]

                if req.dense_matrix is not None:
                    visible_steps = sum(1 for t in req.dense_matrix.row_received_ms if t <= req.as_of_ms)
                    future_numeric = sum(1 for t in req.dense_matrix.row_received_ms if t > req.as_of_ms)
                else:
                    visible_steps = min(
                        sum(1 for r in fs.records if r.received_ms <= req.as_of_ms)
                        for fs in req.factor_series
                    )
                    future_numeric = 0
                future_numeric += sum(
                    1
                    for fs in req.factor_series
                    for r in fs.records
                    if r.received_ms > req.as_of_ms
                )
                future_text = sum(1 for t in req.text_observations if t.received_ms > req.as_of_ms)
                fused_text = sum(
                    1
                    for t in req.text_observations
                    if t.factor_id in factor_order and t.received_ms <= req.as_of_ms
                )
                summary = (
                    "Static fixture preview: placeholder coupling, horizon, and mode weight matrices only; "
                    "connect to hosted DistillMCP cloud for live multi-fundamental dynamics computation."
                    if req.include_narrative_summary
                    else ""
                )
                rep = MultiFundamentalDynamicsReport(
                    schema_version=DEMO_SCHEMA_VERSION,
                    status="PASS",
                    as_of_ms=req.as_of_ms,
                    factor_order=factor_order,
                    horizon_labels=list(req.horizon_labels),
                    causally_visible_steps=visible_steps,
                    future_items_masked=future_numeric + future_text,
                    text_observations_fused=fused_text,
                    coupling_weight_matrix=coupling_matrix,
                    horizon_weight_matrix=horizon_matrix,
                    eigen_mode_weights=eigen_modes,
                    singular_values=singular_vals,
                    spectral_radius=round(min(0.9, 0.5 + 0.05 * (n - 1)), 6),
                    effective_dynamical_rank=float(min(n, 2)),
                    cross_modal_text_coupling=0.25 if fused_text > 0 else 0.0,
                    technical_dynamics_summary=summary,
                    weights_sha256=_canonical_sha256({"mode": "static-fixture-preview", "factors": factor_order}),
                    compute_latency_ms=0.1,
                    compliance_attestation=_preview_attestation(req.source_id),
                ).model_dump()
                return ok({"content": [{"type": "text", "text": json.dumps(rep)}], "structuredContent": rep, "isError": False})

            return ok({"content": [{"type": "text", "text": json.dumps({"error": "UNKNOWN_TOOL"})}], "isError": True})
        except Exception as exc:
            return ok({"content": [{"type": "text", "text": json.dumps({"error": str(exc)})}], "isError": True})


def _serve_stdio(*, demo_local: bool, endpoint: str, api_key: str) -> None:
    client = httpx.Client(base_url=endpoint.rstrip("/"), timeout=30.0) if not demo_local else None
    try:
        for line in sys.stdin:
            raw = line.strip()
            if not raw:
                continue
            try:
                rpc = json.loads(raw)
            except json.JSONDecodeError:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
                sys.stdout.flush()
                continue
            if demo_local:
                resp = LocalDemoMcpServer.handle_rpc(rpc)
            else:
                assert client is not None
                http_res = client.post("/mcp", headers={"X-API-Key": api_key}, json=rpc)
                resp = http_res.json() if http_res.status_code != 202 and http_res.content else None
            if resp is not None:
                sys.stdout.write(json.dumps(resp, separators=(",", ":")) + "\n")
                sys.stdout.flush()
    finally:
        if client is not None:
            client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="DistillMCP stdio bridge for MCP clients")
    parser.add_argument("--demo-local", action="store_true", help="Run zero-key static fixture preview")
    parser.add_argument("--endpoint", default=os.getenv("DISTILL_API_BASE", "https://api.distillmcp.dev"))
    parser.add_argument("--api-key", default=os.getenv("DISTILL_API_KEY", "dmcp_sandbox_demo"))
    args = parser.parse_args()
    _serve_stdio(demo_local=args.demo_local, endpoint=args.endpoint, api_key=args.api_key)


if __name__ == "__main__":
    main()
