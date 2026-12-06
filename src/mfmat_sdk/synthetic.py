"""Deterministic synthetic fixtures and strict JSON/timestamp reference helpers.

All values in this module are synthetic test fixtures (`source_basis="synthetic"`).
Zero proprietary training code, model weights, or external market feeds are included.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
import json
from typing import Any

from .schemas import (
    FACTOR_MATRIX_SCHEMA_VERSION,
    INDEX_MACROS,
    INDEX_MICROS,
    FactorMatrixSnapshot,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
)

DEMO_AS_OF_MS = 1_750_000_000_000


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if key in out:
            raise ValueError(f"Duplicate JSON key: {key}")
        out[key] = val
    return out


def _reject_nonfinite_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant prohibited: {token}")


def decode_strict_json(raw: bytes | str) -> Any:
    """Decode UTF-8 JSON while rejecting duplicate keys and NaN/Infinity tokens."""
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_nonfinite_constant,
    )


def synthetic_factor_matrix_snapshot(*, as_of_ms: int = DEMO_AS_OF_MS) -> FactorMatrixSnapshot:
    """Return a deterministic synthetic `mfmat.factor-matrix.v1` preview snapshot."""
    return FactorMatrixSnapshot(
        schema_version=FACTOR_MATRIX_SCHEMA_VERSION,
        source_basis="synthetic",
        receipt_basis="simulated_clock",
        method="routed_affine_slopes",
        normalization="training_zscore",
        target="standardized_forward_macro_change",
        horizon_unit="release_steps",
        model_sha256="a" * 64,
        panel_sha256="b" * 64,
        as_of_ms=as_of_ms,
        training_cutoff_ms=as_of_ms - 3_600_000,
        training_rows=96,
        horizons=[1, 3, 6],
        macro_factors=list(INDEX_MACROS),
        micro_factors=list(INDEX_MICROS),
        micro_status=["observed", "stale", "missing", "observed"],
        micro_received_ms=[as_of_ms - 50, as_of_ms - 180_000, None, as_of_ms - 100],
        train_label_counts=[[92, 91, 90], [88, 87, 86], [82, 81, 80]],
        weights=[
            [
                [0.42, -0.18, 0.11, 0.09],
                [-0.15, -0.34, -0.22, -0.06],
                [0.08, 0.29, 0.44, 0.14],
            ],
            [
                [0.27, -0.12, 0.07, 0.05],
                [-0.11, -0.21, -0.16, -0.04],
                [0.05, 0.19, 0.31, 0.10],
            ],
            [
                [0.14, -0.06, 0.03, 0.02],
                [-0.05, -0.10, -0.09, -0.02],
                [0.02, 0.09, 0.17, 0.06],
            ],
        ],
    )


def synthetic_point_in_time_cases(
    *,
    as_of_ms: int = DEMO_AS_OF_MS,
) -> tuple[PointInTimeAuditRequest, PointInTimeAuditRequest]:
    """Return `(clean_request, leaky_request)` synthetic timestamp fixtures."""
    clean = PointInTimeAuditRequest(
        source_basis="synthetic",
        as_of_ms=as_of_ms,
        rows=[
            {"observed_ms": as_of_ms - 3_000, "published_ms": as_of_ms - 2_000, "received_ms": as_of_ms - 1_000},
            {"observed_ms": as_of_ms - 1_500, "published_ms": as_of_ms - 500, "received_ms": as_of_ms},
        ],
    )
    leaky = PointInTimeAuditRequest(
        source_basis="synthetic",
        as_of_ms=as_of_ms,
        rows=[
            {"observed_ms": as_of_ms - 3_000, "published_ms": as_of_ms - 2_000, "received_ms": as_of_ms - 1_000},
            {"observed_ms": as_of_ms - 1_000, "published_ms": as_of_ms - 500, "received_ms": as_of_ms + 250},
            {"observed_ms": as_of_ms - 400, "published_ms": as_of_ms - 600, "received_ms": as_of_ms - 200},
        ],
    )
    return clean, leaky


def synthetic_split_overlap_cases(
    *,
    validation_start_ms: int = DEMO_AS_OF_MS,
) -> tuple[SplitOverlapAuditRequest, SplitOverlapAuditRequest]:
    """Return `(clean_split_request, overlapping_split_request)` synthetic interval fixtures."""
    clean = SplitOverlapAuditRequest(
        source_basis="synthetic",
        validation_start_ms=validation_start_ms,
        embargo_ms=500,
        train=[
            {"decision_ms": validation_start_ms - 5_000, "outcome_ms": validation_start_ms - 1_000},
            {"decision_ms": validation_start_ms - 2_000, "outcome_ms": validation_start_ms - 501},
        ],
        validation=[
            {"decision_ms": validation_start_ms, "outcome_ms": validation_start_ms + 1_000},
            {"decision_ms": validation_start_ms + 1_000, "outcome_ms": validation_start_ms + 2_500},
        ],
    )
    leaky = SplitOverlapAuditRequest(
        source_basis="synthetic",
        validation_start_ms=validation_start_ms,
        embargo_ms=500,
        train=[
            {"decision_ms": validation_start_ms - 5_000, "outcome_ms": validation_start_ms - 1_000},
            {"decision_ms": validation_start_ms - 1_200, "outcome_ms": validation_start_ms - 300},  # embargo breach
            {"decision_ms": validation_start_ms - 800, "outcome_ms": validation_start_ms + 100},    # boundary + overlap
        ],
        validation=[
            {"decision_ms": validation_start_ms, "outcome_ms": validation_start_ms + 1_000},
        ],
    )
    return clean, leaky


def evaluate_point_in_time_local(request: PointInTimeAuditRequest | dict[str, Any]) -> PointInTimeAuditReport:
    """Evaluate the public `audit_point_in_time` arithmetic specification locally."""
    req = request if isinstance(request, PointInTimeAuditRequest) else PointInTimeAuditRequest.model_validate(request)
    invalid = 0
    future = 0
    for row in req.rows:
        if not (row.observed_ms <= row.published_ms <= row.received_ms):
            invalid += 1
        elif row.received_ms > req.as_of_ms:
            future += 1
    total = len(req.rows)
    return PointInTimeAuditReport(
        total_rows=total,
        visible_rows=total - invalid - future,
        future_rows=future,
        invalid_order_rows=invalid,
        passed=(invalid == 0 and future == 0),
    )


def evaluate_split_overlap_local(request: SplitOverlapAuditRequest | dict[str, Any]) -> SplitOverlapAuditReport:
    """Evaluate the public `audit_split_overlap` closed-interval specification locally."""
    req = request if isinstance(request, SplitOverlapAuditRequest) else SplitOverlapAuditRequest.model_validate(request)
    train_spans = [(r.decision_ms, r.outcome_ms) for r in req.train if r.decision_ms <= r.outcome_ms]
    val_spans = [(r.decision_ms, r.outcome_ms) for r in req.validation if r.decision_ms <= r.outcome_ms]

    train_starts = sorted(d for d, _ in train_spans)
    train_ends = sorted(o for _, o in train_spans)
    overlaps = sum(
        bisect_right(train_starts, outcome) - bisect_left(train_ends, decision)
        for decision, outcome in val_spans
    )
    start = req.validation_start_ms
    embargo = req.embargo_ms
    findings = {
        "invalid_train_rows": len(req.train) - len(train_spans),
        "invalid_validation_rows": len(req.validation) - len(val_spans),
        "train_boundary_rows": sum(end >= start for end in train_ends),
        "train_embargo_rows": sum(start - embargo <= end < start for end in train_ends),
        "validation_boundary_rows": sum(decision < start for decision, _ in val_spans),
        "overlap_pairs": overlaps,
    }
    return SplitOverlapAuditReport(
        train_rows=len(req.train),
        validation_rows=len(req.validation),
        **findings,
        passed=not any(findings.values()),
    )
