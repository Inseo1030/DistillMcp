"""Reproducible LLM token & USD cost ROI benchmark across batch sizes."""
from __future__ import annotations

from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer
from distill_mcp_sdk.synthetic import generate_synthetic_observations


def main() -> None:
    price_per_1m_tokens_usd = 2.50
    distill_fee_usd = 0.005

    print("=== DistillMCP Autonomous Agent Token-Compression ROI Benchmark ===")
    print(f"{'Observations':>12} | {'Raw Tokens':>10} | {'Distilled':>9} | {'Compression':>11} | {'LLM Saved':>10} | {'Net ROI':>8}")
    print("-" * 76)

    for count in (128, 256, 512, 1024):
        obs = generate_synthetic_observations(count=count)
        res = LocalDemoMcpServer.handle_rpc({
            "jsonrpc": "2.0",
            "id": count,
            "method": "tools/call",
            "params": {
                "name": "distill_multimodal_stream",
                "arguments": {
                    "source_id": "synthetic_benchmark",
                    "as_of_ms": obs[-1].received_ms,
                    "observations": [o.model_dump() for o in obs],
                },
            },
        })["result"]["structuredContent"]
        raw_tok = res["raw_estimated_llm_tokens"]
        dist_tok = res["distilled_response_tokens"]
        ratio = res["token_compression_ratio"]
        saved_usd = ((raw_tok - dist_tok) / 1_000_000.0) * price_per_1m_tokens_usd
        roi = saved_usd / distill_fee_usd
        print(f"{count:12d} | {raw_tok:10d} | {dist_tok:9d} | {ratio:10.2f}x | ${saved_usd:9.4f} | {roi:7.2f}x")
        assert ratio > 10.0


if __name__ == "__main__":
    main()
