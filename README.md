<div align="center">
  <img src="assets/brand/wordmark.svg" alt="MFMAT — Multi-Fundamental Matrix" width="440" />
  <h3>여러 펀더멘털, 한 장의 행렬로.<br/><sub>Signed Micro-to-Macro Factor Slope Matrices &amp; Point-in-Time Timing Audits for AI Agents</sub></h3>
  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/SDK_License-Apache--2.0-0B1323?labelColor=0B1323&color=7AFFD0" alt="Apache-2.0" /></a>
    <a href="mcp.json"><img src="https://img.shields.io/badge/MCP-2025--11--25-0B1323?labelColor=0B1323&color=7AFFD0" alt="MCP 2025-11-25" /></a>
    <a href="COMPLIANCE.md"><img src="https://img.shields.io/badge/Scope-Non--Advisory_%7C_No_Row_Retention-0B1323?labelColor=0B1323&color=FFC78B" alt="Compliance" /></a>
  </p>
  <img src="assets/brand/brand-hero.webp" alt="MFMAT Input Series -> Cutoff Boundary -> Signed Factor Matrix" width="760" />
</div>

**MFMAT (*Multi-Fundamental Matrix*)** is an Apache-2.0 Python SDK, schema suite, and Model Context Protocol (MCP) stdio bridge (`mfmat-sdk` `v0.2.0`) for reading published micro-to-macro factor slope snapshots (`mfmat.factor-matrix.v1`) and auditing non-personal dataset timestamps for causal point-in-time leakage and train/validation split bleed.

> **숫자만 말고, 시각과 근거까지. 요인과 목표의 관계를 AI가 읽을 수 있게.**  
> This public repository distributes the **thin client SDK, wire schemas, and deterministic synthetic preview fixtures only**. Proprietary model architectures, offline training pipelines, and frozen model bundles remain strictly private and are never included in this repository.

## 3-Tool Service Surface (`MCP 2025-11-25` & `REST v1`)

| MCP Tool | REST Endpoint (`POST`) | Input Scope | Output Summary |
|---|---|---|---|
| `get_factor_matrix` | `/v1/factors/matrix` | Empty JSON `{}` | Frozen `mfmat.factor-matrix.v1` snapshot: signed standardized slopes `weights[h][m][f]` across release steps `h`, macro targets `m`, and micro inputs `f`, paired with `as_of_ms`, `micro_status` (`observed` / `stale` / `missing`), `micro_received_ms`, `train_label_counts`, `model_sha256`, and `panel_sha256` |
| `audit_point_in_time` | `/v1/quality/point-in-time` | `source_basis`, `as_of_ms`, `rows` (`observed_ms`, `published_ms`, `received_ms`; up to 1,000 rows / 128 KiB) | Aggregate counts `{total_rows, visible_rows, future_rows, invalid_order_rows, passed}` — zero row values accepted or echoed |
| `audit_split_overlap` | `/v1/quality/split-overlap` | `source_basis`, `validation_start_ms`, `embargo_ms`, `train`, `validation` (`decision_ms`, `outcome_ms`; up to 1,000 combined rows) | Aggregate counts `{train_rows, validation_rows, invalid_train_rows, invalid_validation_rows, train_boundary_rows, train_embargo_rows, validation_boundary_rows, overlap_pairs, passed}` |

## Quickstart (Zero API Key — Synthetic Local Preview)

Install `mfmat-sdk` with Python 3.10 or newer:

```sh
python -m pip install .
```

Register the local MCP preview bridge in your MCP client (`--demo-local` serves deterministic synthetic fixtures with zero network calls or credentials):

```json
{
  "mcpServers": {
    "mfmat": {
      "command": "python",
      "args": [
        "-m",
        "mfmat_sdk.mcp_bridge",
        "--demo-local"
      ]
    }
  }
}
```

Run the bundled offline examples:

```sh
python examples/01_factor_matrix_quickstart.py
python examples/02_point_in_time_leakage_audit.py
python examples/03_split_overlap_and_embargo_gate.py
python examples/04_openai_anthropic_agent_loop.py
python examples/05_client_error_and_auth_handling.py
```

## Reading a Signed Factor Matrix (`mfmat.factor-matrix.v1`)

Below is an illustrative **synthetic** 1-step-ahead slice (`source_basis="synthetic"`, `receipt_basis="simulated_clock"`). Every coefficient `weights[h][m][f]` represents the signed slope (in training standard deviations of forward macro change) per `+1` training standard deviation of micro input `f`, holding other model inputs fixed within the selected model region. Signs are always written explicitly (`+` / `-`) alongside numbers:

| Macro Target (`h = 1` step, synthetic preview) | `flow_imbalance` (`observed`) | `spread_bps` (`stale`) | `realized_vol` (`missing`) | `funding_rate` (`observed`) |
|---|---:|---:|---:|---:|
| `yield_change_index` | `+0.4200` | `-0.1800` | `+0.1100` | `+0.0900` |
| `liquidity_index` | `-0.1500` | `-0.3400` | `-0.2200` | `-0.0600` |
| `risk_index` | `+0.0800` | `+0.2900` | `+0.4400` | `+0.1400` |

> **Interpretation Boundary**: Correlated observational slopes are **not** economic causal effects, portfolio allocation weights, return predictions, or trading signals.

## Python Client Usage (Authorized Local or Enterprise Server)

When connected to an authorized MFMAT server instance (`MFMAT_API_BASE` + `MFMAT_API_TOKEN`), both synchronous (`MfmatClient`) and asynchronous (`AsyncMfmatClient`) clients validate every request and response strictly:

```python
from mfmat_sdk import MfmatClient

with MfmatClient(
    base_url="http://127.0.0.1:8765",
    api_key="YOUR_AUTHORIZED_BEARER_TOKEN",
) as client:
    snapshot = client.get_factor_matrix()
    slope = snapshot.slope(1, snapshot.macro_factors[0], snapshot.micro_factors[0])
    print(f"Schema: {snapshot.schema_version} | Sample slope: {slope:+.4f}")

    pit = client.audit_point_in_time({
        "source_basis": "synthetic",
        "as_of_ms": 1_750_000_000_000,
        "rows": [{"observed_ms": 1_749_999_990_000, "published_ms": 1_749_999_995_000, "received_ms": 1_750_000_000_000}],
    })
    print(f"Point-in-time audit passed: {pit.passed} ({pit.visible_rows}/{pit.total_rows} visible)")
```

## Empirical Public-Domain Validation Summary (U.S. BLS First Releases)

Offline research validation evaluated first-release monthly U.S. Bureau of Labor Statistics (*Employment Situation*, Jan 2015 – Dec 2024, 120 monthly releases; 4 industry employment inputs predicting 1-, 3-, and 6-release forward changes in Total Nonfarm Payrolls and Unemployment Rate across 30 frozen holdout decision dates / 160 overlapping horizon-target cells):

| Forecasting Baseline / Model (Frozen Holdout) | Standardized MAE (BLS) | Standardized Huber (BLS) |
|---|---:|---:|
| Global affine factor matrix (single-regime) | `0.1710` | `0.03296` |
| Learned routed factor-matrix selector | `0.1760` | `0.03635` |
| Fixed ridge regression on identical masked inputs | `0.1906` | `0.03620` |
| Zero macro change baseline | `0.2210` | `0.05049` |

*Disclosure & Attribution*: Underlying employment statistics were compiled from U.S. Bureau of Labor Statistics (BLS) archived news releases (`receipt_basis="archived_publication_time"`). BLS cannot vouch for the data or analyses derived from these data after retrieval from `bls.gov`. On this 30-release holdout window, the single-regime global affine matrix achieved lower error than the routed selector (`0.1710` vs. `0.1760`), illustrating that regime routing does not guarantee universal outperformance.

## Compliance, Commercial Licensing & Documentation

- **Non-Advisory & Non-Custodial Utility**: Emits standardized statistical slopes and aggregate timestamp counts only. Zero investment advice, zero asset selection, zero order execution, zero virtual-asset/wallet custody, and zero third-party market feed resale.
- **Commercial Availability Status**: Public self-serve cloud billing and automated sponsor compute credits are **not active**. Commercial access (enterprise snapshot feeds, hosted API pilots, or air-gapped on-premise containers) is provided solely through separate written B2B evaluation or licensing agreements.
- Reference documents: [`COMMERCIAL_OVERVIEW.md`](COMMERCIAL_OVERVIEW.md) · [`COMPLIANCE.md`](COMPLIANCE.md) · [`TERMS_SUMMARY.md`](TERMS_SUMMARY.md) · [`assets/brand/BRAND_GUIDELINES.md`](assets/brand/BRAND_GUIDELINES.md) · [`examples/README.md`](examples/README.md) · [`llms.txt`](llms.txt) · [`schemas/openapi_v1.json`](schemas/openapi_v1.json)

## 한국어 요약 (Korean Overview)

**MFMAT(Multi-Fundamental Matrix)**는 기준 시각(`as_of_ms`)까지 관측된 미시 요인이 향후 1·3·6회 뒤 거시 지표 변화에 반영되는 부호 있는 표준화 기울기 행렬(`mfmat.factor-matrix.v1`)을 조회하고, 비개인 시각 메타데이터의 시점 인과성(`audit_point_in_time`) 및 학습·검증 구간 중첩(`audit_split_overlap`)을 점검하는 **Apache-2.0 Python SDK 및 MCP 브리지(`mfmat-sdk` `0.2.0`)**입니다.

- **핵심 기술 분리**: 이 공개 저장소에는 얇은 클라이언트 SDK, 입출력 스키마, 100% 합성(`synthetic`) 로컬 미리보기 픽스처만 포함되며, 내부 모델 구조·학습 파이프라인·가중치 번들은 포함하지 않습니다.
- **비자문·데이터 최소 수집 원칙**: 종목 추천·투자 비중·매매 신호·주문 전달·제3자 시세 재배포 기능을 제공하지 않으며, 품질 검사 도구는 정수형 UTC 밀리초 시각 외의 추가 필드(`price`, `symbol`, `account` 등)를 스키마 경계에서 즉시 거부(`HTTP 422`)합니다.
- **상용 제공 상태**: 현재 공개 자동 결제 및 후원 연동 크레딧은 운영하지 않으며, 국내외 리서치·에이전트 개발팀을 위한 설계 파트너 실증 및 기업용 API·온프레미스 라이선스는 별도 서면 계약을 통해 제공됩니다([`COMMERCIAL_OVERVIEW.md`](COMMERCIAL_OVERVIEW.md) 참조).
