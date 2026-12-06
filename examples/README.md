# DistillMCP Agent & Developer Examples

All examples in this directory run **100% offline with zero API keys** using bundled clean-room synthetic fixtures (`LocalDemoMcpServer` or `httpx.MockTransport`).

> **Fixture vs. Hosted Notice**: Local previews demonstrate exact request/response Pydantic contracts, MCP JSON-RPC 2.0 tool schemas, compliance boundaries, and client retry logic. Hosted execution against `https://api.distillmcp.dev` remains pending public availability verification.

## Runnable Offline Examples

| Example | What It Demonstrates | Run Command |
|---|---|---|
| [`multifundamental_matrix_weights_workflow.py`](multifundamental_matrix_weights_workflow.py) | Mixed numeric + causal text fusion into `N×N` coupling & `N×4` horizon weight matrices + `HTTP 402` dimension tier gate | `python examples/multifundamental_matrix_weights_workflow.py` |
| [`catch_silent_lookahead_leak.py`](catch_silent_lookahead_leak.py) | Catching a 350ms silent vintage backfill leak via `audit_point_in_time` | `python examples/catch_silent_lookahead_leak.py` |
| [`catch_multi_agent_echo_chamber.py`](catch_multi_agent_echo_chamber.py) | Abstaining when 5 subagents echo 1 shared evidence hash (`audit_agent_consensus`) | `python examples/catch_multi_agent_echo_chamber.py` |
| [`agent_token_roi_benchmark.py`](agent_token_roi_benchmark.py) | Local compact JSON size estimate (`chars / 4`) vs fixed 180-token fixture | `python examples/agent_token_roi_benchmark.py` |
| [`openai_anthropic_agent_tool_loop.py`](openai_anthropic_agent_tool_loop.py) | Exporting OpenAI Function Calling & Anthropic Tool schemas + 3-step `AgentToolDispatcher` loop | `python examples/openai_anthropic_agent_tool_loop.py` |
| [`autonomous_402_budget_and_compliance_guard.py`](autonomous_402_budget_and_compliance_guard.py) | Client-side daily budget cap (`HTTP 402`), `Idempotency-Key` retries, and `HTTP 403` self-recovery (via mock transport) | `python examples/autonomous_402_budget_and_compliance_guard.py` |
| [`event_burst_shaper_and_panel_hygiene.py`](event_burst_shaper_and_panel_hygiene.py) | Burst event compression, cross-sectional panel concentration (`activity_hhi`), and non-directional execution friction | `python examples/event_burst_shaper_and_panel_hygiene.py` |
| [`walk_forward_purged_splits_pipeline.py`](walk_forward_purged_splits_pipeline.py) | Compliant series frames → point-in-time audit → purged/embargoed chronological splits → certificate request validation | `python examples/walk_forward_purged_splits_pipeline.py` |
| [`why_distillmcp_vs_raw_api.py`](why_distillmcp_vs_raw_api.py) | Side-by-side comparison showing 5 ways DistillMCP guards outperform direct raw third-party API polling | `python examples/why_distillmcp_vs_raw_api.py` |

## Why Call DistillMCP Instead of Raw Third-Party APIs Directly?

| Dimension | Direct Raw Third-Party API / Generic LLM Summary | DistillMCP (`MCP` + `REST v1` Schema & Firewall) |
|---|---|---|
| **Multi-Fundamental Matrix Weights** | Unstructured prose summaries with inconsistent scale & zero linear-algebra interface | Deterministic `N×N` coupling, `N×4` horizon & eigen-mode weight matrices fusing numeric + causal text inputs |
| **Causal Point-in-Time Integrity** | `latest` endpoints overwrite historical timestamps (`vintage=2` backfills pass unnoticed) | Explicit `observed_ms ≤ published_ms ≤ received_ms ≤ as_of_ms`, minimum release-lag & backfill detection |
| **Token & Burst Efficiency** | Dumping 512 raw JSON records consumes ~27k estimated `chars / 4` tokens; naive downsampling drops spikes | Compact structured summaries (fixed `180`-token fixture preview) + burst bypass for value jumps & spread shocks |
| **Multi-Agent Echo Protection** | Polling multiple agents reading the same feed yields `5/5` false unanimity | Deduplicates shared `evidence_ids` & source groups; abstains automatically when independent groups < threshold |
| **Regulatory & License Boundary** | Accidental commercial redistribution of restricted vendor feeds or storing customer payloads for training | Hard `HTTP 403` block on restricted third-party feeds, strict non-advisory checks, `ephemeral-no-training` RAM handling |
| **Autonomous Agent Reliability** | Retries double-bill, runaway loops drain wallets, 4xx errors stall loops | `Idempotency-Key` safe replay, daily spend caps, `readOnlyHint` MCP annotations, and self-healing `402`/`403` hints |

> Note: Hosted execution on `api.distillmcp.dev` remains pending public availability verification; run the offline comparison via `python examples/why_distillmcp_vs_raw_api.py`.

## Agent Framework Quick Wiring

### OpenAI / Anthropic / LangGraph Tool Calling

```python
from distill_mcp_sdk import AgentToolDispatcher, export_anthropic_tools, export_openai_function_tools

openai_tools = export_openai_function_tools(["audit_point_in_time", "distill_multimodal_stream"])
anthropic_tools = export_anthropic_tools(["audit_point_in_time", "distill_multimodal_stream"])
dispatcher = AgentToolDispatcher(demo_local=True)
```

### MCP Client (`stdio` Local Fixture Bridge)

```json
{
  "mcpServers": {
    "distill-mcp": {
      "command": "python",
      "args": ["-m", "distill_mcp_sdk.mcp_bridge", "--demo-local"]
    }
  }
}
```
