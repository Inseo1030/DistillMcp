"""Deterministic synthetic fixtures and strict JSON/timestamp reference helpers.

All values in this module are 100% synthetic test fixtures (`source_basis="synthetic"`).
Zero proprietary training code, model weights, or internal training datasets are included.
"""
from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import defaultdict
import hashlib
import json
import math
from typing import Any

from .schemas import (
    DYNAMICS_EXPLANATION_SCHEMA_VERSION,
    FACTOR_MATRIX_SCHEMA_VERSION,
    FUNDAMENTAL_MATRIX_SCHEMA_VERSION,
    INDEX_MACROS,
    INDEX_MICROS,
    MANDATORY_AI_DISCLAIMER,
    MULTI_DYNAMICS_SCHEMA_VERSION,
    CustomerPanelInput,
    DynamicsDisclaimer,
    DynamicsExplanationRequest,
    DynamicsExplanationResponse,
    DynamicsHighlightItem,
    EpochContrastView,
    ExcludedDriverItem,
    FactorMatrixSnapshot,
    FundamentalMatrixQueryRequest,
    FundamentalMatrixQueryResponse,
    FundamentalMatrixSummary,
    FundamentalMatrixView,
    MultiDynamicsIndexItem,
    MultiDynamicsQueryRequest,
    MultiDynamicsQueryResponse,
    MultiDynamicsView,
    PointInTimeAuditReport,
    PointInTimeAuditRequest,
    SplitOverlapAuditReport,
    SplitOverlapAuditRequest,
    VintageAsOfAuditReport,
    VintageAsOfAuditRequest,
)

DEMO_AS_OF_MS = 1_750_000_000_000
DAY_MS = 86_400_000


class PreviewModelAccessError(PermissionError):
    """Raised when a `release_stage='preview'` model is queried without preview access."""


def _quantize4(val: float | int) -> float:
    num = float(val)
    if abs(num) < 1e-4:
        return 0.0
    rounded = round(num, 4)
    return 0.0 if rounded == 0.0 else rounded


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
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(
        text,
        object_pairs_hook=_reject_duplicate_keys,
        parse_constant=_reject_nonfinite_constant,
    )


def synthetic_factor_matrix_snapshot(*, as_of_ms: int = DEMO_AS_OF_MS) -> FactorMatrixSnapshot:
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


def synthetic_fundamental_catalog(*, as_of_ms: int = DEMO_AS_OF_MS) -> list[FundamentalMatrixView]:
    universe = ["yield_change_index", "liquidity_index", "flow_imbalance", "funding_rate"]
    corr_h1 = [
        [1.0, -0.35, 0.42, 0.18],
        [-0.35, 1.0, -0.28, -0.12],
        [0.42, -0.28, 1.0, 0.31],
        [0.18, -0.12, 0.31, 1.0],
    ]
    return [
        FundamentalMatrixView(
            schema_version=FUNDAMENTAL_MATRIX_SCHEMA_VERSION,
            matrix_id="synth_macro_to_micro",
            release_stage="ga",
            relation_type="macro_to_micro_slope",
            source_basis="synthetic",
            receipt_basis="simulated_clock",
            model_sha256="c" * 64,
            panel_sha256="b" * 64,
            as_of_ms=as_of_ms,
            training_cutoff_ms=as_of_ms - 3_600_000,
            training_rows=96,
            horizons=[1, 3],
            row_factors=list(INDEX_MICROS),
            col_factors=list(INDEX_MACROS),
            col_status=["observed", "observed", "observed"],
            col_received_ms=[as_of_ms - 20, as_of_ms - 30, as_of_ms - 10],
            sample_counts=[[92, 92, 92, 92], [88, 88, 88, 88]],
            values=[
                [
                    [0.36, -0.22, -0.14],
                    [-0.19, -0.41, 0.33],
                    [0.12, -0.27, 0.46],
                    [0.28, 0.15, -0.09],
                ],
                [
                    [0.18, -0.11, -0.07],
                    [-0.09, -0.21, 0.17],
                    [0.06, -0.14, 0.24],
                    [0.14, 0.08, -0.04],
                ],
            ],
        ),
        FundamentalMatrixView(
            schema_version=FUNDAMENTAL_MATRIX_SCHEMA_VERSION,
            matrix_id="synth_fundamental_corr",
            release_stage="ga",
            relation_type="pairwise_correlation",
            source_basis="synthetic",
            receipt_basis="simulated_clock",
            model_sha256="d" * 64,
            panel_sha256="b" * 64,
            as_of_ms=as_of_ms,
            training_cutoff_ms=as_of_ms - 3_600_000,
            training_rows=96,
            horizons=[1],
            row_factors=universe,
            col_factors=universe,
            col_status=["observed", "observed", "observed", "observed"],
            col_received_ms=[as_of_ms - 20, as_of_ms - 30, as_of_ms - 50, as_of_ms - 100],
            sample_counts=[[94, 94, 94, 94]],
            values=[corr_h1],
        ),
        FundamentalMatrixView(
            schema_version=FUNDAMENTAL_MATRIX_SCHEMA_VERSION,
            matrix_id="nextgen_cross_preview_v2",
            release_stage="preview",
            relation_type="cross_fundamental_slope",
            source_basis="synthetic",
            receipt_basis="simulated_clock",
            model_sha256="e" * 64,
            panel_sha256="b" * 64,
            as_of_ms=as_of_ms,
            training_cutoff_ms=as_of_ms - 3_600_000,
            training_rows=96,
            horizons=[1, 6],
            row_factors=universe,
            col_factors=universe,
            col_status=["observed", "observed", "observed", "observed"],
            col_received_ms=[as_of_ms - 20, as_of_ms - 30, as_of_ms - 50, as_of_ms - 100],
            sample_counts=[[92, 92, 92, 92], [82, 82, 82, 82]],
            values=[
                [
                    [0.48, -0.21, 0.29, 0.11],
                    [-0.17, 0.52, -0.18, -0.07],
                    [0.31, -0.19, 0.44, 0.16],
                    [0.14, 0.08, 0.22, 0.39],
                ],
                [
                    [0.21, -0.09, 0.13, 0.05],
                    [-0.08, 0.25, -0.08, -0.03],
                    [0.15, -0.09, 0.20, 0.07],
                    [0.06, 0.04, 0.10, 0.18],
                ],
            ],
        ),
    ]


def synthetic_multi_dynamics_catalog(*, as_of_ms: int = DEMO_AS_OF_MS) -> list[MultiDynamicsView]:
    """Return synthetic multi-scale (`intraday`..`quarterly`), `macro:macro`, `micro:micro` & epoch-contrast views."""
    macros = list(INDEX_MACROS)
    micros = ["flow_imbalance", "spread_bps", "funding_rate"]
    return [
        MultiDynamicsView(
            schema_version=MULTI_DYNAMICS_SCHEMA_VERSION,
            view_id="synth_macro_macro_daily_prior",
            release_stage="ga",
            domain_pair="macro_to_macro",
            dynamics_type="directional_slope",
            scale="daily",
            context_regime="baseline",
            epoch_id="epoch_prior",
            as_of_ms=as_of_ms - 30 * DAY_MS,
            quantization_decimals=4,
            data_disclosure="synthetic_preview_fixture",
            attestation_id="1" * 64,
            horizons=[1, 3],
            target_factors=macros,
            driver_factors=macros,
            driver_status=["observed", "observed", "observed"],
            values=[
                [[0.30, -0.12, 0.05], [-0.20, 0.40, -0.15], [0.10, -0.25, 0.35]],
                [[0.15, -0.06, 0.02], [-0.10, 0.22, -0.08], [0.05, -0.12, 0.18]],
            ],
        ),
        MultiDynamicsView(
            schema_version=MULTI_DYNAMICS_SCHEMA_VERSION,
            view_id="synth_macro_macro_daily_current",
            release_stage="ga",
            domain_pair="macro_to_macro",
            dynamics_type="directional_slope",
            scale="daily",
            context_regime="baseline",
            epoch_id="epoch_current",
            as_of_ms=as_of_ms,
            quantization_decimals=4,
            data_disclosure="synthetic_preview_fixture",
            attestation_id="2" * 64,
            horizons=[1, 3],
            target_factors=macros,
            driver_factors=macros,
            driver_status=["observed", "observed", "observed"],
            values=[
                [[0.45, -0.22, 0.14], [-0.28, 0.32, -0.24], [0.18, -0.34, 0.48]],
                [[0.22, -0.11, 0.07], [-0.14, 0.16, -0.12], [0.09, -0.18, 0.25]],
            ],
        ),
        MultiDynamicsView(
            schema_version=MULTI_DYNAMICS_SCHEMA_VERSION,
            view_id="synth_micro_micro_intraday_stress",
            release_stage="ga",
            domain_pair="micro_to_micro",
            dynamics_type="dispersion_coupling",
            scale="intraday",
            context_regime="stress_volatility",
            epoch_id="epoch_current",
            as_of_ms=as_of_ms,
            quantization_decimals=4,
            data_disclosure="synthetic_preview_fixture",
            attestation_id="3" * 64,
            horizons=[1],
            target_factors=micros,
            driver_factors=micros,
            driver_status=["observed", "observed", "observed"],
            values=[
                [[0.62, 0.41, 0.29], [0.38, 0.71, 0.33], [0.24, 0.30, 0.55]],
            ],
        ),
        MultiDynamicsView(
            schema_version=MULTI_DYNAMICS_SCHEMA_VERSION,
            view_id="nextgen_quarterly_preview_v3",
            release_stage="preview",
            domain_pair="cross_domain",
            dynamics_type="lead_lag_elasticity",
            scale="quarterly",
            context_regime="tightening",
            epoch_id="epoch_current",
            as_of_ms=as_of_ms,
            quantization_decimals=4,
            data_disclosure="synthetic_preview_fixture",
            attestation_id="4" * 64,
            horizons=[1, 2],
            target_factors=macros,
            driver_factors=micros,
            driver_status=["observed", "observed", "observed"],
            values=[
                [[0.31, -0.19, 0.14], [-0.27, -0.33, 0.09], [0.22, 0.37, 0.18]],
                [[0.16, -0.09, 0.07], [-0.13, -0.17, 0.04], [0.11, 0.19, 0.09]],
            ],
        ),
    ]


def _slice_multi_dynamics(
    item: MultiDynamicsView,
    *,
    horizons: list[int] | None,
    target_factors: list[str] | None,
    driver_factors: list[str] | None,
) -> MultiDynamicsView:
    h_idx = list(range(len(item.horizons))) if horizons is None else [item.horizons.index(h) for h in horizons]
    t_idx = list(range(len(item.target_factors))) if target_factors is None else [item.target_factors.index(f) for f in target_factors]
    d_idx = list(range(len(item.driver_factors))) if driver_factors is None else [item.driver_factors.index(f) for f in driver_factors]
    raw = item.model_dump()
    return MultiDynamicsView.model_validate({
        **raw,
        "horizons": [item.horizons[i] for i in h_idx],
        "target_factors": [item.target_factors[i] for i in t_idx],
        "driver_factors": [item.driver_factors[i] for i in d_idx],
        "driver_status": [item.driver_status[i] for i in d_idx],
        "values": [
            [[_quantize4(item.values[hi][ti][di]) for di in d_idx] for ti in t_idx]
            for hi in h_idx
        ],
    })


def query_multi_dynamics_local(
    request: MultiDynamicsQueryRequest | dict[str, Any] | None = None,
    *,
    catalog: list[MultiDynamicsView] | None = None,
    allow_preview: bool = True,
) -> MultiDynamicsQueryResponse:
    """Evaluate `query_multi_dynamics` locally across scales, contexts, and epoch contrasts."""
    req = (
        MultiDynamicsQueryRequest()
        if request is None
        else (
            request
            if isinstance(request, MultiDynamicsQueryRequest)
            else MultiDynamicsQueryRequest.model_validate(request)
        )
    )
    views = synthetic_multi_dynamics_catalog() if catalog is None else catalog
    if not views:
        raise ValueError("Empty multi-dynamics catalog")

    matches: list[MultiDynamicsView] = []
    preview_blocked = False
    for entry in views:
        if req.view_id is not None and entry.view_id != req.view_id:
            continue
        if req.domain_pair is not None and entry.domain_pair != req.domain_pair:
            continue
        if req.dynamics_type is not None and entry.dynamics_type != req.dynamics_type:
            continue
        if req.scales is not None and entry.scale not in req.scales:
            continue
        if req.context_regime is not None and entry.context_regime != req.context_regime:
            continue
        if req.epoch_id is not None and entry.epoch_id != req.epoch_id:
            continue
        if entry.release_stage == "preview" and not allow_preview:
            preview_blocked = True
            if req.view_id is not None:
                raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
            continue
        matches.append(entry)

    if not matches:
        if preview_blocked:
            raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
        raise ValueError("No multi-dynamics view matches requested filters")

    out_views: list[MultiDynamicsView] = []
    for item in matches[: req.max_views]:
        sliced = _slice_multi_dynamics(
            item,
            horizons=req.horizons,
            target_factors=req.target_factors,
            driver_factors=req.driver_factors,
        )
        contrast: EpochContrastView | None = None
        if req.compare_epoch_id is not None:
            candidates = [
                v for v in views
                if v.epoch_id == req.compare_epoch_id
                and v.domain_pair == sliced.domain_pair
                and v.dynamics_type == sliced.dynamics_type
                and v.scale == sliced.scale
                and v.context_regime == sliced.context_regime
            ]
            if not candidates:
                raise ValueError("No compatible baseline view found for compare_epoch_id")
            base_src = candidates[0]
            if base_src.release_stage == "preview" and not allow_preview:
                raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
            base_sliced = _slice_multi_dynamics(
                base_src,
                horizons=sliced.horizons,
                target_factors=sliced.target_factors,
                driver_factors=sliced.driver_factors,
            )
            deltas = []
            max_abs = 0.0
            for c_mat, b_mat in zip(sliced.values, base_sliced.values, strict=True):
                d_mat = []
                for c_row, b_row in zip(c_mat, b_mat, strict=True):
                    d_row = []
                    for cv, bv in zip(c_row, b_row, strict=True):
                        df = _quantize4(float(cv) - float(bv))
                        if abs(df) > max_abs:
                            max_abs = abs(df)
                        d_row.append(df)
                    d_mat.append(d_row)
                deltas.append(d_mat)
            contrast = EpochContrastView(
                baseline_view_id=base_sliced.view_id,
                baseline_epoch_id=base_sliced.epoch_id,
                baseline_as_of_ms=base_sliced.as_of_ms,
                baseline_values=base_sliced.values,
                delta_values=deltas,
                max_abs_delta=_quantize4(max_abs),
            )
        out_views.append(sliced.model_copy(update={"epoch_contrast": contrast}))

    idx_items = [
        MultiDynamicsIndexItem(
            view_id=e.view_id,
            release_stage=e.release_stage,
            domain_pair=e.domain_pair,
            dynamics_type=e.dynamics_type,
            scale=e.scale,
            context_regime=e.context_regime,
            epoch_id=e.epoch_id,
            as_of_ms=e.as_of_ms,
            accessible=(e.release_stage == "ga" or allow_preview),
        )
        for e in views
    ]
    return MultiDynamicsQueryResponse(
        matched_views=out_views,
        catalog_index=idx_items,
        disclaimer=DynamicsDisclaimer(**MANDATORY_AI_DISCLAIMER),
    )


def _evidence_id(view_id: str, attestation_id: str, horizon: int, target: str, driver: str) -> str:
    raw = f"{view_id}:{attestation_id}:{horizon}:{target}:{driver}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


_SCALE_DEFAULT_MAX_AGE_MS: dict[str, int] = {
    "intraday": 2 * DAY_MS,
    "daily": 7 * DAY_MS,
    "weekly": 21 * DAY_MS,
    "monthly": 62 * DAY_MS,
    "quarterly": 140 * DAY_MS,
    "release_steps": 62 * DAY_MS,
}


def _byod_pair_stat(
    xs: list[float | None],
    ys: list[float | None],
    *,
    dynamics_type: str,
    lag: int,
) -> tuple[float, int]:
    n_total = len(xs)
    pairs: list[tuple[float, float]] = []
    if dynamics_type == "pairwise_correlation":
        step = max(1, lag)
        for idx in range(step - 1, n_total):
            if step == 1:
                xv, yv = xs[idx], ys[idx]
            else:
                win_x = xs[idx - step + 1 : idx + 1]
                win_y = ys[idx - step + 1 : idx + 1]
                if any(v is None for v in win_x) or any(v is None for v in win_y):
                    continue
                xv = sum(float(v) for v in win_x if v is not None) / math.sqrt(float(step))
                yv = sum(float(v) for v in win_y if v is not None) / math.sqrt(float(step))
            if xv is not None and yv is not None:
                pairs.append((float(xv), float(yv)))
    else:
        if lag >= n_total:
            return 0.0, 0
        for idx in range(lag, n_total):
            xv = xs[idx - lag]
            yv = ys[idx]
            if xv is not None and yv is not None:
                pairs.append((float(xv), float(yv)))
    m = len(pairs)
    if m < 3:
        return 0.0, m
    mx = sum(p[0] for p in pairs) / float(m)
    my = sum(p[1] for p in pairs) / float(m)
    vx = sum((p[0] - mx) ** 2 for p in pairs)
    vy = sum((p[1] - my) ** 2 for p in pairs)
    if vx <= 1e-18 or vy <= 1e-18:
        return 0.0, m
    cov = sum((p[0] - mx) * (p[1] - my) for p in pairs)
    corr = max(-1.0, min(1.0, cov / math.sqrt(vx * vy)))
    if dynamics_type == "pairwise_correlation":
        return corr, m
    return corr / 1.05, m


def _build_byod_ephemeral_views(
    panel: CustomerPanelInput,
    *,
    as_of_ms: int | None,
    compare_as_of_ms: int | None,
    domain_pair: str,
    dynamics_type: str,
    context_regime: str,
    horizon: int,
) -> tuple[list[MultiDynamicsView], int]:
    default_max_age = _SCALE_DEFAULT_MAX_AGE_MS[panel.scale]
    factors = [spec.factor for spec in panel.series]
    units_by_factor = {spec.factor: spec.unit.strip() for spec in panel.series}
    max_age_by_factor = {
        spec.factor: (default_max_age if spec.max_age_ms is None else spec.max_age_ms)
        for spec in panel.series
    }
    by_factor: dict[str, list[tuple[int, int, int, int, float | None]]] = {f: [] for f in factors}
    for obs in panel.observations:
        by_factor[obs.factor].append(
            (
                obs.observed_ms,
                obs.published_ms,
                obs.received_ms,
                obs.revision,
                None if obs.value is None else float(obs.value),
            )
        )
    effective_as_of = panel.decisions_ms[-1] if as_of_ms is None else as_of_ms

    def _one_cutoff(cutoff: int, view_id: str, epoch_id: str) -> tuple[MultiDynamicsView, int]:
        active_decisions = [d for d in panel.decisions_ms if d <= cutoff]
        if len(active_decisions) < 4:
            raise ValueError("At least 4 customer_panel decision points required at or before cutoff")
        aligned: dict[str, list[float | None]] = {}
        statuses: list[str] = []
        digest = hashlib.sha256()
        digest.update(
            json.dumps(
                {
                    "rights_basis": panel.rights_basis,
                    "scale": panel.scale,
                    "cutoff": cutoff,
                    "horizon": horizon,
                    "units": units_by_factor,
                    "decisions": active_decisions,
                },
                sort_keys=True,
                separators=(",", ":"),
            ).encode("utf-8")
        )
        for f_name in factors:
            all_rows = by_factor[f_name]
            series_grid: list[float | None] = []
            latest_rec: int | None = None
            latest_val: float | None = None
            for d_clock in active_decisions:
                by_obs: dict[int, tuple[int, int, float | None]] = {}
                for o_ms, _p_ms, r_ms, rev, v_num in all_rows:
                    if r_ms <= d_clock and o_ms <= d_clock:
                        prev_entry = by_obs.get(o_ms)
                        if prev_entry is None or (rev, r_ms) >= (prev_entry[0], prev_entry[1]):
                            by_obs[o_ms] = (rev, r_ms, v_num)
                if not by_obs:
                    series_grid.append(None)
                    continue
                latest_obs_ms = max(by_obs)
                best_rev, best_rec, best_val = by_obs[latest_obs_ms]
                if d_clock == active_decisions[-1]:
                    latest_rec = best_rec
                    latest_val = best_val
                    digest.update(f"{f_name}:{latest_obs_ms}:{best_rev}:{best_rec}:{best_val}\n".encode("utf-8"))
                if best_val is None or (d_clock - best_rec) > max_age_by_factor[f_name]:
                    series_grid.append(None)
                else:
                    series_grid.append(best_val)
            aligned[f_name] = series_grid
            if latest_rec is None or latest_val is None:
                statuses.append("missing")
            elif (cutoff - latest_rec) > max_age_by_factor[f_name]:
                statuses.append("stale")
            else:
                statuses.append("observed")

        mat: list[list[float]] = []
        min_pair_samples = len(active_decisions)
        for r_i, t_factor in enumerate(factors):
            row_vals: list[float] = []
            for c_i, d_factor in enumerate(factors):
                if r_i == c_i and dynamics_type == "pairwise_correlation":
                    row_vals.append(1.0)
                    continue
                coef, n_used = _byod_pair_stat(
                    aligned[d_factor],
                    aligned[t_factor],
                    dynamics_type=dynamics_type,
                    lag=horizon,
                )
                if r_i != c_i:
                    min_pair_samples = min(min_pair_samples, n_used)
                row_vals.append(_quantize4(coef))
            mat.append(row_vals)
        if dynamics_type == "pairwise_correlation":
            for i in range(len(factors)):
                for j in range(i + 1, len(factors)):
                    sym = _quantize4(0.5 * (mat[i][j] + mat[j][i]))
                    mat[i][j] = sym
                    mat[j][i] = sym
        return (
            MultiDynamicsView.model_validate(
                {
                    "schema_version": MULTI_DYNAMICS_SCHEMA_VERSION,
                    "view_id": view_id,
                    "release_stage": "preview",
                    "domain_pair": domain_pair,
                    "dynamics_type": dynamics_type,
                    "scale": panel.scale,
                    "context_regime": context_regime,
                    "epoch_id": epoch_id,
                    "as_of_ms": cutoff,
                    "quantization_decimals": 4,
                    "data_disclosure": "public_stats_validation_only",
                    "attestation_id": digest.hexdigest(),
                    "horizons": [horizon],
                    "target_factors": list(factors),
                    "driver_factors": list(factors),
                    "driver_status": statuses,
                    "values": [mat],
                }
            ),
            min_pair_samples,
        )

    cur_view, min_samples = _one_cutoff(effective_as_of, "byod_ephemeral_current", "epoch_current")
    out = [cur_view]
    if compare_as_of_ms is not None:
        prior_view, _ = _one_cutoff(compare_as_of_ms, "byod_ephemeral_prior", "epoch_prior")
        out.append(prior_view)
    return out, min_samples


def explain_multi_dynamics_local(
    request: DynamicsExplanationRequest | dict[str, Any] | None = None,
    *,
    catalog: list[MultiDynamicsView] | None = None,
    allow_preview: bool = True,
) -> DynamicsExplanationResponse:
    """Deterministic grounded explanation for frozen multi-dynamics views or ephemeral BYOD panels."""
    req = (
        DynamicsExplanationRequest()
        if request is None
        else (
            request
            if isinstance(request, DynamicsExplanationRequest)
            else DynamicsExplanationRequest.model_validate(request)
        )
    )
    is_byod = req.customer_panel is not None
    byod_min_samples = 0
    eff_epoch_id = req.epoch_id
    eff_compare_epoch_id = req.compare_epoch_id
    if is_byod and req.customer_panel is not None:
        if not allow_preview:
            raise PreviewModelAccessError("BYOD customer panel analysis requires design-partner or preview-enabled tier.")
        eff_domain = req.domain_pair if req.domain_pair is not None else "cross_domain"
        eff_dtype = req.dynamics_type if req.dynamics_type is not None else "pairwise_correlation"
        if eff_dtype not in ("pairwise_correlation", "lead_lag_elasticity", "directional_slope"):
            raise ValueError("customer_panel supports pairwise_correlation, lead_lag_elasticity, or directional_slope")
        eff_regime = req.context_regime if req.context_regime is not None else "baseline"
        eff_horizon = 1 if req.horizon is None else req.horizon
        views, byod_min_samples = _build_byod_ephemeral_views(
            req.customer_panel,
            as_of_ms=req.as_of_ms,
            compare_as_of_ms=req.compare_as_of_ms,
            domain_pair=eff_domain,
            dynamics_type=eff_dtype,
            context_regime=eff_regime,
            horizon=eff_horizon,
        )
        if req.compare_as_of_ms is not None and eff_compare_epoch_id is None:
            eff_compare_epoch_id = "epoch_prior"
        if eff_epoch_id is None:
            eff_epoch_id = "epoch_current"
    else:
        views = synthetic_multi_dynamics_catalog() if catalog is None else catalog
        if not views:
            raise ValueError("Empty multi-dynamics catalog")

    matches: list[MultiDynamicsView] = []
    preview_blocked = False
    cutoff_blocked = False
    for entry in views:
        if req.view_id is not None and entry.view_id != req.view_id:
            continue
        if req.domain_pair is not None and entry.domain_pair != req.domain_pair:
            continue
        if req.dynamics_type is not None and entry.dynamics_type != req.dynamics_type:
            continue
        if req.scale is not None and entry.scale != req.scale:
            continue
        if req.context_regime is not None and entry.context_regime != req.context_regime:
            continue
        if eff_epoch_id is not None and entry.epoch_id != eff_epoch_id:
            continue
        if entry.release_stage == "preview" and not allow_preview:
            preview_blocked = True
            if req.view_id is not None:
                raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
            continue
        if not is_byod and req.as_of_ms is not None and entry.as_of_ms > req.as_of_ms:
            cutoff_blocked = True
            if req.view_id is not None:
                raise ValueError("Requested view exceeds as_of_ms cutoff")
            continue
        matches.append(entry)

    if not matches:
        if preview_blocked and not cutoff_blocked:
            raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
        raise ValueError("No multi-dynamics view matches the requested filters")

    primary = matches[0]
    chosen_horizon = primary.horizons[0] if req.horizon is None else req.horizon
    if chosen_horizon not in primary.horizons:
        raise ValueError("Requested horizon not in view")

    sliced_cur = _slice_multi_dynamics(
        primary,
        horizons=[chosen_horizon],
        target_factors=req.target_factors,
        driver_factors=req.driver_factors,
    )

    baseline_sliced: MultiDynamicsView | None = None
    if req.compare_view_id is not None or eff_compare_epoch_id is not None:
        if req.compare_view_id is not None:
            comp_candidates = [v for v in views if v.view_id == req.compare_view_id]
            if not comp_candidates:
                raise ValueError("Unknown compare_view_id")
            comp_src = comp_candidates[0]
            if eff_compare_epoch_id is not None and comp_src.epoch_id != eff_compare_epoch_id:
                raise ValueError("compare_view_id does not match compare_epoch_id")
        else:
            comp_candidates = [
                v
                for v in views
                if v.epoch_id == eff_compare_epoch_id
                and v.domain_pair == sliced_cur.domain_pair
                and v.dynamics_type == sliced_cur.dynamics_type
                and v.scale == sliced_cur.scale
                and v.context_regime == sliced_cur.context_regime
            ]
            if not comp_candidates:
                raise ValueError("No compatible baseline view found for compare_epoch_id")
            comp_src = comp_candidates[0]

        if comp_src.release_stage == "preview" and not allow_preview:
            raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
        if comp_src.as_of_ms >= sliced_cur.as_of_ms:
            raise ValueError("Comparison view must have an earlier as_of_ms than the primary view")
        if not is_byod and req.as_of_ms is not None and comp_src.as_of_ms > req.as_of_ms:
            raise ValueError("Comparison view exceeds as_of_ms cutoff")

        baseline_sliced = _slice_multi_dynamics(
            comp_src,
            horizons=[chosen_horizon],
            target_factors=sliced_cur.target_factors,
            driver_factors=sliced_cur.driver_factors,
        )

    targets = sliced_cur.target_factors
    drivers = sliced_cur.driver_factors
    cur_status = sliced_cur.driver_status
    base_status = baseline_sliced.driver_status if baseline_sliced is not None else cur_status

    excluded_drivers: list[ExcludedDriverItem] = []
    excluded_set: set[str] = set()
    for d_name, st_cur, st_base in zip(drivers, cur_status, base_status, strict=True):
        bad_st = st_cur if st_cur != "observed" else (st_base if st_base != "observed" else None)
        if bad_st is not None:
            excluded_set.add(d_name)
            excluded_drivers.append(ExcludedDriverItem(driver_factor=d_name, status=bad_st))

    cur_mat = sliced_cur.values[0]
    base_mat = baseline_sliced.values[0] if baseline_sliced is not None else None
    is_corr = sliced_cur.dynamics_type == "pairwise_correlation"
    seen_undirected: set[tuple[str, str]] = set()

    items: list[DynamicsHighlightItem] = []
    sq_energy = 0.0
    dtype_label = sliced_cur.dynamics_type
    for r_i, t_name in enumerate(targets):
        for c_i, d_name in enumerate(drivers):
            if d_name in excluded_set or t_name == d_name:
                continue
            if is_corr:
                pair_key = (t_name, d_name) if t_name < d_name else (d_name, t_name)
                if pair_key in seen_undirected:
                    continue
                seen_undirected.add(pair_key)

            val = _quantize4(cur_mat[r_i][c_i])
            prior_val = _quantize4(base_mat[r_i][c_i]) if base_mat is not None else None
            delta_val = _quantize4(val - prior_val) if prior_val is not None else None
            flipped = bool(
                prior_val is not None
                and abs(prior_val) >= 0.05
                and abs(val) >= 0.05
                and (prior_val * val) < 0.0
            )
            sq_energy += val * val
            direction = "positive" if val > 0.0 else ("negative" if val < 0.0 else "neutral")
            if prior_val is not None and delta_val is not None:
                flip_ko = " (부호 반전 관측)" if flipped else ""
                flip_en = " (sign flip observed)" if flipped else ""
                summary_ko = (
                    f"'{d_name}' 대비 '{t_name}'의 {dtype_label} 추정 계수는 이전 {prior_val:+.4f}에서 "
                    f"{val:+.4f}로 변화했습니다 (delta={delta_val:+.4f}, horizon={chosen_horizon}){flip_ko}."
                )
                summary_en = (
                    f"Estimated {dtype_label} for '{t_name}' vs '{d_name}' moved from {prior_val:+.4f} to "
                    f"{val:+.4f} (delta={delta_val:+.4f}, horizon={chosen_horizon}){flip_en}."
                )
            else:
                summary_ko = (
                    f"'{d_name}' 대비 '{t_name}'의 {dtype_label} 추정 계수는 {val:+.4f}로 관측되었습니다 "
                    f"(horizon={chosen_horizon})."
                )
                summary_en = (
                    f"Observed estimated {dtype_label} of {val:+.4f} for '{t_name}' relative to driver "
                    f"'{d_name}' (horizon={chosen_horizon})."
                )
            items.append(
                DynamicsHighlightItem(
                    evidence_id=_evidence_id(
                        sliced_cur.view_id,
                        sliced_cur.attestation_id,
                        chosen_horizon,
                        t_name,
                        d_name,
                    ),
                    target_factor=t_name,
                    driver_factor=d_name,
                    direction=direction,
                    value=val,
                    prior_value=prior_val,
                    delta_value=delta_val,
                    sign_flipped=flipped,
                    summary_ko=summary_ko,
                    summary_en=summary_en,
                )
            )

    observed_count = len(items)
    rms_coupling = _quantize4(math.sqrt(sq_energy / max(1, observed_count)))
    positives = sorted(
        (x for x in items if x.value > 0.0),
        key=lambda x: (-x.value, x.target_factor, x.driver_factor),
    )[: req.top_k]
    negatives = sorted(
        (x for x in items if x.value < 0.0),
        key=lambda x: (x.value, x.target_factor, x.driver_factor),
    )[: req.top_k]

    if baseline_sliced is not None:
        epoch_shifts = sorted(
            items,
            key=lambda x: (-abs(x.delta_value or 0.0), -abs(x.value), x.target_factor, x.driver_factor),
        )[: req.top_k]
        sign_flips = sorted(
            (x for x in items if x.sign_flipped),
            key=lambda x: (-abs(x.delta_value or 0.0), x.target_factor, x.driver_factor),
        )[: req.top_k]
        selected_highlights = sorted(
            items,
            key=lambda x: (-(abs(x.delta_value or 0.0) + abs(x.value)), x.target_factor, x.driver_factor),
        )[: req.top_k]
    else:
        epoch_shifts = []
        sign_flips = []
        selected_highlights = sorted(
            items,
            key=lambda x: (-abs(x.value), x.target_factor, x.driver_factor),
        )[: req.top_k]

    limitations = [
        "All matrix coefficients are approximate statistical estimates quantized to 4 decimals with a 1e-4 deadband; correlation does not establish causal allocation.",
        "Self-pairs and reciprocal correlation duplicates are omitted from pairwise rankings.",
    ]
    if is_byod and req.customer_panel is not None:
        limitations.append(
            f"Zero-retention ephemeral BYOD panel ({req.customer_panel.rights_basis}, min_overlapping_samples={byod_min_samples}): "
            "request series are evaluated strictly in RAM and never stored or used for training."
        )
        if req.use_local_llm:
            limitations.append(
                "Model-provider forwarding was skipped because this (tenant, rights_basis, provider) combination is not allowlisted."
            )
    if excluded_drivers:
        excluded_names = ", ".join(item.driver_factor for item in excluded_drivers[:8])
        more = "" if len(excluded_drivers) <= 8 else f" (+{len(excluded_drivers) - 8} more)"
        limitations.append(f"Excluded non-observed drivers (stale/missing): {excluded_names}{more}.")
    if observed_count == 0:
        limitations.append("No observed off-diagonal factor pairs remained after stale/missing and self-pair exclusions.")

    return DynamicsExplanationResponse(
        schema_version=DYNAMICS_EXPLANATION_SCHEMA_VERSION,
        view_id=sliced_cur.view_id,
        release_stage=sliced_cur.release_stage,
        domain_pair=sliced_cur.domain_pair,
        dynamics_type=sliced_cur.dynamics_type,
        scale=sliced_cur.scale,
        context_regime=sliced_cur.context_regime,
        epoch_id=sliced_cur.epoch_id,
        as_of_ms=sliced_cur.as_of_ms,
        horizon=chosen_horizon,
        quantization_decimals=4,
        attestation_id=sliced_cur.attestation_id,
        compare_view_id=baseline_sliced.view_id if baseline_sliced is not None else None,
        compare_epoch_id=baseline_sliced.epoch_id if baseline_sliced is not None else None,
        compare_as_of_ms=baseline_sliced.as_of_ms if baseline_sliced is not None else None,
        compare_attestation_id=baseline_sliced.attestation_id if baseline_sliced is not None else None,
        ranking_source="deterministic_fallback",
        rms_off_diagonal_coupling=rms_coupling,
        observed_pair_count=observed_count,
        excluded_drivers=excluded_drivers,
        selected_highlights=selected_highlights,
        top_positive_comovements=positives,
        top_negative_hedges=negatives,
        top_epoch_shifts=epoch_shifts,
        regime_sign_flips=sign_flips,
        limitations=limitations,
        disclaimer=DynamicsDisclaimer(**MANDATORY_AI_DISCLAIMER),
    )


def query_fundamental_matrix_local(
    request: FundamentalMatrixQueryRequest | dict[str, Any] | None = None,
    *,
    catalog: list[FundamentalMatrixView] | None = None,
    allow_preview: bool = True,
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
    entries = synthetic_fundamental_catalog() if catalog is None else catalog
    if not entries:
        raise ValueError("Empty fundamental matrix catalog")

    target: FundamentalMatrixView | None = None
    if req.matrix_id is not None:
        for item in entries:
            if item.matrix_id == req.matrix_id:
                target = item
                break
        if target is None:
            raise ValueError(f"Unknown matrix_id: {req.matrix_id!r}")
        if req.relation_type is not None and target.relation_type != req.relation_type:
            raise ValueError("matrix_id does not match relation_type")
        if target.release_stage == "preview" and not allow_preview:
            raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
    else:
        candidates = [e for e in entries if (req.relation_type is None or e.relation_type == req.relation_type)]
        if not candidates:
            raise ValueError("No matrix matches requested relation_type")
        permitted = [e for e in candidates if e.release_stage == "ga" or allow_preview]
        if not permitted:
            raise PreviewModelAccessError("Preview model requires early-access sponsor or design-partner tier.")
        target = permitted[0]

    h_indices = (
        list(range(len(target.horizons)))
        if req.horizons is None
        else [target.horizons.index(h) for h in req.horizons]
    )
    r_indices = (
        list(range(len(target.row_factors)))
        if req.row_factors is None
        else [target.row_factors.index(name) for name in req.row_factors]
    )
    c_indices = (
        list(range(len(target.col_factors)))
        if req.col_factors is None
        else [target.col_factors.index(name) for name in req.col_factors]
    )

    raw = target.model_dump()
    sliced = FundamentalMatrixView.model_validate({
        **raw,
        "horizons": [target.horizons[i] for i in h_indices],
        "row_factors": [target.row_factors[i] for i in r_indices],
        "col_factors": [target.col_factors[i] for i in c_indices],
        "col_status": [target.col_status[i] for i in c_indices],
        "col_received_ms": [target.col_received_ms[i] for i in c_indices],
        "sample_counts": [[target.sample_counts[hi][ri] for ri in r_indices] for hi in h_indices],
        "values": [
            [[_quantize4(target.values[hi][ri][ci]) for ci in c_indices] for ri in r_indices]
            for hi in h_indices
        ],
    })
    summaries = [
        FundamentalMatrixSummary(
            matrix_id=e.matrix_id,
            release_stage=e.release_stage,
            relation_type=e.relation_type,
            source_basis=e.source_basis,
            as_of_ms=e.as_of_ms,
            horizons=list(e.horizons),
            row_count=len(e.row_factors),
            col_count=len(e.col_factors),
            accessible=(e.release_stage == "ga" or allow_preview),
        )
        for e in entries
    ]
    return FundamentalMatrixQueryResponse(selected=sliced, available_matrices=summaries)


def synthetic_point_in_time_cases(
    *,
    as_of_ms: int = DEMO_AS_OF_MS,
) -> tuple[PointInTimeAuditRequest, PointInTimeAuditRequest]:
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
            {"decision_ms": validation_start_ms - 1_200, "outcome_ms": validation_start_ms - 300},
            {"decision_ms": validation_start_ms - 800, "outcome_ms": validation_start_ms + 100},
        ],
        validation=[
            {"decision_ms": validation_start_ms, "outcome_ms": validation_start_ms + 1_000},
        ],
    )
    return clean, leaky


def synthetic_vintage_asof_cases() -> dict[str, VintageAsOfAuditRequest]:
    obs_ms = 1_704_067_200_000
    pub_090000 = 1_706_864_400_000
    dec_090001 = 1_706_864_401_000
    rec_090002 = 1_706_864_402_000
    s1_rows = [
        {
            "series_key": "MACRO_SERIES_A",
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
                    "series_key": "MACRO_SERIES_A",
                    "observed_ms": obs_ms,
                    "vintage_seq": 0,
                    "published_ms": pub_090000,
                    "received_ms": rec_090002,
                    "precision": "ms",
                    "selected": False,
                },
                {
                    "series_key": "MACRO_SERIES_A",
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
