![MFMAT: Multi-Fundamental Matrix](assets/brand/wordmark.svg)

# MFMAT: Multi-Scale Fundamental Dynamics & Point-in-Time Leakage Audit SDK

[![SDK License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-141923?style=flat-square&labelColor=141923&color=1D4ED8)](LICENSE)
[![SDK Version: v0.8.7](https://img.shields.io/badge/mfmat--sdk-v0.8.7-141923?style=flat-square&labelColor=141923&color=334155)](pyproject.toml)
[![MCP Protocol: 2025-11-25](https://img.shields.io/badge/MCP-2025--11--25-141923?style=flat-square&labelColor=141923&color=334155)](mcp.json)
[![Public SDK CI](https://github.com/Inseo1030/MFMAT/actions/workflows/sdk-ci.yml/badge.svg)](https://github.com/Inseo1030/MFMAT/actions/workflows/sdk-ci.yml)

> **IMPORTANT AI INACCURACY & INVESTMENT LIABILITY NOTICE (필독 면책 고지)**
> - **AI & Statistical Fallibility**: All matrices, correlations, slopes, and multi-dynamics outputs are approximate AI/statistical model estimates. **AI and statistical models are not accurate, can make mistakes, and may contain errors, omissions, lag, or regime distortion. None of these outputs are exact economic or financial indicators.**
> - **Zero Investment Advice / 100% User Responsibility**: Nothing in MFMAT constitutes financial, investment, legal, or trading advice, individualized asset valuation, portfolio weighting, or buy/sell signals. **All risks, losses, and legal or financial responsibilities arising from any investment, trading, or operational decision that references MFMAT outputs rest 100% solely with the user.**

**MFMAT (*Multi-Fundamental Matrix*)** is an `Apache-2.0` Python SDK (`mfmat-sdk` `v0.8.7`), CI/CD dataset leakage gate (`mfmat-ci-gate`), deterministic non-advisory compliance harness (`mfmat-harness`), wire-schema suite, and Model Context Protocol (`MCP 2025-11-25`) stdio bridge built for **quantitative research, risk engineering, and Model Risk Management (MRM) pipelines at licensed financial institutions and data infrastructure teams**.

![MFMAT Architecture Flow](assets/brand/brand-hero.webp)

## Why Institutional Quant & MRM Teams Use MFMAT

| Engineering Pillar | Verified Capability (`mfmat-sdk v0.8.7`) |
|---|---|
| **10,000-Row Temporal & Vintage CI Gate** | Single-transaction point-in-time (`observed <= published <= received <= as_of`) and vintage revision (`S1` publication lag, `S2` post-cutoff revision leak, `S3` date-precision ambiguity) audits up to **`10,000` rows (`4 MiB`)** with full `REST v1` and `MCP stdio` parity (`p95 <= 187.4 ms` on local loopback). |
| **128 x 128 Multi-Scale & Epoch-Contrast Matrix** | Query `4`-decimal quantized slopes, `[-1, +1]` pairwise correlations, lead-lag elasticities, and dispersion couplings across `intraday` to `quarterly` scales, four context regimes, and **epoch-vs-epoch structural shifts (`delta_values = current - baseline`)**. |
| **Zero-Retention Ephemeral BYOD Panel (`0 Bytes`)** | Pass authorized in-memory `customer_panel` series with causal `observed_ms / published_ms / received_ms` clocks and `compare_as_of_ms` cutoffs; evaluated strictly in RAM (`X-Data-Retention: none`, `Cache-Control: no-store`) with zero disk or log persistence. |
| **Air-Gapped & Regulatory Boundary Enforcement** | Built to clear Korean financial network-separation (`전자금융감독규정 제15조`) and on-premise non-outsourcing criteria (`비조치의견서 240002`), paired with a deterministic Capital Markets Act (`자본시장법`) non-advisory text filter (`enforce_non_advisory_compliance`). |

## 8-Tool Service Surface (`MCP 2025-11-25` & `REST v1`)

| MCP Tool | REST Endpoint (`POST`) | Input Scope | Output Summary |
|---|---|---|---|
| `query_multi_dynamics` | `/v1/dynamics/query` | `domain_pair` (`macro_to_macro`, `micro_to_micro`, `macro_to_micro`, `micro_to_macro`, `cross_domain`), `dynamics_type` (`directional_slope`, `pairwise_correlation`, `lead_lag_elasticity`, `dispersion_coupling`), `scales` (`intraday`..`quarterly`), `context_regime`, `epoch_id`, `compare_epoch_id`, `horizons`, `target_factors` (`<=128`), `driver_factors` (`<=128`) | Quantized (`4`-decimal) multi-scale views + **epoch-vs-epoch shift (`delta_values`)** + HMAC `attestation_id` + mandatory `disclaimer` |
| `explain_multi_dynamics` | `/v1/dynamics/explain` | Catalog view filters or ephemeral `customer_panel` (`as_of_ms`, `compare_as_of_ms`), `horizon`, `top_k` (`1..16`), `use_local_llm` | Grounded `evidence_id` highlights, stale/missing driver exclusions, top epoch shifts, sign-flip flags, and mandatory `disclaimer` |
| `query_fundamental_matrix` | `/v1/factors/query` | Optional `matrix_id`, `relation_type`, `horizons`, `row_factors` (`<=128`), `col_factors` (`<=128`) | Sliced `mfmat.fundamental-matrix.v1` slope or `[-1, +1]` correlation view (`preview` views gated to authorized tiers) |
| `get_factor_matrix` | `/v1/factors/matrix` | Empty JSON `{}` | Frozen `mfmat.factor-matrix.v1` baseline slope snapshot |
| `audit_point_in_time` | `/v1/quality/point-in-time` | `source_basis`, `as_of_ms`, `rows` (`1..10,000` items of `observed_ms`, `published_ms`, `received_ms`) | Aggregate verdict `{total_rows, visible_rows, future_rows, invalid_order_rows, passed}` |
| `audit_split_overlap` | `/v1/quality/split-overlap` | `source_basis`, `validation_start_ms`, `embargo_ms`, `train`, `validation` (`<=1,000` combined rows) | Aggregate verdict `{train_rows, validation_rows, train_boundary_rows, train_embargo_rows, overlap_pairs, passed}` |
| `audit_vintage_asof` | `/v1/quality/vintage-asof` | `source_basis`, `availability_basis` (`published` / `received`), `as_of_ms`, `rows` (`1..10,000` items) | Verdict `{status: "PASS" \| "FAIL" \| "UNKNOWN", future_rows, future_revision_rows, superseded_revision_rows, ambiguous_precision_rows, passed}` |
| `batch_execute` | `/v1/batch` | `requests` (`1..16` items of `{id, tool, params}`, up to `10,000` combined temporal rows) | Multi-request batch envelope `{total, succeeded, failed, results}` |

Operational `GET` probes on `MfmatClient` and `AsyncMfmatClient`: `GET /healthz` (`healthz()`), `GET /readyz` (`readyz()`), and authenticated `GET /v1/tenant/usage` (`get_tenant_usage()`), returning `X-Catalog-Generation`, `X-Data-Retention: none`, and `X-AI-Disclaimer` receipt headers.

## Quickstart (Zero API Key, 100% Synthetic Offline Evaluation)

```sh
python -m pip install -e ".[dev]"
python -B -m pytest -W error -q tests
python examples/01_factor_matrix_quickstart.py
python examples/06_vintage_revision_and_ci_gate.py
python examples/08_multiscale_epoch_dynamics_and_disclaimer.py
python examples/09_grounded_explainer_and_compliance_harness.py
```

### Register Local MCP Server (`Claude Code`, `Codex`, `Cursor`, `Gemini`)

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

### GitHub Actions CI/CD Dataset Leakage Gate (`mfmat-ci-gate`)

```yaml
- name: Audit dataset point-in-time & vintage integrity
  uses: Inseo1030/MFMAT@main
  with:
    input: ci/mfmat_audit_suite.json
    demo-local: "true"
```

### Python SDK: Epoch-vs-Epoch (`시점 대비 시점`) & Non-Advisory Harness

```python
from mfmat_sdk import (
    MANDATORY_FOOTER_KO,
    enforce_non_advisory_compliance,
    query_multi_dynamics_local,
)

resp = query_multi_dynamics_local({
    "domain_pair": "macro_to_macro",
    "scales": ["daily"],
    "context_regime": "baseline",
    "epoch_id": "epoch_current",
    "compare_epoch_id": "epoch_prior",
    "horizons": [1],
})
view = resp.matched_views[0]
note = (
    f"Yield-to-liquidity slope: {view.cell(1, 'yield_change_index', 'liquidity_index'):+.4f} "
    f"(delta {view.delta_cell(1, 'yield_change_index', 'liquidity_index'):+.4f}).\n"
    f"{MANDATORY_FOOTER_KO}"
)
assert enforce_non_advisory_compliance(note).passed is True
```

## Clean-Room Boundary, Documentation & Institutional Onboarding

- **Clean-Room & Trade-Secret Policy**: This public repository distributes **thin HTTP/MCP client wrappers, strict wire schemas, and 100% synthetic preview fixtures only (`PUBLIC_RELEASE_MANIFEST.json`)**. Core offline estimation pipelines, model weights, internal feature compositions, and the hardened 14-file zero-dependency serving wheel (`mfmat-quality-api`) remain proprietary trade secrets licensed under separate B2B agreements ([`TERMS_SUMMARY.md`](TERMS_SUMMARY.md), [`COMPLIANCE.md`](COMPLIANCE.md)).
- **Enterprise PoC & R&D Sponsorship**:
  - Institutional R&D network pilots (30-60 day Design Partner PoC) & air-gapped on-premise containers: [`COMMERCIAL_OVERVIEW.md`](COMMERCIAL_OVERVIEW.md)
  - Open-source R&D sponsorship & priority preview lanes: [`SPONSORSHIP.md`](SPONSORSHIP.md) and [GitHub Sponsors (`@Inseo1030`)](https://github.com/sponsors/Inseo1030)
  - Machine-readable index for coding agents: [`llms.txt`](llms.txt), [`schemas/openapi_v1.json`](schemas/openapi_v1.json), [`schemas/mcp_tools_v1.json`](schemas/mcp_tools_v1.json)

## 한국어 요약 및 필수 법적 고지 (Korean Overview & Disclaimer)

**엠에프매트(MFMAT, Multi-Fundamental Matrix)**는 인허가 금융회사(자산운용사, 증권사, 은행, 선물사, 등록 투자자문 및 일임사)의 퀀트운용 및 모델위험관리(MRM) 파이프라인과 금융 데이터 인프라 팀을 위해 설계된 **시점 및 빈티지 미래참조 누수 감사(단일 트랜잭션 최대 `10,000`행, `4 MiB`) 및 다중 스케일(`intraday`~`quarterly`), 시점 대비 시점(`delta_values`) 128축 멀티역학 통계 조회용 `Apache-2.0` Python SDK, CI 게이트, 비자문 컴플라이언스 하네스(`mfmat-harness`), MCP 브리지(`mfmat-sdk` `v0.8.7`)**입니다.

1. **AI 부정확성 및 투자 책임 100% 사용자 귀속**: 본 소프트웨어의 모든 행렬, 상관, 기울기 및 멀티역학 산출물은 AI 및 통계 추정 모델이 생성한 근사 참고치로서 **정확하지 않으며 언제든 실수, 오류, 지연, 체제 왜곡을 포함할 수 있습니다.** 이는 확정적 경제 및 금융 지표나 투자자문, 매매신호가 아니며, **해당 결과를 참조하여 행하는 모든 투자 및 운용 의사결정에 따른 손실과 법적, 경제적 책임은 100% 전적으로 사용자 본인(도입 기관)에게 귀속됩니다.**
2. **클린룸 공개 원칙 및 역공학 금지**: 본 공개 저장소에는 클라이언트 스키마와 100% 합성(`synthetic`) 검증 픽스처만 포함됩니다. 오프라인 모델 구조, 가중치 및 내부 학습 파이프라인은 영업비밀로서 공개하지 않으며(일부 오프라인 거시 검증 시 미국 노동통계국 등 공개 공공 통계를 상위 수준에서 참고함, 해당 기관은 파생 분석을 보증하지 않음), 상용 서빙 런타임 및 스냅샷에 대한 역공학, 디컴파일 및 반복 질의 기반 모델 추출 시도는 엄격히 금지됩니다.
