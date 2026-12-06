"""Comprehensive clean-room, wire-contract, vintage counterexample, CI gate, and manifest tests for MFMAT Public SDK."""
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
    FactorMatrixSnapshot,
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
    SplitOverlapAuditRequest,
    VintageAsOfAuditRequest,
    __version__,
    evaluate_vintage_asof_local,
    export_anthropic_tools,
    export_openai_function_tools,
    mcp_tool_definitions,
    run_ci_gate,
    synthetic_factor_matrix_snapshot,
    synthetic_point_in_time_cases,
    synthetic_split_overlap_cases,
    synthetic_vintage_asof_cases,
)
from mfmat_sdk.ci_gate import main as ci_gate_main
from mfmat_sdk.mcp_bridge import serve_stdio

SDK_ROOT = Path(__file__).resolve().parent.parent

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
    "x402",
)
FORBIDDEN_CHECKPOINT_SUFFIXES = {".pt", ".pth", ".npz", ".safetensors", ".onnx", ".pkl"}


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
    assert replies[0]["result"]["protocolVersion"] == "2025-11-25"
    assert replies[0]["result"]["serverInfo"] == {"name": "mfmat-local-preview", "version": __version__}
    assert [t["name"] for t in replies[2]["result"]["tools"]] == [
        "get_factor_matrix",
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
    ]
    assert replies[3]["result"]["structuredContent"]["schema_version"] == "mfmat.factor-matrix.v1"

    oversized = json.dumps({"pad": "X" * 131_072}) + "\n"
    ping = json.dumps({"jsonrpc": "2.0", "id": 9, "method": "ping"}) + "\n"
    out_over = io.BytesIO()
    serve_stdio(io.BytesIO((oversized + ping).encode("utf-8")), out_over, session=MfmatMcpSession(demo_local=True))
    over_replies = [json.loads(line) for line in out_over.getvalue().decode("utf-8").splitlines()]
    assert over_replies[0]["error"]["code"] == -32600
    assert over_replies[1] == {"jsonrpc": "2.0", "id": 9, "result": {}}

    dup_line = b'{"jsonrpc":"2.0","id":1,"method":"ping","method":"tools/list"}\n'
    out_dup = io.BytesIO()
    serve_stdio(io.BytesIO(dup_line), out_dup, session=MfmatMcpSession(demo_local=True))
    dup_reply = json.loads(out_dup.getvalue().decode("utf-8"))
    assert dup_reply["error"]["code"] == -32700


def test_factor_matrix_and_quality_schema_strictness():
    snap = synthetic_factor_matrix_snapshot()
    assert snap.slope(1, "yield_change_index", "flow_imbalance") == 0.42
    assert len(snap.to_flat_records()) == 36
    assert snap.to_flat_records()[0]["signed_slope"].startswith("+")

    raw = snap.model_dump()
    for invalid_patch in (
        {"schema_version": "other.v1"},
        {"source_basis": "bls_first_release"},
        {"training_cutoff_ms": raw["as_of_ms"] + 1},
        {"horizons": [3, 1]},
        {"micro_received_ms": [raw["as_of_ms"], raw["as_of_ms"], 100, raw["as_of_ms"]]},
        {"weights": [[[float("nan")] * 4] * 3] * 3},
        {"weights": [[[True] * 4] * 3] * 3},
        {"extra_private_field": "forbidden"},
    ):
        with pytest.raises(ValidationError):
            FactorMatrixSnapshot.model_validate({**raw, **invalid_patch})

    clean_pit, leaky_pit = synthetic_point_in_time_cases()
    with pytest.raises(ValidationError):
        PointInTimeAuditRequest.model_validate({**clean_pit.model_dump(), "account_id": "user-123"})
    with pytest.raises(ValidationError):
        PointInTimeAuditRequest.model_validate({
            "source_basis": "synthetic",
            "as_of_ms": 100,
            "rows": [{"observed_ms": True, "published_ms": 50, "received_ms": 60}],
        })
    with pytest.raises(ValidationError):
        SplitOverlapAuditRequest.model_validate({
            "source_basis": "synthetic",
            "validation_start_ms": 1000,
            "embargo_ms": 10,
            "train": [{"decision_ms": 1, "outcome_ms": 2}] * 501,
            "validation": [{"decision_ms": 1000, "outcome_ms": 1001}] * 500,
        })

    pit_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 10,
        "method": "tools/call",
        "params": {"name": "audit_point_in_time", "arguments": leaky_pit.model_dump()},
    })
    assert pit_res is not None
    assert pit_res["result"]["structuredContent"] == {
        "total_rows": 3,
        "visible_rows": 1,
        "future_rows": 1,
        "invalid_order_rows": 1,
        "passed": False,
    }

    _, leaky_split = synthetic_split_overlap_cases()
    split_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 11,
        "method": "tools/call",
        "params": {"name": "audit_split_overlap", "arguments": leaky_split.model_dump()},
    })
    assert split_res is not None
    assert split_res["result"]["structuredContent"]["passed"] is False
    assert split_res["result"]["structuredContent"]["overlap_pairs"] == 1


def test_vintage_asof_counterexamples_s1_s2_s3_and_superseded_vintages():
    cases = synthetic_vintage_asof_cases()

    s1_pub = evaluate_vintage_asof_local(cases["s1_published_pass"])
    assert s1_pub.status == "PASS" and s1_pub.passed is True and s1_pub.visible_selected_rows == 1

    s1_rec = evaluate_vintage_asof_local(cases["s1_received_fail"])
    assert s1_rec.status == "FAIL" and s1_rec.passed is False and s1_rec.future_rows == 1 and s1_rec.future_revision_rows == 0

    s2_rev = evaluate_vintage_asof_local(cases["s2_future_revision_fail"])
    assert s2_rev.status == "FAIL" and s2_rev.future_rows == 1 and s2_rev.future_revision_rows == 1

    s3_unk = evaluate_vintage_asof_local(cases["s3_date_precision_unknown"])
    assert s3_unk.status == "UNKNOWN" and s3_unk.passed is False and s3_unk.ambiguous_precision_rows == 1

    # Superseded vintage (selecting vintage 0 when vintage 1 is already unambiguously available) fails
    superseded = evaluate_vintage_asof_local({
        "source_basis": "synthetic",
        "availability_basis": "received",
        "as_of_ms": 2_000,
        "rows": [
            {
                "series_key": "CPIAUCSL",
                "observed_ms": 500,
                "vintage_seq": 0,
                "published_ms": 1_000,
                "received_ms": 1_000,
                "precision": "ms",
                "selected": True,
            },
            {
                "series_key": "CPIAUCSL",
                "observed_ms": 500,
                "vintage_seq": 1,
                "published_ms": 1_500,
                "received_ms": 1_500,
                "precision": "ms",
                "selected": False,
            },
        ],
    })
    assert superseded.status == "FAIL" and superseded.superseded_revision_rows == 1

    # Strict schema rejects unsafe series_key or string boolean
    with pytest.raises(ValidationError):
        VintageAsOfAuditRequest.model_validate({
            "source_basis": "synthetic",
            "availability_basis": "published",
            "as_of_ms": 1000,
            "rows": [{
                "series_key": "BAD SPACE KEY",
                "observed_ms": 100,
                "vintage_seq": 0,
                "published_ms": 200,
                "received_ms": 300,
                "precision": "ms",
                "selected": True,
            }],
        })
    with pytest.raises(ValidationError):
        VintageAsOfAuditRequest.model_validate({
            "source_basis": "synthetic",
            "availability_basis": "published",
            "as_of_ms": 1000,
            "rows": [{
                "series_key": "PAYEMS",
                "observed_ms": 100,
                "vintage_seq": 0,
                "published_ms": 200,
                "received_ms": 300,
                "precision": "ms",
                "selected": "true",
            }],
        })

    # LocalDemoMcpServer dispatches audit_vintage_asof identically
    mcp_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 12,
        "method": "tools/call",
        "params": {"name": "audit_vintage_asof", "arguments": cases["s3_date_precision_unknown"].model_dump()},
    })
    assert mcp_res is not None
    assert mcp_res["result"]["structuredContent"] == s3_unk.model_dump()


def test_sync_and_async_client_parity_idempotency_receipts_and_error_mapping():
    sync_methods = {m for m in dir(MfmatClient) if not m.startswith("_") and m != "last_receipt"}
    async_methods = {m for m in dir(AsyncMfmatClient) if not m.startswith("_") and m != "last_receipt"}
    assert sync_methods == async_methods == {
        "get_factor_matrix",
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
        "close",
    }

    snap_dict = synthetic_factor_matrix_snapshot().model_dump()
    clean_pit, _ = synthetic_point_in_time_cases()
    clean_split, _ = synthetic_split_overlap_cases()
    vintage_cases = synthetic_vintage_asof_cases()
    seen_idem: dict[tuple[str, str], tuple[str, dict[str, object]]] = {}

    def _handler(req: httpx.Request) -> httpx.Response:
        auth = req.headers.get("Authorization")
        if auth == "Bearer ci-only-token" and req.url.path == "/v1/factors/matrix":
            return httpx.Response(403, json={"error": "Matrix access not enabled for this key"})
        if auth != "Bearer test-secret":
            return httpx.Response(401, json={"error": "Authentication required"})

        body_sha = hashlib.sha256(req.content).hexdigest()
        idem = req.headers.get("Idempotency-Key")
        if idem:
            cache_key = (req.url.path, idem)
            if cache_key in seen_idem:
                old_sha, old_payload = seen_idem[cache_key]
                if old_sha != body_sha:
                    return httpx.Response(409, json={"error": "Idempotency key conflict"})
                return httpx.Response(
                    200,
                    headers={
                        "X-Engine-Version": "0.3.0",
                        "X-Request-SHA256": body_sha,
                        "X-Idempotent-Replay": "true",
                        "X-Quota-Remaining": "99",
                        "X-Data-Retention": "none",
                    },
                    json=old_payload,
                )

        if req.url.path == "/v1/factors/matrix":
            if req.content != b"{}":
                return httpx.Response(422, json={"error": "Expected an empty request"})
            out: dict[str, object] = snap_dict
        elif req.url.path == "/v1/quality/point-in-time":
            out = {"total_rows": 2, "visible_rows": 2, "future_rows": 0, "invalid_order_rows": 0, "passed": True}
        elif req.url.path == "/v1/quality/split-overlap":
            out = {
                "train_rows": 2, "validation_rows": 2, "invalid_train_rows": 0, "invalid_validation_rows": 0,
                "train_boundary_rows": 0, "train_embargo_rows": 0, "validation_boundary_rows": 0,
                "overlap_pairs": 0, "passed": True,
            }
        elif req.url.path == "/v1/quality/vintage-asof":
            out = evaluate_vintage_asof_local(json.loads(req.content.decode("utf-8"))).model_dump()
        else:
            return httpx.Response(404, json={"error": "Unknown endpoint"})

        if idem:
            seen_idem[(req.url.path, idem)] = (body_sha, out)
        return httpx.Response(
            200,
            headers={
                "X-Engine-Version": "0.3.0",
                "X-Request-SHA256": body_sha,
                "X-Quota-Remaining": "99",
                "X-Data-Retention": "none",
            },
            json=out,
        )

    transport = httpx.MockTransport(_handler)
    with MfmatClient(base_url="http://127.0.0.1:8765", api_key="bad", transport=transport) as unauth:
        with pytest.raises(MfmatAuthError):
            unauth.get_factor_matrix()

    with MfmatClient(base_url="http://127.0.0.1:8765", api_key="ci-only-token", transport=transport) as ci_only:
        with pytest.raises(MfmatForbiddenError):
            ci_only.get_factor_matrix()

    with MfmatClient(base_url="http://127.0.0.1:8765", api_key="test-secret", transport=transport) as client:
        with pytest.raises(MfmatValidationError):
            client.get_factor_matrix(idempotency_key="bad key with spaces")

        s1 = client.get_factor_matrix()
        p1 = client.audit_point_in_time(clean_pit, idempotency_key="idem-pit-1")
        assert client.last_receipt is not None
        assert client.last_receipt.engine_version == "0.3.0"
        assert client.last_receipt.idempotent_replay is False
        assert client.last_receipt.quota_remaining == 99

        p1_replay = client.audit_point_in_time(clean_pit, idempotency_key="idem-pit-1")
        assert p1_replay == p1
        assert client.last_receipt.idempotent_replay is True

        o1 = client.audit_split_overlap(clean_split)
        v1 = client.audit_vintage_asof(vintage_cases["s1_published_pass"], idempotency_key="idem-vin-1")
        assert s1.schema_version == "mfmat.factor-matrix.v1"
        assert p1.passed and o1.passed and v1.passed

        with pytest.raises(MfmatConflictError):
            client.audit_vintage_asof(vintage_cases["s1_received_fail"], idempotency_key="idem-vin-1")

        dispatcher = AgentToolDispatcher(demo_local=False, client=client)
        assert dispatcher.call_tool("get_factor_matrix")["model_sha256"] == s1.model_sha256
        assert dispatcher.call_tool("audit_vintage_asof", vintage_cases["s1_published_pass"].model_dump())["passed"] is True

    async def _exercise_async() -> None:
        async with AsyncMfmatClient(
            base_url="http://127.0.0.1:8765",
            api_key="test-secret",
            transport=httpx.MockTransport(_handler),
        ) as aclient:
            s2 = await aclient.get_factor_matrix()
            p2 = await aclient.audit_point_in_time(clean_pit)
            o2 = await aclient.audit_split_overlap(clean_split)
            v2 = await aclient.audit_vintage_asof(vintage_cases["s1_published_pass"], idempotency_key="async-vin-1")
            assert s2 == s1 and p2 == p1 and o2 == o1 and v2 == v1
            assert aclient.last_receipt is not None and aclient.last_receipt.request_sha256 is not None

    asyncio.run(_exercise_async())

    with MfmatClient(
        api_key="k",
        transport=httpx.MockTransport(lambda _: httpx.Response(503, json={"error": "Matrix snapshot unavailable."})),
    ) as c503:
        with pytest.raises(MfmatUnavailableError):
            c503.get_factor_matrix()

    with MfmatClient(
        api_key="k",
        transport=httpx.MockTransport(
            lambda _: httpx.Response(429, headers={"Retry-After": "60"}, json={"error": "Rate limit reached"})
        ),
    ) as c429:
        with pytest.raises(MfmatRateLimitError) as exc_info:
            c429.get_factor_matrix()
        assert exc_info.value.retry_after_s == 60

    with MfmatClient(
        api_key="k",
        transport=httpx.MockTransport(lambda _: httpx.Response(422, json={"error": "Invalid audit input"})),
    ) as c422:
        with pytest.raises(MfmatValidationError):
            c422.audit_point_in_time(clean_pit)


def test_ci_gate_cli_exit_codes_and_step_summary(tmp_path: Path):
    clean_pit, _ = synthetic_point_in_time_cases()
    vintages = synthetic_vintage_asof_cases()

    pass_file = tmp_path / "pass_suite.json"
    summary_md = tmp_path / "summary.md"
    out_json = tmp_path / "out.json"
    pass_file.write_text(
        json.dumps({
            "checks": [
                {"name": "pit-clean", "request": clean_pit.model_dump()},
                {"name": "vintage-s1-pub", "request": vintages["s1_published_pass"].model_dump()},
            ]
        }),
        encoding="utf-8",
    )
    rc_pass = ci_gate_main([
        "--input", str(pass_file),
        "--demo-local",
        "--summary-file", str(summary_md),
        "--output-json", str(out_json),
    ])
    assert rc_pass == 0
    assert "PASS" in summary_md.read_text(encoding="utf-8")
    assert json.loads(out_json.read_text(encoding="utf-8"))["passed"] is True

    # UNKNOWN precision (S3) must also fail the CI gate (exit code 1)
    unk_file = tmp_path / "unknown_s3.json"
    unk_file.write_text(json.dumps(vintages["s3_date_precision_unknown"].model_dump()), encoding="utf-8")
    assert ci_gate_main(["--input", str(unk_file), "--demo-local"]) == 1

    # Malformed input exits with code 2
    bad_file = tmp_path / "bad.json"
    bad_file.write_text('{"unexpected": 1}', encoding="utf-8")
    assert ci_gate_main(["--input", str(bad_file), "--demo-local"]) == 2

    # Remote client execution via run_ci_gate forwards Idempotency-Key
    seen_headers: list[str] = []

    def _gate_mock(req: httpx.Request) -> httpx.Response:
        seen_headers.append(req.headers.get("Idempotency-Key", ""))
        body = json.loads(req.content.decode("utf-8"))
        return httpx.Response(
            200,
            headers={"X-Request-SHA256": hashlib.sha256(req.content).hexdigest(), "X-Engine-Version": "0.3.0"},
            json=evaluate_vintage_asof_local(body).model_dump(),
        )

    single_pass = tmp_path / "single_vintage.json"
    single_pass.write_text(json.dumps(vintages["s1_published_pass"].model_dump()), encoding="utf-8")
    with MfmatClient(api_key="tok", transport=httpx.MockTransport(_gate_mock)) as gate_client:
        res = run_ci_gate(input_path=single_pass, client=gate_client, idempotency_prefix="gh-run-99")
    assert res["passed"] is True
    assert len(seen_headers) == 1 and seen_headers[0].startswith("gh-run-99:1:")


def test_agent_tool_exports_and_schema_manifests_aligned():
    expected_names = [
        "get_factor_matrix",
        "audit_point_in_time",
        "audit_split_overlap",
        "audit_vintage_asof",
    ]
    oai = export_openai_function_tools()
    ant = export_anthropic_tools()
    mcp_defs = mcp_tool_definitions()
    assert [t["function"]["name"] for t in oai] == expected_names
    assert [t["name"] for t in ant] == expected_names
    assert [t["name"] for t in mcp_defs] == expected_names

    openapi = json.loads((SDK_ROOT / "schemas" / "openapi_v1.json").read_text(encoding="utf-8"))
    mcp_tools = json.loads((SDK_ROOT / "schemas" / "mcp_tools_v1.json").read_text(encoding="utf-8"))
    agent_card = json.loads((SDK_ROOT / "schemas" / "agent_card_v1.json").read_text(encoding="utf-8"))
    mcp_manifest = json.loads((SDK_ROOT / "mcp.json").read_text(encoding="utf-8"))
    server_manifest = json.loads((SDK_ROOT / "server.json").read_text(encoding="utf-8"))

    assert sorted(openapi["paths"].keys()) == [
        "/v1/factors/matrix",
        "/v1/quality/point-in-time",
        "/v1/quality/split-overlap",
        "/v1/quality/vintage-asof",
    ]
    assert [t["name"] for t in mcp_tools] == expected_names
    assert [s["id"] for s in agent_card["skills"]] == expected_names
    assert mcp_manifest["tools"] == expected_names
    assert server_manifest["name"] == "io.github.Inseo1030/mfmat"
    assert server_manifest["version"] == __version__


def test_clean_room_no_trade_secrets_and_manifest_sha256_integrity():
    manifest = json.loads((SDK_ROOT / "PUBLIC_RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["sdk_package"] == "mfmat-sdk"
    assert manifest["version"] == __version__
    assert manifest["license"] == "Apache-2.0"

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
        assert path.suffix.lower() not in FORBIDDEN_CHECKPOINT_SUFFIXES, f"Forbidden binary weight file: {rel}"
        raw = path.read_bytes()
        actual_files[rel] = hashlib.sha256(raw).hexdigest()

        if rel != "tests/test_public_sdk.py" and path.suffix.lower() in {".py", ".md", ".json", ".toml", ".txt", ".yml"}:
            lowered = raw.decode("utf-8").lower()
            for marker in FORBIDDEN_INTERNAL_MARKERS:
                assert marker not in lowered, f"Forbidden internal/legacy marker {marker!r} leaked in {rel}"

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
    ],
)
def test_all_public_examples_execute_offline(script_name: str):
    runpy.run_path(str(SDK_ROOT / "examples" / script_name), run_name="__main__")
