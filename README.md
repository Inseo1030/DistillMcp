<div align="center">
  <img src="assets/brand/wordmark.svg" alt="MFMAT — Multi-Fundamental Matrix" width="440" />
  <h3>여러 펀더멘털, 한 장의 행렬로.<br/><sub>Multi-Scale, Multi-Context &amp; Epoch-Contrast Fundamental Dynamics and Point-in-Time Timing Audits</sub></h3>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/SDK_License-Apache--2.0-0B1323?labelColor=0B1323&color=7AFFD0" alt="Apache-2.0" /></a>
    <a href="mcp.json"><img src="https://img.shields.io/badge/MCP-2025--11--25-0B1323?labelColor=0B1323&color=7AFFD0" alt="MCP 2025-11-25" /></a>
    <a href="SPONSORSHIP.md"><img src="https://img.shields.io/badge/R%26D_Sponsors-Early_Access_%26_Priority_Lane-0B1323?labelColor=0B1323&color=FFC78B" alt="Sponsorship & Priority Access" /></a>
  </p>
  <img src="assets/brand/brand-hero.webp" alt="MFMAT Input Series -> Cutoff Boundary -> Signed Factor Matrix" width="760" />
</div>

> **IMPORTANT AI INACCURACY & INVESTMENT LIABILITY NOTICE (필독 면책 고지)**  
> - **AI & Statistical Fallibility**: All matrices, correlations, slopes, and multi-dynamics outputs are approximate AI/statistical model estimates. **AI and statistical models are not accurate, can make mistakes, and may contain errors, omissions, lag, or regime distortion. None of these outputs are exact economic or financial indicators.**  
> - **Zero Investment Advice / 100% User Responsibility**: Nothing in MFMAT constitutes financial, investment, legal, or trading advice, asset valuation, or buy/sell signals. **All risks, losses, and legal or financial responsibilities arising from any investment, trading, or operational decision that references MFMAT outputs rest 100% solely with the user.**

**MFMAT (*Multi-Fundamental Matrix*)** is an Apache-2.0 Python SDK, CI/CD leakage gate, clean-room compliance harness (`mfmat-harness`), schema suite, and Model Context Protocol (MCP) stdio bridge (`mfmat-sdk` `v0.6.0`) for querying **multi-scale (`intraday` to `quarterly`), multi-context (`baseline`, `expansion`, `tightening`, `stress_volatility`), domain-agnostic (`macro:macro`, `micro:micro`, `macro:micro`, `micro:macro`, `cross_domain`), and epoch-vs-epoch (`시점 대비 시점`) fundamental dynamics**, generating **grounded explanations**, executing **batched multi-requests**, and auditing non-personal dataset timestamps and vintages.

## 8-Tool Service Surface (`MCP 2025-11-25` & `REST v1`)

| MCP Tool | REST Endpoint (`POST`) | Input Scope | Output Summary |
|---|---|---|---|
| `query_multi_dynamics` | `/v1/dynamics/query` | `domain_pair` (`macro_to_macro`, `micro_to_micro`, `macro_to_micro`, `micro_to_macro`, `cross_domain`), `dynamics_type` (`directional_slope`, `pairwise_correlation`, `lead_lag_elasticity`, `dispersion_coupling`), `scales` (`intraday`..`quarterly`), `context_regime`, `epoch_id`, `compare_epoch_id`, `horizons`, `target_factors`, `driver_factors` | Quantized (`4`-decimal) multi-scale views + **epoch-vs-epoch structural shift (`delta_values = current - baseline`)** + mandatory `disclaimer` |
| `explain_multi_dynamics` | `/v1/dynamics/explain` | View/domain/regime/epoch filters, optional `compare_epoch_id`/`compare_view_id`, `horizon`, `top_k` (`1..16`), `use_local_llm` | Grounded attestation `evidence_id` highlights, stale/missing exclusions, epoch shifts, limitations, and mandatory `disclaimer` |
| `query_fundamental_matrix` | `/v1/factors/query` | Optional `matrix_id`, `relation_type`, `horizons`, `row_factors`, `col_factors` | Sliced `mfmat.fundamental-matrix.v1` slope or `[-1, +1]` correlation view (`preview` models gated to priority sponsors/partners) |
| `get_factor_matrix` | `/v1/factors/matrix` | Empty JSON `{}` | Frozen `mfmat.factor-matrix.v1` baseline slope snapshot |
| `audit_point_in_time` | `/v1/quality/point-in-time` | `source_basis`, `as_of_ms`, `rows` (`observed_ms`, `published_ms`, `received_ms`) | Aggregate counts `{total_rows, visible_rows, future_rows, invalid_order_rows, passed}` |
| `audit_split_overlap` | `/v1/quality/split-overlap` | `source_basis`, `validation_start_ms`, `embargo_ms`, `train`, `validation` | Aggregate counts `{train_rows, validation_rows, train_boundary_rows, train_embargo_rows, overlap_pairs, passed}` |
| `audit_vintage_asof` | `/v1/quality/vintage-asof` | `source_basis`, `availability_basis` (`published` / `received`), `as_of_ms`, `rows` | Verdict `{status: "PASS" \| "FAIL" \| "UNKNOWN", future_rows, future_revision_rows, superseded_revision_rows, ambiguous_precision_rows, passed}` |
| `batch_execute` | `/v1/batch` | `requests` (`1..16` items of `{id, tool, params}`) | Multi-request batch envelope `{total, succeeded, failed, results}` |

Operational `GET` endpoints on the REST server and SDK client (`MfmatClient` / `AsyncMfmatClient`): `GET /healthz` (`healthz()`), `GET /readyz` (`readyz()`), and authenticated `GET /v1/tenant/usage` (`get_tenant_usage()`), plus `X-Catalog-Generation` receipt headers for zero-downtime catalog reload tracking.

## Quickstart (Zero API Key — 100% Synthetic Local Preview)

```sh
python -m pip install .
python examples/01_factor_matrix_quickstart.py
python examples/06_vintage_revision_and_ci_gate.py
python examples/07_cross_fundamental_correlation_and_batch.py
python examples/08_multiscale_epoch_dynamics_and_disclaimer.py
python examples/09_grounded_explainer_and_compliance_harness.py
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

## Multi-Scale, Multi-Context & Epoch-vs-Epoch (`시점 대비 시점`) Queries

Query `macro_to_macro`, `micro_to_micro`, or cross-domain dynamics across multiple scales (`intraday`, `daily`, `weekly`, `monthly`, `quarterly`) and compare structural shifts between two points in time (`epoch_id` vs `compare_epoch_id`):

```python
from mfmat_sdk import query_multi_dynamics_local

resp = query_multi_dynamics_local({
    "domain_pair": "macro_to_macro",
    "scales": ["daily"],
    "context_regime": "baseline",
    "epoch_id": "epoch_current",
    "compare_epoch_id": "epoch_prior",
    "horizons": [1],
})
view = resp.matched_views[0]
print("Current slope:", f"{view.cell(1, 'yield_change_index', 'liquidity_index'):+.4f}")
print("Epoch delta  :", f"{view.delta_cell(1, 'yield_change_index', 'liquidity_index'):+.4f}")
print("Disclaimer   :", resp.disclaimer.user_liability)
```

## Training Data Confidentiality, Anti-Reverse-Engineering & Sponsorship

- **Clean-Room & Training Data Policy**: This public repository contains **thin client schemas and 100% synthetic preview fixtures only**. Proprietary model architectures, training pipelines, feature recipes, and internal datasets are strictly confidential and never published. Certain offline macro-dynamics validations referenced public-domain statistical releases (including U.S. Bureau of Labor Statistics publications, which do not endorse derived analyses) at a high level only. Reverse engineering, decompilation, and systematic model extraction against proprietary MFMAT serving endpoints or snapshots are prohibited ([`TERMS_SUMMARY.md`](TERMS_SUMMARY.md)).
- **R&D Sponsorship & Priority Preview Access**: Support ongoing R&D via [`SPONSORSHIP.md`](SPONSORSHIP.md) / [GitHub Sponsors (`@Inseo1030`)](https://github.com/sponsors/Inseo1030) or onboard as a B2B Design Partner ([`COMMERCIAL_OVERVIEW.md`](COMMERCIAL_OVERVIEW.md)) for multi-token credentials, reserved `priority` concurrency lanes, and early access to upcoming `release_stage="preview"` models.

## 한국어 요약 및 필수 법적 고지 (Korean Overview & Disclaimer)

**MFMAT(Multi-Fundamental Matrix)**는 매크로:매크로, 마이크로:마이크로, 매크로:마이크로, 마이크로:매크로 및 임의 이종 펀더멘털 간 역학 관계를 **다중 스케일(`intraday`~`quarterly`)**, **다중 맥락(`baseline`, `expansion`, `tightening`, `stress_volatility`)**, 그리고 **시점 대비 시점(`compare_epoch_id` 구조 변화량 `delta_values`)**으로 질의·설명하고, 비개인 시각·빈티지 누수를 점검하는 **Apache-2.0 Python SDK · CI 게이트 · 컴플라이언스 하네스(`mfmat-harness`) · MCP 브리지(`mfmat-sdk` `v0.6.0`)**입니다.

1. **AI 부정확성 및 투자 책임 100% 사용자 귀속**: 본 서비스의 모든 행렬·상관·멀티역학 산출물은 AI 및 통계 추정 모델이 생성한 근사 참고치로서 **정확하지 않으며 언제든 실수·오류·지연·왜곡을 포함할 수 있습니다.** 이는 확정적·정확한 경제·금융 지표나 투자자문·매매신호가 아니며, **해당 결과를 참조하여 행하는 모든 투자 및 의사결정에 대한 손실과 법적·경제적 책임은 전적으로 사용자 본인에게 있습니다.**
2. **핵심 기술 및 학습데이터 비공개 원칙**: 본 공개 저장소에는 얇은 클라이언트 SDK와 100% 합성(`synthetic`) 예시만 포함됩니다. 코어 모델 구조·가중치 및 공개할 이유가 없는 내부 학습데이터 구성·전처리 방식은 영업비밀로서 공개하지 않으며(일부 오프라인 검증 과정에서 미국 노동통계국 등 공개 공공 통계를 일정 수준 참고함; 해당 기관은 파생 분석을 보증하지 않음), 상용 엔드포인트·패키지에 대한 리버스엔지니어링 및 모델 추출 시도는 금지됩니다.
