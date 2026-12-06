"""Deterministic clean-room synthetic multimodal streams and silent leakage demos."""
from __future__ import annotations

import math

from .schemas import MicroModalObservation, PointInTimeRecord


def generate_synthetic_observations(
    *,
    count: int = 64,
    start_ms: int = 1_760_000_000_000,
    step_ms: int = 1_000,
) -> list[MicroModalObservation]:
    """Generate deterministic causal multimodal observations for benchmarks and sandbox demos."""
    obs: list[MicroModalObservation] = []
    val = 100.0
    for idx in range(count):
        ts = start_ms + idx * step_ms
        val *= math.exp(0.0008 * math.sin(idx / 5.0) + 0.0002 * math.cos(idx / 11.0))
        obs.append(
            MicroModalObservation(
                received_ms=ts,
                event_ms=max(0, ts - 12),
                primary_value=round(val, 6),
                spread_bps=round(2.5 + abs(math.sin(idx / 7.0)) * 3.0, 4),
                order_flow_imbalance=round(0.45 * math.sin(idx / 4.0), 4),
                book_imbalance=round(0.35 * math.cos(idx / 6.0), 4),
                volume=round(10.0 + 4.0 * abs(math.sin(idx / 3.0)), 4),
                auxiliary_features=[round(math.sin(idx / 9.0), 4), round(math.cos(idx / 13.0), 4)],
            )
        )
    return obs


def generate_clean_and_leaky_vintages(
    *,
    base_ms: int = 1_760_000_000_000,
) -> tuple[int, list[PointInTimeRecord], list[PointInTimeRecord]]:
    """Return (as_of_ms, clean_records, leaky_records) illustrating a silent 350ms revision backfill leak."""
    day_ms = 86_400_000
    clean: list[PointInTimeRecord] = []
    for idx in range(5):
        obs_ms = base_ms + idx * day_ms
        pub_ms = obs_ms + 21 * 3_600_000
        clean.append(
            PointInTimeRecord(
                series_id="us_treasury_fiscal",
                period_start_ms=max(0, obs_ms - day_ms),
                observed_ms=obs_ms,
                published_ms=pub_ms,
                received_ms=pub_ms + 500,
                vintage=1,
                value=650_000.0 + idx * 1_200.0,
                min_release_lag_ms=21 * 3_600_000,
                revisable=True,
            )
        )

    as_of_ms = clean[-1].received_ms + 10_000
    leaky = list(clean)
    # Inject a subtle silent revision backfill: vintage 2 revised days later, but stamped
    # with an artificially early received_ms (< vintage 1 received_ms) and insufficient lag!
    target = clean[2]
    leaky.append(
        PointInTimeRecord(
            series_id="us_treasury_fiscal",
            period_start_ms=target.period_start_ms,
            observed_ms=target.observed_ms,
            published_ms=target.observed_ms + 1_000,  # violates 21h minimum release lag
            received_ms=target.received_ms - 350,    # 350ms silent backfill before vintage 1 arrived
            vintage=2,
            value=target.value + 9_500.0,
            min_release_lag_ms=21 * 3_600_000,
            revisable=True,
        )
    )
    return as_of_ms, clean, leaky
