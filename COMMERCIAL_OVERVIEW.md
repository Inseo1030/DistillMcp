# MFMAT Enterprise & Design-Partner Commercial Overview

<div align="center">
  <img src="assets/brand/banner.svg" alt="MFMAT — Multi-Fundamental Matrix" width="720" />
</div>

**MFMAT (*Multi-Fundamental Matrix*)** helps quantitative research teams, time-series data platform engineers, and AI agent developers consume **auditable micro-to-macro factor slope matrices** (`mfmat.factor-matrix.v1`) and enforce **point-in-time, vintage-revision, and split-hygiene CI gates** before deploying models or agent workflows.

## 1. Delivery Models (B2B Pilot & Licensing)

| Delivery Mode | What Your Team Receives | Ideal Fit |
|---|---|---|
| **1. Free Open-Source SDK & CI Gate (`Apache-2.0`)** | `mfmat-sdk` (`v0.3.0`) Python sync/async clients, `mfmat-ci-gate` CLI, GitHub Action (`Inseo1030/MFMAT@main`), OpenAI/Anthropic tool schemas, and `--demo-local` synthetic MCP preview | Local schema integration, PR-level CI pipeline wiring, and agent tool testing with zero credentials |
| **2. CI Timing-Hygiene & Hosted Snapshot API (B2B Pilot)** | Scoped multi-tenant Bearer credentials (`POST /v1/factors/matrix`, `/v1/quality/point-in-time`, `/v1/quality/split-overlap`, `/v1/quality/vintage-asof`) with `Idempotency-Key` retry protection and hard quota caps | Research & AI agent teams automating look-ahead / revision / embargo checks and consuming rights-cleared macro slope matrices |
| **3. Air-Gapped / On-Premise Runtime (Enterprise License)** | Signed, non-root (`uid=65532`) zero-external-dependency Python wheel / container runtime (`127.0.0.1` / VPC-isolated) reading customer-governed frozen snapshots | Financial institutions and high-security labs that cannot transmit internal timestamps outside their VPC |

## 2. Why Engineering Teams Adopt MFMAT

- **Structured Linear-Algebra Contract**: Instead of uncalibrated LLM prose, `get_factor_matrix` delivers exact `horizons × macro_factors × micro_factors` standardized slopes (`weights[h][m][f]`), input freshness states (`observed`, `stale`, `missing`), receipt timestamps, sample counts, and SHA-256 model/panel provenance digests.
- **Zero-Price, Zero-Ticker CI Leakage Gate**: `audit_point_in_time`, `audit_split_overlap`, and `audit_vintage_asof` require **only** UTC millisecond timestamps and non-personal vintage sequence metadata — blocking collector lag leaks (`published` vs `received`), future revision backfills, date-only intraday cutoff ambiguity (`UNKNOWN`), and train/validation label bleed without exposing proprietary prices, tickers, or strategies.
- **Fair Quota & Idempotent CI Retries**: Schema/auth errors (`4xx`) and server errors (`5xx`) never consume tenant quota; re-running a CI job with the same `Idempotency-Key` and payload replays the cached report at zero extra quota cost (`X-Idempotent-Replay: true`) while rejecting payload mismatches (`HTTP 409`); reaching a plan cap halts cleanly (`HTTP 429`) with zero surprise overage charges.

## 3. Design-Partner Evaluation & Inquiries

Public self-serve billing is not currently enabled; commercial pilots and enterprise evaluations are onboarded via direct B2B order forms with explicit scope, data-rights verification, and usage caps.

- **Technical Evaluation**: Install `mfmat-sdk` from this repository and run `examples/01_factor_matrix_quickstart.py` through `06_vintage_revision_and_ci_gate.py`.
- **Pilot & Licensing Contact**: Open an inquiry on [GitHub Issues (`Inseo1030/MFMAT`)](https://github.com/Inseo1030/MFMAT/issues) or reach [`@Inseo1030`](https://github.com/Inseo1030).
