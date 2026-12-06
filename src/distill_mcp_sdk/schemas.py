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


class AgentTrustSpec(StrictModel):
    agent_id: str = Field(..., min_length=1, max_length=128)
    source_group: str = Field(..., min_length=1, max_length=128)
    reliability: float | None = Field(default=None, gt=0.0, le=1.0)
    temperature: float = Field(default=1.0, ge=0.05, le=10.0)
    calibrated_until_ms: int | None = Field(default=None, ge=0)


class AgentOpinionSubmission(StrictModel):
    agent_id: str = Field(..., min_length=1, max_length=128)
    logits: list[float] = Field(..., min_length=2, max_length=16)
    uncertainty: float = Field(default=0.2, ge=0.0, le=1.0)
    evidence_ids: list[str] = Field(..., min_length=1, max_length=32)
    evidence_groups: list[str] = Field(default_factory=list, max_length=32)
    observed_ms: int = Field(..., ge=0)
    published_ms: int = Field(..., ge=0)
    received_ms: int = Field(..., ge=0)
    expires_ms: int = Field(..., gt=0)


class AgentConsensusAuditRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    hypothesis_labels: list[str] = Field(
        default_factory=lambda: ["hypothesis_a", "hypothesis_b", "abstain"],
        min_length=2,
        max_length=16,
    )
    min_independent_groups: int = Field(default=2, ge=2, le=64)
    max_normalized_entropy: float = Field(default=0.92, gt=0.0, le=1.0)
    max_uncertainty: float = Field(default=0.80, gt=0.0, le=1.0)
    trust_profiles: list[AgentTrustSpec] = Field(..., min_length=1, max_length=64)
    submissions: list[AgentOpinionSubmission] = Field(..., min_length=1, max_length=256)


class AgentConsensusAuditReport(StrictModel):
    schema_version: str
    consensus_status: Literal[
        "CONSENSUS_REACHED",
        "ABSTAIN_INSUFFICIENT_INDEPENDENT_GROUPS",
        "ABSTAIN_HIGH_ENTROPY",
    ]
    as_of_ms: int
    total_submissions: int
    causally_valid_submissions: int
    conflicting_or_stale_dropped: int
    correlated_echo_dropped: int
    independent_groups_used: list[str]
    calibrated_weighting_active: bool
    consensus_probabilities: dict[str, float]
    normalized_entropy: float
    effective_independent_ratio: float
    audit_sha256: str
    compliance_attestation: ComplianceAttestation


class StreamBurstEvent(StrictModel):
    event_ms: int = Field(..., ge=0)
    received_ms: int = Field(..., ge=0)
    primary_value: float = Field(..., gt=0.0)
    bid_value: float | None = Field(default=None, gt=0.0)
    ask_value: float | None = Field(default=None, gt=0.0)
    book_imbalance: float | None = Field(default=None, ge=-1.0, le=1.0)
    event_volume: float | None = Field(default=None, ge=0.0)
    structural_reset_id: str | None = Field(default=None, max_length=64)


class StreamBurstCompressRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    slot_window_ms: int = Field(default=100, ge=5, le=60_000)
    jump_bypass_bps: float = Field(default=10.0, gt=0.0, le=5000.0)
    spread_bypass_bps: float = Field(default=20.0, gt=0.0, le=5000.0)
    events: list[StreamBurstEvent] = Field(..., min_length=2, max_length=2000)


class CompressedStreamSlot(StrictModel):
    slot_start_ms: int
    slot_end_ms: int
    raw_event_count: int
    volume_weighted_value: float
    latest_value: float
    total_volume: float
    signed_flow_imbalance: float
    spread_bps: float
    urgent_bypass_reason: Literal["NONE", "VALUE_JUMP", "SPREAD_SHOCK", "STRUCTURAL_RESET"]


class StreamBurstCompressReport(StrictModel):
    schema_version: str
    status: Literal["PASS"]
    as_of_ms: int
    raw_events_processed: int
    compressed_slot_count: int
    urgent_bypass_count: int
    frame_compression_ratio: float
    raw_estimated_llm_tokens: int
    distilled_response_tokens: int
    token_compression_ratio: float
    slots: list[CompressedStreamSlot]
    batch_sha256: str
    compliance_attestation: ComplianceAttestation


class PanelEntityBar(StrictModel):
    entity_id: str = Field(..., min_length=1, max_length=64)
    period_start_ms: int = Field(..., ge=0)
    end_ms: int = Field(..., gt=0)
    received_ms: int = Field(..., ge=0)
    metric_value: float = Field(..., gt=0.0)
    activity_volume: float = Field(..., ge=0.0)
    revision: int = Field(default=1, ge=1)


class CrossSectionalHygieneRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    top_k: int = Field(default=10, ge=2, le=50)
    hysteresis_buffer: int = Field(default=12, ge=2, le=60)
    trailing_window_ms: int = Field(default=604_800_000, ge=1000)
    previous_cohort_ids: list[str] = Field(default_factory=list, max_length=50)
    bars: list[PanelEntityBar] = Field(..., min_length=4, max_length=2000)


class CrossSectionalHygieneReport(StrictModel):
    schema_version: str
    hygiene_status: Literal["PASS", "CONCENTRATION_ELEVATED", "LOW_EFFECTIVE_SAMPLE"]
    as_of_ms: int
    entities_evaluated: int
    future_bars_masked: int
    revisions_deduplicated: int
    active_cohort_ids: list[str]
    cohort_turnover_ratio: float
    activity_hhi: float
    cross_sectional_dispersion: float
    positive_change_breadth: float
    effective_independent_n: float
    panel_sha256: str
    compliance_attestation: ComplianceAttestation


class SponsorTierSpec(StrictModel):
    tier_id: str
    name: str
    billing_cadence: Literal["one_time", "monthly"]
    price_usd: float
    auto_plan: PlanTier
    included_credit_usd_micros: int
    perks: list[str]


class PricingCatalogResponse(StrictModel):
    schema_version: str
    legal_classification: str
    data_retention: str
    github_sponsors_url: str = "https://github.com/sponsors/Inseo1030"
    plans: list[PlanSpecification]
    sponsor_tiers: list[SponsorTierSpec] = Field(default_factory=list)


class UsageReport(StrictModel):
    tenant_id: str
    plan: PlanTier
    billing_month: str
    units_used: int
    monthly_quota_units: int
    remaining_quota_units: int
    credit_balance_usd_micros: int
    total_tokens_saved_estimate: int
    daily_spend_cap_usd_micros: int | None = None
    daily_charged_usd_micros: int = 0


class SpendCapUpdateRequest(StrictModel):
    daily_spend_cap_usd_micros: int | None = Field(default=None, ge=0)


class ApiKeyMetadata(StrictModel):
    key_id: str
    tenant_id: str
    label: str
    revoked: bool
    created_ns: int


class ApiKeyRevokeRequest(StrictModel):
    key_id: str = Field(..., min_length=6, max_length=64)


class ApiKeyRotateRequest(StrictModel):
    key_id: str = Field(..., min_length=6, max_length=64)
    label: str = Field(default="rotated", min_length=1, max_length=64)
    environment: Literal["live", "test"] = "live"


class FundamentalFactorSeries(StrictModel):
    factor_id: str = Field(..., min_length=1, max_length=64)
    records: list[PointInTimeRecord] = Field(..., min_length=2, max_length=512)


class DenseFundamentalMatrix(StrictModel):
    factor_ids: list[str] = Field(..., min_length=2, max_length=32)
    row_observed_ms: list[int] = Field(..., min_length=2, max_length=1024)
    row_received_ms: list[int] = Field(..., min_length=2, max_length=1024)
    values: list[list[float]] = Field(..., min_length=2, max_length=1024)


class FundamentalTextObservation(StrictModel):
    factor_id: str = Field(..., min_length=1, max_length=64)
    observed_ms: int = Field(..., ge=0)
    published_ms: int = Field(..., ge=0)
    received_ms: int = Field(..., ge=0)
    text_summary: str = Field(..., min_length=1, max_length=1024)
    structural_intensity: float | None = Field(default=None, ge=-1.0, le=1.0)


class MultiFundamentalDynamicsRequest(StrictModel):
    source_id: str = Field(default="byod_ephemeral", min_length=1, max_length=128)
    caller_rights_attested: bool = False
    as_of_ms: int = Field(..., ge=0)
    factor_series: list[FundamentalFactorSeries] = Field(default_factory=list, max_length=32)
    dense_matrix: DenseFundamentalMatrix | None = None
    text_observations: list[FundamentalTextObservation] = Field(default_factory=list, max_length=64)
    horizon_labels: list[str] = Field(
        default_factory=lambda: ["h1_immediate", "h2_short", "h3_medium", "h4_structural"],
        min_length=4,
        max_length=4,
    )
    include_narrative_summary: bool = True
    profile: Literal["standard", "deep"] = "standard"


class MultiFundamentalDynamicsReport(StrictModel):
    schema_version: str
    status: Literal["PASS"]
    as_of_ms: int
    factor_order: list[str]
    horizon_labels: list[str]
    causally_visible_steps: int
    future_items_masked: int
    text_observations_fused: int
    coupling_weight_matrix: list[list[float]]
    horizon_weight_matrix: list[list[float]]
    eigen_mode_weights: list[list[float]]
    singular_values: list[float]
    spectral_radius: float
    effective_dynamical_rank: float
    cross_modal_text_coupling: float
    technical_dynamics_summary: str
    weights_sha256: str
    compute_latency_ms: float
    compliance_attestation: ComplianceAttestation

