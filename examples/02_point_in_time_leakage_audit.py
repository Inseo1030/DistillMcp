"""Example 02: Audit non-personal UTC millisecond clocks for future leakage & order errors."""
from __future__ import annotations

from mfmat_sdk import LocalDemoMcpServer, synthetic_point_in_time_cases


def main() -> None:
    clean_req, leaky_req = synthetic_point_in_time_cases()

    clean_rpc = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "audit_point_in_time", "arguments": clean_req.model_dump()},
    })
    leaky_rpc = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "audit_point_in_time", "arguments": leaky_req.model_dump()},
    })
    assert clean_rpc is not None and leaky_rpc is not None
    clean_report = clean_rpc["result"]["structuredContent"]
    leaky_report = leaky_rpc["result"]["structuredContent"]

    print("=== MFMAT Point-in-Time Visibility Audit (Synthetic Preview) ===")
    print("Clean dataset :", clean_report)
    print("Leaky dataset :", leaky_report)

    assert clean_report["passed"] is True
    assert leaky_report["passed"] is False
    assert leaky_report["future_rows"] == 1
    assert leaky_report["invalid_order_rows"] == 1


if __name__ == "__main__":
    main()
