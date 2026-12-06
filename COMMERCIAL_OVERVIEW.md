# MFMAT Enterprise & Design-Partner Commercial Overview

<div align="center">
  <img src="assets/brand/banner.svg" alt="MFMAT — Multi-Fundamental Matrix" width="720" />
</div>

**MFMAT (*Multi-Fundamental Matrix*)** helps quantitative research teams, time-series data platform engineers, and AI agent developers consume **auditable micro-to-macro factor slope matrices** (`mfmat.factor-matrix.v1`) and enforce **point-in-time & split-hygiene CI gates** before deploying models or agent workflows.

## 1. Delivery Models (B2B Pilot & Licensing)

| Delivery Mode | What Your Team Receives | Ideal Fit |
|---|---|---|
| **1. Free Open-Source SDK (`Apache-2.0`)** | `mfmat-sdk` Python sync/async clients, OpenAI/Anthropic tool schemas, and `--demo-local` synthetic MCP stdio preview | Local schema integration, CI pipeline wiring, and agent tool testing with zero credentials |
| **2. CI Timing-Hygiene & Hosted Snapshot API (B2B Pilot)** | Scoped Bearer credentials (`POST /v1/factors/matrix`, `/v1/quality/point-in-time`, `/v1/quality/split-overlap`) with contractual rate limits and version-pinned snapshots | Research & AI agent teams automating PR-level look-ahead / embargo checks and consuming rights-cleared macro slope matrices |
| **3. Air-Gapped / On-Premise Runtime (Enterprise License)** | Signed, zero-external-dependency Python wheel / container runtime (`127.0.0.1` / VPC-isolated) reading customer-governed frozen snapshots | Financial institutions and high-security labs that cannot transmit internal timestamps outside their VPC |

## 2. Why Engineering Teams Adopt MFMAT

- **Structured Linear-Algebra Contract**: Instead of uncalibrated LLM prose, `get_factor_matrix` delivers exact `horizons × macro_factors × micro_factors` standardized slopes (`weights[h][m][f]`), input freshness states (`observed`, `stale`, `missing`), receipt timestamps, sample counts, and SHA-256 model/panel provenance digests.
- **Zero-Price, Zero-Ticker CI Leakage Gate**: `audit_point_in_time` and `audit_split_overlap` require **only** UTC millisecond timestamps — allowing security-sensitive teams to block revision backfills, future receipts, and train/validation label bleed in CI without exposing proprietary prices, tickers, or strategies.
- **Identical Semantics Across REST & MCP**: AI agents calling MCP stdio tools and CI pipelines calling HTTP `POST` endpoints receive byte-for-byte identical schemas and deterministic aggregate verdicts.

## 3. Design-Partner Evaluation & Inquiries

Public self-serve billing is not currently enabled; commercial pilots and enterprise evaluations are onboarded via direct B2B order forms with explicit scope, data-rights verification, and usage caps.

- **Technical Evaluation**: Install `mfmat-sdk` from this repository and run `examples/01_factor_matrix_quickstart.py` through `05_client_error_and_auth_handling.py`.
- **Pilot & Licensing Contact**: Open an inquiry on [GitHub Issues (`Inseo1030/MFMAT`)](https://github.com/Inseo1030/MFMAT/issues) or reach [`@Inseo1030`](https://github.com/Inseo1030).
