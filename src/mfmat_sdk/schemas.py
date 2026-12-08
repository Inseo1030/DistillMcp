"""Clean-room Pydantic v2 wire contracts for MFMAT (Multi-Fundamental Matrix)."""
from __future__ import annotations

import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, model_validator

MAX_SPLIT_ROWS = 1_000
MAX_TEMPORAL_ROWS = 10_000
MAX_ROWS = MAX_SPLIT_ROWS  # Backward-compatible alias for split-overlap combined row cap
MAX_MS = 253_402_300_799_999  # Last millisecond in UTC year 9999.
MAX_HORIZONS = 32
MAX_FACTORS = 128
MAX_MATRICES = 32
MAX_DYNAMICS_VIEWS = 64
MAX_RETURNED_VIEWS = 8
MAX_BATCH_ITEMS = 16
MAX_TOP_K = 16
MAX_BYOD_SERIES = 32
MAX_BYOD_DECISIONS = 512
MAX_BYOD_OBSERVATIONS = 2048
MAX_COUNT = 2**53 - 1
MAX_VINTAGE = 2**31 - 1

SERIES_KEY_PATTERN = r"^[A-Za-z0-9_.:-]{1,64}$"
UNIT_LABEL_PATTERN = r"^[A-Za-z0-9_./:%+ -]{1,64}$"
MATRIX_ID_PATTERN = r"^[a-z0-9][a-z0-9_.-]{1,63}$"
FACTOR_MATRIX_SCHEMA_VERSION = "mfmat.factor-matrix.v1"
FUNDAMENTAL_MATRIX_SCHEMA_VERSION = "mfmat.fundamental-matrix.v1"
MATRIX_CATALOG_SCHEMA_VERSION = "mfmat.matrix-catalog.v1"
MULTI_DYNAMICS_SCHEMA_VERSION = "mfmat.multi-dynamics.v1"
DYNAMICS_CATALOG_SCHEMA_VERSION = "mfmat.dynamics-catalog.v1"
DYNAMICS_EXPLANATION_SCHEMA_VERSION = "mfmat.dynamics-explanation.v1"
TENANT_USAGE_SCHEMA_VERSION = "mfmat.tenant-usage.v1"

MANDATORY_AI_DISCLAIMER: dict[str, str] = {
    "ai_fallibility": (
        "AI 및 통계 모델 산출물은 근사 추정치로서 부정확하거나 오류·실수·지연을 포함할 수 있으며 정확한 지표가 아닙니다. "
        "(AI and statistical model outputs are approximate estimates, can make mistakes or contain errors, and are not exact indicators.)"
    ),
    "non_advisory": (
        "본 산출물은 투자자문·유사투자자문·종목추천·매매신호가 아닙니다. "
        "(This output does not constitute investment advice, asset recommendations, or trading signals.)"
    ),
    "user_liability": (
        "본 결과를 참조하여 행하는 모든 투자 및 의사결정의 손익과 법적·경제적 책임은 전적으로 사용자 본인에게 있습니다. "
        "(All financial outcomes, risks, and legal liabilities from any investment or decision referencing this output rest 100% with the user.)"
    ),
    "data_policy": (
        "세부 학습데이터 구성 및 전처리는 비공개 영업비밀이며, 일부 검증 시 공개 공공 통계를 일정 수준 참고하였습니다. "
        "(Specific training datasets and preprocessing remain confidential; public-domain statistics were referenced only at a high level during validation.)"
    ),
}

INDEX_MACROS: tuple[str, ...] = ("yield_change_index", "liquidity_index", "risk_index")
INDEX_MICROS: tuple[str, ...] = ("flow_imbalance", "spread_bps", "realized_vol", "funding_rate")
PUBLIC_REF_MACROS: tuple[str, ...] = ("total_nonfarm", "unemployment_rate")
PUBLIC_REF_MICROS: tuple[str, ...] = (
    "construction_change",
    "manufacturing_change",
    "retail_trade_change",
    "motor_vehicles_and_parts_change",
)

SOURCE_SPECIFICATIONS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {
    "synthetic": ("simulated_clock", INDEX_MACROS, INDEX_MICROS),
    "operator_panel": ("recorded_receipt", INDEX_MACROS, INDEX_MICROS),
    "bls_first_release": ("archived_publication_time", PUBLIC_REF_MACROS, PUBLIC_REF_MICROS),
}

BoundedMs = Annotated[StrictInt, Field(ge=0, le=MAX_MS)]
BoundedCount = Annotated[StrictInt, Field(ge=0, le=MAX_COUNT)]
PositiveCount = Annotated[StrictInt, Field(ge=1, le=MAX_COUNT)]
BoundedVintage = Annotated[StrictInt, Field(ge=0, le=MAX_VINTAGE)]
SeriesKey = Annotated[str, Field(min_length=1, max_length=64, pattern=SERIES_KEY_PATTERN)]
MatrixId = Annotated[str, Field(min_length=2, max_length=64, pattern=MATRIX_ID_PATTERN)]
Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
EvidenceIdHex = Annotated[str, Field(pattern=r"^[0-9a-f]{16}$")]

AuditSourceBasis = Literal["synthetic", "authorized"]
AvailabilityBasis = Literal["published", "received"]
TimestampPrecision = Literal["ms", "date"]
AuditVerdictStatus = Literal["PASS", "FAIL", "UNKNOWN"]
MatrixSourceBasis = Literal["synthetic", "operator_panel", "bls_first_release"]
FundamentalSourceBasis = Literal["synthetic", "operator_panel", "bls_first_release", "authorized_panel"]
ReceiptBasis = Literal["simulated_clock", "recorded_receipt", "archived_publication_time"]
MicroStatus = Literal["observed", "stale", "missing"]
RelationType = Literal[
    "micro_to_macro_slope",
    "macro_to_micro_slope",
    "cross_fundamental_slope",
    "pairwise_correlation",
]
DomainPair = Literal[
    "macro_to_macro",
    "micro_to_micro",
    "macro_to_micro",
    "micro_to_macro",
    "cross_domain",
]
DynamicsType = Literal[
    "directional_slope",
    "pairwise_correlation",
    "lead_lag_elasticity",
    "dispersion_coupling",
]
DynamicsScale = Literal["intraday", "daily", "weekly", "monthly", "quarterly", "release_steps"]
ContextRegime = Literal["baseline", "expansion", "tightening", "stress_volatility", "custom_regime"]
ReleaseStage = Literal["ga", "preview"]
ByodRightsBasis = Literal["byod_authorized", "public_stats", "synthetic"]
PriorityLane = Literal["standard", "priority"]
SingleToolName = Literal[
    "get_factor_matrix",
    "query_fundamental_matrix",
    "query_multi_dynamics",
    "explain_multi_dynamics",
    "audit_point_in_time",
    "audit_split_overlap",
    "audit_vintage_asof",
]


class StrictModel(BaseModel):
    """Forbid extra keys, booleans masquerading as ints, and NaN/Inf floats."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CallReceipt(StrictModel):
    """Audit, priority-lane, and AI-disclaimer receipt headers returned by MFMAT servers."""

    request_sha256: Sha256Hex | None = None
    engine_version: str | None = None
    idempotent_replay: StrictBool = False
    quota_remaining: BoundedCount | None = None
    catalog_generation: PositiveCount | None = None
    data_retention: str | None = None
    tenant_tier: str | None = None
    priority_lane: PriorityLane | None = None
    preview_access: StrictBool = False
    ai_disclaimer: str | None = None


class DynamicsDisclaimer(StrictModel):
    """Mandatory AI fallibility, non-exact-indicator, and 100% user-liability notice."""

    ai_fallibility: str
    non_advisory: str
    user_liability: str
    data_policy: str


class FactorMatrixRequest(StrictModel):
    """Empty JSON request object (`{}`) for `get_factor_matrix` / `POST /v1/factors/matrix`."""


class FactorMatrixSnapshot(StrictModel):
    """Published projection of one frozen micro-to-macro factor slope matrix (`mfmat.factor-matrix.v1`)."""

    schema_version: Literal["mfmat.factor-matrix.v1"] = FACTOR_MATRIX_SCHEMA_VERSION
    source_basis: MatrixSourceBasis
    receipt_basis: ReceiptBasis
    method: Literal["routed_affine_slopes"] = "routed_affine_slopes"
    normalization: Literal["training_zscore"] = "training_zscore"
    target: Literal["standardized_forward_macro_change"] = "standardized_forward_macro_change"
    horizon_unit: Literal["release_steps"] = "release_steps"
    model_sha256: Sha256Hex
    panel_sha256: Sha256Hex
    as_of_ms: BoundedMs
    training_cutoff_ms: BoundedMs
    training_rows: PositiveCount
    horizons: list[PositiveCount] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    macro_factors: list[str] = Field(..., min_length=2, max_length=3)
    micro_factors: list[str] = Field(..., min_length=4, max_length=4)
    micro_status: list[MicroStatus] = Field(..., min_length=4, max_length=4)
    micro_received_ms: list[BoundedMs | None] = Field(..., min_length=4, max_length=4)
    train_label_counts: list[list[PositiveCount]] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    weights: list[list[list[StrictFloat | StrictInt]]] = Field(..., min_length=1, max_length=MAX_HORIZONS)

    @model_validator(mode="after")
    def _validate_matrix_contract(self) -> FactorMatrixSnapshot:
        expected_clock, expected_macros, expected_micros = SOURCE_SPECIFICATIONS[self.source_basis]
        if self.receipt_basis != expected_clock:
            raise ValueError(f"receipt_basis must be {expected_clock!r} for source_basis={self.source_basis!r}")
        if self.macro_factors != list(expected_macros) or self.micro_factors != list(expected_micros):
            raise ValueError("macro_factors and micro_factors must match the canonical source_basis axes")
        if self.training_cutoff_ms > self.as_of_ms:
            raise ValueError("training_cutoff_ms cannot exceed as_of_ms")
        if self.horizons != sorted(set(self.horizons)):
            raise ValueError("horizons must be strictly increasing positive integers")

        for state, ts in zip(self.micro_status, self.micro_received_ms, strict=True):
            if state == "missing":
                if ts is not None:
                    raise ValueError("missing micro factor must have micro_received_ms=None")
            elif ts is None or ts > self.as_of_ms:
                raise ValueError("observed/stale micro factor requires micro_received_ms <= as_of_ms")

        n_h = len(self.horizons)
        n_m = len(expected_macros)
        n_f = len(expected_micros)
        if len(self.train_label_counts) != n_h or len(self.weights) != n_h:
            raise ValueError("train_label_counts and weights outer dimension must match len(horizons)")

        for count_row, matrix in zip(self.train_label_counts, self.weights, strict=True):
            if len(count_row) != n_m or any(c > self.training_rows for c in count_row):
                raise ValueError("train_label_counts entries must match macro axis and be <= training_rows")
            if len(matrix) != n_m:
                raise ValueError("weights macro dimension mismatch")
            for row in matrix:
                if len(row) != n_f:
                    raise ValueError("weights micro dimension mismatch")
                for coef in row:
                    if isinstance(coef, int):
                        if abs(coef) > MAX_COUNT:
                            raise ValueError("integer slope exceeds IEEE-754 exact integer range")
                    elif not math.isfinite(coef):
                        raise ValueError("slope coefficients must be finite numbers")
        return self

    def slope(self, horizon: int, macro_factor: str, micro_factor: str) -> float:
        try:
            h_idx = self.horizons.index(horizon)
            m_idx = self.macro_factors.index(macro_factor)
            f_idx = self.micro_factors.index(micro_factor)
        except ValueError as exc:
            raise KeyError("Requested horizon, macro_factor, or micro_factor not in snapshot axes") from exc
        return float(self.weights[h_idx][m_idx][f_idx])

    def horizon_matrix(self, horizon: int) -> dict[str, dict[str, float]]:
        try:
            h_idx = self.horizons.index(horizon)
        except ValueError as exc:
            raise KeyError(f"Horizon {horizon} not in {self.horizons}") from exc
        return {
            macro: {
                micro: float(self.weights[h_idx][m_idx][f_idx])
                for f_idx, micro in enumerate(self.micro_factors)
            }
            for m_idx, macro in enumerate(self.macro_factors)
        }

    def to_flat_records(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for h_idx, horizon in enumerate(self.horizons):
            for m_idx, macro in enumerate(self.macro_factors):
                label_count = self.train_label_counts[h_idx][m_idx]
                for f_idx, micro in enumerate(self.micro_factors):
                    val = float(self.weights[h_idx][m_idx][f_idx])
                    records.append({
                        "as_of_ms": self.as_of_ms,
                        "horizon_steps": horizon,
                        "macro_factor": macro,
                        "micro_factor": micro,
                        "micro_status": self.micro_status[f_idx],
                        "micro_received_ms": self.micro_received_ms[f_idx],
                        "train_label_count": label_count,
                        "slope": val,
                        "signed_slope": f"{val:+.4f}",
                    })
        return records


class FundamentalMatrixView(StrictModel):
    """Generalized multi-fundamental matrix (`micro->macro`, `macro->micro`, `cross_fundamental`, or `pairwise_correlation`)."""

    schema_version: Literal["mfmat.fundamental-matrix.v1"] = FUNDAMENTAL_MATRIX_SCHEMA_VERSION
    matrix_id: MatrixId
    release_stage: ReleaseStage
    relation_type: RelationType
    source_basis: FundamentalSourceBasis
    receipt_basis: ReceiptBasis
    normalization: Literal["training_zscore"] = "training_zscore"
    horizon_unit: Literal["release_steps"] = "release_steps"
    model_sha256: Sha256Hex
    panel_sha256: Sha256Hex
    as_of_ms: BoundedMs
    training_cutoff_ms: BoundedMs
    training_rows: PositiveCount
    horizons: list[PositiveCount] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    row_factors: list[SeriesKey] = Field(..., min_length=1, max_length=MAX_FACTORS)
    col_factors: list[SeriesKey] = Field(..., min_length=1, max_length=MAX_FACTORS)
    col_status: list[MicroStatus] = Field(..., min_length=1, max_length=MAX_FACTORS)
    col_received_ms: list[BoundedMs | None] = Field(..., min_length=1, max_length=MAX_FACTORS)
    sample_counts: list[list[PositiveCount]] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    values: list[list[list[StrictFloat | StrictInt]]] = Field(..., min_length=1, max_length=MAX_HORIZONS)

    @model_validator(mode="after")
    def _validate_fundamental_view(self) -> FundamentalMatrixView:
        if self.training_cutoff_ms > self.as_of_ms:
            raise ValueError("training_cutoff_ms cannot exceed as_of_ms")
        if self.horizons != sorted(set(self.horizons)):
            raise ValueError("horizons must be strictly increasing positive integers")
        if len(set(self.row_factors)) != len(self.row_factors) or len(set(self.col_factors)) != len(self.col_factors):
            raise ValueError("row_factors and col_factors must not contain duplicates")
        if len(self.col_status) != len(self.col_factors) or len(self.col_received_ms) != len(self.col_factors):
            raise ValueError("col_status and col_received_ms must match len(col_factors)")
        for st, ts in zip(self.col_status, self.col_received_ms, strict=True):
            if st == "missing":
                if ts is not None:
                    raise ValueError("missing column factor must have col_received_ms=None")
            elif ts is None or ts > self.as_of_ms:
                raise ValueError("observed/stale column factor requires col_received_ms <= as_of_ms")

        n_h = len(self.horizons)
        n_r = len(self.row_factors)
        n_c = len(self.col_factors)
        if len(self.sample_counts) != n_h or len(self.values) != n_h:
            raise ValueError("sample_counts and values outer length must match len(horizons)")

        is_corr = self.relation_type == "pairwise_correlation"
        same_axes = self.row_factors == self.col_factors
        for c_row, mat in zip(self.sample_counts, self.values, strict=True):
            if len(c_row) != n_r or any(c > self.training_rows for c in c_row):
                raise ValueError("sample_counts entries must match row_factors and be <= training_rows")
            if len(mat) != n_r:
                raise ValueError("values row dimension mismatch")
            for r_idx, vec in enumerate(mat):
                if len(vec) != n_c:
                    raise ValueError("values column dimension mismatch")
                for c_idx, cell in enumerate(vec):
                    num = float(cell)
                    if not math.isfinite(num):
                        raise ValueError("matrix entries must be finite")
                    if is_corr:
                        if not (-1.0 - 1e-9 <= num <= 1.0 + 1e-9):
                            raise ValueError("correlation entries must lie in [-1, +1]")
                        if same_axes and r_idx == c_idx and abs(num - 1.0) > 1e-6:
                            raise ValueError("self-correlation diagonal must equal +1.0")
            if is_corr and same_axes:
                for r_idx in range(n_r):
                    for c_idx in range(r_idx + 1, n_c):
                        if abs(float(mat[r_idx][c_idx]) - float(mat[c_idx][r_idx])) > 1e-6:
                            raise ValueError("square correlation matrix must be symmetric")
        return self

    def cell(self, horizon: int, row_factor: str, col_factor: str) -> float:
        try:
            h_idx = self.horizons.index(horizon)
            r_idx = self.row_factors.index(row_factor)
            c_idx = self.col_factors.index(col_factor)
        except ValueError as exc:
            raise KeyError("Requested horizon, row_factor, or col_factor not in matrix view") from exc
        return float(self.values[h_idx][r_idx][c_idx])

    def horizon_table(self, horizon: int) -> dict[str, dict[str, str]]:
        try:
            h_idx = self.horizons.index(horizon)
        except ValueError as exc:
            raise KeyError(f"Horizon {horizon} not in {self.horizons}") from exc
        return {
            r_name: {
                c_name: f"{float(self.values[h_idx][r_idx][c_idx]):+.4f}"
                for c_idx, c_name in enumerate(self.col_factors)
            }
            for r_idx, r_name in enumerate(self.row_factors)
        }


class FundamentalMatrixSummary(StrictModel):
    matrix_id: MatrixId
    release_stage: ReleaseStage
    relation_type: RelationType
    source_basis: FundamentalSourceBasis
    as_of_ms: BoundedMs
    horizons: list[PositiveCount]
    row_count: PositiveCount
    col_count: PositiveCount
    accessible: StrictBool


class FundamentalMatrixQueryRequest(StrictModel):
    matrix_id: MatrixId | None = None
    relation_type: RelationType | None = None
    horizons: list[PositiveCount] | None = Field(default=None, min_length=1, max_length=MAX_HORIZONS)
    row_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)
    col_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)


class FundamentalMatrixQueryResponse(StrictModel):
    selected: FundamentalMatrixView
    available_matrices: list[FundamentalMatrixSummary] = Field(..., min_length=1, max_length=MAX_MATRICES)


class EpochContrastView(StrictModel):
    """Epoch-vs-epoch (`시점 대비 시점`) shift `delta_values = current - baseline`."""

    baseline_view_id: MatrixId
    baseline_epoch_id: MatrixId
    baseline_as_of_ms: BoundedMs
    baseline_values: list[list[list[StrictFloat | StrictInt]]] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    delta_values: list[list[list[StrictFloat | StrictInt]]] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    max_abs_delta: Annotated[StrictFloat | StrictInt, Field(ge=0)]


class MultiDynamicsView(StrictModel):
    """Quantized multi-scale, multi-context, domain-agnostic dynamics cube (`mfmat.multi-dynamics.v1`)."""

    schema_version: Literal["mfmat.multi-dynamics.v1"] = MULTI_DYNAMICS_SCHEMA_VERSION
    view_id: MatrixId
    release_stage: ReleaseStage
    domain_pair: DomainPair
    dynamics_type: DynamicsType
    scale: DynamicsScale
    context_regime: ContextRegime
    epoch_id: MatrixId
    as_of_ms: BoundedMs
    quantization_decimals: Literal[4] = 4
    data_disclosure: str = Field(..., min_length=1, max_length=128)
    attestation_id: Sha256Hex
    horizons: list[PositiveCount] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    target_factors: list[SeriesKey] = Field(..., min_length=1, max_length=MAX_FACTORS)
    driver_factors: list[SeriesKey] = Field(..., min_length=1, max_length=MAX_FACTORS)
    driver_status: list[MicroStatus] = Field(..., min_length=1, max_length=MAX_FACTORS)
    values: list[list[list[StrictFloat | StrictInt]]] = Field(..., min_length=1, max_length=MAX_HORIZONS)
    epoch_contrast: EpochContrastView | None = None

    @model_validator(mode="after")
    def _validate_dynamics_contract(self) -> MultiDynamicsView:
        if self.horizons != sorted(set(self.horizons)):
            raise ValueError("horizons must be strictly increasing positive integers")
        if len(set(self.target_factors)) != len(self.target_factors) or len(set(self.driver_factors)) != len(self.driver_factors):
            raise ValueError("target_factors and driver_factors must not contain duplicates")
        if len(self.driver_status) != len(self.driver_factors):
            raise ValueError("driver_status length must match driver_factors")

        n_h = len(self.horizons)
        n_t = len(self.target_factors)
        n_d = len(self.driver_factors)
        if len(self.values) != n_h:
            raise ValueError("values outer dimension must match horizons")
        for mat in self.values:
            if len(mat) != n_t or any(len(row) != n_d for row in mat):
                raise ValueError("values matrix shape must match target_factors x driver_factors")
            for row in mat:
                for val in row:
                    num = float(val)
                    if not math.isfinite(num):
                        raise ValueError("non-finite value prohibited")
                    if self.dynamics_type == "pairwise_correlation" and not (-1.0 - 1e-9 <= num <= 1.0 + 1e-9):
                        raise ValueError("pairwise_correlation entries must lie in [-1, +1]")
        if self.epoch_contrast is not None:
            if len(self.epoch_contrast.delta_values) != n_h or len(self.epoch_contrast.baseline_values) != n_h:
                raise ValueError("epoch_contrast shape mismatch")
        return self

    def cell(self, horizon: int, target_factor: str, driver_factor: str) -> float:
        h_idx = self.horizons.index(horizon)
        t_idx = self.target_factors.index(target_factor)
        d_idx = self.driver_factors.index(driver_factor)
        return float(self.values[h_idx][t_idx][d_idx])

    def delta_cell(self, horizon: int, target_factor: str, driver_factor: str) -> float:
        if self.epoch_contrast is None:
            raise ValueError("No epoch_contrast present; pass compare_epoch_id in query")
        h_idx = self.horizons.index(horizon)
        t_idx = self.target_factors.index(target_factor)
        d_idx = self.driver_factors.index(driver_factor)
        return float(self.epoch_contrast.delta_values[h_idx][t_idx][d_idx])


class MultiDynamicsIndexItem(StrictModel):
    view_id: MatrixId
    release_stage: ReleaseStage
    domain_pair: DomainPair
    dynamics_type: DynamicsType
    scale: DynamicsScale
    context_regime: ContextRegime
    epoch_id: MatrixId
    as_of_ms: BoundedMs
    accessible: StrictBool


class MultiDynamicsQueryRequest(StrictModel):
    """Universal query contract for `query_multi_dynamics` / `POST /v1/dynamics/query`."""

    view_id: MatrixId | None = None
    domain_pair: DomainPair | None = None
    dynamics_type: DynamicsType | None = None
    scales: list[DynamicsScale] | None = Field(default=None, min_length=1, max_length=6)
    context_regime: ContextRegime | None = None
    epoch_id: MatrixId | None = None
    compare_epoch_id: MatrixId | None = None
    horizons: list[PositiveCount] | None = Field(default=None, min_length=1, max_length=MAX_HORIZONS)
    target_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)
    driver_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)
    max_views: Annotated[StrictInt, Field(ge=1, le=MAX_RETURNED_VIEWS)] = 4


class MultiDynamicsQueryResponse(StrictModel):
    """Multi-scale / epoch-contrast response paired with mandatory AI fallibility & user-liability disclaimer."""

    matched_views: list[MultiDynamicsView] = Field(..., min_length=1, max_length=MAX_RETURNED_VIEWS)
    catalog_index: list[MultiDynamicsIndexItem] = Field(..., min_length=1, max_length=MAX_DYNAMICS_VIEWS)
    disclaimer: DynamicsDisclaimer


class PointInTimeRow(StrictModel):
    observed_ms: BoundedMs
    published_ms: BoundedMs
    received_ms: BoundedMs


class PointInTimeAuditRequest(StrictModel):
    source_basis: AuditSourceBasis
    as_of_ms: BoundedMs
    rows: list[PointInTimeRow] = Field(..., min_length=1, max_length=MAX_TEMPORAL_ROWS)


class PointInTimeAuditReport(StrictModel):
    total_rows: BoundedCount
    visible_rows: BoundedCount
    future_rows: BoundedCount
    invalid_order_rows: BoundedCount
    passed: StrictBool


class SplitSpanRow(StrictModel):
    decision_ms: BoundedMs
    outcome_ms: BoundedMs


class SplitOverlapAuditRequest(StrictModel):
    source_basis: AuditSourceBasis
    validation_start_ms: BoundedMs
    embargo_ms: BoundedMs
    train: list[SplitSpanRow] = Field(..., min_length=1, max_length=MAX_SPLIT_ROWS)
    validation: list[SplitSpanRow] = Field(..., min_length=1, max_length=MAX_SPLIT_ROWS)

    @model_validator(mode="after")
    def _check_combined_row_limit(self) -> SplitOverlapAuditRequest:
        if len(self.train) + len(self.validation) > MAX_SPLIT_ROWS:
            raise ValueError(f"Combined train and validation rows cannot exceed {MAX_SPLIT_ROWS}")
        return self


class SplitOverlapAuditReport(StrictModel):
    train_rows: BoundedCount
    validation_rows: BoundedCount
    invalid_train_rows: BoundedCount
    invalid_validation_rows: BoundedCount
    train_boundary_rows: BoundedCount
    train_embargo_rows: BoundedCount
    validation_boundary_rows: BoundedCount
    overlap_pairs: BoundedCount
    passed: StrictBool


class VintageAsOfRow(StrictModel):
    series_key: SeriesKey
    observed_ms: BoundedMs
    vintage_seq: BoundedVintage
    published_ms: BoundedMs
    received_ms: BoundedMs
    precision: TimestampPrecision
    selected: StrictBool


class VintageAsOfAuditRequest(StrictModel):
    source_basis: AuditSourceBasis
    availability_basis: AvailabilityBasis
    as_of_ms: BoundedMs
    rows: list[VintageAsOfRow] = Field(..., min_length=1, max_length=MAX_TEMPORAL_ROWS)


class VintageAsOfAuditReport(StrictModel):
    total_rows: BoundedCount
    selected_rows: BoundedCount
    visible_selected_rows: BoundedCount
    invalid_rows: BoundedCount
    future_rows: BoundedCount
    future_revision_rows: BoundedCount
    superseded_revision_rows: BoundedCount
    ambiguous_precision_rows: BoundedCount
    status: AuditVerdictStatus
    passed: StrictBool


class BatchItemRequest(StrictModel):
    id: SeriesKey
    tool: SingleToolName
    params: dict[str, Any] = Field(default_factory=dict)


class BatchExecuteRequest(StrictModel):
    requests: list[BatchItemRequest] = Field(..., min_length=1, max_length=MAX_BATCH_ITEMS)

    @model_validator(mode="after")
    def _unique_batch_ids(self) -> BatchExecuteRequest:
        ids = [item.id for item in self.requests]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate item id in BatchExecuteRequest.requests")
        return self


class BatchItemResult(StrictModel):
    id: SeriesKey
    tool: SingleToolName
    ok: StrictBool
    status: StrictInt
    result: dict[str, Any] | None = None
    error: str | None = None


class BatchExecuteResponse(StrictModel):
    total: PositiveCount
    succeeded: BoundedCount
    failed: BoundedCount
    results: list[BatchItemResult] = Field(..., min_length=1, max_length=MAX_BATCH_ITEMS)


class DynamicsHighlightItem(StrictModel):
    """One grounded pair coefficient and reproducible evidence identifier."""

    evidence_id: EvidenceIdHex
    target_factor: SeriesKey
    driver_factor: SeriesKey
    direction: Literal["positive", "negative", "neutral"]
    value: StrictFloat | StrictInt
    prior_value: StrictFloat | StrictInt | None = None
    delta_value: StrictFloat | StrictInt | None = None
    sign_flipped: StrictBool
    summary_ko: str
    summary_en: str


class ExcludedDriverItem(StrictModel):
    driver_factor: SeriesKey
    status: Literal["stale", "missing"]


class CustomerPanelSeriesSpec(StrictModel):
    """Declared factor and native unit for an ephemeral BYOD customer panel."""

    factor: SeriesKey
    unit: Annotated[str, Field(min_length=1, max_length=64, pattern=UNIT_LABEL_PATTERN)]
    max_age_ms: Annotated[StrictInt, Field(ge=1, le=MAX_MS)] | None = None


class CustomerPanelObservation(StrictModel):
    """One point-in-time vintage observation row for an ephemeral BYOD customer panel."""

    factor: SeriesKey
    observed_ms: BoundedMs
    published_ms: BoundedMs
    received_ms: BoundedMs
    revision: Annotated[StrictInt, Field(ge=0, le=1000)]
    value: StrictFloat | StrictInt | None

    @model_validator(mode="after")
    def _validate_causal_clocks(self) -> CustomerPanelObservation:
        if not (self.observed_ms <= self.published_ms <= self.received_ms):
            raise ValueError(
                "Causal timestamp violation in customer_panel (expected observed_ms <= published_ms <= received_ms)"
            )
        if isinstance(self.value, (int, float)) and not math.isfinite(float(self.value)):
            raise ValueError("Observation value must be finite number or null")
        return self


class CustomerPanelInput(StrictModel):
    """Zero-retention ephemeral BYOD customer panel input evaluated strictly in RAM."""

    rights_basis: ByodRightsBasis
    scale: DynamicsScale
    series: list[CustomerPanelSeriesSpec] = Field(..., min_length=2, max_length=MAX_BYOD_SERIES)
    decisions_ms: list[BoundedMs] = Field(..., min_length=4, max_length=MAX_BYOD_DECISIONS)
    observations: list[CustomerPanelObservation] = Field(..., min_length=8, max_length=MAX_BYOD_OBSERVATIONS)

    @model_validator(mode="after")
    def _validate_panel_contract(self) -> CustomerPanelInput:
        declared = [spec.factor for spec in self.series]
        if len(set(declared)) != len(declared):
            raise ValueError("Duplicate factor in customer_panel.series")
        declared_set = set(declared)
        prev = -1
        for ts in self.decisions_ms:
            if ts <= prev:
                raise ValueError("customer_panel.decisions_ms must be strictly ascending integers")
            prev = ts
        for obs in self.observations:
            if obs.factor not in declared_set:
                raise ValueError(f"Observation references undeclared factor: {obs.factor!r}")
        return self


class DynamicsExplanationRequest(StrictModel):
    """Request contract for `explain_multi_dynamics` / `POST /v1/dynamics/explain`."""

    view_id: MatrixId | None = None
    domain_pair: DomainPair | None = None
    dynamics_type: DynamicsType | None = None
    scale: DynamicsScale | None = None
    context_regime: ContextRegime | None = None
    epoch_id: MatrixId | None = None
    compare_epoch_id: MatrixId | None = None
    compare_view_id: MatrixId | None = None
    as_of_ms: BoundedMs | None = None
    compare_as_of_ms: BoundedMs | None = None
    horizon: PositiveCount | None = None
    target_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)
    driver_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)
    top_k: Annotated[StrictInt, Field(ge=1, le=MAX_TOP_K)] = 5
    use_local_llm: StrictBool = False
    customer_panel: CustomerPanelInput | None = None

    @model_validator(mode="after")
    def _validate_byod_combinations(self) -> DynamicsExplanationRequest:
        if self.customer_panel is not None:
            if self.view_id is not None or self.compare_view_id is not None:
                raise ValueError("view_id and compare_view_id cannot be combined with customer_panel")
            if self.scale is not None and self.scale != self.customer_panel.scale:
                raise ValueError("scale disagrees with customer_panel.scale")
            eff_as_of = self.customer_panel.decisions_ms[-1] if self.as_of_ms is None else self.as_of_ms
            if self.compare_as_of_ms is not None and self.compare_as_of_ms >= eff_as_of:
                raise ValueError("compare_as_of_ms must be strictly earlier than as_of_ms")
        elif self.compare_as_of_ms is not None:
            raise ValueError(
                "compare_as_of_ms is only supported with customer_panel; use compare_epoch_id or compare_view_id"
            )
        return self


class DynamicsExplanationResponse(StrictModel):
    """Grounded bilingual explanation of a frozen multi-dynamics view (`mfmat.dynamics-explanation.v1`)."""

    schema_version: Literal["mfmat.dynamics-explanation.v1"] = DYNAMICS_EXPLANATION_SCHEMA_VERSION
    view_id: MatrixId
    release_stage: ReleaseStage
    domain_pair: DomainPair
    dynamics_type: DynamicsType
    scale: DynamicsScale
    context_regime: ContextRegime
    epoch_id: MatrixId
    as_of_ms: BoundedMs
    horizon: PositiveCount
    quantization_decimals: Literal[4] = 4
    attestation_id: Sha256Hex
    compare_view_id: MatrixId | None = None
    compare_epoch_id: MatrixId | None = None
    compare_as_of_ms: BoundedMs | None = None
    compare_attestation_id: Sha256Hex | None = None
    ranking_source: Literal["deterministic_fallback", "local_model_verified"]
    rms_off_diagonal_coupling: Annotated[StrictFloat | StrictInt, Field(ge=0)]
    observed_pair_count: BoundedCount
    excluded_drivers: list[ExcludedDriverItem]
    selected_highlights: list[DynamicsHighlightItem]
    top_positive_comovements: list[DynamicsHighlightItem]
    top_negative_hedges: list[DynamicsHighlightItem]
    top_epoch_shifts: list[DynamicsHighlightItem]
    regime_sign_flips: list[DynamicsHighlightItem]
    limitations: list[str] = Field(..., min_length=1)
    disclaimer: DynamicsDisclaimer


class HealthStatusResponse(StrictModel):
    """Response for `GET /healthz`."""

    status: Literal["ok"] = "ok"
    version: str
    catalog_generation: PositiveCount


class ReadyStatusResponse(StrictModel):
    """Response for `GET /readyz` (`200` when ready, `503` payload otherwise)."""

    status: Literal["ready", "not_ready"]
    version: str | None = None
    auth_configured: StrictBool | None = None
    snapshot_loaded: StrictBool | None = None
    catalog_matrices: BoundedCount | None = None
    dynamics_views: BoundedCount | None = None
    catalog_generation: PositiveCount | None = None
    error: str | None = None


class TenantUsageSnapshot(StrictModel):
    """Response for `GET /v1/tenant/usage` (`mfmat.tenant-usage.v1`)."""

    schema_version: Literal["mfmat.tenant-usage.v1"] = TENANT_USAGE_SCHEMA_VERSION
    tenant_id: str
    token_id: str
    tier: str
    priority_lane: PriorityLane
    rpm_limit: PositiveCount
    rpm_used: BoundedCount
    period_quota: PositiveCount | None = None
    quota_used: BoundedCount
    quota_remaining: BoundedCount | None = None
    total_requests_succeeded: BoundedCount
    total_units_billed: BoundedCount
    idempotent_replays: BoundedCount
    quota_denied_count: BoundedCount
    idempotency_cache_entries: BoundedCount
    allow_matrix: StrictBool
    allow_preview_models: StrictBool
    allow_batch: StrictBool
    catalog_generation: PositiveCount
    active_dynamics_views: BoundedCount
    reload_failures: BoundedCount


class DynamicsPairMetric(StrictModel):
    target_factor: SeriesKey
    driver_factor: SeriesKey
    value: StrictFloat | StrictInt


class EpochShiftMetric(StrictModel):
    target_factor: SeriesKey
    driver_factor: SeriesKey
    current_value: StrictFloat | StrictInt
    baseline_value: StrictFloat | StrictInt
    delta_value: StrictFloat | StrictInt
    sign_flipped: StrictBool


class DynamicsViewSummary(StrictModel):
    view_id: MatrixId
    domain_pair: DomainPair
    dynamics_type: DynamicsType
    scale: DynamicsScale
    context_regime: ContextRegime
    epoch_id: MatrixId
    horizon: PositiveCount
    observed_pair_count: BoundedCount
    excluded_drivers: list[ExcludedDriverItem]
    top_positive_comovements: list[DynamicsPairMetric]
    top_negative_couplings: list[DynamicsPairMetric] = Field(default_factory=list)
    top_negative_hedges: list[DynamicsPairMetric]
    top_epoch_shifts: list[EpochShiftMetric]
    regime_sign_flips: list[EpochShiftMetric]


class ComplianceViolation(StrictModel):
    category: str
    excerpt: str


class NonAdvisoryComplianceReport(StrictModel):
    passed: StrictBool
    has_mandatory_footer: StrictBool
    violations: list[ComplianceViolation]

