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
    evaluate_vintage_asof_local,
    export_anthropic_tools,
    export_openai_function_tools,
    mcp_tool_definitions,
    query_fundamental_matrix_local,
    query_multi_dynamics_local,
    run_ci_gate,
    synthetic_factor_matrix_snapshot,
    synthetic_fundamental_catalog,
    synthetic_multi_dynamics_catalog,
    synthetic_point_in_time_cases,
    synthetic_split_overlap_cases,
    synthetic_vintage_asof_cases,
)
from mfmat_sdk.ci_gate import main as ci_gate_main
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
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
        "batch_execute",
        "close",
    }

    snap_dict = synthetic_factor_matrix_snapshot().model_dump()
    clean_pit, _ = synthetic_point_in_time_cases()
    clean_split, _ = synthetic_split_overlap_cases()
    vintage_cases = synthetic_vintage_asof_cases()
    seen_idem: dict[tuple[str, str], tuple[str, dict[str, object]]] = {}

    def _handler(req: httpx.Request) -> httpx.Response:
        auth = req.headers.get("Authorization")
        if auth == "Bearer ci-only-token" and req.url.path in ("/v1/factors/matrix", "/v1/factors/query", "/v1/dynamics/query"):
            return httpx.Response(403, json={"error": "Matrix access not enabled for this key"})
        if auth != "Bearer test-secret":
            return httpx.Response(401, json={"error": "Authentication required"})

        body_sha = hashlib.sha256(req.content).hexdigest()
        idem = req.headers.get("Idempotency-Key")
        base_headers = {
            "X-Engine-Version": "0.5.0",
            "X-Request-SHA256": body_sha,
            "X-Quota-Remaining": "99",
            "X-Data-Retention": "none",
            "X-Tenant-Tier": "early_access_sponsor",
            "X-Priority-Lane": "priority",
            "X-Preview-Access": "enabled",
            "X-AI-Disclaimer": "Approximate AI/statistical estimate; not an exact indicator. User bears 100% of investment risk.",
        }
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

    with MfmatClient(api_key="test-secret", transport=transport) as client:
        s1 = client.get_factor_matrix()
        d1 = client.query_multi_dynamics({
            "domain_pair": "macro_to_macro",
            "epoch_id": "epoch_current",
            "compare_epoch_id": "epoch_prior",
        })
        assert d1.matched_views[0].epoch_contrast is not None
        assert client.last_receipt is not None
        assert client.last_receipt.ai_disclaimer is not None

        p1 = client.audit_point_in_time(clean_pit, idempotency_key="idem-pit-1")
        assert client.audit_point_in_time(clean_pit, idempotency_key="idem-pit-1") == p1
        with pytest.raises(MfmatConflictError):
            client.audit_point_in_time({**clean_pit.model_dump(), "as_of_ms": 99}, idempotency_key="idem-pit-1")

        b1 = client.batch_execute({
            "requests": [
                {"id": "r1", "tool": "query_multi_dynamics", "params": {"domain_pair": "micro_to_micro"}},
                {"id": "r2", "tool": "audit_vintage_asof", "params": vintage_cases["s1_published_pass"].model_dump()},
            ]
        })
        assert b1.succeeded == 2

        dispatcher = AgentToolDispatcher(demo_local=False, client=client)
        assert dispatcher.call_tool("query_multi_dynamics", {"domain_pair": "micro_to_micro"})["matched_views"][0]["scale"] == "intraday"

    async def _exercise_async() -> None:
        async with AsyncMfmatClient(api_key="test-secret", transport=httpx.MockTransport(_handler)) as aclient:
            s2 = await aclient.get_factor_matrix()
            d2 = await aclient.query_multi_dynamics({
                "domain_pair": "macro_to_macro",
                "epoch_id": "epoch_current",
                "compare_epoch_id": "epoch_prior",
            })
            o2 = await aclient.audit_split_overlap(clean_split)
            assert s2 == s1 and d2 == d1 and o2.passed

    asyncio.run(_exercise_async())

    with MfmatClient(api_key="k", transport=httpx.MockTransport(lambda _: httpx.Response(503, json={"error": "Unavailable"}))) as c503:
        with pytest.raises(MfmatUnavailableError):
            c503.get_factor_matrix()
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

    assert sorted(openapi["paths"].keys()) == [
        "/v1/batch",
        "/v1/dynamics/query",
        "/v1/factors/matrix",
        "/v1/factors/query",
        "/v1/quality/point-in-time",
        "/v1/quality/split-overlap",
        "/v1/quality/vintage-asof",
    ]
    assert [t["name"] for t in mcp_tools] == expected_names
    assert [s["id"] for s in agent_card["skills"]] == expected_names
    assert mcp_manifest["tools"] == expected_names
    assert server_manifest["version"] == __version__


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
    ],
)
def test_all_public_examples_execute_offline(script_name: str):
    runpy.run_path(str(SDK_ROOT / "examples" / script_name), run_name="__main__")

def test_supports_128x128_fundamental_and_multi_dynamics_schemas():
    from mfmat_sdk.schemas import (
        FundamentalMatrixQueryRequest,
        FundamentalMatrixQueryResponse,
        MANDATORY_AI_DISCLAIMER,
        MAX_FACTORS,
        MultiDynamicsQueryRequest,
        MultiDynamicsQueryResponse,
    )

    assert MAX_FACTORS == 128
    factors = [f"factor_{idx:03d}" for idx in range(128)]
    status = ["observed"] * 128
    received_ms = [1700000000000] * 128
    values_128 = [[0.01 * ((r + c) % 5) for c in range(128)] for r in range(128)]
    counts_128 = [100 for _ in range(128)]
    hex64 = "a" * 64

    fq_req = FundamentalMatrixQueryRequest.model_validate(
        {"matrix_id": "inst_128", "row_factors": factors, "col_factors": factors}
    )
    assert len(fq_req.row_factors) == 128 and len(fq_req.col_factors) == 128

    fq_res = FundamentalMatrixQueryResponse.model_validate(
        {
            "selected": {
                "schema_version": "mfmat.fundamental-matrix.v1",
                "matrix_id": "inst_128",
                "release_stage": "ga",
                "relation_type": "cross_fundamental_slope",
                "source_basis": "operator_panel",
                "receipt_basis": "recorded_receipt",
                "model_sha256": hex64,
                "panel_sha256": hex64,
                "as_of_ms": 1700000000000,
                "training_cutoff_ms": 1700000000000,
                "training_rows": 200,
                "horizons": [1],
                "row_factors": factors,
                "col_factors": factors,
                "col_status": status,
                "col_received_ms": received_ms,
                "sample_counts": [counts_128],
                "values": [values_128],
            },
            "available_matrices": [
                {
                    "matrix_id": "inst_128",
                    "release_stage": "ga",
                    "relation_type": "cross_fundamental_slope",
                    "source_basis": "operator_panel",
                    "as_of_ms": 1700000000000,
                    "horizons": [1],
                    "row_count": 128,
                    "col_count": 128,
                    "accessible": True,
                }
            ],
        }
    )
    assert len(fq_res.selected.values[0]) == 128
    assert len(fq_res.selected.values[0][0]) == 128

    dq_req = MultiDynamicsQueryRequest.model_validate(
        {"view_id": "inst128_cross_weekly_current", "target_factors": factors, "driver_factors": factors}
    )
    assert len(dq_req.target_factors) == 128 and len(dq_req.driver_factors) == 128

    dq_res = MultiDynamicsQueryResponse.model_validate(
        {
            "disclaimer": MANDATORY_AI_DISCLAIMER,
            "matched_views": [
                {
                    "schema_version": "mfmat.multi-dynamics.v1",
                    "view_id": "inst128_cross_weekly_current",
                    "release_stage": "ga",
                    "domain_pair": "macro_to_macro",
                    "dynamics_type": "pairwise_correlation",
                    "scale": "weekly",
                    "context_regime": "baseline",
                    "epoch_id": "epoch_2026_q4",
                    "as_of_ms": 1700000000000,
                    "quantization_decimals": 4,
                    "data_disclosure": "public_stats_validation_only",
                    "attestation_id": hex64,
                    "horizons": [1],
                    "target_factors": factors,
                    "driver_factors": factors,
                    "driver_status": status,
                    "values": [values_128],
                }
            ],
            "catalog_index": [
                {
                    "view_id": "inst128_cross_weekly_current",
                    "release_stage": "ga",
                    "domain_pair": "macro_to_macro",
                    "dynamics_type": "pairwise_correlation",
                    "scale": "weekly",
                    "context_regime": "baseline",
                    "epoch_id": "epoch_2026_q4",
                    "as_of_ms": 1700000000000,
                    "accessible": True,
                }
            ],
        }
    )
    assert len(dq_res.matched_views[0].values[0]) == 128
    assert len(dq_res.matched_views[0].values[0][0]) == 128
