"""Example 03: Audit closed `[decision_ms, outcome_ms]` intervals for split bleed & embargo breaches."""
from __future__ import annotations

from mfmat_sdk import AgentToolDispatcher, synthetic_split_overlap_cases


def main() -> None:
    dispatcher = AgentToolDispatcher(demo_local=True)
    clean_req, leaky_req = synthetic_split_overlap_cases()

    clean_res = dispatcher.call_tool("audit_split_overlap", clean_req.model_dump())
    leaky_res = dispatcher.call_tool("audit_split_overlap", leaky_req.model_dump())

    print("=== MFMAT Chronological Split & Embargo CI Gate (Synthetic Preview) ===")
    print("Purged split  :", clean_res)
    print("Bleed split   :", leaky_res)

    assert clean_res["passed"] is True
    assert leaky_res["passed"] is False
    assert leaky_res["train_embargo_rows"] == 1
    assert leaky_res["train_boundary_rows"] == 1
    assert leaky_res["overlap_pairs"] == 1


if __name__ == "__main__":
    main()
