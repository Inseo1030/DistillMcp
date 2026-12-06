# MFMAT SDK, CI Gate & MCP Examples

All examples in this directory run 100% offline using bundled **synthetic fixtures** (`source_basis="synthetic"`). No API key, network connection, or proprietary server engine is required.

| Script | Purpose | Command |
|---|---|---|
| [`01_factor_matrix_quickstart.py`](01_factor_matrix_quickstart.py) | Read a synthetic `mfmat.factor-matrix.v1` snapshot and inspect signed standardized slopes (`+`/`-`) and input freshness | `python examples/01_factor_matrix_quickstart.py` |
| [`02_point_in_time_leakage_audit.py`](02_point_in_time_leakage_audit.py) | Detect future receipts (`received_ms > as_of_ms`) and reversed publication clocks using timestamp-only metadata | `python examples/02_point_in_time_leakage_audit.py` |
| [`03_split_overlap_and_embargo_gate.py`](03_split_overlap_and_embargo_gate.py) | Block train-to-validation outcome bleed and embargo window breaches in CI | `python examples/03_split_overlap_and_embargo_gate.py` |
| [`04_openai_anthropic_agent_loop.py`](04_openai_anthropic_agent_loop.py) | Export MFMAT tool schemas for OpenAI & Anthropic tool-calling loops | `python examples/04_openai_anthropic_agent_loop.py` |
| [`05_client_error_and_auth_handling.py`](05_client_error_and_auth_handling.py) | Exercise `MfmatClient` & `AsyncMfmatClient` Bearer auth, `503` isolation, and `429` `Retry-After` handling | `python examples/05_client_error_and_auth_handling.py` |
| [`06_vintage_revision_and_ci_gate.py`](06_vintage_revision_and_ci_gate.py) | Run vintage counterexamples (`S1` published vs received, `S2` revision backfill, `S3` date ambiguity `UNKNOWN`), `Idempotency-Key` replay / `409` guard, and `mfmat-ci-gate` | `python examples/06_vintage_revision_and_ci_gate.py` |

## Wiring into an MCP Client (`--demo-local`)

```json
{
  "mcpServers": {
    "mfmat": {
      "command": "python",
      "args": ["-m", "mfmat_sdk.mcp_bridge", "--demo-local"]
    }
  }
}
```

When connecting to an authorized local or enterprise MFMAT server instance (`POST /v1/factors/matrix`, `/v1/quality/point-in-time`, `/v1/quality/split-overlap`, `/v1/quality/vintage-asof`), omit `--demo-local` and pass `MFMAT_API_BASE` and `MFMAT_API_TOKEN` via environment variables.
