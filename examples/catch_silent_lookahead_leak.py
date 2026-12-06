"""Demonstrates how DistillMCP catches a silent 350ms vintage backfill leak in seconds."""
from __future__ import annotations

from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer
from distill_mcp_sdk.synthetic import generate_clean_and_leaky_vintages


def main() -> None:
    as_of_ms, clean_records, leaky_records = generate_clean_and_leaky_vintages()

    clean_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 1,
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

    leaky_res = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "audit_point_in_time",
            "arguments": {
                "source_id": "us_treasury_fiscal",
                "as_of_ms": as_of_ms,
                "records": [r.model_dump() for r in leaky_records],
            },
        },
    })["result"]["structuredContent"]

    print("=== DistillMCP Point-in-Time Leakage Firewall Demo ===")
    print(f"Clean Stream Status : {clean_res['audit_status']} (visible={clean_res['causally_visible_records']})")
    print(f"Leaky Stream Status : {leaky_res['audit_status']} (violations={len(leaky_res['violations'])})")
    for v in leaky_res["violations"]:
        print(f"  -> [{v['violation_type']}] series={v['series_id']} vintage={v['vintage']}: {v['detail']}")
    assert clean_res["audit_status"] == "PASS"
    assert leaky_res["audit_status"] == "LEAKAGE_DETECTED"


if __name__ == "__main__":
    main()
