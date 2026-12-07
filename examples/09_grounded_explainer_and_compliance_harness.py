"""Example 09: Grounded Multi-Dynamics Explainer & Non-Advisory Research Harness."""
from __future__ import annotations

from mfmat_sdk import (
    MANDATORY_FOOTER_KO,
    LocalDemoMcpServer,
    enforce_non_advisory_compliance,
    explain_multi_dynamics_local,
    plan_dynamics_batch,
    query_multi_dynamics_local,
    summarize_dynamics_view,
)


def main() -> None:
    # 1. Generate a grounded explanation with attestation evidence IDs and epoch-shift tracking
    explanation = explain_multi_dynamics_local({
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
        "compare_epoch_id": "epoch_prior",
        "horizon": 1,
        "top_k": 4,
    })
    assert explanation.ranking_source == "deterministic_fallback"
    assert explanation.observed_pair_count > 0
    assert explanation.selected_highlights and len(explanation.selected_highlights[0].evidence_id) == 16
    print("[Grounded Explainer] top highlight:", explanation.selected_highlights[0].evidence_id, explanation.selected_highlights[0].summary_en)

    # 2. Plan a batch including `explain_multi_dynamics` and run it via LocalDemoMcpServer
    batch_req = plan_dynamics_batch(include_explain=True, top_k=3)
    rpc = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 9,
        "method": "tools/call",
        "params": {"name": "batch_execute", "arguments": batch_req.model_dump()},
    })
    assert rpc is not None
    batch_res = rpc["result"]["structuredContent"]
    assert batch_res["succeeded"] == len(batch_req.requests)
    print("[Planned Batch]      items=", batch_res["total"], "succeeded=", batch_res["succeeded"])

    # 3. Summarize a MultiDynamicsView and enforce non-advisory compliance on generated text
    dyn = query_multi_dynamics_local({
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
        "compare_epoch_id": "epoch_prior",
        "horizons": [1],
    })
    summary = summarize_dynamics_view(dyn.matched_views[0], horizon=1, top_k=3)
    assert summary.observed_pair_count > 0

    clean_note = (
        f"Quantized summary for {summary.view_id}: {explanation.selected_highlights[0].summary_ko}\n\n"
        f"{MANDATORY_FOOTER_KO}"
    )
    ok_report = enforce_non_advisory_compliance(clean_note)
    assert ok_report.passed is True

    bad_report = enforce_non_advisory_compliance("Strong buy signal with price target 999!")
    assert bad_report.passed is False and len(bad_report.violations) >= 2
    print("[Compliance Check]   clean_passed=", ok_report.passed, "violation_count_bad=", len(bad_report.violations))


if __name__ == "__main__":
    main()
