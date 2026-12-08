"""Synchronous and asynchronous HTTP clients for the MFMAT v1 REST API."""
from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

from .schemas import (
    MAX_BATCH_ITEMS,
    MAX_TEMPORAL_ROWS,
    BatchExecuteRequest,
    BatchExecuteResponse,
    CallReceipt,
    DynamicsExplanationRequest,
    DynamicsExplanationResponse,
    FactorMatrixRequest,
    FactorMatrixSnapshot,
    FundamentalMatrixQueryRequest,
    FundamentalMatrixQueryResponse,
    HealthStatusResponse,
    MultiDynamicsQueryRequest,
    MultiDynamicsQueryResponse,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    ReadyStatusResponse,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
    TenantUsageSnapshot,
    VintageAsOfAuditReport,
    VintageAsOfAuditRequest,
)
from .synthetic import decode_strict_json

MAX_REQUEST_BYTES = 128 * 1024
MAX_TEMPORAL_REQUEST_BYTES = 4 * 1024 * 1024
TEMPORAL_AUDIT_TOOLS = ("audit_point_in_time", "audit_vintage_asof")
DEFAULT_BASE_URL = "http://127.0.0.1:8765"
_IDEMPOTENCY_KEY_RE = re.compile(r"^[A-Za-z0-9._:/-]{1,128}$")

ROUTES = {
    "get_factor_matrix": "/v1/factors/matrix",
    "query_fundamental_matrix": "/v1/factors/query",
    "query_multi_dynamics": "/v1/dynamics/query",
    "explain_multi_dynamics": "/v1/dynamics/explain",
    "audit_point_in_time": "/v1/quality/point-in-time",
    "audit_split_overlap": "/v1/quality/split-overlap",
    "audit_vintage_asof": "/v1/quality/vintage-asof",
    "batch_execute": "/v1/batch",
    "get_tenant_usage": "/v1/tenant/usage",
    "healthz": "/healthz",
    "readyz": "/readyz",
}


class MfmatApiError(RuntimeError):
    """Base error raised on non-2xx MFMAT HTTP responses."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code
        self.message = message


class MfmatAuthError(MfmatApiError):
    """Raised on HTTP 401/403 when Bearer credentials are missing, invalid, or lack scope."""


class MfmatForbiddenError(MfmatAuthError):
    """Raised on HTTP 403 when a token lacks matrix or upcoming preview-model access."""


class MfmatConflictError(MfmatApiError):
    """Raised on HTTP 409 when an `Idempotency-Key` is reused with a different request payload."""


class MfmatValidationError(MfmatApiError):
    """Raised on HTTP 400, 413, 415, or 422 malformed or out-of-contract payloads."""


class MfmatRateLimitError(MfmatApiError):
    """Raised on HTTP 429 when RPM, priority queue capacity, or period quota is reached."""

    def __init__(self, message: str, *, retry_after_s: int | None = None) -> None:
        super().__init__(429, message)
        self.retry_after_s = retry_after_s


class MfmatUnavailableError(MfmatApiError):
    """Raised on HTTP 503 when auth is unconfigured or the matrix snapshot is unavailable."""


def _resolve_base_url(base_url: str | None) -> str:
    raw = base_url or os.getenv("MFMAT_API_BASE") or DEFAULT_BASE_URL
    return raw.rstrip("/")


def _resolve_token(api_key: str | None) -> str:
    if api_key is not None:
        return api_key
    return os.getenv("MFMAT_API_TOKEN") or os.getenv("MFMAT_QUALITY_TOKEN") or ""


def permits_large_temporal_request(name_or_path: str, payload: Any) -> bool:
    """Permit up to 4 MiB only for direct 10,000-row temporal audits or temporal-only batches (<= 10,000 combined rows)."""
    if name_or_path in (*TEMPORAL_AUDIT_TOOLS, "/v1/quality/point-in-time", "/v1/quality/vintage-asof"):
        return True
    if name_or_path not in ("batch_execute", "/v1/batch") or not isinstance(payload, dict):
        return False
    items = payload.get("requests")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_BATCH_ITEMS:
        return False
    total_rows = 0
    for item in items:
        if not isinstance(item, dict) or item.get("tool") not in TEMPORAL_AUDIT_TOOLS:
            return False
        params = item.get("params")
        rows = params.get("rows") if isinstance(params, dict) else None
        if not isinstance(rows, list):
            return False
        total_rows += len(rows)
    return total_rows <= MAX_TEMPORAL_ROWS


def _encode_body(payload: dict[str, Any], *, path: str = "") -> bytes:
    raw = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
    max_bytes = MAX_TEMPORAL_REQUEST_BYTES if permits_large_temporal_request(path, payload) else MAX_REQUEST_BYTES
    if len(raw) > max_bytes:
        limit_label = "4 MiB" if max_bytes == MAX_TEMPORAL_REQUEST_BYTES else "128 KiB"
        raise MfmatValidationError(413, f"Request payload exceeds {limit_label} limit")
    return raw


def _build_headers(token: str, idempotency_key: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idempotency_key is not None:
        if not isinstance(idempotency_key, str) or _IDEMPOTENCY_KEY_RE.fullmatch(idempotency_key) is None:
            raise MfmatValidationError(400, "Invalid Idempotency-Key format")
        headers["Idempotency-Key"] = idempotency_key
    return headers


def _extract_receipt(resp: httpx.Response) -> CallReceipt:
    quota_raw = resp.headers.get("X-Quota-Remaining")
    quota_val = int(quota_raw) if (quota_raw and quota_raw.isdigit()) else None
    gen_raw = resp.headers.get("X-Catalog-Generation")
    gen_val = int(gen_raw) if (gen_raw and gen_raw.isdigit() and int(gen_raw) >= 1) else None
    req_sha = resp.headers.get("X-Request-SHA256")
    lane_raw = resp.headers.get("X-Priority-Lane")
    lane = lane_raw if lane_raw in ("standard", "priority") else None
    return CallReceipt(
        request_sha256=req_sha if (req_sha and len(req_sha) == 64) else None,
        engine_version=resp.headers.get("X-Engine-Version"),
        idempotent_replay=(resp.headers.get("X-Idempotent-Replay", "").lower() == "true"),
        quota_remaining=quota_val,
        catalog_generation=gen_val,
        data_retention=resp.headers.get("X-Data-Retention"),
        tenant_tier=resp.headers.get("X-Tenant-Tier"),
        priority_lane=lane,
        preview_access=(resp.headers.get("X-Preview-Access", "").lower() == "enabled"),
        ai_disclaimer=resp.headers.get("X-AI-Disclaimer"),
    )


def _parse_response(resp: httpx.Response) -> tuple[dict[str, Any], CallReceipt]:
    try:
        parsed = decode_strict_json(resp.content) if resp.content else {}
    except Exception:
        parsed = {"error": resp.text or "Invalid JSON response"}

    if 200 <= resp.status_code < 300:
        if not isinstance(parsed, dict):
            raise MfmatApiError(resp.status_code, "Expected JSON object response")
        return parsed, _extract_receipt(resp)

    msg = str(parsed.get("error") if isinstance(parsed, dict) else parsed)
    if resp.status_code == 401:
        raise MfmatAuthError(401, msg)
    if resp.status_code == 403:
        raise MfmatForbiddenError(403, msg)
    if resp.status_code == 409:
        raise MfmatConflictError(409, msg)
    if resp.status_code in (400, 413, 415, 422):
        raise MfmatValidationError(resp.status_code, msg)
    if resp.status_code == 429:
        retry_hdr = resp.headers.get("Retry-After")
        retry_s = int(retry_hdr) if (retry_hdr and retry_hdr.isdigit()) else None
        raise MfmatRateLimitError(msg, retry_after_s=retry_s)
    if resp.status_code == 503:
        raise MfmatUnavailableError(503, msg)
    raise MfmatApiError(resp.status_code, msg)



def _serialize_explain_request(req: DynamicsExplanationRequest) -> dict[str, Any]:
    payload = {k: v for k, v in req.model_dump().items() if v is not None}
    panel = payload.get("customer_panel")
    if isinstance(panel, dict) and isinstance(panel.get("series"), list):
        panel["series"] = [
            {sk: sv for sk, sv in spec.items() if sv is not None}
            for spec in panel["series"]
        ]
    return payload


class MfmatClient:
    """Synchronous MFMAT HTTP client supporting multi-scale dynamics, matrices, batch calls, and receipts."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout_s: float = 15.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = _resolve_base_url(base_url)
        self.api_key = _resolve_token(api_key)
        self.last_receipt: CallReceipt | None = None
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout_s, transport=transport)

    def __enter__(self) -> MfmatClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _post(self, path: str, payload: dict[str, Any], *, idempotency_key: str | None = None) -> dict[str, Any]:
        body = _encode_body(payload, path=path)
        headers = _build_headers(self.api_key, idempotency_key=idempotency_key)
        resp = self._client.post(path, content=body, headers=headers)
        parsed, receipt = _parse_response(resp)
        self.last_receipt = receipt
        return parsed

    def _get(self, path: str, *, require_auth: bool = False) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if require_auth and self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        resp = self._client.get(path, headers=headers)
        parsed, receipt = _parse_response(resp)
        self.last_receipt = receipt
        return parsed

    def get_factor_matrix(
        self,
        request: FactorMatrixRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> FactorMatrixSnapshot:
        req = (
            FactorMatrixRequest()
            if request is None
            else (request if isinstance(request, FactorMatrixRequest) else FactorMatrixRequest.model_validate(request))
        )
        return FactorMatrixSnapshot.model_validate(
            self._post(ROUTES["get_factor_matrix"], req.model_dump(), idempotency_key=idempotency_key)
        )

    def query_fundamental_matrix(
        self,
        request: FundamentalMatrixQueryRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> FundamentalMatrixQueryResponse:
        req = (
            FundamentalMatrixQueryRequest()
            if request is None
            else (
                request
                if isinstance(request, FundamentalMatrixQueryRequest)
                else FundamentalMatrixQueryRequest.model_validate(request)
            )
        )
        return FundamentalMatrixQueryResponse.model_validate(
            self._post(
                ROUTES["query_fundamental_matrix"],
                req.model_dump(exclude_none=True),
                idempotency_key=idempotency_key,
            )
        )

    def query_multi_dynamics(
        self,
        request: MultiDynamicsQueryRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> MultiDynamicsQueryResponse:
        req = (
            MultiDynamicsQueryRequest()
            if request is None
            else (
                request
                if isinstance(request, MultiDynamicsQueryRequest)
                else MultiDynamicsQueryRequest.model_validate(request)
            )
        )
        payload = req.model_dump(exclude_none=True)
        if "max_views" in payload and (request is None or (isinstance(request, dict) and "max_views" not in request)):
            payload.pop("max_views", None)
        return MultiDynamicsQueryResponse.model_validate(
            self._post(ROUTES["query_multi_dynamics"], payload, idempotency_key=idempotency_key)
        )

    def explain_multi_dynamics(
        self,
        request: DynamicsExplanationRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> DynamicsExplanationResponse:
        req = (
            DynamicsExplanationRequest()
            if request is None
            else (
                request
                if isinstance(request, DynamicsExplanationRequest)
                else DynamicsExplanationRequest.model_validate(request)
            )
        )
        return DynamicsExplanationResponse.model_validate(
            self._post(
                ROUTES["explain_multi_dynamics"],
                _serialize_explain_request(req),
                idempotency_key=idempotency_key,
            )
        )

    def audit_point_in_time(
        self,
        request: PointInTimeAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> PointInTimeAuditReport:
        req = request if isinstance(request, PointInTimeAuditRequest) else PointInTimeAuditRequest.model_validate(request)
        return PointInTimeAuditReport.model_validate(
            self._post(ROUTES["audit_point_in_time"], req.model_dump(), idempotency_key=idempotency_key)
        )

    def audit_split_overlap(
        self,
        request: SplitOverlapAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> SplitOverlapAuditReport:
        req = (
            request
            if isinstance(request, SplitOverlapAuditRequest)
            else SplitOverlapAuditRequest.model_validate(request)
        )
        return SplitOverlapAuditReport.model_validate(
            self._post(ROUTES["audit_split_overlap"], req.model_dump(), idempotency_key=idempotency_key)
        )

    def audit_vintage_asof(
        self,
        request: VintageAsOfAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> VintageAsOfAuditReport:
        req = (
            request
            if isinstance(request, VintageAsOfAuditRequest)
            else VintageAsOfAuditRequest.model_validate(request)
        )
        return VintageAsOfAuditReport.model_validate(
            self._post(ROUTES["audit_vintage_asof"], req.model_dump(), idempotency_key=idempotency_key)
        )

    def batch_execute(
        self,
        request: BatchExecuteRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> BatchExecuteResponse:
        req = request if isinstance(request, BatchExecuteRequest) else BatchExecuteRequest.model_validate(request)
        return BatchExecuteResponse.model_validate(
            self._post(ROUTES["batch_execute"], req.model_dump(), idempotency_key=idempotency_key)
        )

    def get_tenant_usage(self) -> TenantUsageSnapshot:
        return TenantUsageSnapshot.model_validate(self._get(ROUTES["get_tenant_usage"], require_auth=True))

    def healthz(self) -> HealthStatusResponse:
        return HealthStatusResponse.model_validate(self._get(ROUTES["healthz"], require_auth=False))

    def readyz(self) -> ReadyStatusResponse:
        headers = {"Accept": "application/json"}
        resp = self._client.get(ROUTES["readyz"], headers=headers)
        if resp.status_code == 503 and resp.content:
            try:
                raw = decode_strict_json(resp.content)
            except Exception:
                raw = None
            if isinstance(raw, dict) and raw.get("status") == "not_ready":
                self.last_receipt = _extract_receipt(resp)
                return ReadyStatusResponse.model_validate(raw)
        parsed, receipt = _parse_response(resp)
        self.last_receipt = receipt
        return ReadyStatusResponse.model_validate(parsed)


class AsyncMfmatClient:
    """Asynchronous MFMAT HTTP client with 100% method parity to `MfmatClient`."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout_s: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = _resolve_base_url(base_url)
        self.api_key = _resolve_token(api_key)
        self.last_receipt: CallReceipt | None = None
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout_s, transport=transport)

    async def __aenter__(self) -> AsyncMfmatClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def _post(self, path: str, payload: dict[str, Any], *, idempotency_key: str | None = None) -> dict[str, Any]:
        body = _encode_body(payload, path=path)
        headers = _build_headers(self.api_key, idempotency_key=idempotency_key)
        resp = await self._client.post(path, content=body, headers=headers)
        parsed, receipt = _parse_response(resp)
        self.last_receipt = receipt
        return parsed

    async def _get(self, path: str, *, require_auth: bool = False) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if require_auth and self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        resp = await self._client.get(path, headers=headers)
        parsed, receipt = _parse_response(resp)
        self.last_receipt = receipt
        return parsed

    async def get_factor_matrix(
        self,
        request: FactorMatrixRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> FactorMatrixSnapshot:
        req = (
            FactorMatrixRequest()
            if request is None
            else (request if isinstance(request, FactorMatrixRequest) else FactorMatrixRequest.model_validate(request))
        )
        return FactorMatrixSnapshot.model_validate(
            await self._post(ROUTES["get_factor_matrix"], req.model_dump(), idempotency_key=idempotency_key)
        )

    async def query_fundamental_matrix(
        self,
        request: FundamentalMatrixQueryRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> FundamentalMatrixQueryResponse:
        req = (
            FundamentalMatrixQueryRequest()
            if request is None
            else (
                request
                if isinstance(request, FundamentalMatrixQueryRequest)
                else FundamentalMatrixQueryRequest.model_validate(request)
            )
        )
        return FundamentalMatrixQueryResponse.model_validate(
            await self._post(
                ROUTES["query_fundamental_matrix"],
                req.model_dump(exclude_none=True),
                idempotency_key=idempotency_key,
            )
        )

    async def query_multi_dynamics(
        self,
        request: MultiDynamicsQueryRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> MultiDynamicsQueryResponse:
        req = (
            MultiDynamicsQueryRequest()
            if request is None
            else (
                request
                if isinstance(request, MultiDynamicsQueryRequest)
                else MultiDynamicsQueryRequest.model_validate(request)
            )
        )
        payload = req.model_dump(exclude_none=True)
        if "max_views" in payload and (request is None or (isinstance(request, dict) and "max_views" not in request)):
            payload.pop("max_views", None)
        return MultiDynamicsQueryResponse.model_validate(
            await self._post(ROUTES["query_multi_dynamics"], payload, idempotency_key=idempotency_key)
        )

    async def explain_multi_dynamics(
        self,
        request: DynamicsExplanationRequest | dict[str, Any] | None = None,
        *,
        idempotency_key: str | None = None,
    ) -> DynamicsExplanationResponse:
        req = (
            DynamicsExplanationRequest()
            if request is None
            else (
                request
                if isinstance(request, DynamicsExplanationRequest)
                else DynamicsExplanationRequest.model_validate(request)
            )
        )
        return DynamicsExplanationResponse.model_validate(
            await self._post(
                ROUTES["explain_multi_dynamics"],
                _serialize_explain_request(req),
                idempotency_key=idempotency_key,
            )
        )

    async def audit_point_in_time(
        self,
        request: PointInTimeAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> PointInTimeAuditReport:
        req = request if isinstance(request, PointInTimeAuditRequest) else PointInTimeAuditRequest.model_validate(request)
        return PointInTimeAuditReport.model_validate(
            await self._post(ROUTES["audit_point_in_time"], req.model_dump(), idempotency_key=idempotency_key)
        )

    async def audit_split_overlap(
        self,
        request: SplitOverlapAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> SplitOverlapAuditReport:
        req = (
            request
            if isinstance(request, SplitOverlapAuditRequest)
            else SplitOverlapAuditRequest.model_validate(request)
        )
        return SplitOverlapAuditReport.model_validate(
            await self._post(ROUTES["audit_split_overlap"], req.model_dump(), idempotency_key=idempotency_key)
        )

    async def audit_vintage_asof(
        self,
        request: VintageAsOfAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> VintageAsOfAuditReport:
        req = (
            request
            if isinstance(request, VintageAsOfAuditRequest)
            else VintageAsOfAuditRequest.model_validate(request)
        )
        return VintageAsOfAuditReport.model_validate(
            await self._post(ROUTES["audit_vintage_asof"], req.model_dump(), idempotency_key=idempotency_key)
        )

    async def batch_execute(
        self,
        request: BatchExecuteRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> BatchExecuteResponse:
        req = request if isinstance(request, BatchExecuteRequest) else BatchExecuteRequest.model_validate(request)
        return BatchExecuteResponse.model_validate(
            await self._post(ROUTES["batch_execute"], req.model_dump(), idempotency_key=idempotency_key)
        )

    async def get_tenant_usage(self) -> TenantUsageSnapshot:
        return TenantUsageSnapshot.model_validate(await self._get(ROUTES["get_tenant_usage"], require_auth=True))

    async def healthz(self) -> HealthStatusResponse:
        return HealthStatusResponse.model_validate(await self._get(ROUTES["healthz"], require_auth=False))

    async def readyz(self) -> ReadyStatusResponse:
        headers = {"Accept": "application/json"}
        resp = await self._client.get(ROUTES["readyz"], headers=headers)
        if resp.status_code == 503 and resp.content:
            try:
                raw = decode_strict_json(resp.content)
            except Exception:
                raw = None
            if isinstance(raw, dict) and raw.get("status") == "not_ready":
                self.last_receipt = _extract_receipt(resp)
                return ReadyStatusResponse.model_validate(raw)
        parsed, receipt = _parse_response(resp)
        self.last_receipt = receipt
        return ReadyStatusResponse.model_validate(parsed)
