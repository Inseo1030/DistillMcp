"""Runnable example: public-domain transport -> point-in-time audit -> purged walk-forward splits pipeline.

Offline static-fixture preview only (LocalDemoMcpServer); shows request/response schema contracts cleanly.
"""
from __future__ import annotations

from distill_mcp_sdk import ValidationCertificateRequest, generate_clean_and_leaky_vintages
from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer


def main() -> None:
    print("Note: Local static fixture preview (--demo-local); demonstrates schema contracts offline.")
    day_ms = 86_400_000
    t0 = 1_760_000_000_000

    # 1. Compliant public-domain series frame preview
    transport_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "transport_compliant_series",
            "arguments": {
                "source_id": "us_treasury_fiscal",
                "series_id": "us_tga_balance",
                "start_ms": t0,
                "end_ms": t0 + 10 * day_ms,
                "as_of_ms": t0 + 11 * day_ms,
                "limit": 4,
            },
        },
    })["result"]["structuredContent"]

    # 2. Point-in-time causal audit preview on synthetic vintages
    as_of_ms, clean_records, _leaky = generate_clean_and_leaky_vintages(base_ms=t0)
    audit_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "audit_point_in_time",
            "arguments": {
                "source_id": "us_treasury_fiscal",
                "as_of_ms": as_of_ms,
                "records": [r.model_dump() for r in clean_records],
            },
        },
    })["result"]["structuredContent"]

    # 3. Purged & embargoed chronological walk-forward split manifest
    splits_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "build_purged_splits",
            "arguments": {
                "start_ms": t0,
                "end_ms": t0 + 30 * day_ms,
                "n_folds": 3,
                "purge_ms": day_ms,
                "embargo_ms": day_ms // 2,
                "mode": "expanding",
                "spans": [
                    {"sample_id": "span_0", "decision_ms": t0 + day_ms, "outcome_ms": t0 + 2 * day_ms},
                    {"sample_id": "span_1", "decision_ms": t0 + 8 * day_ms, "outcome_ms": t0 + 9 * day_ms},
                ],
            },
        },
    })["result"]["structuredContent"]

    fold0 = splits_res["folds"][0]
    cert_req = ValidationCertificateRequest(
        source_id="synthetic_benchmark",
        model_id="causal-panel-v1",
        split_manifest_sha256=splits_res["manifest_sha256"],
        train_end_ms=fold0["train_end_ms"],
        train_feature_rows=[
            (fold0["start_ms"] + 1_000, [0.1, 0.2, 0.3]),
            (fold0["train_end_ms"] - 1_000, [0.15, 0.25, 0.35]),
        ],
        val_max_drawdown=0.07,
        sealed_test_evaluations=1,
    )

    print(f"Step 1 (Compliant Frames): frames={transport_res['frames_count']} batch_sha={transport_res['batch_sha256'][:16]}...")
    print(f"Step 2 (PIT Audit)       : status={audit_res['audit_status']} visible={audit_res['causally_visible_records']}")
    print(
        f"Step 3 (Purged Splits)   : val_start_ms={fold0['val_start_ms']} "
        f"(gap_after_train={fold0['val_start_ms'] - fold0['train_end_ms']}ms)"
    )
    print(f"Step 4 (Cert Request OK) : model_id={cert_req.model_id} manifest={cert_req.split_manifest_sha256[:16]}...")

    assert audit_res["audit_status"] == "PASS"
    assert fold0["val_start_ms"] > fold0["train_end_ms"]


if __name__ == "__main__":
    main()
