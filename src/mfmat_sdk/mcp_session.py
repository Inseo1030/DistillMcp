"""MCP stdio bridge for MFMAT: local synthetic preview (`--demo-local`) and authenticated REST proxy."""
from __future__ import annotations

from collections import deque
import json
import os
from pathlib import Path
import stat
from threading import Lock
import time
from typing import Any, BinaryIO

from pydantic import ValidationError

from . import __version__
from .client import (
    MfmatApiError,
    MfmatClient,
    MfmatForbiddenError,
    MfmatUnavailableError,
    MAX_TEMPORAL_REQUEST_BYTES,
    MfmatValidationError,
    permits_large_temporal_request,
)
from .schemas import (
    BatchExecuteRequest,
    BatchExecuteResponse,
    BatchItemResult,
    DynamicsExplanationRequest,
    DynamicsExplanationResponse,
    FactorMatrixRequest,
    FactorMatrixSnapshot,
    FundamentalMatrixQueryRequest,
    FundamentalMatrixQueryResponse,
    MultiDynamicsQueryRequest,
    MultiDynamicsQueryResponse,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
    VintageAsOfAuditReport,
    VintageAsOfAuditRequest,
)
from .synthetic import (
    PreviewModelAccessError,
    decode_strict_json,
    evaluate_point_in_time_local,
    evaluate_split_overlap_local,
    evaluate_vintage_asof_local,
    explain_multi_dynamics_local,
    query_fundamental_matrix_local,
    query_multi_dynamics_local,
    synthetic_factor_matrix_snapshot,
)

MAX_STDIO_BYTES = 128 * 1024
MAX_TEMPORAL_STDIO_BYTES = MAX_TEMPORAL_REQUEST_BYTES
PROTOCOL_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")


def _read_only_annotations(title: str) -> dict[str, Any]:
    return {
        "title": title,
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    }


def mcp_tool_definitions() -> list[dict[str, Any]]:
    """Return the 8 canonical MFMAT MCP tool descriptors with input/output schemas."""
    return [
        {
            "name": "get_factor_matrix",
            "description": (
                "Read the published MFMAT factor weight matrix snapshot (`mfmat.factor-matrix.v1`). "
                "Approximate AI/statistical model output only — can contain errors, is not an exact "
                "indicator, and is never investment advice; all investment risks rest with the user."
            ),
            "annotations": _read_only_annotations("MFMAT Multi-Fundamental Weight Matrix"),
            "inputSchema": FactorMatrixRequest.model_json_schema(),
            "outputSchema": FactorMatrixSnapshot.model_json_schema(),
        },
        {
            "name": "query_fundamental_matrix",
            "description": (
                "Query generalized multi-fundamental matrices (`mfmat.fundamental-matrix.v1`) across "
                "micro->macro, macro->micro, cross-fundamental slopes, and pairwise correlations [-1, +1]. "
                "Approximate AI/statistical estimate; can make mistakes and is not investment advice."
            ),
            "annotations": _read_only_annotations("Multi-Fundamental Slope & Correlation Query"),
            "inputSchema": FundamentalMatrixQueryRequest.model_json_schema(),
            "outputSchema": FundamentalMatrixQueryResponse.model_json_schema(),
        },
        {
            "name": "query_multi_dynamics",
            "description": (
                "Query quantized multi-scale (`intraday`..`quarterly`), multi-context (`baseline`, "
                "`expansion`, `tightening`, `stress_volatility`), domain-agnostic (`macro_to_macro`, "
                "`micro_to_micro`, `macro_to_micro`, `micro_to_macro`, `cross_domain`) dynamics and "
                "epoch-vs-epoch shifts (`compare_epoch_id`). Approximate AI/statistical estimate only — "
                "may contain errors, not an exact indicator; all investment responsibility rests with the user."
            ),
            "annotations": _read_only_annotations("Multi-Scale & Epoch-Contrast Fundamental Dynamics"),
            "inputSchema": MultiDynamicsQueryRequest.model_json_schema(),
            "outputSchema": MultiDynamicsQueryResponse.model_json_schema(),
        },
        {
            "name": "explain_multi_dynamics",
            "description": (
                "Produce a grounded, reproducible statistical explanation of frozen multi-scale dynamics, "
                "correlation views, or zero-retention BYOD partner time-series panels with point-in-time/revision "
                "verification, attestation evidence IDs, stale/missing exclusions, optional earlier-view contrast, "
                "and mandatory non-advisory disclaimers."
            ),
            "annotations": _read_only_annotations("Grounded Multi-Scale Dynamics Explanation"),
            "inputSchema": DynamicsExplanationRequest.model_json_schema(),
            "outputSchema": DynamicsExplanationResponse.model_json_schema(),
        },
        {
            "name": "audit_point_in_time",
            "description": (
                "Audit non-personal UTC millisecond timestamp order (`observed_ms <= published_ms <= received_ms`) "
                "and cutoff visibility (`received_ms <= as_of_ms`). Returns aggregate counts only."
            ),
            "annotations": _read_only_annotations("Point-in-Time Visibility Audit"),
            "inputSchema": PointInTimeAuditRequest.model_json_schema(),
            "outputSchema": PointInTimeAuditReport.model_json_schema(),
        },
        {
            "name": "audit_split_overlap",
            "description": (
                "Audit closed `[decision_ms, outcome_ms]` intervals across train and validation splits "
                "for boundary breaches, embargo `[validation_start_ms - embargo_ms, validation_start_ms)` "
                "violations, and cross-split pair overlaps. Returns aggregate counts only."
            ),
            "annotations": _read_only_annotations("Chronological Split & Embargo Audit"),
            "inputSchema": SplitOverlapAuditRequest.model_json_schema(),
            "outputSchema": SplitOverlapAuditReport.model_json_schema(),
        },
        {
            "name": "audit_vintage_asof",
            "description": (
                "Audit point-in-time vintage selection across official publication (`published`) vs "
                "collector receipt (`received`) clocks, future revision backfills (`future_revision_rows`), "
                "superseded vintages, and date-only intraday precision ambiguity (`status='UNKNOWN'`)."
            ),
            "annotations": _read_only_annotations("Vintage & Revision As-Of Audit"),
            "inputSchema": VintageAsOfAuditRequest.model_json_schema(),
            "outputSchema": VintageAsOfAuditReport.model_json_schema(),
        },
        {
            "name": "batch_execute",
            "description": (
                "Execute 1 to 16 MFMAT dynamics/matrix queries or temporal quality audits in a single "
                "batched call with isolated per-item status and results."
            ),
            "annotations": _read_only_annotations("MFMAT Multi-Request Batch Execution"),
            "inputSchema": BatchExecuteRequest.model_json_schema(),
            "outputSchema": BatchExecuteResponse.model_json_schema(),
        },
    ]


TOOL_NAMES = frozenset(t["name"] for t in mcp_tool_definitions())


class _RollingCallLimit:
    def __init__(self, max_calls: int = 120, window_s: float = 60.0) -> None:
        self._max_calls = max_calls
        self._window_s = window_s
        self._times: deque[float] = deque()
        self._lock = Lock()

    def admit(self) -> bool:
        with self._lock:
            now = time.monotonic()
            while self._times and self._times[0] <= now - self._window_s:
                self._times.popleft()
            if len(self._times) >= self._max_calls:
                return False
            self._times.append(now)
            return True


def _load_local_snapshot(path: str | Path | None, *, use_synthetic_default: bool) -> FactorMatrixSnapshot | None:
    if path is None:
        env_path = os.getenv("MFMAT_FACTOR_SNAPSHOT")
        if env_path:
            path = env_path
        elif use_synthetic_default:
            return synthetic_factor_matrix_snapshot()
        else:
            return None
    target = Path(path)
    try:
        fd = os.open(target, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_STDIO_BYTES:
                return None
            raw = stream.read(MAX_STDIO_BYTES + 1)
        if len(raw) > MAX_STDIO_BYTES:
            return None
        return FactorMatrixSnapshot.model_validate(decode_strict_json(raw))
    except (OSError, ValueError, ValidationError, RecursionError):
        return None


def _rpc_error(request_id: int | str | None, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


class MfmatMcpSession:
    """Stateful MCP JSON-RPC 2.0 session supporting local preview or remote REST proxy."""

    def __init__(
        self,
        *,
        demo_local: bool = True,
        snapshot_path: str | Path | None = None,
        client: MfmatClient | None = None,
        strict_init: bool = False,
        allow_preview: bool = True,
    ) -> None:
        if not demo_local and client is None:
            raise ValueError("MfmatClient is required when demo_local=False")
        self.demo_local = demo_local
        self.client = client
        self.strict_init = strict_init
        self.allow_preview = allow_preview
        self.phase = "new" if strict_init else "ready"
        self.limit = _RollingCallLimit()
        self.snapshot = (
            _load_local_snapshot(snapshot_path, use_synthetic_default=(snapshot_path is None))
            if demo_local
            else None
        )

    def handle(self, message: Any) -> dict[str, Any] | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return _rpc_error(None, -32600, "Invalid request")
        method = message.get("method")
        if not isinstance(method, str):
            if "method" not in message and ("result" in message or "error" in message):
                return None
            return _rpc_error(None, -32600, "Invalid request")

        raw_params = message.get("params", {})
        params = {} if raw_params is None else raw_params

        if "id" not in message:
            if method == "notifications/initialized" and isinstance(params, dict):
                if self.phase == "negotiated":
                    self.phase = "ready"
            return None

        request_id = message["id"]
        if type(request_id) not in (int, str):
            return _rpc_error(None, -32600, "Invalid request id")
        if not isinstance(params, dict):
            return _rpc_error(request_id, -32602, "Invalid parameters")

        if method == "initialize":
            if self.strict_init and self.phase != "new":
                return _rpc_error(request_id, -32600, "Already initialized")
            requested_version = params.get("protocolVersion")
            negotiated = requested_version if requested_version in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
            self.phase = "negotiated" if self.strict_init else "ready"
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": negotiated,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {
                        "name": "mfmat-local-preview" if self.demo_local else "mfmat-bridge",
                        "version": __version__,
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": request_id, "result": {}}

        if self.phase != "ready":
            return _rpc_error(request_id, -32002, "Initialization required")

        if method == "tools/list":
            if params.get("cursor") is not None:
                return _rpc_error(request_id, -32602, "Invalid cursor")
            return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": mcp_tool_definitions()}}

        if method != "tools/call":
            return _rpc_error(request_id, -32601, "Unknown method")

        name = params.get("name")
        raw_args = params.get("arguments", {})
        args = {} if raw_args is None else raw_args
        if not isinstance(name, str) or name not in TOOL_NAMES:
            return _rpc_error(request_id, -32602, "Unknown tool")
        if not isinstance(args, dict):
            return _rpc_error(request_id, -32602, "Invalid parameters")
        if not self.limit.admit():
            return _rpc_error(request_id, -32000, "Rate limit reached")

        try:
            data = self._dispatch_tool(name, args)
        except (MfmatUnavailableError, MfmatForbiddenError, PreviewModelAccessError) as exc:
            msg = exc.message if isinstance(exc, MfmatApiError) else str(exc)
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"content": [{"type": "text", "text": msg}], "isError": True},
            }
        except (ValidationError, MfmatValidationError, ValueError):
            hint = (
                "Expected an empty request."
                if name == "get_factor_matrix"
                else "Invalid audit input. Check the tool input schema."
            )
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"content": [{"type": "text", "text": hint}], "isError": True},
            }
        except MfmatApiError as exc:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {"content": [{"type": "text", "text": str(exc)}], "isError": True},
            }

        serialized = json.dumps(data, separators=(",", ":"), allow_nan=False)
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "content": [{"type": "text", "text": serialized}],
                "structuredContent": data,
                "isError": False,
            },
        }

    def _dispatch_single_local(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name == "get_factor_matrix":
            FactorMatrixRequest.model_validate(args)
            if self.snapshot is None:
                raise MfmatUnavailableError(503, "Matrix snapshot unavailable.")
            return self.snapshot.model_dump()
        if name == "query_fundamental_matrix":
            return query_fundamental_matrix_local(args, allow_preview=self.allow_preview).model_dump()
        if name == "query_multi_dynamics":
            return query_multi_dynamics_local(args, allow_preview=self.allow_preview).model_dump()
        if name == "explain_multi_dynamics":
            return explain_multi_dynamics_local(args, allow_preview=self.allow_preview).model_dump()
        if name == "audit_point_in_time":
            return evaluate_point_in_time_local(args).model_dump()
        if name == "audit_split_overlap":
            return evaluate_split_overlap_local(args).model_dump()
        if name == "audit_vintage_asof":
            return evaluate_vintage_asof_local(args).model_dump()
        raise ValueError(f"Unsupported tool: {name}")

    def _dispatch_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if self.demo_local:
            if name != "batch_execute":
                return self._dispatch_single_local(name, args)
            batch_req = BatchExecuteRequest.model_validate(args)
            items_out: list[BatchItemResult] = []
            succeeded = 0
            for item in batch_req.requests:
                try:
                    res = self._dispatch_single_local(item.tool, item.params)
                except PreviewModelAccessError as exc:
                    items_out.append(BatchItemResult(id=item.id, tool=item.tool, ok=False, status=403, error=str(exc)))
                except MfmatUnavailableError as exc:
                    items_out.append(BatchItemResult(id=item.id, tool=item.tool, ok=False, status=503, error=exc.message))
                except (ValidationError, ValueError):
                    items_out.append(BatchItemResult(id=item.id, tool=item.tool, ok=False, status=422, error="Invalid tool input"))
                else:
                    succeeded += 1
                    items_out.append(BatchItemResult(id=item.id, tool=item.tool, ok=True, status=200, result=res))
            return BatchExecuteResponse(
                total=len(items_out),
                succeeded=succeeded,
                failed=len(items_out) - succeeded,
                results=items_out,
            ).model_dump()

        assert self.client is not None
        if name == "get_factor_matrix":
            return self.client.get_factor_matrix(args).model_dump()
        if name == "query_fundamental_matrix":
            return self.client.query_fundamental_matrix(args).model_dump()
        if name == "query_multi_dynamics":
            return self.client.query_multi_dynamics(args).model_dump()
        if name == "explain_multi_dynamics":
            return self.client.explain_multi_dynamics(args).model_dump()
        if name == "audit_point_in_time":
            return self.client.audit_point_in_time(args).model_dump()
        if name == "audit_split_overlap":
            return self.client.audit_split_overlap(args).model_dump()
        if name == "audit_vintage_asof":
            return self.client.audit_vintage_asof(args).model_dump()
        if name == "batch_execute":
            return self.client.batch_execute(args).model_dump()
        raise ValueError(f"Unsupported tool: {name}")


class LocalDemoMcpServer:
    @staticmethod
    def handle_rpc(
        rpc: dict[str, Any],
        *,
        snapshot_path: str | Path | None = None,
        allow_preview: bool = True,
    ) -> dict[str, Any] | None:
        session = MfmatMcpSession(
            demo_local=True,
            snapshot_path=snapshot_path,
            strict_init=False,
            allow_preview=allow_preview,
        )
        return session.handle(rpc)


def _permits_large_mcp_call(message: Any) -> bool:
    if not isinstance(message, dict) or message.get("method") != "tools/call":
        return False
    params = message.get("params")
    return (
        isinstance(params, dict)
        and isinstance(params.get("name"), str)
        and permits_large_temporal_request(params["name"], params.get("arguments"))
    )


def serve_stdio(
    incoming: BinaryIO,
    outgoing: BinaryIO,
    *,
    session: MfmatMcpSession,
) -> None:
    while True:
        line = incoming.readline(MAX_TEMPORAL_STDIO_BYTES + 2)
        if not line:
            return
        record = line.removesuffix(b"\n").removesuffix(b"\r")
        if not record.strip():
            continue
        if len(record) > MAX_TEMPORAL_STDIO_BYTES:
            while line and not line.endswith(b"\n"):
                line = incoming.readline(MAX_TEMPORAL_STDIO_BYTES + 2)
            response: dict[str, Any] | None = _rpc_error(None, -32600, "Message too large")
        else:
            try:
                message = decode_strict_json(record)
            except (ValueError, UnicodeDecodeError, RecursionError):
                response = _rpc_error(None, -32700, "Invalid JSON")
            else:
                if len(record) > MAX_STDIO_BYTES and not _permits_large_mcp_call(message):
                    response = _rpc_error(None, -32600, "Message too large")
                else:
                    try:
                        response = session.handle(message)
                    except Exception:
                        req_id = message.get("id") if isinstance(message, dict) else None
                        response = _rpc_error(req_id if type(req_id) in (int, str) else None, -32603, "Internal error")
        if response is not None:
            outgoing.write(json.dumps(response, separators=(",", ":"), allow_nan=False).encode("utf-8") + b"\n")
            outgoing.flush()
