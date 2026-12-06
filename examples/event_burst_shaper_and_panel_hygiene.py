"""Runnable example: event-burst stream compression, cross-sectional panel hygiene, and execution friction diagnostics.

Offline static-fixture preview only (LocalDemoMcpServer); requires no API key.
"""
from __future__ import annotations

from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer


def main() -> None:
    print("Note: Local static fixture preview (--demo-local); no hosted analysis engine used.")
    t0 = 1_760_040_000_000

    # 1. Adaptive event-burst compression preview
    burst_events = [
        {
            "event_ms": t0 + idx * 15,
            "received_ms": t0 + idx * 15 + 3,
            "primary_value": 100.0 + idx * 0.05,
            "event_volume": 2.5,
        }
        for idx in range(32)
    ]
    shaper_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": "compress_stream_burst",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": t0 + 1_000,
                "slot_window_ms": 100,
                "events": burst_events,
            },
        },
    })["result"]["structuredContent"]

    # 2. Cross-sectional panel hygiene preview (concentration HHI + cohort membership)
    bars = []
    for eid, base_val, vol in (("ENTITY_A", 100.0, 800.0), ("ENTITY_B", 200.0, 500.0), ("ENTITY_C", 50.0, 300.0)):
        for step in range(2):
            bars.append({
                "entity_id": eid,
                "period_start_ms": t0 + step * 60_000,
                "end_ms": t0 + (step + 1) * 60_000,
                "received_ms": t0 + (step + 1) * 60_000 + 100,
                "metric_value": base_val + step * 1.5,
                "activity_volume": vol,
            })

    panel_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "audit_cross_sectional_panel",
            "arguments": {
                "source_id": "synthetic_benchmark",
                "as_of_ms": t0 + 150_000,
                "top_k": 3,
                "hysteresis_buffer": 4,
                "bars": bars,
            },
        },
    })["result"]["structuredContent"]

    # 3. Objective non-directional execution friction telemetry preview
    friction_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "analyze_execution_friction",
            "arguments": {
                "source_id": "byod_ephemeral",
                "caller_rights_attested": True,
                "as_of_ms": t0 + 150_000,
                "mid_price": 100_000.0,
                "bid_price": 99_995.0,
                "ask_price": 100_005.0,
                "signed_volume_imbalance": 0.12,
                "book_imbalance": 0.08,
            },
        },
    })["result"]["structuredContent"]

    print(
        f"Stream Burst Preview : raw_events={shaper_res['raw_events_processed']} -> "
        f"slots={shaper_res['compressed_slot_count']} (frame_ratio={shaper_res['frame_compression_ratio']}x)"
    )
    print(
        f"Panel Hygiene Preview: status={panel_res['hygiene_status']} "
        f"cohort={panel_res['active_cohort_ids']} hhi={panel_res['activity_hhi']} "
        f"effective_n={panel_res['effective_independent_n']}"
    )
    print(
        f"Friction Telemetry   : state={friction_res['friction_state']} "
        f"spread_bps={friction_res['spread_bps']} friction_bps={friction_res['estimated_friction_bps']}"
    )

    assert shaper_res["status"] == "PASS"
    assert panel_res["hygiene_status"] == "PASS"
    assert friction_res["compliance_attestation"]["advisory_signals_present"] is False


if __name__ == "__main__":
    main()
