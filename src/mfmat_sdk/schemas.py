"""Clean-room Pydantic v2 wire contracts for MFMAT (Multi-Fundamental Matrix)."""
from __future__ import annotations

import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, model_validator

MAX_ROWS = 1000
MAX_MS = 253_402_300_799_999  # Last millisecond in UTC year 9999.
MAX_HORIZONS = 32
MAX_FACTORS = 32
MAX_MATRICES = 32
MAX_BATCH_ITEMS = 16
MAX_COUNT = 2**53 - 1
MAX_VINTAGE = 2**31 - 1

SERIES_KEY_PATTERN = r"^[A-Za-z0-9_.:-]{1,64}$"
MATRIX_ID_PATTERN = r"^[a-z0-9][a-z0-9_.-]{1,63}$"
FACTOR_MATRIX_SCHEMA_VERSION = "mfmat.factor-matrix.v1"
FUNDAMENTAL_MATRIX_SCHEMA_VERSION = "mfmat.fundamental-matrix.v1"
MATRIX_CATALOG_SCHEMA_VERSION = "mfmat.matrix-catalog.v1"

INDEX_MACROS: tuple[str, ...] = ("yield_change_index", "liquidity_index", "risk_index")
INDEX_MICROS: tuple[str, ...] = ("flow_imbalance", "spread_bps", "realized_vol", "funding_rate")
BLS_MACROS: tuple[str, ...] = ("total_nonfarm", "unemployment_rate")
BLS_MICROS: tuple[str, ...] = (
    "construction_change",
    "manufacturing_change",
    "retail_trade_change",
    "motor_vehicles_and_parts_change",
)

SOURCE_SPECIFICATIONS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {
    "synthetic": ("simulated_clock", INDEX_MACROS, INDEX_MICROS),
    "operator_panel": ("recorded_receipt", INDEX_MACROS, INDEX_MICROS),
    "bls_first_release": ("archived_publication_time", BLS_MACROS, BLS_MICROS),
}

BoundedMs = Annotated[StrictInt, Field(ge=0, le=MAX_MS)]
BoundedCount = Annotated[StrictInt, Field(ge=0, le=MAX_COUNT)]
PositiveCount = Annotated[StrictInt, Field(ge=1, le=MAX_COUNT)]
BoundedVintage = Annotated[StrictInt, Field(ge=0, le=MAX_VINTAGE)]
SeriesKey = Annotated[str, Field(min_length=1, max_length=64, pattern=SERIES_KEY_PATTERN)]
MatrixId = Annotated[str, Field(min_length=2, max_length=64, pattern=MATRIX_ID_PATTERN)]
Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]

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
ReleaseStage = Literal["ga", "preview"]
PriorityLane = Literal["standard", "priority"]
SingleToolName = Literal[
    "get_factor_matrix",
    "query_fundamental_matrix",
    "audit_point_in_time",
    "audit_split_overlap",
    "audit_vintage_asof",
]


class StrictModel(BaseModel):
    """Forbid extra keys, booleans masquerading as ints, and NaN/Inf floats."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CallReceipt(StrictModel):
    """Audit and priority-lane receipt headers returned by an MFMAT server on 2xx completions."""

    request_sha256: Sha256Hex | None = None
    engine_version: str | None = None
    idempotent_replay: StrictBool = False
    quota_remaining: BoundedCount | None = None
    data_retention: str | None = None
    tenant_tier: str | None = None
    priority_lane: PriorityLane | None = None
    preview_access: StrictBool = False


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
        """Return signed entry `values[h][row_factor][col_factor]`."""
        try:
            h_idx = self.horizons.index(horizon)
            r_idx = self.row_factors.index(row_factor)
            c_idx = self.col_factors.index(col_factor)
        except ValueError as exc:
            raise KeyError("Requested horizon, row_factor, or col_factor not in matrix view") from exc
        return float(self.values[h_idx][r_idx][c_idx])

    def horizon_table(self, horizon: int) -> dict[str, dict[str, str]]:
        """Return `{row_factor: {col_factor: '+0.4200'}}` with explicit `+`/`-` sign formatting."""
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
    """Catalog metadata entry describing an available GA or upcoming preview matrix."""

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
    """Input contract for `query_fundamental_matrix` / `POST /v1/factors/query`."""

    matrix_id: MatrixId | None = None
    relation_type: RelationType | None = None
    horizons: list[PositiveCount] | None = Field(default=None, min_length=1, max_length=MAX_HORIZONS)
    row_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)
    col_factors: list[SeriesKey] | None = Field(default=None, min_length=1, max_length=MAX_FACTORS)


class FundamentalMatrixQueryResponse(StrictModel):
    """Selected (optionally sliced) fundamental matrix view plus catalog availability summary."""

    selected: FundamentalMatrixView
    available_matrices: list[FundamentalMatrixSummary] = Field(..., min_length=1, max_length=MAX_MATRICES)


class PointInTimeRow(StrictModel):
    observed_ms: BoundedMs
    published_ms: BoundedMs
    received_ms: BoundedMs


class PointInTimeAuditRequest(StrictModel):
    source_basis: AuditSourceBasis
    as_of_ms: BoundedMs
    rows: list[PointInTimeRow] = Field(..., min_length=1, max_length=MAX_ROWS)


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
    train: list[SplitSpanRow] = Field(..., min_length=1, max_length=MAX_ROWS)
    validation: list[SplitSpanRow] = Field(..., min_length=1, max_length=MAX_ROWS)

    @model_validator(mode="after")
    def _check_combined_row_limit(self) -> SplitOverlapAuditRequest:
        if len(self.train) + len(self.validation) > MAX_ROWS:
            raise ValueError(f"Combined train and validation rows cannot exceed {MAX_ROWS}")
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
    rows: list[VintageAsOfRow] = Field(..., min_length=1, max_length=MAX_ROWS)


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
    """One sub-request inside `batch_execute` / `POST /v1/batch`."""

    id: SeriesKey
    tool: SingleToolName
    params: dict[str, Any] = Field(default_factory=dict)


class BatchExecuteRequest(StrictModel):
    """Multi-request batch payload (`1..16` items) for `batch_execute` / `POST /v1/batch`."""

    requests: list[BatchItemRequest] = Field(..., min_length=1, max_length=MAX_BATCH_ITEMS)

    @model_validator(mode="after")
    def _unique_batch_ids(self) -> BatchExecuteRequest:
        ids = [item.id for item in self.requests]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate item id in BatchExecuteRequest.requests")
        return self


class BatchItemResult(StrictModel):
    """Per-item outcome returned by `batch_execute`."""

    id: SeriesKey
    tool: SingleToolName
    ok: StrictBool
    status: StrictInt
    result: dict[str, Any] | None = None
    error: str | None = None


class BatchExecuteResponse(StrictModel):
    """Aggregated response for `batch_execute` / `POST /v1/batch`."""

    total: PositiveCount
    succeeded: BoundedCount
    failed: BoundedCount
    results: list[BatchItemResult] = Field(..., min_length=1, max_length=MAX_BATCH_ITEMS)
