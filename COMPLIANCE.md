# Legal, Regulatory, AI-Fallibility & Data-Confidentiality Charter (`MFMAT`)

**Product**: MFMAT (*Multi-Fundamental Matrix*) Public SDK, CI Gate & MCP Bridge (`mfmat-sdk` `v0.8.7`)  
**Operational Scope**: Approximate Non-Advisory Statistical Dynamics & Timestamp Hygiene Utility  
**Data Handling**: Bounded Non-Personal Metadata (`<= 4 MiB` / `10,000` rows for temporal audits; `<= 128 KiB` for matrix queries; `Cache-Control: no-store`, Zero Row Retention)

## 1. AI Fallibility, Non-Exact Indicator & 100% User Liability Notice

1. **AI & Statistical Models Can Make Mistakes and Are Not Exact Indicators**
   - Every matrix, slope, correlation, elasticity, dispersion coupling, and epoch-vs-epoch shift produced by MFMAT is an approximate statistical or AI-assisted estimate.
   - **AI and statistical models are inherently fallible, inaccurate, and subject to estimation error, regime shifts, data lag, and specification limits. No MFMAT output is an exact economic, market, or financial indicator.**
   - **한국어 명시**: AI 및 통계 모델은 정확하지 않으며 실수나 오류를 포함할 수 있습니다. 본 서비스의 어떠한 수치도 정확한 지표가 아닙니다.
2. **Zero Investment Advice & Exclusive User Assumption of Risk**
   - MFMAT never provides investment advice, quasi-investment advisory services, asset valuations, portfolio weights, buy/sell/hold recommendations, or order execution.
   - **100% of all financial outcomes, trading or investment losses, model deployment consequences, and legal or regulatory liabilities resulting from referencing MFMAT outputs rest exclusively with the user.**
   - **한국어 명시**: 본 산출물을 참조하여 행하는 모든 투자·매매·자산배분 및 의사결정에 따른 손익과 모든 법적·경제적 책임은 100% 전적으로 사용자 본인에게 귀속되며, 제공자는 어떠한 책임도 지지 않습니다.

## 2. Training Data Confidentiality, Clean-Room & Anti-Reverse-Engineering

1. **Confidentiality of Training Datasets & High-Level Public Reference**
   - Internal training dataset compositions, sampling horizons, preprocessing pipelines, and proprietary panels are confidential trade secrets and are not disclosed.
   - Where public-domain macroeconomic releases (such as U.S. Bureau of Labor Statistics publications) were referenced at a high level during offline validation, those agencies do not endorse or vouch for any derived MFMAT estimates. This public repository distributes **100% synthetic preview fixtures only** (`source_basis="synthetic"`).
2. **Prohibition of Reverse Engineering & Model Extraction**
   - Server-side model architectures, regime selectors, shrinkage estimators, and frozen parameter bundles remain strictly private outside this repository. Decompilation, reverse engineering (including static/dynamic binary or traffic extraction tools), systematic oracle probing, and model extraction against proprietary MFMAT serving runtimes or snapshots are strictly prohibited.

## 3. Privacy & Strict Schema Minimization

- `audit_point_in_time`, `audit_split_overlap`, and `audit_vintage_asof` accept only integer UTC millisecond timestamps and non-personal vintage sequence metadata. Extra fields (names, accounts, prices, tickers, free text) are rejected immediately (`HTTP 422` / `extra="forbid"`), and caller inputs are never logged or used to train models.
