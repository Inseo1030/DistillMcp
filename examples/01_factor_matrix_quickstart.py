"""Example 01: Inspect a synthetic MFMAT (`mfmat.factor-matrix.v1`) factor matrix snapshot.

Note: All coefficients below come from the bundled synthetic preview fixture
(`source_basis="synthetic"`). They represent standardized statistical slopes only,
never causal effects, portfolio weights, or investment advice.
"""
from __future__ import annotations

from mfmat_sdk import AgentToolDispatcher, FactorMatrixSnapshot


def main() -> None:
    dispatcher = AgentToolDispatcher(demo_local=True)
    raw = dispatcher.call_tool("get_factor_matrix", {})
    snapshot = FactorMatrixSnapshot.model_validate(raw)

    print("=== MFMAT Synthetic Factor Matrix Snapshot (mfmat.factor-matrix.v1) ===")
    print(f"Source basis   : {snapshot.source_basis} ({snapshot.receipt_basis})")
    print(f"As-of UTC (ms) : {snapshot.as_of_ms} | Training rows: {snapshot.training_rows}")
    print(f"Horizons       : {snapshot.horizons} ({snapshot.horizon_unit})")
    print("Micro statuses : " + ", ".join(
        f"{m}={s}" for m, s in zip(snapshot.micro_factors, snapshot.micro_status, strict=True)
    ))
    print()

    h1 = snapshot.horizon_matrix(1)
    header = f"{'Macro Target (h=1)':<22} | " + " | ".join(f"{m:>15}" for m in snapshot.micro_factors)
    print(header)
    print("-" * len(header))
    for macro, row in h1.items():
        # Always pair explicit +/- signs with numeric values (never rely on color alone).
        cells = " | ".join(f"{row[micro]:>+15.4f}" for micro in snapshot.micro_factors)
        print(f"{macro:<22} | {cells}")

    assert snapshot.slope(1, "yield_change_index", "flow_imbalance") == 0.42
    assert len(snapshot.to_flat_records()) == len(snapshot.horizons) * len(snapshot.macro_factors) * len(snapshot.micro_factors)


if __name__ == "__main__":
    main()
