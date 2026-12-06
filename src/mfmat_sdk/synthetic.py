"""Deterministic synthetic fixtures and strict JSON/timestamp reference helpers.

All values in this module are synthetic test fixtures (`source_basis="synthetic"`).
Zero proprietary training code, model weights, or external market feeds are included.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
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
    VintageAsOfAuditReport,
    VintageAsOfAuditRequest,
)

DEMO_AS_OF_MS = 1_750_000_000_000
DAY_MS = 86_400_000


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


def synthetic_vintage_asof_cases() -> dict[str, VintageAsOfAuditRequest]:
    """Return canonical counterexamples S1 (published vs received), S2 (revision backfill), and S3 (date ambiguity)."""
    # 2024-02-02T09:00:00Z = 1706864400000 ms (observed 2024-01-01T00:00:00Z = 1704067200000 ms)
    obs_ms = 1_704_067_200_000
    pub_090000 = 1_706_864_400_000
    dec_090001 = 1_706_864_401_000
    rec_090002 = 1_706_864_402_000
    s1_rows = [
        {
            "series_key": "PAYEMS",
            "observed_ms": obs_ms,
            "vintage_seq": 0,
            "published_ms": pub_090000,
            "received_ms": rec_090002,
            "precision": "ms",
            "selected": True,
        }
    ]
    day_midnight = (dec_090001 // DAY_MS) * DAY_MS
    return {
        "s1_published_pass": VintageAsOfAuditRequest(
            source_basis="synthetic",
            availability_basis="published",
            as_of_ms=dec_090001,
            rows=s1_rows,
        ),
        "s1_received_fail": VintageAsOfAuditRequest(
            source_basis="synthetic",
            availability_basis="received",
            as_of_ms=dec_090001,
            rows=s1_rows,
        ),
        "s2_future_revision_fail": VintageAsOfAuditRequest(
            source_basis="synthetic",
            availability_basis="received",
            as_of_ms=dec_090001 + 60_000,
            rows=[
                {
                    "series_key": "PAYEMS",
                    "observed_ms": obs_ms,
                    "vintage_seq": 0,
                    "published_ms": pub_090000,
                    "received_ms": rec_090002,
                    "precision": "ms",
                    "selected": False,
                },
                {
                    "series_key": "PAYEMS",
                    "observed_ms": obs_ms,
                    "vintage_seq": 1,
                    "published_ms": pub_090000 + 30 * DAY_MS,
                    "received_ms": pub_090000 + 30 * DAY_MS + 1_000,
                    "precision": "ms",
                    "selected": True,
                },
            ],
        ),
        "s3_date_precision_unknown": VintageAsOfAuditRequest(
            source_basis="synthetic",
            availability_basis="published",
            as_of_ms=dec_090001,
            rows=[
                {
                    "series_key": "MACRO_DAILY_VINTAGE",
                    "observed_ms": obs_ms,
                    "vintage_seq": 0,
                    "published_ms": day_midnight,
                    "received_ms": day_midnight,
                    "precision": "date",
                    "selected": True,
                }
            ],
        ),
    }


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


def evaluate_vintage_asof_local(request: VintageAsOfAuditRequest | dict[str, Any]) -> VintageAsOfAuditReport:
    """Evaluate the public `audit_vintage_asof` clock-basis, revision, and precision rules locally."""
    req = request if isinstance(request, VintageAsOfAuditRequest) else VintageAsOfAuditRequest.model_validate(request)
    cutoff = req.as_of_ms
    cutoff_day = cutoff // DAY_MS

    invalid = 0
    seen_vintages: set[tuple[str, int, int]] = set()
    selected_groups: set[tuple[str, int]] = set()
    groups: dict[tuple[str, int], list[tuple[int, int, str, bool]]] = defaultdict(list)

    for row in req.rows:
        key = (row.series_key, row.observed_ms, row.vintage_seq)
        group_key = (row.series_key, row.observed_ms)
        if (
            not (row.observed_ms <= row.published_ms <= row.received_ms)
            or key in seen_vintages
            or (row.selected and group_key in selected_groups)
        ):
            invalid += 1
            continue
        seen_vintages.add(key)
        if row.selected:
            selected_groups.add(group_key)
        avail_ms = row.published_ms if req.availability_basis == "published" else row.received_ms
        groups[group_key].append((row.vintage_seq, avail_ms, row.precision, row.selected))

    selected_rows = 0
    visible_selected = 0
    future_rows = 0
    future_revision_rows = 0
    superseded_rows = 0
    ambiguous_rows = 0

    for entries in groups.values():
        min_vintage = min(v for v, _, _, _ in entries)
        unambiguous_vintages = [
            v for v, avail, prec, _ in entries
            if avail <= cutoff and (prec == "ms" or avail // DAY_MS < cutoff_day)
        ]
        latest_unambiguous = max(unambiguous_vintages) if unambiguous_vintages else None

        for vintage, avail, prec, selected in entries:
            if not selected:
                continue
            selected_rows += 1
            if avail > cutoff:
                future_rows += 1
                if vintage > min_vintage:
                    future_revision_rows += 1
            elif latest_unambiguous is not None and vintage < latest_unambiguous:
                superseded_rows += 1
            elif prec == "date" and avail // DAY_MS == cutoff_day:
                ambiguous_rows += 1
            else:
                visible_selected += 1

    if selected_rows == 0 or invalid > 0 or future_rows > 0 or superseded_rows > 0:
        status = "FAIL"
    elif ambiguous_rows > 0:
        status = "UNKNOWN"
    else:
        status = "PASS"

    return VintageAsOfAuditReport(
        total_rows=len(req.rows),
        selected_rows=selected_rows,
        visible_selected_rows=visible_selected,
        invalid_rows=invalid,
        future_rows=future_rows,
        future_revision_rows=future_revision_rows,
        superseded_revision_rows=superseded_rows,
        ambiguous_precision_rows=ambiguous_rows,
        status=status,
        passed=(status == "PASS"),
    )
