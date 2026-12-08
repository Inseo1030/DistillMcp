"""Comprehensive clean-room, multi-scale/epoch dynamics, Anti-REA leak guard, disclaimer, and manifest tests."""
from __future__ import annotations

import asyncio
import hashlib
import io
import json
from pathlib import Path
import runpy

import httpx
import pytest
from pydantic import ValidationError

from mfmat_sdk import (
    MANDATORY_FOOTER_KO,
    AgentToolDispatcher,
    AsyncMfmatClient,
    BatchExecuteRequest,
    FundamentalMatrixView,
    LocalDemoMcpServer,
    MfmatAuthError,
    MfmatClient,
    MfmatConflictError,
    MfmatForbiddenError,
    MfmatMcpSession,
    MfmatRateLimitError,
    MfmatUnavailableError,
    MfmatValidationError,
    PointInTimeAuditRequest,
    PreviewModelAccessError,
    SplitOverlapAuditRequest,
    VintageAsOfAuditRequest,
    __version__,
    enforce_non_advisory_compliance,
    evaluate_vintage_asof_local,
    explain_multi_dynamics_local,
    export_anthropic_tools,
    export_openai_function_tools,
    mcp_tool_definitions,
    plan_dynamics_batch,
    query_fundamental_matrix_local,
    query_multi_dynamics_local,
    resolve_theme_factors,
    run_ci_gate,
    summarize_dynamics_view,
    synthetic_factor_matrix_snapshot,
    synthetic_fundamental_catalog,
    synthetic_multi_dynamics_catalog,
    synthetic_point_in_time_cases,
    synthetic_split_overlap_cases,
    synthetic_vintage_asof_cases,
)
from mfmat_sdk.ci_gate import main as ci_gate_main
from mfmat_sdk.harness import main as harness_main
from mfmat_sdk.mcp_bridge import serve_stdio

SDK_ROOT = Path(__file__).resolve().parent.parent

# Blocks internal architectures, private estimator names, AND detailed training dataset recipes
FORBIDDEN_INTERNAL_MARKERS = (
    "distill_mcp_sdk",
    "distill-mcp-sdk",
    "distillmcp",
    "bong9",
    "choihweigyeong",
    "echobit",
    "upbit",
    "qr-dqn",
    "distributional_double_q_loss",
    "mla_learning",
    "ledoit_wolf",
    "ridge_l2",
    "bls_first_release.csv",
    "120 monthly",
    "jan 2015",
    "table b-1",
    "x402",
)
FORBIDDEN_CHECKPOINT_SUFFIXES = {".pt", ".pth", ".npz", ".safetensors", ".onnx", ".pkl", ".gguf", ".csv", ".sqlite"}


def test_mcp_protocol_negotiation_null_params_and_bounded_stdio():
    session = MfmatMcpSession(demo_local=True, strict_init=True)
    pre_init = session.handle({"jsonrpc": "2.0", "id": 0, "method": "tools/list", "params": {}})
    assert pre_init is not None and pre_init["error"]["code"] == -32002

    frames = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "sdk-test", "version": "1.0"},
        }},
        {"jsonrpc": "2.0", "method": "notifications/initialized", "params": None},
        {"jsonrpc": "2.0", "id": 2, "method": "ping", "params": None},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": None},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_factor_matrix", "arguments": None}},
    ]
    incoming = io.BytesIO("".join(json.dumps(f) + "\n" for f in frames).encode("utf-8"))
    outgoing = io.BytesIO()
    serve_stdio(incoming, outgoing, session=MfmatMcpSession(demo_local=True, strict_init=True))
    replies = [json.loads(line) for line in outgoing.getvalue().decode("utf-8").splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3, 4]
    assert [t["name"] for t in replies[2]["result"]["tools"]] == [
        "get_factor_matrix",
        "query_fundamental_matrix",
        "query_multi_dynamics",
        "explain_multi_dynamics",
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
        "batch_execute",
    ]


def test_multiscale_macro_macro_micro_micro_epoch_contrast_and_disclaimer():
    views = synthetic_multi_dynamics_catalog()
    assert len(views) == 4

    # Epoch-vs-Epoch (`시점 대비 시점`) macro:macro shift
    res = query_multi_dynamics_local({
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
        "compare_epoch_id": "epoch_prior",
        "horizons": [1],
        "target_factors": ["yield_change_index", "risk_index"],
        "driver_factors": ["yield_change_index", "liquidity_index"],
    })
    assert "정확한 지표가 아닙니다" in res.disclaimer.ai_fallibility
    assert "전적으로 사용자 본인" in res.disclaimer.user_liability
    matched = res.matched_views[0]
    assert matched.delta_cell(1, "yield_change_index", "yield_change_index") == 0.15
    assert matched.epoch_contrast is not None and matched.epoch_contrast.max_abs_delta == 0.15

    # Simultaneous multi-scale query (`daily` + `intraday`) across `macro_to_macro` and `micro_to_micro`
    ms = query_multi_dynamics_local({"scales": ["daily", "intraday"], "epoch_id": "epoch_current"})
    assert {v.domain_pair for v in ms.matched_views} == {"macro_to_macro", "micro_to_micro"}

    # Preview gating on quarterly cross-domain view
    with pytest.raises(PreviewModelAccessError):
        query_multi_dynamics_local({"view_id": "nextgen_quarterly_preview_v3"}, allow_preview=False)
    ok_prev = query_multi_dynamics_local({"view_id": "nextgen_quarterly_preview_v3"}, allow_preview=True)
    assert ok_prev.matched_views[0].scale == "quarterly"


def test_cross_fundamental_correlation_preview_gate_and_batch_local():
    catalog = synthetic_fundamental_catalog()
    corr_raw = catalog[1].model_dump()
    with pytest.raises(ValidationError):
        FundamentalMatrixView.model_validate({**corr_raw, "values": [[[1.0, 1.5, 0.0, 0.0], [1.5, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]]})

    with pytest.raises(PreviewModelAccessError):
        query_fundamental_matrix_local({"matrix_id": "nextgen_cross_preview_v2"}, allow_preview=False)

    with pytest.raises(ValidationError):
        BatchExecuteRequest.model_validate({
            "requests": [
                {"id": "dup", "tool": "get_factor_matrix", "params": {}},
                {"id": "dup", "tool": "get_factor_matrix", "params": {}},
            ]
        })

    batch_rpc = LocalDemoMcpServer.handle_rpc(
        {
            "jsonrpc": "2.0",
            "id": 20,
            "method": "tools/call",
            "params": {
                "name": "batch_execute",
                "arguments": {
                    "requests": [
                        {"id": "ok-dyn", "tool": "query_multi_dynamics", "params": {"domain_pair": "micro_to_micro"}},
                        {"id": "blocked-prev", "tool": "query_multi_dynamics", "params": {"view_id": "nextgen_quarterly_preview_v3"}},
                    ]
                },
            },
        },
        allow_preview=False,
    )
    assert batch_rpc is not None
    b_data = batch_rpc["result"]["structuredContent"]
    assert b_data["total"] == 2 and b_data["succeeded"] == 1 and b_data["failed"] == 1


def test_factor_matrix_and_quality_schema_strictness():
    snap = synthetic_factor_matrix_snapshot()
    assert snap.slope(1, "yield_change_index", "flow_imbalance") == 0.42
    clean_pit, leaky_pit = synthetic_point_in_time_cases()
    with pytest.raises(ValidationError):
        PointInTimeAuditRequest.model_validate({**clean_pit.model_dump(), "account_id": "user-123"})
    with pytest.raises(ValidationError):
        SplitOverlapAuditRequest.model_validate({
            "source_basis": "synthetic",
            "validation_start_ms": 1000,
            "embargo_ms": 10,
            "train": [{"decision_ms": 1, "outcome_ms": 2}] * 501,
            "validation": [{"decision_ms": 1000, "outcome_ms": 1001}] * 500,
        })
    pit_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0", "id": 10, "method": "tools/call",
        "params": {"name": "audit_point_in_time", "arguments": leaky_pit.model_dump()},
    })
    assert pit_res is not None and pit_res["result"]["structuredContent"]["passed"] is False


def test_vintage_asof_counterexamples_s1_s2_s3():
    cases = synthetic_vintage_asof_cases()
    assert evaluate_vintage_asof_local(cases["s1_published_pass"]).status == "PASS"
    assert evaluate_vintage_asof_local(cases["s1_received_fail"]).status == "FAIL"
    assert evaluate_vintage_asof_local(cases["s2_future_revision_fail"]).future_revision_rows == 1
    assert evaluate_vintage_asof_local(cases["s3_date_precision_unknown"]).status == "UNKNOWN"
    with pytest.raises(ValidationError):
        VintageAsOfAuditRequest.model_validate({
            "source_basis": "synthetic",
            "availability_basis": "published",
            "as_of_ms": 1000,
            "rows": [{
                "series_key": "MACRO_A",
                "observed_ms": 100,
                "vintage_seq": 0,
                "published_ms": 200,
                "received_ms": 300,
                "precision": "ms",
                "selected": "true",
            }],
        })


def test_sync_and_async_client_parity_priority_receipts_and_multi_dynamics():
    sync_methods = {m for m in dir(MfmatClient) if not m.startswith("_") and m != "last_receipt"}
    async_methods = {m for m in dir(AsyncMfmatClient) if not m.startswith("_") and m != "last_receipt"}
    assert sync_methods == async_methods == {
        "get_factor_matrix",
        "query_fundamental_matrix",
        "query_multi_dynamics",
        "explain_multi_dynamics",
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
        "batch_execute",
        "get_tenant_usage",
        "healthz",
        "readyz",
        "close",
    }

    snap_dict = synthetic_factor_matrix_snapshot().model_dump()
    clean_pit, _ = synthetic_point_in_time_cases()
    clean_split, _ = synthetic_split_overlap_cases()
    vintage_cases = synthetic_vintage_asof_cases()
    seen_idem: dict[tuple[str, str], tuple[str, dict[str, object]]] = {}

    def _handler(req: httpx.Request) -> httpx.Response:
        if req.method == "GET" and req.url.path == "/healthz":
            return httpx.Response(
                200,
                headers={"X-Catalog-Generation": "3"},
                json={"status": "ok", "version": __version__, "catalog_generation": 3},
            )
        if req.method == "GET" and req.url.path == "/readyz":
            return httpx.Response(
                200,
                headers={"X-Catalog-Generation": "3"},
                json={
                    "status": "ready",
                    "version": __version__,
                    "auth_configured": True,
                    "snapshot_loaded": True,
                    "catalog_matrices": 4,
                    "dynamics_views": 4,
                    "catalog_generation": 3,
                },
            )

        auth = req.headers.get("Authorization")
        if auth == "Bearer ci-only-token" and req.url.path in (
            "/v1/factors/matrix",
            "/v1/factors/query",
            "/v1/dynamics/query",
            "/v1/dynamics/explain",
        ):
            return httpx.Response(403, json={"error": "Matrix access not enabled for this key"})
        if auth != "Bearer test-secret":
            return httpx.Response(401, json={"error": "Authentication required"})

        body_sha = hashlib.sha256(req.content).hexdigest()
        base_headers = {
            "X-Engine-Version": __version__,
            "X-Request-SHA256": body_sha,
            "X-Quota-Remaining": "99",
            "X-Catalog-Generation": "3",
            "X-Data-Retention": "none",
            "X-Tenant-Tier": "early_access_sponsor",
            "X-Priority-Lane": "priority",
            "X-Preview-Access": "enabled",
            "X-AI-Disclaimer": "Approximate AI/statistical estimate; not an exact indicator. User bears 100% of investment risk.",
        }

        if req.method == "GET" and req.url.path == "/v1/tenant/usage":
            return httpx.Response(
                200,
                headers=base_headers,
                json={
                    "schema_version": "mfmat.tenant-usage.v1",
                    "tenant_id": "sponsor_alpha",
                    "token_id": "tok_primary",
                    "tier": "early_access_sponsor",
                    "priority_lane": "priority",
                    "rpm_limit": 60,
                    "rpm_used": 4,
                    "period_quota": 1000,
                    "quota_used": 1,
                    "quota_remaining": 999,
                    "total_requests_succeeded": 1,
                    "total_units_billed": 1,
                    "idempotent_replays": 0,
                    "quota_denied_count": 0,
                    "idempotency_cache_entries": 1,
                    "allow_matrix": True,
                    "allow_preview_models": True,
                    "allow_batch": True,
                    "catalog_generation": 3,
                    "active_dynamics_views": 4,
                    "reload_failures": 0,
                },
            )

        idem = req.headers.get("Idempotency-Key")
        if idem:
            cache_key = (req.url.path, idem)
            if cache_key in seen_idem:
                old_sha, old_payload = seen_idem[cache_key]
                if old_sha != body_sha:
                    return httpx.Response(409, json={"error": "Idempotency key conflict"})
                return httpx.Response(200, headers={**base_headers, "X-Idempotent-Replay": "true"}, json=old_payload)

        body_obj = json.loads(req.content.decode("utf-8"))
        if req.url.path == "/v1/factors/matrix":
            out: dict[str, object] = snap_dict
        elif req.url.path == "/v1/factors/query":
            out = query_fundamental_matrix_local(body_obj, allow_preview=True).model_dump()
        elif req.url.path == "/v1/dynamics/query":
            out = query_multi_dynamics_local(body_obj, allow_preview=True).model_dump()
        elif req.url.path == "/v1/dynamics/explain":
            out = explain_multi_dynamics_local(body_obj, allow_preview=True).model_dump()
        elif req.url.path == "/v1/quality/point-in-time":
            out = {"total_rows": 2, "visible_rows": 2, "future_rows": 0, "invalid_order_rows": 0, "passed": True}
        elif req.url.path == "/v1/quality/split-overlap":
            out = {
                "train_rows": 2, "validation_rows": 2, "invalid_train_rows": 0, "invalid_validation_rows": 0,
                "train_boundary_rows": 0, "train_embargo_rows": 0, "validation_boundary_rows": 0,
                "overlap_pairs": 0, "passed": True,
            }
        elif req.url.path == "/v1/quality/vintage-asof":
            out = evaluate_vintage_asof_local(body_obj).model_dump()
        elif req.url.path == "/v1/batch":
            rpc = LocalDemoMcpServer.handle_rpc({
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "batch_execute", "arguments": body_obj},
            })
            assert rpc is not None
            out = rpc["result"]["structuredContent"]
        else:
            return httpx.Response(404, json={"error": "Unknown endpoint"})

        if idem:
            seen_idem[(req.url.path, idem)] = (body_sha, out)
        return httpx.Response(200, headers=base_headers, json=out)

    transport = httpx.MockTransport(_handler)
    with MfmatClient(api_key="bad", transport=transport) as unauth:
        with pytest.raises(MfmatAuthError):
            unauth.get_factor_matrix()

    with MfmatClient(api_key="ci-only-token", transport=transport) as ci_only:
        with pytest.raises(MfmatForbiddenError):
            ci_only.query_multi_dynamics({"domain_pair": "macro_to_macro"})
        with pytest.raises(MfmatForbiddenError):
            ci_only.explain_multi_dynamics({"domain_pair": "macro_to_macro"})

    with MfmatClient(api_key="test-secret", transport=transport) as client:
        h1 = client.healthz()
        r1 = client.readyz()
        u1 = client.get_tenant_usage()
        assert h1.catalog_generation == 3 and r1.status == "ready" and u1.tenant_id == "sponsor_alpha"

        s1 = client.get_factor_matrix()
        d1 = client.query_multi_dynamics({
            "domain_pair": "macro_to_macro",
            "epoch_id": "epoch_current",
            "compare_epoch_id": "epoch_prior",
        })
        e1 = client.explain_multi_dynamics({
            "domain_pair": "macro_to_macro",
            "epoch_id": "epoch_current",
            "compare_epoch_id": "epoch_prior",
            "horizon": 1,
        })
        assert d1.matched_views[0].epoch_contrast is not None
        assert e1.schema_version == "mfmat.dynamics-explanation.v1" and len(e1.top_epoch_shifts) > 0
        assert client.last_receipt is not None
        assert client.last_receipt.catalog_generation == 3
        assert client.last_receipt.ai_disclaimer is not None

        p1 = client.audit_point_in_time(clean_pit, idempotency_key="idem-pit-1")
        assert client.audit_point_in_time(clean_pit, idempotency_key="idem-pit-1") == p1
        with pytest.raises(MfmatConflictError):
            client.audit_point_in_time({**clean_pit.model_dump(), "as_of_ms": 99}, idempotency_key="idem-pit-1")

        b1 = client.batch_execute({
            "requests": [
                {"id": "r1", "tool": "query_multi_dynamics", "params": {"domain_pair": "micro_to_micro"}},
                {"id": "r2", "tool": "explain_multi_dynamics", "params": {"domain_pair": "macro_to_macro", "epoch_id": "epoch_current"}},
                {"id": "r3", "tool": "audit_vintage_asof", "params": vintage_cases["s1_published_pass"].model_dump()},
            ]
        })
        assert b1.succeeded == 3

        dispatcher = AgentToolDispatcher(demo_local=False, client=client)
        assert dispatcher.call_tool("query_multi_dynamics", {"domain_pair": "micro_to_micro"})["matched_views"][0]["scale"] == "intraday"
        assert dispatcher.call_tool("explain_multi_dynamics", {"domain_pair": "macro_to_macro", "epoch_id": "epoch_current"})["schema_version"] == "mfmat.dynamics-explanation.v1"

    async def _exercise_async() -> None:
        async with AsyncMfmatClient(api_key="test-secret", transport=httpx.MockTransport(_handler)) as aclient:
            ah = await aclient.healthz()
            ar = await aclient.readyz()
            au = await aclient.get_tenant_usage()
            s2 = await aclient.get_factor_matrix()
            d2 = await aclient.query_multi_dynamics({
                "domain_pair": "macro_to_macro",
                "epoch_id": "epoch_current",
                "compare_epoch_id": "epoch_prior",
            })
            e2 = await aclient.explain_multi_dynamics({
                "domain_pair": "macro_to_macro",
                "epoch_id": "epoch_current",
                "compare_epoch_id": "epoch_prior",
                "horizon": 1,
            })
            o2 = await aclient.audit_split_overlap(clean_split)
            assert ah == h1 and ar == r1 and au == u1 and s2 == s1 and d2 == d1 and e2 == e1 and o2.passed

    asyncio.run(_exercise_async())

    with MfmatClient(api_key="k", transport=httpx.MockTransport(lambda _: httpx.Response(503, json={"error": "Unavailable"}))) as c503:
        with pytest.raises(MfmatUnavailableError):
            c503.get_factor_matrix()
    with MfmatClient(
        api_key="k",
        transport=httpx.MockTransport(lambda _: httpx.Response(503, json={"status": "not_ready", "error": "Matrix snapshot unavailable."})),
    ) as c_not_ready:
        nr = c_not_ready.readyz()
        assert nr.status == "not_ready" and nr.error == "Matrix snapshot unavailable."
    with MfmatClient(api_key="k", transport=httpx.MockTransport(lambda _: httpx.Response(429, headers={"Retry-After": "60"}, json={"error": "Busy"}))) as c429:
        with pytest.raises(MfmatRateLimitError):
            c429.get_factor_matrix()
    with MfmatClient(api_key="k", transport=httpx.MockTransport(lambda _: httpx.Response(422, json={"error": "Invalid"}))) as c422:
        with pytest.raises(MfmatValidationError):
            c422.audit_point_in_time(clean_pit)


def test_ci_gate_cli_exit_codes_and_step_summary(tmp_path: Path):
    clean_pit, _ = synthetic_point_in_time_cases()
    vintages = synthetic_vintage_asof_cases()
    pass_file = tmp_path / "pass_suite.json"
    pass_file.write_text(
        json.dumps({"checks": [{"name": "pit-clean", "request": clean_pit.model_dump()}]}),
        encoding="utf-8",
    )
    assert ci_gate_main(["--input", str(pass_file), "--demo-local"]) == 0
    unk_file = tmp_path / "unknown_s3.json"
    unk_file.write_text(json.dumps(vintages["s3_date_precision_unknown"].model_dump()), encoding="utf-8")
    assert ci_gate_main(["--input", str(unk_file), "--demo-local"]) == 1
    assert run_ci_gate(input_path=pass_file, demo_local=True)["passed"] is True


def test_agent_tool_exports_and_schema_manifests_aligned():
    expected_names = [
        "get_factor_matrix",
        "query_fundamental_matrix",
        "query_multi_dynamics",
        "explain_multi_dynamics",
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
        "batch_execute",
    ]
    assert [t["function"]["name"] for t in export_openai_function_tools()] == expected_names
    assert [t["name"] for t in export_anthropic_tools()] == expected_names
    assert [t["name"] for t in mcp_tool_definitions()] == expected_names

    openapi = json.loads((SDK_ROOT / "schemas" / "openapi_v1.json").read_text(encoding="utf-8"))
    mcp_tools = json.loads((SDK_ROOT / "schemas" / "mcp_tools_v1.json").read_text(encoding="utf-8"))
    agent_card = json.loads((SDK_ROOT / "schemas" / "agent_card_v1.json").read_text(encoding="utf-8"))
    mcp_manifest = json.loads((SDK_ROOT / "mcp.json").read_text(encoding="utf-8"))
    server_manifest = json.loads((SDK_ROOT / "server.json").read_text(encoding="utf-8"))

    assert openapi["info"]["version"] == __version__
    assert sorted(openapi["paths"].keys()) == [
        "/healthz",
        "/readyz",
        "/v1/batch",
        "/v1/dynamics/explain",
        "/v1/dynamics/query",
        "/v1/factors/matrix",
        "/v1/factors/query",
        "/v1/quality/point-in-time",
        "/v1/quality/split-overlap",
        "/v1/quality/vintage-asof",
        "/v1/tenant/usage",
    ]
    assert [t["name"] for t in mcp_tools] == expected_names
    assert [s["id"] for s in agent_card["skills"]] == expected_names
    assert agent_card["version"] == __version__
    assert mcp_manifest["tools"] == expected_names
    assert mcp_manifest["version"] == __version__
    assert server_manifest["version"] == __version__


def test_explain_multi_dynamics_local_and_stale_exclusion():
    exp = explain_multi_dynamics_local({
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
        "compare_epoch_id": "epoch_prior",
        "horizon": 1,
        "top_k": 4,
    })
    assert exp.ranking_source == "deterministic_fallback"
    assert exp.observed_pair_count == 6
    assert len(exp.top_epoch_shifts) == 4
    assert all(len(item.evidence_id) == 16 for item in exp.selected_highlights)
    assert "정확한 지표가 아닙니다" in exp.disclaimer.ai_fallibility

    base_views = synthetic_multi_dynamics_catalog()
    stale_view = base_views[1].model_copy(
        update={
            "view_id": "synth_with_stale_driver",
            "driver_status": ["observed", "stale", "missing"],
        }
    )
    stale_exp = explain_multi_dynamics_local(
        {"view_id": "synth_with_stale_driver", "horizon": 1},
        catalog=[stale_view],
    )
    assert [(e.driver_factor, e.status) for e in stale_exp.excluded_drivers] == [
        ("liquidity_index", "stale"),
        ("risk_index", "missing"),
    ]
    assert stale_exp.observed_pair_count == 2

    with pytest.raises(PreviewModelAccessError):
        explain_multi_dynamics_local({"view_id": "nextgen_quarterly_preview_v3"}, allow_preview=False)


def test_harness_planning_summarization_compliance_and_cli(tmp_path: Path):
    factors = resolve_theme_factors(["rates_duration", "credit_funding", "options_vol_skew"])
    assert len(factors) == 12 and len(set(factors)) == 12
    assert len(resolve_theme_factors()) == 28
    with pytest.raises(ValueError):
        resolve_theme_factors(["nonexistent_theme"])

    batch_req = plan_dynamics_batch(include_explain=True, top_k=3)
    assert [r.tool for r in batch_req.requests] == [
        "query_multi_dynamics",
        "query_multi_dynamics",
        "explain_multi_dynamics",
    ]
    batch_rpc = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 91,
        "method": "tools/call",
        "params": {"name": "batch_execute", "arguments": batch_req.model_dump()},
    })
    assert batch_rpc is not None
    assert batch_rpc["result"]["structuredContent"]["succeeded"] == 3

    dyn_res = query_multi_dynamics_local({
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
        "compare_epoch_id": "epoch_prior",
        "horizons": [1],
    })
    summary = summarize_dynamics_view(dyn_res.matched_views[0], horizon=1, top_k=3)
    assert summary.observed_pair_count == 6 and len(summary.top_epoch_shifts) == 3
    assert summary.top_negative_couplings == summary.top_negative_hedges

    ok_note = f"Quantized dynamics note without recommendations.\n{MANDATORY_FOOTER_KO}"
    assert enforce_non_advisory_compliance(ok_note).passed is True
    assert enforce_non_advisory_compliance("Neutral stats only", require_footer=True).passed is False
    bad_note = f"Strong buy signal! 목표가 상향. {MANDATORY_FOOTER_KO}"
    bad_rep = enforce_non_advisory_compliance(bad_note)
    assert bad_rep.passed is False and len(bad_rep.violations) >= 2
    for indirect_note in (
        f"풋옵션을 활용한 헤지 포지션 구축 권고. {MANDATORY_FOOTER_KO}",
        f"현재 저평가 구간이므로 포트폴리오 편입 제안. {MANDATORY_FOOTER_KO}",
        f"Suggest overweight exposure and a put hedge position. {MANDATORY_FOOTER_KO}",
    ):
        assert enforce_non_advisory_compliance(indirect_note).passed is False

    view_file = tmp_path / "dyn_view.json"
    view_file.write_text(json.dumps(dyn_res.model_dump()), encoding="utf-8")
    assert harness_main(["plan-batch", "--include-explain"]) == 0
    assert harness_main(["summarize", "--input", str(view_file), "--horizon", "1"]) == 0
    assert harness_main(["check-compliance", "--text", ok_note]) == 0
    assert harness_main(["check-compliance", "--text", bad_note]) == 2


def test_clean_room_no_trade_secrets_or_dataset_recipes_and_manifest_sha256():
    manifest = json.loads((SDK_ROOT / "PUBLIC_RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["sdk_package"] == "mfmat-sdk"
    assert manifest["version"] == __version__

    recorded_files: dict[str, str] = manifest["files_sha256"]
    actual_files: dict[str, str] = {}
    for path in sorted(SDK_ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(SDK_ROOT).as_posix()
        if (
            rel.startswith(".git/")
            or rel.startswith("build/")
            or rel.startswith("dist/")
            or ".egg-info/" in rel
            or "__pycache__/" in rel
            or ".pytest_cache/" in rel
            or rel == "PUBLIC_RELEASE_MANIFEST.json"
        ):
            continue
        assert path.suffix.lower() not in FORBIDDEN_CHECKPOINT_SUFFIXES, f"Forbidden binary/dataset file: {rel}"
        raw = path.read_bytes()
        actual_files[rel] = hashlib.sha256(raw).hexdigest()

        if rel != "tests/test_public_sdk.py" and path.suffix.lower() in {".py", ".md", ".json", ".toml", ".txt", ".yml"}:
            lowered = raw.decode("utf-8").lower()
            for marker in FORBIDDEN_INTERNAL_MARKERS:
                assert marker not in lowered, f"Forbidden internal/dataset marker {marker!r} leaked in {rel}"

    assert actual_files == recorded_files
    assert manifest["file_count"] == len(actual_files)


@pytest.mark.parametrize(
    "script_name",
    [
        "01_factor_matrix_quickstart.py",
        "02_point_in_time_leakage_audit.py",
        "03_split_overlap_and_embargo_gate.py",
        "04_openai_anthropic_agent_loop.py",
        "05_client_error_and_auth_handling.py",
        "06_vintage_revision_and_ci_gate.py",
        "07_cross_fundamental_correlation_and_batch.py",
        "08_multiscale_epoch_dynamics_and_disclaimer.py",
        "09_grounded_explainer_and_compliance_harness.py",
    ],
)
def test_all_public_examples_execute_offline(script_name: str):
    runpy.run_path(str(SDK_ROOT / "examples" / script_name), run_name="__main__")


def test_v060_full_128x128_query_and_explain_contracts_and_schema_parity():
    from mfmat_sdk.schemas import (
        DynamicsExplanationRequest,
        FundamentalMatrixQueryRequest,
        MAX_FACTORS,
        MultiDynamicsQueryRequest,
        MultiDynamicsView,
    )

    assert MAX_FACTORS == 128
    mcp_disk = json.loads((SDK_ROOT / "schemas" / "mcp_tools_v1.json").read_text(encoding="utf-8"))
    assert mcp_tool_definitions() == mcp_disk
    openapi_disk = json.loads((SDK_ROOT / "schemas" / "openapi_v1.json").read_text(encoding="utf-8"))
    assert (
        openapi_disk["components"]["schemas"]["DynamicsExplanationRequest"]["properties"]["target_factors"]["anyOf"][0]["maxItems"]
        == 128
    )
    assert (
        openapi_disk["components"]["schemas"]["MultiDynamicsQueryRequest"]["properties"]["driver_factors"]["anyOf"][0]["maxItems"]
        == 128
    )

    factors = [f"inst_factor_{idx:03d}" for idx in range(128)]
    statuses = ["observed"] * 128
    mat_cur = [
        [1.0 if r == c else round(0.45 * (((r - c) % 7) - 3) / 3.0, 4) for c in range(128)]
        for r in range(128)
    ]
    mat_prev = [
        [1.0 if r == c else round(0.25 * (((r - c) % 5) - 2) / 2.0, 4) for c in range(128)]
        for r in range(128)
    ]
    # Make symmetric for pairwise_correlation validation
    for r in range(128):
        for c in range(r + 1, 128):
            mat_cur[c][r] = mat_cur[r][c]
            mat_prev[c][r] = mat_prev[r][c]

    fq_req = FundamentalMatrixQueryRequest(matrix_id="inst_128", row_factors=factors, col_factors=factors)
    dq_req = MultiDynamicsQueryRequest(
        view_id="inst128_cross_weekly_current",
        compare_epoch_id="epoch_prior",
        target_factors=factors,
        driver_factors=factors,
    )
    eq_req = DynamicsExplanationRequest(
        view_id="inst128_cross_weekly_current",
        compare_epoch_id="epoch_prior",
        target_factors=factors,
        driver_factors=factors,
        top_k=5,
    )
    assert len(fq_req.row_factors) == 128 and len(dq_req.target_factors) == 128 and len(eq_req.driver_factors) == 128

    v_prev = MultiDynamicsView(
        view_id="inst128_cross_weekly_prior",
        release_stage="ga",
        domain_pair="cross_domain",
        dynamics_type="pairwise_correlation",
        scale="weekly",
        context_regime="baseline",
        epoch_id="epoch_prior",
        as_of_ms=1700000000000,
        data_disclosure="public_stats_validation_only",
        attestation_id="1" * 64,
        horizons=[1],
        target_factors=factors,
        driver_factors=factors,
        driver_status=statuses,
        values=[mat_prev],
    )
    v_cur = MultiDynamicsView(
        view_id="inst128_cross_weekly_current",
        release_stage="ga",
        domain_pair="cross_domain",
        dynamics_type="pairwise_correlation",
        scale="weekly",
        context_regime="baseline",
        epoch_id="epoch_current",
        as_of_ms=1700604800000,
        data_disclosure="public_stats_validation_only",
        attestation_id="2" * 64,
        horizons=[1],
        target_factors=factors,
        driver_factors=factors,
        driver_status=statuses,
        values=[mat_cur],
    )

    q_res = query_multi_dynamics_local(dq_req, catalog=[v_prev, v_cur])
    assert len(q_res.matched_views[0].target_factors) == 128
    assert len(q_res.matched_views[0].driver_factors) == 128
    assert q_res.matched_views[0].epoch_contrast is not None
    assert len(q_res.matched_views[0].epoch_contrast.delta_values[0]) == 128

    e_res = explain_multi_dynamics_local(eq_req, catalog=[v_prev, v_cur])
    assert e_res.observed_pair_count == (128 * 127) // 2
    assert len(e_res.selected_highlights) == 5
    assert e_res.compare_view_id == "inst128_cross_weekly_prior"


def test_clients_accept_wide_factor_requests_and_reject_129_factor_overflow_pre_send():
    factors = [f"synthetic_{index:03d}" for index in range(128)]
    matrix = [[float(row == col) for col in range(len(factors))] for row in range(len(factors))]
    matrix[0][-1] = matrix[-1][0] = -0.25

    factor_reply = query_fundamental_matrix_local(
        {"relation_type": "pairwise_correlation", "horizons": [1]}
    ).model_dump()
    factor_view = factor_reply["selected"]
    factor_view.update(
        row_factors=factors,
        col_factors=factors,
        col_status=["observed"] * len(factors),
        col_received_ms=[factor_view["as_of_ms"]] * len(factors),
        sample_counts=[[1] * len(factors)],
        values=[matrix],
    )
    for item in factor_reply["available_matrices"]:
        if item["matrix_id"] == factor_view["matrix_id"]:
            item.update(row_count=len(factors), col_count=len(factors))

    dynamics_reply = query_multi_dynamics_local(
        {"domain_pair": "macro_to_macro", "epoch_id": "epoch_current", "horizons": [1]}
    ).model_dump()
    dynamics_view = dynamics_reply["matched_views"][0]
    dynamics_view.update(
        target_factors=factors,
        driver_factors=factors,
        driver_status=["observed"] * len(factors),
        dynamics_type="pairwise_correlation",
        values=[matrix],
    )
    for item in dynamics_reply["catalog_index"]:
        if item["view_id"] == dynamics_view["view_id"]:
            item["dynamics_type"] = "pairwise_correlation"

    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        calls.append(path)
        payload = json.loads(request.content)
        if path == "/v1/factors/query":
            assert payload["row_factors"] == payload["col_factors"] == factors
            return httpx.Response(200, json=factor_reply)
        assert path == "/v1/dynamics/query"
        assert payload["target_factors"] == payload["driver_factors"] == factors
        return httpx.Response(200, json=dynamics_reply)

    transport = httpx.MockTransport(handler)
    with MfmatClient(api_key="test-secret", transport=transport) as client:
        factor_result = client.query_fundamental_matrix({"row_factors": factors, "col_factors": factors})
        assert factor_result.selected.cell(1, factors[0], factors[-1]) == -0.25
        dynamics_result = client.query_multi_dynamics({"target_factors": factors, "driver_factors": factors})
        assert dynamics_result.matched_views[0].cell(1, factors[0], factors[-1]) == -0.25
        too_many = [*factors, "synthetic_overflow"]
        with pytest.raises(ValidationError):
            client.query_fundamental_matrix({"row_factors": too_many})
        with pytest.raises(ValidationError):
            client.query_multi_dynamics({"driver_factors": too_many})
        with pytest.raises(ValidationError):
            client.explain_multi_dynamics({"target_factors": too_many})
    assert calls == ["/v1/factors/query", "/v1/dynamics/query"]


def test_byod_ephemeral_customer_panel_explain_and_causal_validation():
    from mfmat_sdk import (
        CustomerPanelInput,
        CustomerPanelObservation,
        CustomerPanelSeriesSpec,
        DynamicsExplanationRequest,
    )

    t0 = 1_700_000_000_000
    step = 7 * 86_400_000
    decisions = [t0 + idx * step for idx in range(12)]
    t_prior = decisions[5]
    t_cur = decisions[11]

    x_rate = [1.0, -1.0, 1.2, -0.8, 0.9, -1.1, 2.0, -2.2, 2.4, -2.1, 2.5, -2.3]
    y_dur = [-0.2, 0.9, 0.5, -0.7, -0.8, 0.4, -2.1, 2.3, -2.5, 2.0, -2.6, 2.4]
    y_cyc = [0.9, -0.7, 1.1, -0.9, 0.6, -0.8, -4.2, 4.5, -4.9, 4.3, -5.1, 4.7]

    obs = []
    for idx, d_ms in enumerate(decisions):
        for fname, val in (("rate_shock", x_rate[idx]), ("duration_nav", y_dur[idx]), ("cyclical_beta", y_cyc[idx])):
            obs.append(
                CustomerPanelObservation(
                    factor=fname,
                    observed_ms=d_ms - 3_600_000,
                    published_ms=d_ms - 1_800_000,
                    received_ms=d_ms,
                    revision=0,
                    value=val,
                )
            )
        if idx < 2:
            obs.append(
                CustomerPanelObservation(
                    factor="stale_feed",
                    observed_ms=d_ms - 3_600_000,
                    published_ms=d_ms - 1_800_000,
                    received_ms=d_ms,
                    revision=0,
                    value=None if idx == 0 else 0.5,
                )
            )
    # Post-cutoff revision received after t_cur must have zero effect at as_of_ms=t_cur
    obs.append(
        CustomerPanelObservation(
            factor="duration_nav",
            observed_ms=decisions[10] - 3_600_000,
            published_ms=t_cur + 5_000,
            received_ms=t_cur + 10_000,
            revision=1,
            value=99999.0,
        )
    )

    panel = CustomerPanelInput(
        rights_basis="byod_authorized",
        scale="weekly",
        series=[
            CustomerPanelSeriesSpec(factor="rate_shock", unit="bps"),
            CustomerPanelSeriesSpec(factor="duration_nav", unit="pct_return"),
            CustomerPanelSeriesSpec(factor="cyclical_beta", unit="pct_return"),
            CustomerPanelSeriesSpec(factor="stale_feed", unit="index_pts", max_age_ms=2 * step),
        ],
        decisions_ms=decisions,
        observations=obs,
    )
    req = DynamicsExplanationRequest(
        as_of_ms=t_cur,
        compare_as_of_ms=t_prior,
        customer_panel=panel,
        top_k=5,
    )
    res = explain_multi_dynamics_local(req)
    assert res.view_id == "byod_ephemeral_current"
    assert res.compare_view_id == "byod_ephemeral_prior"
    assert res.compare_as_of_ms == t_prior
    assert [(e.driver_factor, e.status) for e in res.excluded_drivers] == [("stale_feed", "stale")]

    panel_no_future = panel.model_copy(update={"observations": obs[:-1]})
    res_no_future = explain_multi_dynamics_local(
        req.model_copy(update={"customer_panel": panel_no_future})
    )
    assert res == res_no_future

    by_pair = {frozenset((h.target_factor, h.driver_factor)): h for h in res.top_epoch_shifts}
    inv = by_pair[frozenset(("rate_shock", "duration_nav"))]
    assert inv.prior_value is not None and inv.prior_value < -0.15
    assert inv.value < -0.65 and (inv.delta_value or 0.0) < -0.35 and not inv.sign_flipped
    flip = by_pair[frozenset(("rate_shock", "cyclical_beta"))]
    assert flip.prior_value is not None and flip.prior_value > 0.50 and flip.value < -0.60 and flip.sign_flipped

    # Causal clock violation rejected before sending
    with pytest.raises(ValidationError):
        CustomerPanelObservation(
            factor="rate_shock",
            observed_ms=100,
            published_ms=200,
            received_ms=150,
            revision=0,
            value=1.0,
        )
    with pytest.raises(ValidationError):
        DynamicsExplanationRequest(compare_as_of_ms=1_700_000_000_000)

    # HTTP client preserves required `"value": null` on observation rows while omitting unset top-level fields
    captured_payloads: list[dict] = []

    def handler(http_req: httpx.Request) -> httpx.Response:
        body = json.loads(http_req.content)
        captured_payloads.append(body)
        return httpx.Response(200, headers={"X-Data-Retention": "none"}, json=res.model_dump())

    with MfmatClient(api_key="test_token", transport=httpx.MockTransport(handler)) as client:
        wire_res = client.explain_multi_dynamics(req)
        assert wire_res == res
        assert client.last_receipt is not None and client.last_receipt.data_retention == "none"

    assert len(captured_payloads) == 1
    sent = captured_payloads[0]
    assert "view_id" not in sent
    assert all("value" in row for row in sent["customer_panel"]["observations"])
    assert any(row["value"] is None for row in sent["customer_panel"]["observations"])
    assert "max_age_ms" not in sent["customer_panel"]["series"][0]
    assert sent["customer_panel"]["series"][3]["max_age_ms"] == 2 * step


def test_10k_row_temporal_audits_rest_mcp_stdio_and_batch_envelope_guards():
    from mfmat_sdk import MAX_SPLIT_ROWS, MAX_TEMPORAL_ROWS

    assert MAX_TEMPORAL_ROWS == 10_000
    assert MAX_SPLIT_ROWS == 1_000

    pit_rows_10k = [
        {"observed_ms": 1_000 + i * 10, "published_ms": 1_002 + i * 10, "received_ms": 1_005 + i * 10}
        for i in range(10_000)
    ]
    # Mark final row as future receipt (> as_of_ms) to verify exact 10,000th-row scanning
    as_of_ms = 1_005 + 9_998 * 10
    pit_req = PointInTimeAuditRequest.model_validate(
        {"source_basis": "authorized", "as_of_ms": as_of_ms, "rows": pit_rows_10k}
    )
    from mfmat_sdk import evaluate_point_in_time_local

    pit_rep = evaluate_point_in_time_local(pit_req)
    assert pit_rep.total_rows == 10_000
    assert pit_rep.visible_rows == 9_999
    assert pit_rep.future_rows == 1
    assert pit_rep.passed is False

    # 10,001 rows rejected pre-send
    with pytest.raises(ValidationError):
        PointInTimeAuditRequest.model_validate(
            {"source_basis": "authorized", "as_of_ms": as_of_ms, "rows": pit_rows_10k + [pit_rows_10k[-1]]}
        )

    # Vintage 10,000 rows (> 2 MiB JSON payload) succeeds over HTTP client & MCP stdio (> 128 KiB allowed up to 4 MiB)
    vin_rows_10k = [
        {
            "series_key": f"macro_series_{i % 64:02d}",
            "observed_ms": 10_000 + (i // 2) * 60_000,
            "vintage_seq": i % 2,
            "published_ms": 10_000 + (i // 2) * 60_000 + (1_000 if i % 2 == 0 else 2_000),
            "received_ms": 10_000 + (i // 2) * 60_000 + (1_500 if i % 2 == 0 else 2_500),
            "precision": "ms",
            "selected": (i % 2 == 1),
        }
        for i in range(10_000)
    ]
    vin_req = VintageAsOfAuditRequest.model_validate(
        {
            "source_basis": "authorized",
            "availability_basis": "received",
            "as_of_ms": 10_000 + 6_000 * 60_000,
            "rows": vin_rows_10k,
        }
    )
    vin_rep = evaluate_vintage_asof_local(vin_req)
    assert vin_rep.total_rows == 10_000 and vin_rep.passed is True

    def mock_handler(http_req: httpx.Request) -> httpx.Response:
        assert len(http_req.content) > 128 * 1024
        if http_req.url.path == "/v1/quality/vintage-asof":
            return httpx.Response(200, json=vin_rep.model_dump())
        if http_req.url.path == "/v1/batch":
            return httpx.Response(
                200,
                json={
                    "total": 2,
                    "succeeded": 2,
                    "failed": 0,
                    "results": [
                        {"id": "b1", "tool": "audit_point_in_time", "ok": True, "status": 200, "result": pit_rep.model_dump()},
                        {"id": "b2", "tool": "audit_point_in_time", "ok": True, "status": 200, "result": pit_rep.model_dump()},
                    ],
                },
            )
        return httpx.Response(200, json=pit_rep.model_dump())

    with MfmatClient(api_key="tok", transport=httpx.MockTransport(mock_handler)) as client:
        assert client.audit_vintage_asof(vin_req) == vin_rep
        # Temporal-only batch <= 10,000 combined rows (> 128 KiB) is permitted
        b_ok = BatchExecuteRequest.model_validate(
            {
                "requests": [
                    {"id": "b1", "tool": "audit_point_in_time", "params": {"source_basis": "synthetic", "as_of_ms": as_of_ms, "rows": pit_rows_10k[:5000]}},
                    {"id": "b2", "tool": "audit_point_in_time", "params": {"source_basis": "synthetic", "as_of_ms": as_of_ms, "rows": pit_rows_10k[5000:]}},
                ]
            }
        )
        assert client.batch_execute(b_ok).succeeded == 2

        # Temporal-only batch > 10,000 combined rows & > 128 KiB is rejected pre-send with 413
        b_too_many = BatchExecuteRequest.model_validate(
            {
                "requests": [
                    {"id": "b1", "tool": "audit_point_in_time", "params": {"source_basis": "synthetic", "as_of_ms": as_of_ms, "rows": pit_rows_10k[:6000]}},
                    {"id": "b2", "tool": "audit_point_in_time", "params": {"source_basis": "synthetic", "as_of_ms": as_of_ms, "rows": pit_rows_10k[:4001]}},
                ]
            }
        )
        with pytest.raises(MfmatValidationError) as exc_info:
            client.batch_execute(b_too_many)
        assert exc_info.value.status_code == 413

    # MCP stdio accepts 10,000-row audit_point_in_time (> 128 KiB) and rejects > 128 KiB non-temporal calls
    rpc_ok = {
        "jsonrpc": "2.0",
        "id": 101,
        "method": "tools/call",
        "params": {"name": "audit_point_in_time", "arguments": pit_req.model_dump()},
    }
    rpc_bad_non_temporal = {
        "jsonrpc": "2.0",
        "id": 102,
        "method": "tools/call",
        "params": {"name": "get_factor_matrix", "arguments": {"pad": "x" * (140 * 1024)}},
    }
    in_buf = io.BytesIO((json.dumps(rpc_ok) + "\n" + json.dumps(rpc_bad_non_temporal) + "\n").encode("utf-8"))
    out_buf = io.BytesIO()
    serve_stdio(in_buf, out_buf, session=MfmatMcpSession(demo_local=True, strict_init=False))
    lines = [json.loads(ln) for ln in out_buf.getvalue().decode("utf-8").splitlines()]
    assert lines[0]["id"] == 101 and lines[0]["result"]["structuredContent"]["total_rows"] == 10_000
    assert lines[1]["error"]["code"] == -32600 and lines[1]["error"]["message"] == "Message too large"
