# MFMAT SDK, Multi-Dynamics, CI Gate & MCP Examples

All examples in this directory run 100% offline using bundled **synthetic fixtures** (`source_basis="synthetic"`). No API key, network connection, or proprietary server engine is required.

| Script | Purpose | Command |
|---|---|---|
| [`01_factor_matrix_quickstart.py`](01_factor_matrix_quickstart.py) | Read a synthetic `mfmat.factor-matrix.v1` snapshot and inspect signed standardized slopes (`+`/`-`) and input freshness | `python examples/01_factor_matrix_quickstart.py` |
| [`02_point_in_time_leakage_audit.py`](02_point_in_time_leakage_audit.py) | Detect future receipts (`received_ms > as_of_ms`) and reversed publication clocks using timestamp-only metadata | `python examples/02_point_in_time_leakage_audit.py` |
| [`03_split_overlap_and_embargo_gate.py`](03_split_overlap_and_embargo_gate.py) | Block train-to-validation outcome bleed and embargo window breaches in CI | `python examples/03_split_overlap_and_embargo_gate.py` |
| [`04_openai_anthropic_agent_loop.py`](04_openai_anthropic_agent_loop.py) | Export all 8 MFMAT tool schemas for OpenAI & Anthropic tool-calling loops | `python examples/04_openai_anthropic_agent_loop.py` |
| [`05_client_error_and_auth_handling.py`](05_client_error_and_auth_handling.py) | Exercise `MfmatClient` & `AsyncMfmatClient` Bearer auth, `503` isolation, and `429` `Retry-After` handling | `python examples/05_client_error_and_auth_handling.py` |
| [`06_vintage_revision_and_ci_gate.py`](06_vintage_revision_and_ci_gate.py) | Run vintage counterexamples (`S1`–`S3`), `Idempotency-Key` replay / `409` guard, and `mfmat-ci-gate` | `python examples/06_vintage_revision_and_ci_gate.py` |
| [`07_cross_fundamental_correlation_and_batch.py`](07_cross_fundamental_correlation_and_batch.py) | Query `macro->micro` slopes, `pairwise_correlation` (`[-1, +1]`), `preview` early-access gating, priority lanes, and `/v1/batch` | `python examples/07_cross_fundamental_correlation_and_batch.py` |
| [`08_multiscale_epoch_dynamics_and_disclaimer.py`](08_multiscale_epoch_dynamics_and_disclaimer.py) | Query multi-scale (`daily` + `intraday`), `macro:macro`, `micro:micro`, epoch-vs-epoch (`compare_epoch_id`), and verify mandatory AI disclaimers | `python examples/08_multiscale_epoch_dynamics_and_disclaimer.py` |
| [`09_grounded_explainer_and_compliance_harness.py`](09_grounded_explainer_and_compliance_harness.py) | Run offline grounded explainers (`explain_multi_dynamics_local`), batch planning, view summarization, and `enforce_non_advisory_compliance` | `python examples/09_grounded_explainer_and_compliance_harness.py` |
