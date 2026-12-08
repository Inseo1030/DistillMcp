"""Clean-room downstream research planning, view summarization, and non-advisory compliance harness."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from types import MappingProxyType
from typing import Any, Sequence

from .schemas import (
    INDEX_MACROS,
    INDEX_MICROS,
    MAX_FACTORS,
    MAX_TOP_K,
    BatchExecuteRequest,
    BatchItemRequest,
    ComplianceViolation,
    DynamicsPairMetric,
    DynamicsViewSummary,
    EpochShiftMetric,
    ExcludedDriverItem,
    MultiDynamicsView,
    NonAdvisoryComplianceReport,
)

MANDATORY_FOOTER_KO = (
    "[필수 고지] 본 분석은 비자문 AI·통계 모델의 4자리 양자화 근사 추정치로서 정확하지 않으며 "
    "오류·지연·왜곡을 포함할 수 있습니다. 투자자문·유사투자자문·종목추천·매매신호가 아니며, "
    "본 결과를 참고한 모든 투자 판단 및 손익·법적 책임은 전적으로 사용자 본인에게 있습니다."
)

PUBLIC_THEME_BUNDLES: MappingProxyType[str, tuple[str, ...]] = MappingProxyType({
    "synthetic_demo": tuple(INDEX_MACROS) + tuple(INDEX_MICROS),
    "rates_duration": (
        "nyfed_sofr_rate",
        "nyfed_sofr_99_1_dispersion",
        "ust_10y_yield",
        "tips_10y_real_yield",
    ),
    "credit_funding": (
        "credit_hy_oas",
        "nyfed_sofr_volume",
        "us_treasury_tga_balance",
        "fed_reverse_repo_usage",
    ),
    "fx_cross_currency": (
        "fx_broad_trade_weighted_usd",
        "fx_spot_eurusd",
        "fx_spot_usdjpy",
        "bis_real_effective_fx",
    ),
    "commodities_physical": (
        "wti_crude_spot",
        "brent_crude_spot",
        "eia_us_crude_commercial_stocks",
        "gold_london_pm_fix",
    ),
    "futures_microstructure": (
        "fut_front_second_roll_yield",
        "fut_commercial_hedger_imbalance",
        "cftc_tff_ust10y_asset_mgr_net",
        "cftc_cot_wti_prod_hedger_net",
    ),
    "options_vol_skew": (
        "opt_atm_iv_30d_level",
        "opt_25d_risk_reversal_put_skew",
        "opt_variance_risk_premium",
        "opt_dealer_gamma_exposure",
    ),
    "cross_asset_coordinates": (
        "coord_global_duration_rates",
        "coord_implied_vol_skew_fear",
        "coord_credit_liquidity_stress",
        "coord_fx_usd_carry",
    ),
})

_DEFAULT_INSTITUTIONAL_THEMES = (
    "rates_duration",
    "credit_funding",
    "fx_cross_currency",
    "commodities_physical",
    "futures_microstructure",
    "options_vol_skew",
    "cross_asset_coordinates",
)

_COMPLIANCE_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "advisory_directive_en",
        re.compile(
            r"\b(?:strong\s+buy|strong\s+sell|buy\s+signal|sell\s+signal|go\s+long|go\s+short|"
            r"overweight\s+(?:rating|exposure)|underweight\s+(?:rating|exposure)|price\s+target|"
            r"accumulate\s+shares|trim\s+exposure|rebalance\s+into|recommended\s+hedge|put\s+hedge\s+position|"
            r"undervalued\s+opportunity|overvalued\s+asset|"
            r"recommend(?:ed|s|ing)?\s+(?:buying|selling|longing|shorting|a\s+position))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "advisory_directive_ko",
        re.compile(
            r"(?:강력\s*매수|매수\s*추천|매도\s*추천|매수\s*의견|매도\s*의견|목표\s*주가|목표가|"
            r"비중\s*(?:확대|축소|상향|하향)|신규\s*매수\s*권고|청산\s*권고|"
            r"포트폴리오\s*(?:편입|교체|리밸런싱)\s*(?:권고|권장|추천|제안)|"
            r"(?:선물|풋\s*옵션|콜\s*옵션|옵션|국채)(?:을|를)?\s*(?:활용한\s*)?(?:헤지|헷지)\s*(?:포지션|구축|진입)\s*(?:권고|권장|추천|제안)?|"
            r"(?:저평가|고평가)\s*(?:구간|영역|매력|종목|상태)|(?:상승|하락)\s*여력\s*[0-9]+|"
            r"종목\s*추천(?!\s*[·/]?\s*매매신호가\s*아니)|매매\s*신호(?!\s*[은는이가]?\s*아니))"
        ),
    ),
    (
        "guarantee_claim",
        re.compile(
            r"\b(?:guaranteed?\s+returns?|risk[-\s]*free\s+profit|certain\s+profit|"
            r"always\s+profitable|exact\s+economic\s+indicator)\b|"
            r"원금\s*보장|수익\s*보장|확정\s*수익|무조건\s*수익|무위험\s*수익|"
            r"정확한\s*(?:경제|금융)\s*지표(?!\s*[은는이가]?\s*아니)",
            re.IGNORECASE,
        ),
    ),
)


def _quantize4(val: float | int) -> float:
    num = float(val)
    if abs(num) < 1e-4:
        return 0.0
    rounded = round(num, 4)
    return 0.0 if rounded == 0.0 else rounded


def resolve_theme_factors(
    themes: Sequence[str] | None = None,
    extra_factors: Sequence[str] | None = None,
) -> list[str]:
    """Resolve non-duplicate theme bundle factor IDs capped strictly at `MAX_FACTORS` (128)."""
    chosen_themes = _DEFAULT_INSTITUTIONAL_THEMES if themes is None else tuple(themes)
    resolved: list[str] = []
    seen: set[str] = set()

    for theme in chosen_themes:
        if theme not in PUBLIC_THEME_BUNDLES:
            raise ValueError(f"Unknown public theme bundle: {theme!r}")
        for key in PUBLIC_THEME_BUNDLES[theme]:
            if key not in seen:
                seen.add(key)
                resolved.append(key)

    if extra_factors is not None:
        for raw_key in extra_factors:
            key = str(raw_key).strip()
            if key and key not in seen:
                seen.add(key)
                resolved.append(key)

    if not resolved:
        raise ValueError("Resolved factor selection is empty")
    return resolved[:MAX_FACTORS]


def plan_dynamics_batch(
    *,
    themes: Sequence[str] | None = None,
    extra_factors: Sequence[str] | None = None,
    compare_epoch_id: str | None = "epoch_prior",
    include_preview: bool = False,
    include_explain: bool = False,
    top_k: int = 5,
) -> BatchExecuteRequest:
    """Build a bounded `BatchExecuteRequest` covering multi-scale dynamics and optional grounded explainers."""
    bounded_k = max(1, min(MAX_TOP_K, int(top_k)))
    sliced_factors: list[str] | None = None
    if themes is not None or extra_factors is not None:
        sliced_factors = resolve_theme_factors(themes=themes, extra_factors=extra_factors)

    macro_params: dict[str, Any] = {
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
    }
    if compare_epoch_id:
        macro_params["compare_epoch_id"] = compare_epoch_id
    if sliced_factors is not None:
        macro_params["target_factors"] = sliced_factors
        macro_params["driver_factors"] = sliced_factors

    micro_params: dict[str, Any] = {
        "domain_pair": "micro_to_micro",
        "epoch_id": "epoch_current",
    }
    if sliced_factors is not None:
        micro_params["target_factors"] = sliced_factors
        micro_params["driver_factors"] = sliced_factors

    requests: list[BatchItemRequest] = [
        BatchItemRequest(id="macro_dynamics", tool="query_multi_dynamics", params=macro_params),
        BatchItemRequest(id="micro_dynamics", tool="query_multi_dynamics", params=micro_params),
    ]

    if include_preview:
        prev_params: dict[str, Any] = {
            "domain_pair": "cross_domain",
            "epoch_id": "epoch_current",
            "max_views": 2,
        }
        if sliced_factors is not None:
            prev_params["target_factors"] = sliced_factors
            prev_params["driver_factors"] = sliced_factors
        requests.append(BatchItemRequest(id="preview_cross_domain", tool="query_multi_dynamics", params=prev_params))

    if include_explain:
        exp_params: dict[str, Any] = {
            "domain_pair": "macro_to_macro",
            "epoch_id": "epoch_current",
            "horizon": 1,
            "top_k": bounded_k,
        }
        if compare_epoch_id:
            exp_params["compare_epoch_id"] = compare_epoch_id
        if sliced_factors is not None:
            exp_params["target_factors"] = sliced_factors
            exp_params["driver_factors"] = sliced_factors
        requests.append(BatchItemRequest(id="explain_macro_dynamics", tool="explain_multi_dynamics", params=exp_params))

    return BatchExecuteRequest(requests=requests)


def summarize_dynamics_view(
    view: MultiDynamicsView | dict[str, Any],
    *,
    horizon: int = 1,
    top_k: int = 5,
) -> DynamicsViewSummary:
    """Summarize top positive co-movements, negative hedges, and epoch shifts excluding non-observed drivers."""
    parsed = view if isinstance(view, MultiDynamicsView) else MultiDynamicsView.model_validate(view)
    if horizon not in parsed.horizons:
        raise ValueError(f"Horizon {horizon} not present in view.horizons={parsed.horizons}")
    h_idx = parsed.horizons.index(horizon)
    limit = max(1, min(MAX_TOP_K, int(top_k)))

    excluded: list[ExcludedDriverItem] = []
    excluded_names: set[str] = set()
    for drv, st in zip(parsed.driver_factors, parsed.driver_status, strict=True):
        if st != "observed":
            excluded_names.add(drv)
            excluded.append(ExcludedDriverItem(driver_factor=drv, status=st))

    mat = parsed.values[h_idx]
    contrast = parsed.epoch_contrast
    base_mat = contrast.baseline_values[h_idx] if contrast is not None else None
    is_corr = parsed.dynamics_type == "pairwise_correlation"
    seen_undirected: set[tuple[str, str]] = set()

    pairs: list[DynamicsPairMetric] = []
    shifts: list[EpochShiftMetric] = []
    for r_i, t_name in enumerate(parsed.target_factors):
        for c_i, d_name in enumerate(parsed.driver_factors):
            if d_name in excluded_names or t_name == d_name:
                continue
            if is_corr:
                canon = (t_name, d_name) if t_name < d_name else (d_name, t_name)
                if canon in seen_undirected:
                    continue
                seen_undirected.add(canon)

            cur_val = _quantize4(mat[r_i][c_i])
            pairs.append(DynamicsPairMetric(target_factor=t_name, driver_factor=d_name, value=cur_val))
            if base_mat is not None:
                base_val = _quantize4(base_mat[r_i][c_i])
                delta_val = _quantize4(cur_val - base_val)
                flipped = bool(abs(base_val) >= 0.05 and abs(cur_val) >= 0.05 and (base_val * cur_val) < 0.0)
                shifts.append(
                    EpochShiftMetric(
                        target_factor=t_name,
                        driver_factor=d_name,
                        current_value=cur_val,
                        baseline_value=base_val,
                        delta_value=delta_val,
                        sign_flipped=flipped,
                    )
                )

    positives = sorted(
        (p for p in pairs if p.value > 0.0),
        key=lambda p: (-p.value, p.target_factor, p.driver_factor),
    )[:limit]
    negatives = sorted(
        (p for p in pairs if p.value < 0.0),
        key=lambda p: (p.value, p.target_factor, p.driver_factor),
    )[:limit]
    top_shifts = sorted(
        shifts,
        key=lambda s: (-abs(s.delta_value), -abs(s.current_value), s.target_factor, s.driver_factor),
    )[:limit]
    sign_flips = sorted(
        (s for s in shifts if s.sign_flipped),
        key=lambda s: (-abs(s.delta_value), s.target_factor, s.driver_factor),
    )[:limit]

    return DynamicsViewSummary(
        view_id=parsed.view_id,
        domain_pair=parsed.domain_pair,
        dynamics_type=parsed.dynamics_type,
        scale=parsed.scale,
        context_regime=parsed.context_regime,
        epoch_id=parsed.epoch_id,
        horizon=horizon,
        observed_pair_count=len(pairs),
        excluded_drivers=excluded,
        top_positive_comovements=positives,
        top_negative_couplings=negatives,
        top_negative_hedges=negatives,
        top_epoch_shifts=top_shifts,
        regime_sign_flips=sign_flips,
    )


def enforce_non_advisory_compliance(
    text: str,
    *,
    require_footer: bool = True,
) -> NonAdvisoryComplianceReport:
    """Scan generated commentary for advisory/guarantee violations and verify the mandatory liability footer."""
    has_footer = MANDATORY_FOOTER_KO in text
    body = text.replace(MANDATORY_FOOTER_KO, "")

    violations: list[ComplianceViolation] = []
    if require_footer and not has_footer:
        violations.append(ComplianceViolation(category="missing_mandatory_footer", excerpt="MANDATORY_FOOTER_KO"))

    for category, pattern in _COMPLIANCE_RULES:
        for match in pattern.finditer(body):
            violations.append(ComplianceViolation(category=category, excerpt=match.group(0)))

    return NonAdvisoryComplianceReport(
        passed=(len(violations) == 0),
        has_mandatory_footer=has_footer,
        violations=violations,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MFMAT clean-room downstream agent & compliance harness")
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan-batch", help="Generate a bounded BatchExecuteRequest payload")
    p_plan.add_argument("--themes", nargs="*", default=None)
    p_plan.add_argument("--extra-factors", nargs="*", default=None)
    p_plan.add_argument("--compare-epoch-id", default="epoch_prior")
    p_plan.add_argument("--include-preview", action="store_true")
    p_plan.add_argument("--include-explain", action="store_true")
    p_plan.add_argument("--top-k", type=int, default=5)

    p_sum = sub.add_parser("summarize", help="Summarize a MultiDynamicsView or query response JSON file")
    p_sum.add_argument("--input", type=Path, required=True)
    p_sum.add_argument("--horizon", type=int, default=1)
    p_sum.add_argument("--top-k", type=int, default=5)

    p_comp = sub.add_parser("check-compliance", help="Audit report text for non-advisory compliance")
    grp = p_comp.add_mutually_exclusive_group(required=True)
    grp.add_argument("--input", type=Path, default=None)
    grp.add_argument("--text", type=str, default=None)
    p_comp.add_argument("--no-require-footer", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "plan-batch":
        req = plan_dynamics_batch(
            themes=args.themes,
            extra_factors=args.extra_factors,
            compare_epoch_id=(args.compare_epoch_id or None),
            include_preview=args.include_preview,
            include_explain=args.include_explain,
            top_k=args.top_k,
        )
        print(json.dumps(req.model_dump(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "summarize":
        raw_obj = json.loads(args.input.read_text(encoding="utf-8"))
        if isinstance(raw_obj, dict) and "matched_views" in raw_obj:
            view_obj = raw_obj["matched_views"][0]
        else:
            view_obj = raw_obj
        summary = summarize_dynamics_view(view_obj, horizon=args.horizon, top_k=args.top_k)
        print(json.dumps(summary.model_dump(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "check-compliance":
        text = args.text if args.text is not None else args.input.read_text(encoding="utf-8")
        report = enforce_non_advisory_compliance(text, require_footer=not args.no_require_footer)
        print(json.dumps(report.model_dump(), indent=2, ensure_ascii=False))
        return 0 if report.passed else 2

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
