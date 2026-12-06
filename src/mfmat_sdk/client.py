"""Synchronous and asynchronous HTTP clients for the MFMAT v1 REST API."""
from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .schemas import (
    FactorMatrixRequest,
    FactorMatrixSnapshot,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
)
from .synthetic import decode_strict_json

MAX_REQUEST_BYTES = 128 * 1024
DEFAULT_BASE_URL = "http://127.0.0.1:8765"

ROUTES = {
    "get_factor_matrix": "/v1/factors/matrix",
    "audit_point_in_time": "/v1/quality/point-in-time",
    "audit_split_overlap": "/v1/quality/split-overlap",
}


class MfmatApiError(RuntimeError):
    """Base error raised on non-2xx MFMAT HTTP responses."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code
        self.message = message


class MfmatAuthError(MfmatApiError):
    """Raised on HTTP 401 when Bearer token authentication is missing or invalid."""


class MfmatValidationError(MfmatApiError):
    """Raised on HTTP 400, 413, 415, or 422 malformed or out-of-contract payloads."""


class MfmatRateLimitError(MfmatApiError):
    """Raised on HTTP 429 when the rolling call limit is reached."""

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


def _encode_body(payload: dict[str, Any]) -> bytes:
    raw = json.dumps(payload, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(raw) > MAX_REQUEST_BYTES:
        raise MfmatValidationError(413, "Request payload exceeds 128 KiB limit")
    return raw


def _build_headers(token: str) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _parse_response(resp: httpx.Response) -> dict[str, Any]:
    try:
        parsed = decode_strict_json(resp.content) if resp.content else {}
    except Exception:
        parsed = {"error": resp.text or "Invalid JSON response"}

    if 200 <= resp.status_code < 300:
        if not isinstance(parsed, dict):
            raise MfmatApiError(resp.status_code, "Expected JSON object response")
        return parsed

    msg = str(parsed.get("error") if isinstance(parsed, dict) else parsed)
    if resp.status_code == 401:
        raise MfmatAuthError(401, msg)
    if resp.status_code in (400, 413, 415, 422):
        raise MfmatValidationError(resp.status_code, msg)
    if resp.status_code == 429:
        retry_hdr = resp.headers.get("Retry-After")
        retry_s = int(retry_hdr) if (retry_hdr and retry_hdr.isdigit()) else None
        raise MfmatRateLimitError(msg, retry_after_s=retry_s)
    if resp.status_code == 503:
        raise MfmatUnavailableError(503, msg)
    raise MfmatApiError(resp.status_code, msg)


class MfmatClient:
    """Synchronous MFMAT HTTP client supporting Bearer authentication."""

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
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout_s, transport=transport)

    def __enter__(self) -> MfmatClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = _encode_body(payload)
        resp = self._client.post(path, content=body, headers=_build_headers(self.api_key))
        return _parse_response(resp)

    def get_factor_matrix(
        self,
        request: FactorMatrixRequest | dict[str, Any] | None = None,
    ) -> FactorMatrixSnapshot:
        req = (
            FactorMatrixRequest()
            if request is None
            else (request if isinstance(request, FactorMatrixRequest) else FactorMatrixRequest.model_validate(request))
        )
        return FactorMatrixSnapshot.model_validate(self._post(ROUTES["get_factor_matrix"], req.model_dump()))

    def audit_point_in_time(
        self,
        request: PointInTimeAuditRequest | dict[str, Any],
    ) -> PointInTimeAuditReport:
        req = request if isinstance(request, PointInTimeAuditRequest) else PointInTimeAuditRequest.model_validate(request)
        return PointInTimeAuditReport.model_validate(self._post(ROUTES["audit_point_in_time"], req.model_dump()))

    def audit_split_overlap(
        self,
        request: SplitOverlapAuditRequest | dict[str, Any],
    ) -> SplitOverlapAuditReport:
        req = (
            request
            if isinstance(request, SplitOverlapAuditRequest)
            else SplitOverlapAuditRequest.model_validate(request)
        )
        return SplitOverlapAuditReport.model_validate(self._post(ROUTES["audit_split_overlap"], req.model_dump()))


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
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout_s, transport=transport)

    async def __aenter__(self) -> AsyncMfmatClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = _encode_body(payload)
        resp = await self._client.post(path, content=body, headers=_build_headers(self.api_key))
        return _parse_response(resp)

    async def get_factor_matrix(
        self,
        request: FactorMatrixRequest | dict[str, Any] | None = None,
    ) -> FactorMatrixSnapshot:
        req = (
            FactorMatrixRequest()
            if request is None
            else (request if isinstance(request, FactorMatrixRequest) else FactorMatrixRequest.model_validate(request))
        )
        return FactorMatrixSnapshot.model_validate(await self._post(ROUTES["get_factor_matrix"], req.model_dump()))

    async def audit_point_in_time(
        self,
        request: PointInTimeAuditRequest | dict[str, Any],
    ) -> PointInTimeAuditReport:
        req = request if isinstance(request, PointInTimeAuditRequest) else PointInTimeAuditRequest.model_validate(request)
        return PointInTimeAuditReport.model_validate(await self._post(ROUTES["audit_point_in_time"], req.model_dump()))

    async def audit_split_overlap(
        self,
        request: SplitOverlapAuditRequest | dict[str, Any],
    ) -> SplitOverlapAuditReport:
        req = (
            request
            if isinstance(request, SplitOverlapAuditRequest)
            else SplitOverlapAuditRequest.model_validate(request)
        )
        return SplitOverlapAuditReport.model_validate(await self._post(ROUTES["audit_split_overlap"], req.model_dump()))
