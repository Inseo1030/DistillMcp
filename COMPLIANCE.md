# Legal, Regulatory & Data-Minimization Charter (`MFMAT`)

**Product**: MFMAT (*Multi-Fundamental Matrix*) Public SDK, CI Gate & MCP Bridge (`mfmat-sdk`)  
**Operational Scope**: Non-Advisory Statistical Factor Projection & Timestamp / Vintage Hygiene Utility  
**Data Handling**: Bounded Non-Personal Metadata (`<= 128 KiB`, `Cache-Control: no-store`, Zero Row Retention)

## 1. Non-Advisory & Non-Financial-Intermediation Boundary

1. **No Investment Advice or Asset Recommendations**
   - MFMAT outputs standardized statistical slope matrices (`weights[h][m][f]`) over aggregate indicators and deterministic timestamp / vintage validation counts (`status`, `passed`, violation tallies).
   - MFMAT never generates, recommends, or transmits securities or digital-asset valuations, portfolio weights, directional buy/sell/hold signals, or execution orders.
2. **No Custody, Brokerage, Wallet, or Token Mechanics**
   - MFMAT never accepts exchange API keys, wallet credentials, account balances, or order instructions, and issues no tokens, NFTs, equity shares, or revenue-sharing instruments.

## 2. Third-Party Data Rights & Clean-Room Isolation

1. **Zero Restricted Feed Redistribution**
   - This repository bundles **synthetic preview fixtures only** (`source_basis="synthetic"`). It does not store, broker, or redistribute proprietary exchange market data, restricted index series, or third-party databases.
   - Any empirical macro statistics referenced in documentation (such as U.S. Bureau of Labor Statistics first-release employment aggregates) carry explicit source attribution and non-endorsement disclosures.
2. **Strict Trade-Secret & Clean-Room Boundary**
   - Server-side model architectures, training routines, regime selectors, and frozen parameter bundles remain isolated outside this repository under separate proprietary rights.

## 3. Privacy, Input Minimization & AI Output Transparency

1. **Strict Schema Rejection of Personal or Sensitive Fields**
   - `audit_point_in_time`, `audit_split_overlap`, and `audit_vintage_asof` accept only integer UTC millisecond timestamps (`observed_ms`, `published_ms`, `received_ms`, `decision_ms`, `outcome_ms`), non-personal vintage sequence metadata (`series_key`, `vintage_seq`, `precision`, `selected`), and `source_basis` (`"synthetic"` | `"authorized"`). Any extra field (names, identifiers, prices, symbols, text) is rejected (`HTTP 422` / `extra="forbid"`).
   - Callers must submit only synthetic or lawfully authorized non-personal timestamp metadata and never reuse caller inputs for model training.
2. **Model-Generated Coefficient Transparency**
   - Coefficients served by `get_factor_matrix` (`method="routed_affine_slopes"`) are statistical estimates produced by an offline machine-learning model fitted prior to `training_cutoff_ms`, whereas `audit_point_in_time`, `audit_split_overlap`, and `audit_vintage_asof` execute fixed deterministic arithmetic checks.

## 4. Open-Source Maintenance Sponsorship Notice

- Optional sponsorships via [GitHub Sponsors (@Inseo1030)](https://github.com/sponsors/Inseo1030) support open-source SDK maintenance only. They convey zero equity, profit-sharing, or investment rights, and do not automatically provision hosted API credits prior to formal commercial service activation.
