"""HTTP sync & async clients for DistillMCP with autonomous x402 payment retry hooks."""
from __future__ import annotations

import inspect
import os
from typing import Any, Awaitable, Callable

import httpx

from .schemas import (
    AgentConsensusAuditReport,
    AgentConsensusAuditRequest,
    AgentPaymentChallenge,
    CompliantSeriesTransportRequest,
    CompliantSeriesTransportResponse,
    CrossSectionalHygieneReport,
    CrossSectionalHygieneRequest,
    ExecutionFrictionReport,
    ExecutionFrictionRequest,
    MultiFundamentalDynamicsReport,
    MultiFundamentalDynamicsRequest,
    MultimodalDistillReport,
    MultimodalDistillRequest,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    PricingCatalogResponse,
    PurgedSplitReport,
    PurgedSplitRequest,
    SpendCapUpdateRequest,
    StreamBurstCompressReport,
    StreamBurstCompressRequest,
    UsageReport,
    ValidationCertificateRequest,
    ValidationCertificateResponse,
)

PaymentCallback = Callable[[AgentPaymentChallenge], str]
AsyncPaymentCallback = Callable[[AgentPaymentChallenge], str | Awaitable[str]]


class DistillApiError(RuntimeError):
    def __init__(self, status_code: int, code: str, detail: Any) -> None:
        super().__init__(f"HTTP {status_code} ({code}): {detail}")
        self.status_code = status_code
        self.code = code
        self.detail = detail


class ApiComplianceError(DistillApiError):
    """Raised when HTTP 403 CompliancePolicyGate rejects restricted data or missing attestation."""


class PaymentChallengeError(DistillApiError):
    """Raised on HTTP 402 when no autonomous on_payment_required callback settles the challenge."""

    def __init__(self, challenge: AgentPaymentChallenge) -> None:
        super().__init__(402, challenge.code, challenge.model_dump())
        self.challenge = challenge


def _raise_for_error(resp: httpx.Response) -> None:
    if resp.status_code < 400:
        return
    try:
        data = resp.json()
    except Exception:
        data = {"error": "HTTP_ERROR", "detail": resp.text}
    if resp.status_code == 402:
        challenge = AgentPaymentChallenge.model_validate(data)
        raise PaymentChallengeError(challenge)
    if resp.status_code == 403:
        raise ApiComplianceError(403, str(data.get("error", "COMPLIANCE_BLOCKED")), data.get("detail", data))
    raise DistillApiError(resp.status_code, str(data.get("error", "API_ERROR")), data.get("detail", data))


class DistillMcpClient:
    """Synchronous DistillMCP client supporting API keys and x402 autonomous wallet settlement."""

    def __init__(
        self,
        *,
        base_url: str = "https://api.distillmcp.dev",
        api_key: str | None = None,
        on_payment_required: PaymentCallback | None = None,
        timeout_s: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("DISTILL_API_KEY", "dmcp_sandbox_demo")
        self.on_payment_required = on_payment_required
        self._client = httpx.Client(base_url=self.base_url, timeout=timeout_s, transport=transport)

    def __enter__(self) -> DistillMcpClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def _headers(self, receipt: str | None = None, idempotency_key: str | None = None) -> dict[str, str]:
        hdrs = {"Accept": "application/json", "X-API-Key": self.api_key}
        if receipt:
            hdrs["X-Agent-Payment-Receipt"] = receipt
        if idempotency_key:
            hdrs["Idempotency-Key"] = idempotency_key
        return hdrs

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        resp = self._client.request(method, path, headers=self._headers(idempotency_key=idempotency_key), json=json_body)
        if resp.status_code == 402 and self.on_payment_required is not None:
            challenge = AgentPaymentChallenge.model_validate(resp.json())
            receipt = self.on_payment_required(challenge)
            resp = self._client.request(
                method,
                path,
                headers=self._headers(receipt=receipt, idempotency_key=idempotency_key),
                json=json_body,
            )
        _raise_for_error(resp)
        return resp.json()

    def pricing(self) -> PricingCatalogResponse:
        return PricingCatalogResponse.model_validate(self._request("GET", "/v1/billing/pricing"))

    def usage(self) -> UsageReport:
        return UsageReport.model_validate(self._request("GET", "/v1/billing/usage"))

    def set_spend_cap(self, daily_spend_cap_usd_micros: int | None) -> UsageReport:
        req = SpendCapUpdateRequest(daily_spend_cap_usd_micros=daily_spend_cap_usd_micros)
        return UsageReport.model_validate(self._request("POST", "/v1/billing/spend-cap", json_body=req.model_dump()))

    def audit_point_in_time(
        self,
        request: PointInTimeAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> PointInTimeAuditReport:
        req = request if isinstance(request, PointInTimeAuditRequest) else PointInTimeAuditRequest.model_validate(request)
        return PointInTimeAuditReport.model_validate(
            self._request("POST", "/v1/analysis/point-in-time", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def build_purged_splits(
        self,
        request: PurgedSplitRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> PurgedSplitReport:
        req = request if isinstance(request, PurgedSplitRequest) else PurgedSplitRequest.model_validate(request)
        return PurgedSplitReport.model_validate(
            self._request("POST", "/v1/analysis/purged-splits", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def issue_validation_certificate(
        self,
        request: ValidationCertificateRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> ValidationCertificateResponse:
        req = (
            request
            if isinstance(request, ValidationCertificateRequest)
            else ValidationCertificateRequest.model_validate(request)
        )
        return ValidationCertificateResponse.model_validate(
            self._request(
                "POST",
                "/v1/analysis/validation-certificate",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    def distill_multimodal_stream(
        self,
        request: MultimodalDistillRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> MultimodalDistillReport:
        req = (
            request
            if isinstance(request, MultimodalDistillRequest)
            else MultimodalDistillRequest.model_validate(request)
        )
        return MultimodalDistillReport.model_validate(
            self._request("POST", "/v1/analysis/multimodal-distill", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def analyze_execution_friction(
        self,
        request: ExecutionFrictionRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> ExecutionFrictionReport:
        req = (
            request
            if isinstance(request, ExecutionFrictionRequest)
            else ExecutionFrictionRequest.model_validate(request)
        )
        return ExecutionFrictionReport.model_validate(
            self._request("POST", "/v1/analysis/execution-friction", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def transport_compliant_series(
        self,
        request: CompliantSeriesTransportRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> CompliantSeriesTransportResponse:
        req = (
            request
            if isinstance(request, CompliantSeriesTransportRequest)
            else CompliantSeriesTransportRequest.model_validate(request)
        )
        return CompliantSeriesTransportResponse.model_validate(
            self._request("POST", "/v1/transport/compliant-series", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def audit_agent_consensus(
        self,
        request: AgentConsensusAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> AgentConsensusAuditReport:
        req = (
            request
            if isinstance(request, AgentConsensusAuditRequest)
            else AgentConsensusAuditRequest.model_validate(request)
        )
        return AgentConsensusAuditReport.model_validate(
            self._request("POST", "/v1/analysis/agent-consensus", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def compress_stream_burst(
        self,
        request: StreamBurstCompressRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> StreamBurstCompressReport:
        req = (
            request
            if isinstance(request, StreamBurstCompressRequest)
            else StreamBurstCompressRequest.model_validate(request)
        )
        return StreamBurstCompressReport.model_validate(
            self._request("POST", "/v1/analysis/stream-shaper", json_body=req.model_dump(), idempotency_key=idempotency_key)
        )

    def audit_cross_sectional_panel(
        self,
        request: CrossSectionalHygieneRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> CrossSectionalHygieneReport:
        req = (
            request
            if isinstance(request, CrossSectionalHygieneRequest)
            else CrossSectionalHygieneRequest.model_validate(request)
        )
        return CrossSectionalHygieneReport.model_validate(
            self._request(
                "POST",
                "/v1/analysis/cross-sectional-hygiene",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    def analyze_multifundamental_dynamics(
        self,
        request: MultiFundamentalDynamicsRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> MultiFundamentalDynamicsReport:
        req = (
            request
            if isinstance(request, MultiFundamentalDynamicsRequest)
            else MultiFundamentalDynamicsRequest.model_validate(request)
        )
        return MultiFundamentalDynamicsReport.model_validate(
            self._request(
                "POST",
                "/v1/analysis/multifundamental-dynamics",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    def benchmark_proof(self) -> dict[str, Any]:
        return self._request("GET", "/v1/public/benchmark-proof")

    def mcp_call(self, rpc_payload: dict[str, Any], *, idempotency_key: str | None = None) -> dict[str, Any]:
        return self._request("POST", "/mcp", json_body=rpc_payload, idempotency_key=idempotency_key)


class AsyncDistillMcpClient:
    """Asynchronous DistillMCP client supporting autonomous async x402 payment hooks."""

    def __init__(
        self,
        *,
        base_url: str = "https://api.distillmcp.dev",
        api_key: str | None = None,
        on_payment_required: AsyncPaymentCallback | None = None,
        timeout_s: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key if api_key is not None else os.getenv("DISTILL_API_KEY", "dmcp_sandbox_demo")
        self.on_payment_required = on_payment_required
        self._client = httpx.AsyncClient(base_url=self.base_url, timeout=timeout_s, transport=transport)

    async def __aenter__(self) -> AsyncDistillMcpClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    def _headers(self, receipt: str | None = None, idempotency_key: str | None = None) -> dict[str, str]:
        hdrs = {"Accept": "application/json", "X-API-Key": self.api_key}
        if receipt:
            hdrs["X-Agent-Payment-Receipt"] = receipt
        if idempotency_key:
            hdrs["Idempotency-Key"] = idempotency_key
        return hdrs

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        resp = await self._client.request(method, path, headers=self._headers(idempotency_key=idempotency_key), json=json_body)
        if resp.status_code == 402 and self.on_payment_required is not None:
            challenge = AgentPaymentChallenge.model_validate(resp.json())
            res = self.on_payment_required(challenge)
            receipt = await res if inspect.isawaitable(res) else res
            resp = await self._client.request(
                method,
                path,
                headers=self._headers(receipt=receipt, idempotency_key=idempotency_key),
                json=json_body,
            )
        _raise_for_error(resp)
        return resp.json()

    async def set_spend_cap(self, daily_spend_cap_usd_micros: int | None) -> UsageReport:
        req = SpendCapUpdateRequest(daily_spend_cap_usd_micros=daily_spend_cap_usd_micros)
        return UsageReport.model_validate(
            await self._request("POST", "/v1/billing/spend-cap", json_body=req.model_dump())
        )

    async def distill_multimodal_stream(
        self,
        request: MultimodalDistillRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> MultimodalDistillReport:
        req = (
            request
            if isinstance(request, MultimodalDistillRequest)
            else MultimodalDistillRequest.model_validate(request)
        )
        return MultimodalDistillReport.model_validate(
            await self._request(
                "POST",
                "/v1/analysis/multimodal-distill",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    async def audit_agent_consensus(
        self,
        request: AgentConsensusAuditRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> AgentConsensusAuditReport:
        req = (
            request
            if isinstance(request, AgentConsensusAuditRequest)
            else AgentConsensusAuditRequest.model_validate(request)
        )
        return AgentConsensusAuditReport.model_validate(
            await self._request(
                "POST",
                "/v1/analysis/agent-consensus",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    async def compress_stream_burst(
        self,
        request: StreamBurstCompressRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> StreamBurstCompressReport:
        req = (
            request
            if isinstance(request, StreamBurstCompressRequest)
            else StreamBurstCompressRequest.model_validate(request)
        )
        return StreamBurstCompressReport.model_validate(
            await self._request(
                "POST",
                "/v1/analysis/stream-shaper",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    async def audit_cross_sectional_panel(
        self,
        request: CrossSectionalHygieneRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> CrossSectionalHygieneReport:
        req = (
            request
            if isinstance(request, CrossSectionalHygieneRequest)
            else CrossSectionalHygieneRequest.model_validate(request)
        )
        return CrossSectionalHygieneReport.model_validate(
            await self._request(
                "POST",
                "/v1/analysis/cross-sectional-hygiene",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    async def analyze_multifundamental_dynamics(
        self,
        request: MultiFundamentalDynamicsRequest | dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> MultiFundamentalDynamicsReport:
        req = (
            request
            if isinstance(request, MultiFundamentalDynamicsRequest)
            else MultiFundamentalDynamicsRequest.model_validate(request)
        )
        return MultiFundamentalDynamicsReport.model_validate(
            await self._request(
                "POST",
                "/v1/analysis/multifundamental-dynamics",
                json_body=req.model_dump(),
                idempotency_key=idempotency_key,
            )
        )

    async def benchmark_proof(self) -> dict[str, Any]:
        return await self._request("GET", "/v1/public/benchmark-proof")
