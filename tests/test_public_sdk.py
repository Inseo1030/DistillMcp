"""Comprehensive clean-room, wire-contract, stdio framing, and manifest tests for MFMAT Public SDK."""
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
    MfmatMcpSession,
    MfmatRateLimitError,
    MfmatUnavailableError,
    MfmatValidationError,
    PointInTimeAuditRequest,
    SplitOverlapAuditRequest,
    __version__,
    export_anthropic_tools,
    export_openai_function_tools,
    mcp_tool_definitions,
    synthetic_factor_matrix_snapshot,
    synthetic_point_in_time_cases,
    synthetic_split_overlap_cases,
)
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
    # Tool calls before initialization fail with -32002
    pre_init = session.handle({"jsonrpc": "2.0", "id": 0, "method": "tools/list", "params": {}})
    assert pre_init is not None and pre_init["error"]["code"] == -32002

    # Initialize & notifications/initialized with params=None must succeed cleanly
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
    ]
    assert replies[3]["result"]["structuredContent"]["schema_version"] == "mfmat.factor-matrix.v1"

    # Oversized record (> 128 KiB) is rejected without crashing subsequent frames
    oversized = json.dumps({"pad": "X" * 131_072}) + "\n"
    ping = json.dumps({"jsonrpc": "2.0", "id": 9, "method": "ping"}) + "\n"
    out_over = io.BytesIO()
    serve_stdio(io.BytesIO((oversized + ping).encode("utf-8")), out_over, session=MfmatMcpSession(demo_local=True))
    over_replies = [json.loads(line) for line in out_over.getvalue().decode("utf-8").splitlines()]
    assert over_replies[0]["error"]["code"] == -32600
    assert over_replies[1] == {"jsonrpc": "2.0", "id": 9, "result": {}}

    # Duplicate JSON keys are rejected at stdio parse boundary (-32700)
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
        {"source_basis": "bls_first_release"},  # mismatched receipt_basis & axes
        {"training_cutoff_ms": raw["as_of_ms"] + 1},
        {"horizons": [3, 1]},
        {"micro_received_ms": [raw["as_of_ms"], raw["as_of_ms"], 100, raw["as_of_ms"]]},  # missing must be None
        {"weights": [[[float("nan")] * 4] * 3] * 3},
        {"weights": [[[True] * 4] * 3] * 3},
        {"extra_private_field": "forbidden"},
    ):
        with pytest.raises(ValidationError):
            FactorMatrixSnapshot.model_validate({**raw, **invalid_patch})

    # Timestamp audits reject extra PII/market keys, floats, and booleans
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

    # Verify LocalDemoMcpServer exact counts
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


def test_sync_and_async_client_method_parity_and_error_mapping():
    sync_methods = {m for m in dir(MfmatClient) if not m.startswith("_")}
    async_methods = {m for m in dir(AsyncMfmatClient) if not m.startswith("_")}
    assert sync_methods == async_methods == {"get_factor_matrix", "audit_point_in_time", "audit_split_overlap", "close"}

    snap_dict = synthetic_factor_matrix_snapshot().model_dump()
    clean_pit, _ = synthetic_point_in_time_cases()
    clean_split, _ = synthetic_split_overlap_cases()

    def _handler(req: httpx.Request) -> httpx.Response:
        if req.headers.get("Authorization") != "Bearer test-secret":
            return httpx.Response(401, json={"error": "Authentication required"})
        if req.url.path == "/v1/factors/matrix":
            if req.content != b"{}":
                return httpx.Response(422, json={"error": "Expected an empty request"})
            return httpx.Response(200, json=snap_dict)
        if req.url.path == "/v1/quality/point-in-time":
            return httpx.Response(200, json={
                "total_rows": 2, "visible_rows": 2, "future_rows": 0, "invalid_order_rows": 0, "passed": True,
            })
        if req.url.path == "/v1/quality/split-overlap":
            return httpx.Response(200, json={
                "train_rows": 2, "validation_rows": 2, "invalid_train_rows": 0, "invalid_validation_rows": 0,
                "train_boundary_rows": 0, "train_embargo_rows": 0, "validation_boundary_rows": 0,
                "overlap_pairs": 0, "passed": True,
            })
        return httpx.Response(404, json={"error": "Unknown endpoint"})

    transport = httpx.MockTransport(_handler)
    with MfmatClient(base_url="http://127.0.0.1:8765", api_key="bad", transport=transport) as unauth:
        with pytest.raises(MfmatAuthError):
            unauth.get_factor_matrix()

    with MfmatClient(base_url="http://127.0.0.1:8765", api_key="test-secret", transport=transport) as client:
        s1 = client.get_factor_matrix()
        p1 = client.audit_point_in_time(clean_pit)
        o1 = client.audit_split_overlap(clean_split)
        assert s1.schema_version == "mfmat.factor-matrix.v1"
        assert p1.passed and o1.passed

        # Remote AgentToolDispatcher & MfmatMcpSession proxy over client
        dispatcher = AgentToolDispatcher(demo_local=False, client=client)
        assert dispatcher.call_tool("get_factor_matrix")["model_sha256"] == s1.model_sha256
        assert dispatcher.call_tool("audit_point_in_time", clean_pit.model_dump())["passed"] is True

    async def _exercise_async() -> None:
        async with AsyncMfmatClient(
            base_url="http://127.0.0.1:8765",
            api_key="test-secret",
            transport=httpx.MockTransport(_handler),
        ) as aclient:
            s2 = await aclient.get_factor_matrix()
            p2 = await aclient.audit_point_in_time(clean_pit)
            o2 = await aclient.audit_split_overlap(clean_split)
            assert s2 == s1 and p2 == p1 and o2 == o1

    asyncio.run(_exercise_async())

    # 503 & 429 & 422 mapping checks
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


def test_agent_tool_exports_and_schema_manifests_aligned():
    expected_names = ["get_factor_matrix", "audit_point_in_time", "audit_split_overlap"]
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

        # Scan text files (except this test file's own forbidden-marker list) for leaked internal terms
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
    ],
)
def test_all_public_examples_execute_offline(script_name: str):
    runpy.run_path(str(SDK_ROOT / "examples" / script_name), run_name="__main__")
