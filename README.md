<div align="center">
  <img src="assets/brand/wordmark.svg" alt="MFMAT — Multi-Fundamental Matrix" width="440" />
  <h3>여러 펀더멘털, 한 장의 행렬로.<br/><sub>Multi-Fundamental Cross-Slopes, Shrinkage Correlations &amp; Point-in-Time / Vintage Audits for AI Agents</sub></h3>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/SDK_License-Apache--2.0-0B1323?labelColor=0B1323&color=7AFFD0" alt="Apache-2.0" /></a>
    <a href="mcp.json"><img src="https://img.shields.io/badge/MCP-2025--11--25-0B1323?labelColor=0B1323&color=7AFFD0" alt="MCP 2025-11-25" /></a>
    <a href="SPONSORSHIP.md"><img src="https://img.shields.io/badge/R%26D_Sponsors-Early_Access_%26_Priority_Lane-0B1323?labelColor=0B1323&color=FFC78B" alt="Sponsorship & Priority Access" /></a>
  </p>
  <img src="assets/brand/brand-hero.webp" alt="MFMAT Input Series -> Cutoff Boundary -> Signed Factor Matrix" width="760" />
</div>

**MFMAT (*Multi-Fundamental Matrix*)** is an Apache-2.0 Python SDK, CI/CD leakage gate, schema suite, and Model Context Protocol (MCP) stdio bridge (`mfmat-sdk` `v0.4.0`) for consuming **directional `micro -> macro`, `macro -> micro`, arbitrary `fundamental <-> fundamental` slope matrices, and pairwise correlation matrices (`[-1, +1]`)**, executing **batched multi-requests**, and auditing non-personal dataset timestamps and vintages.

> **숫자만 말고, 시각과 근거까지. 요인과 목표의 관계를 AI가 읽을 수 있게.**  
> This public repository distributes the **thin client SDK, CI/CD gate, wire schemas, and deterministic synthetic preview fixtures only**. Proprietary model architectures, shrinkage/regime estimators, offline training pipelines, and frozen parameter bundles remain strictly private.

## 6-Tool Service Surface (`MCP 2025-11-25` & `REST v1`)

| MCP Tool | REST Endpoint (`POST`) | Input Scope | Output Summary |
|---|---|---|---|
| `get_factor_matrix` | `/v1/factors/matrix` | Empty JSON `{}` | Frozen `mfmat.factor-matrix.v1` `micro -> macro` slope snapshot (`weights[h][m][f]`, freshness states, `model_sha256`, `panel_sha256`) |
| `query_fundamental_matrix` | `/v1/factors/query` | Optional `matrix_id`, `relation_type` (`micro_to_macro_slope` \| `macro_to_micro_slope` \| `cross_fundamental_slope` \| `pairwise_correlation`), `horizons`, `row_factors`, `col_factors` | Sliced `mfmat.fundamental-matrix.v1` view + catalog summary (`release_stage="preview"` gated to priority sponsors & design partners) |
| `audit_point_in_time` | `/v1/quality/point-in-time` | `source_basis`, `as_of_ms`, `rows` (`observed_ms`, `published_ms`, `received_ms`) | Aggregate counts `{total_rows, visible_rows, future_rows, invalid_order_rows, passed}` |
| `audit_split_overlap` | `/v1/quality/split-overlap` | `source_basis`, `validation_start_ms`, `embargo_ms`, `train`, `validation` (`decision_ms`, `outcome_ms`) | Aggregate counts `{train_rows, validation_rows, train_boundary_rows, train_embargo_rows, overlap_pairs, passed}` |
| `audit_vintage_asof` | `/v1/quality/vintage-asof` | `source_basis`, `availability_basis` (`published` / `received`), `as_of_ms`, `rows` | Verdict `{status: "PASS" \| "FAIL" \| "UNKNOWN", future_rows, future_revision_rows, superseded_revision_rows, ambiguous_precision_rows, passed}` |
| `batch_execute` | `/v1/batch` | `requests` (`1..16` items of `{id, tool, params}`) | Multi-request batch envelope `{total, succeeded, failed, results}` in a single round-trip |

## Quickstart (Zero API Key — Synthetic Local Preview)

```sh
python -m pip install .
python examples/01_factor_matrix_quickstart.py
python examples/06_vintage_revision_and_ci_gate.py
python examples/07_cross_fundamental_correlation_and_batch.py
```

Register the local MCP preview bridge in your MCP client:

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

## GitHub Actions CI/CD Leakage Gate (`mfmat-ci-gate`)

```yaml
- name: Audit dataset timestamps & vintages
  uses: Inseo1030/MFMAT@main
  with:
    input: ci/mfmat_audit_suite.json
    demo-local: "true"
```

## Multi-Fundamental Matrices: Cross-Slopes & Correlations (`mfmat.fundamental-matrix.v1`)

Beyond `micro -> macro`, `query_fundamental_matrix` serves `macro -> micro`, arbitrary `fundamental <-> fundamental` lead-lag slopes, and symmetric pairwise correlation matrices (`[-1.0, +1.0]`). Illustrative **synthetic** correlation slice (`source_basis="synthetic"`, explicit `+`/`-` signs):

| Fundamental Axis (`h = 1`, synthetic) | `yield_change_index` | `liquidity_index` | `flow_imbalance` | `funding_rate` |
|---|---:|---:|---:|---:|
| `yield_change_index` | `+1.0000` | `-0.3500` | `+0.4200` | `+0.1800` |
| `liquidity_index` | `-0.3500` | `+1.0000` | `-0.2800` | `-0.1200` |
| `flow_imbalance` | `+0.4200` | `-0.2800` | `+1.0000` | `+0.3100` |
| `funding_rate` | `+0.1800` | `-0.1200` | `+0.3100` | `+1.0000` |

> **Interpretation Boundary**: Standardized slopes and correlations are observational statistical summaries — **never** economic causal claims, portfolio weights, or trading signals.

## R&D Sponsorship, Early-Access Preview Models & Commercial Roadmap

Support ongoing MFMAT model R&D via [`SPONSORSHIP.md`](SPONSORSHIP.md) / [GitHub Sponsors (`@Inseo1030`)](https://github.com/sponsors/Inseo1030) or onboard as a **B2B Founding Design Partner** ([`COMMERCIAL_OVERVIEW.md`](COMMERCIAL_OVERVIEW.md)):

- **Priority Preview Access & Priority Queue Lane**: Priority sponsors (`early_access_sponsor`) and B2B design partners (`design_partner`) receive multi-token credentials (`token_id` rotation), reserved `priority` concurrency slots (`X-Priority-Lane: priority`), and early access (`X-Preview-Access: enabled`) to upcoming `release_stage="preview"` multi-fundamental models ahead of general availability.
- **Empirical Public-Domain Validation (U.S. BLS First Releases, Jan 2015 – Dec 2024)**: Global affine matrix MAE `0.1710` (Huber `0.03296`), Learned routed selector MAE `0.1760` (Huber `0.03635`), Ridge MAE `0.1906`, Zero-change MAE `0.2210` across 30 frozen holdout releases (*BLS cannot vouch for derived analyses after retrieval from `bls.gov`*).
- Reference documents: [`SPONSORSHIP.md`](SPONSORSHIP.md) · [`COMMERCIAL_OVERVIEW.md`](COMMERCIAL_OVERVIEW.md) · [`COMPLIANCE.md`](COMPLIANCE.md) · [`TERMS_SUMMARY.md`](TERMS_SUMMARY.md) · [`assets/brand/BRAND_GUIDELINES.md`](assets/brand/BRAND_GUIDELINES.md) · [`schemas/openapi_v1.json`](schemas/openapi_v1.json)

## 한국어 요약 (Korean Overview)

**MFMAT(Multi-Fundamental Matrix)**는 미시→거시뿐만 아니라 **거시→미시 역방향 민감도**, **임의의 펀더멘털 대비 다른 펀더멘털 교차 기울기(`cross_fundamental_slope`)**, **쌍별 수축 상관행렬(`pairwise_correlation`, `[-1, +1]`)**, **멀티 요청 일괄 실행(`batch_execute`)**, 그리고 비개인 시각·빈티지 누수 감사(`audit_point_in_time`, `audit_split_overlap`, `audit_vintage_asof`)를 제공하는 **Apache-2.0 Python SDK · CI 게이트 · MCP 브리지(`mfmat-sdk` `v0.4.0`)**입니다.

- **R&D 후원 및 차기 모델 우선 접근·우선 처리**: [`SPONSORSHIP.md`](SPONSORSHIP.md)의 상위 후원 티어(`Priority Preview Sponsor`) 및 B2B 파운딩 설계 파트너에게는 용도별 멀티 토큰, 전용 우선 처리 레인(`X-Priority-Lane: priority`), 그리고 정식 출시 전 차기 프리뷰 모델(`release_stage="preview"`) 우선 열람 권한이 부여됩니다(지분·수익배분·투자자문 기능 없음).
- **핵심 기술 비공개 유지**: 본 공개 저장소에는 얇은 클라이언트 SDK, 스키마, 합성 예제만 수록되며, 코어 모델 구조·수축 추정기·가중치 번들은 포함하지 않습니다.
