"""Clean-room Pydantic v2 schemas for DistillMCP Public SDK."""
from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PlanTier(str, Enum):
    FREE_SANDBOX = "free_sandbox"
    AGENT_METERED = "agent_metered"
    PRO_SAAS = "pro_saas"
    ENTERPRISE_HYBRID = "enterprise_hybrid"


class ComplianceAttestation(StrictModel):
    legal_classification: str = "non-advisory-statistical-analysis"
    data_retention: str = "ephemeral-no-training"
    source_license_class: str
    attribution: str
    advisory_signals_present: bool = False


class PointInTimeRecord(StrictModel):
    series_id: str = Field(..., min_length=1, max_length=128)
    period_start_ms: int = Field(..., ge=0)
    observed_ms: int = Field(..., ge=0)
    published_ms: int = Field(..., ge=0)
    received_ms: int = Field(..., ge=0)
    vintage: int = Field(default=1, ge=1)
    value: float
    min_release_lag_ms: int = Field(default=0, ge=0)
    revisable: bool = False


class PointInTimeAuditRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    records: list[PointInTimeRecord] = Field(..., min_length=1, max_length=5000)


class PointInTimeViolation(StrictModel):
    index: int
    series_id: str
    vintage: int
    violation_type: str
    detail: str


class SeriesAuditSummary(StrictModel):
    series_id: str
    visible_observations: int
    latest_observed_ms: int
    latest_published_ms: int
    latest_received_ms: int
    latest_vintage: int
    revision_delta: float
    age_ms: int
    z_score: float


class PointInTimeAuditReport(StrictModel):
    schema_version: str
    audit_status: Literal["PASS", "LEAKAGE_DETECTED"]
    as_of_ms: int
    total_records_submitted: int
    causally_visible_records: int
    future_records_masked: int
    violations: list[PointInTimeViolation]
    series_summaries: dict[str, SeriesAuditSummary]
    snapshot_sha256: str
    compliance_attestation: ComplianceAttestation


class TransitionSpan(StrictModel):
    sample_id: str = Field(..., min_length=1, max_length=128)
    decision_ms: int = Field(..., ge=0)
    outcome_ms: int = Field(..., ge=0)


class PurgedSplitRequest(StrictModel):
    start_ms: int = Field(..., ge=0)
    end_ms: int = Field(..., gt=0)
    n_folds: int = Field(default=3, ge=1, le=24)
    purge_ms: int = Field(..., ge=0)
    embargo_ms: int = Field(..., ge=0)
    mode: Literal["expanding", "rolling"] = "expanding"
    spans: list[TransitionSpan] = Field(default_factory=list, max_length=5000)


class FoldBoundary(StrictModel):
    fold_index: int
    start_ms: int
    train_end_ms: int
    val_start_ms: int
    val_end_ms: int
    test_start_ms: int
    end_ms: int
    purge_ms: int
    embargo_ms: int
    train_count: int
    val_count: int
    test_count: int
    purged_overlap_count: int


class PurgedSplitReport(StrictModel):
    schema_version: str
    status: Literal["PASS"]
    mode: Literal["expanding", "rolling"]
    n_folds: int
    total_spans_submitted: int
    folds: list[FoldBoundary]
    manifest_sha256: str
    compliance_attestation: ComplianceAttestation


class ValidationCertificateRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    model_id: str = Field(..., min_length=1, max_length=128)
    split_manifest_sha256: str = Field(..., min_length=16, max_length=128)
    train_end_ms: int = Field(..., ge=0)
    train_feature_rows: list[tuple[int, list[float]]] = Field(..., min_length=2, max_length=2000)
    val_max_drawdown: float = Field(..., ge=0.0, le=1.0)
    sealed_test_evaluations: int = Field(default=1, ge=1)


class ValidationCertificateResponse(StrictModel):
    schema_version: str
    certificate_id: str
    status: Literal["PASS", "REJECTED"]
    reason: str
    model_id: str
    normalizer_sha256: str
    split_manifest_sha256: str
    sealed_test_evaluations: int
    val_max_drawdown: float
    issued_at_ms: int
    certificate_hmac_sha256: str
    compliance_attestation: ComplianceAttestation


class MicroModalObservation(StrictModel):
    received_ms: int = Field(..., ge=0)
    event_ms: int = Field(..., ge=0)
    primary_value: float = Field(..., gt=0.0)
    spread_bps: float = Field(default=0.0, ge=0.0)
    order_flow_imbalance: float = Field(default=0.0, ge=-1.0, le=1.0)
    book_imbalance: float = Field(default=0.0, ge=-1.0, le=1.0)
    volume: float = Field(default=0.0, ge=0.0)
    auxiliary_features: list[float] = Field(default_factory=list, max_length=16)


class MultimodalDistillRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    observations: list[MicroModalObservation] = Field(..., min_length=4, max_length=1024)
    macro_records: list[PointInTimeRecord] = Field(default_factory=list, max_length=1000)
    profile: Literal["standard", "deep"] = "standard"


class MultimodalDistillReport(StrictModel):
    schema_version: str
    status: Literal["PASS"]
    as_of_ms: int
    observations_processed: int
    horizon_band_weights: dict[str, float]
    state_probabilities: dict[str, float]
    state_entropy: float
    cross_modal_coherence: float
    summary_norm: float
    summary_digest_sha256: str
    raw_estimated_llm_tokens: int
    distilled_response_tokens: int
    token_compression_ratio: float
    compute_latency_ms: float
    compliance_attestation: ComplianceAttestation


class ExecutionFrictionRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    mid_price: float = Field(..., gt=0.0)
    bid_price: float = Field(..., gt=0.0)
    ask_price: float = Field(..., gt=0.0)
    signed_volume_imbalance: float = Field(..., ge=-1.0, le=1.0)
    book_imbalance: float = Field(..., ge=-1.0, le=1.0)
    fee_assumption_bps: float = Field(default=10.0, ge=0.0, le=500.0)
    spread_alert_bps: float = Field(default=30.0, gt=0.0, le=5000.0)
    imbalance_alert_level: float = Field(default=0.85, gt=0.0, le=1.0)
    cooldown_window_ms: int = Field(default=1000, ge=1)
    last_event_ms: int | None = Field(default=None, ge=0)
    observed_latency_us: float = Field(default=500.0, ge=0.0)
    max_latency_budget_us: float = Field(default=50_000.0, gt=0.0)


class ExecutionFrictionReport(StrictModel):
    schema_version: str
    as_of_ms: int
    spread_bps: float
    estimated_friction_bps: float
    imbalance_stress_score: float
    friction_state: Literal["CLEAR", "SPREAD_ELEVATED", "IMBALANCE_STRESS", "COOLDOWN_ACTIVE", "LATENCY_DEGRADED"]
    cooldown_active: bool
    latency_budget_ok: bool
    compliance_attestation: ComplianceAttestation


class CompliantSeriesTransportRequest(StrictModel):
    source_id: str = Field(..., min_length=1, max_length=128)
    series_id: str = Field(..., min_length=1, max_length=128)
    start_ms: int = Field(..., ge=0)
    end_ms: int = Field(..., gt=0)
    as_of_ms: int = Field(..., ge=0)
    limit: int = Field(default=32, ge=1, le=500)
    caller_rights_attested: bool = False
    caller_records: list[PointInTimeRecord] = Field(default_factory=list, max_length=500)


class CompliantSeriesFrame(StrictModel):
    series_id: str
    observed_ms: int
    published_ms: int
    received_ms: int
    vintage: int
    value: float
    causal_watermark_ms: int
    frame_sha256: str


class CompliantSeriesTransportResponse(StrictModel):
    schema_version: str
    source_id: str
    series_id: str
    license_class: str
    attribution: str
    source_url: str
    as_of_ms: int
    frames_count: int
    frames: list[CompliantSeriesFrame]
    batch_sha256: str
    compliance_attestation: ComplianceAttestation


class PaymentMethodOffer(StrictModel):
    method: str
    provider: str
    checkout_url: str | None = None
    header_name: str | None = None
    currency: str
    amount_display: str
    instructions: str


class AgentPaymentChallenge(StrictModel):
    protocol: str = "x402-compatible/v1"
    error: str = "payment_or_plan_upgrade_required"
    code: str
    endpoint: str
    current_plan: PlanTier
    required_plan: PlanTier
    call_price_usd_micros: int
    estimated_llm_tokens_saved: int
    estimated_llm_cost_saved_usd_micros: int
    roi_multiple: float
    payment_methods: list[PaymentMethodOffer]
    sandbox_hint: str


class PlanSpecification(StrictModel):
    tier: PlanTier
    display_name: str
    monthly_price_usd: float
    monthly_price_krw: int
    monthly_quota_units: int
    max_observations_per_call: int
    rpm_limit: int
    per_call_price_usd_micros: int
    features: list[str]


class PricingCatalogResponse(StrictModel):
    schema_version: str
    legal_classification: str
    data_retention: str
    github_sponsors_url: str = "https://github.com/sponsors/Inseo1030"
    plans: list[PlanSpecification]


class UsageReport(StrictModel):
    tenant_id: str
    plan: PlanTier
    billing_month: str
    units_used: int
    monthly_quota_units: int
    remaining_quota_units: int
    credit_balance_usd_micros: int
    total_tokens_saved_estimate: int
