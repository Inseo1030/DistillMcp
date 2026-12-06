"""Clean-room Pydantic v2 wire contracts for MFMAT (Multi-Fundamental Matrix)."""
from __future__ import annotations

import math
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, model_validator

MAX_ROWS = 1000
MAX_MS = 253_402_300_799_999  # Last millisecond in UTC year 9999.
MAX_HORIZONS = 32
MAX_COUNT = 2**53 - 1
MAX_VINTAGE = 2**31 - 1
SERIES_KEY_PATTERN = r"^[A-Za-z0-9_.:-]{1,64}$"
FACTOR_MATRIX_SCHEMA_VERSION = "mfmat.factor-matrix.v1"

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
Sha256Hex = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
AuditSourceBasis = Literal["synthetic", "authorized"]
AvailabilityBasis = Literal["published", "received"]
TimestampPrecision = Literal["ms", "date"]
AuditVerdictStatus = Literal["PASS", "FAIL", "UNKNOWN"]
MatrixSourceBasis = Literal["synthetic", "operator_panel", "bls_first_release"]
ReceiptBasis = Literal["simulated_clock", "recorded_receipt", "archived_publication_time"]
MicroStatus = Literal["observed", "stale", "missing"]


class StrictModel(BaseModel):
    """Forbid extra keys, booleans masquerading as ints, and NaN/Inf floats."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CallReceipt(StrictModel):
    """Audit receipt headers returned by an MFMAT v0.3+ server on 2xx completions."""

    request_sha256: Sha256Hex | None = None
    engine_version: str | None = None
    idempotent_replay: StrictBool = False
    quota_remaining: BoundedCount | None = None
    data_retention: str | None = None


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
        """Return signed standardized slope `weights[h][m][f]` by release step and factor names."""
        try:
            h_idx = self.horizons.index(horizon)
            m_idx = self.macro_factors.index(macro_factor)
            f_idx = self.micro_factors.index(micro_factor)
        except ValueError as exc:
            raise KeyError("Requested horizon, macro_factor, or micro_factor not in snapshot axes") from exc
        return float(self.weights[h_idx][m_idx][f_idx])

    def horizon_matrix(self, horizon: int) -> dict[str, dict[str, float]]:
        """Return `{macro_factor: {micro_factor: signed_slope}}` for one release horizon."""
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
        """Flatten `weights[h][m][f]` into tidy records with explicit `+`/`-` formatted text."""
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


class PointInTimeRow(StrictModel):
    """Non-personal UTC millisecond clocks for one observation."""

    observed_ms: BoundedMs
    published_ms: BoundedMs
    received_ms: BoundedMs


class PointInTimeAuditRequest(StrictModel):
    """Input contract for `audit_point_in_time` / `POST /v1/quality/point-in-time`."""

    source_basis: AuditSourceBasis
    as_of_ms: BoundedMs
    rows: list[PointInTimeRow] = Field(..., min_length=1, max_length=MAX_ROWS)


class PointInTimeAuditReport(StrictModel):
    """Aggregate-only timestamp visibility report."""

    total_rows: BoundedCount
    visible_rows: BoundedCount
    future_rows: BoundedCount
    invalid_order_rows: BoundedCount
    passed: StrictBool


class SplitSpanRow(StrictModel):
    """Closed `[decision_ms, outcome_ms]` interval in UTC milliseconds."""

    decision_ms: BoundedMs
    outcome_ms: BoundedMs


class SplitOverlapAuditRequest(StrictModel):
    """Input contract for `audit_split_overlap` / `POST /v1/quality/split-overlap`."""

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
    """Aggregate-only train/validation boundary, embargo, and interval overlap report."""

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
    """Non-personal vintage/revision clock metadata for one `(series_key, observed_ms, vintage_seq)` entry."""

    series_key: SeriesKey
    observed_ms: BoundedMs
    vintage_seq: BoundedVintage
    published_ms: BoundedMs
    received_ms: BoundedMs
    precision: TimestampPrecision
    selected: StrictBool


class VintageAsOfAuditRequest(StrictModel):
    """Input contract for `audit_vintage_asof` / `POST /v1/quality/vintage-asof`."""

    source_basis: AuditSourceBasis
    availability_basis: AvailabilityBasis
    as_of_ms: BoundedMs
    rows: list[VintageAsOfRow] = Field(..., min_length=1, max_length=MAX_ROWS)


class VintageAsOfAuditReport(StrictModel):
    """Aggregate-only vintage revision, clock-basis, and date-precision verdict (`PASS` / `FAIL` / `UNKNOWN`)."""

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
