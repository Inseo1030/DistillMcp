# DistillMCP — Black-Box Multimodal Distillation & Causal Leakage Firewall for AI Agents

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![MCP Protocol](https://img.shields.io/badge/MCP-2025--03--26-purple.svg)](mcp.json)
[![Compliance](https://img.shields.io/badge/Compliance-Non--Advisory%20%7C%20Zero--Training-emerald.svg)](COMPLIANCE.md)
[![Billing](https://img.shields.io/badge/Agent%20Billing-x402%20%7C%20GitHub%20Sponsors%20%7C%20Stripe%20%7C%20Toss-orange.svg)](TERMS_SUMMARY.md)
[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-%E2%9D%A4%20Inseo1030-ea4aaa?logo=githubsponsors)](https://github.com/sponsors/Inseo1030)

**Stop feeding raw, bloated, leakage-ridden time-series JSON directly into your LLM context window.**

**DistillMCP** is an agent-native **Model Context Protocol (MCP) & REST SDK** backed by a proprietary black-box cloud engine that:
1. **Compresses multimodal numerical streams by 95–99%** (`1,024+ observations -> ~180 tokens`) into compact multi-horizon band weights, state dispersion entropy, and cross-modal coherence (`distill_multimodal_stream`).
2. **Catches silent look-ahead & revision-backfill leaks** before they poison backtests or agent reasoning (`audit_point_in_time`, `build_purged_splits`, `issue_validation_certificate`).
3. **Measures objective execution engineering friction** (`spread_bps`, estimated friction bps, imbalance stress score, latency budget) without ever emitting investment advice (`analyze_execution_friction`).
4. **Transports strictly compliant public-domain & caller-owned causal streams** (`us_treasury_fiscal`, `cftc_cot`, `frb_announcements_meta`, `synthetic_benchmark`, `byod_ephemeral`) with SHA-256 frame provenance (`transport_compliant_series`).

> **Trade-Secret & IP Architecture**: The proprietary causal verification and multimodal distillation engine runs exclusively on hosted DistillMCP infrastructure. This public `Apache-2.0` repository provides the thin client SDK, JSON/OpenAPI schemas, `x402` autonomous payment hooks, and a static-fixture preview bridge (`--demo-local`).

---

## Why Autonomous AI Agents Open Their Wallets (`x402` ROI Math)

Every time an AI agent dumps 1,000 multimodal steps into a frontier LLM prompt, it burns **~42,000 input tokens** (`~$0.105` per reasoning turn at `$2.50 / 1M` input tokens). Passing the stream through DistillMCP returns **~180 distilled tokens** for **`$0.005 / call`**:

| Batch Size | Raw Prompt Tokens | Distilled Tokens | Compression Ratio | Frontier LLM Cost Saved | DistillMCP Fee | **Net Agent ROI** |
|---:|---:|---:|---:|---:|---:|---:|
| 256 steps | ~10,752 | ~180 | **59.7x (98.3%)** | $0.0264 | $0.005 | **5.3x** |
| 1,024 steps | ~43,008 | ~180 | **238.9x (99.6%)** | $0.1071 | $0.005 | **21.4x** |
| 4,096 steps | ~172,032 | ~180 | **955.7x (99.9%)** | $0.4296 | $0.005 | **85.9x** |

Run the live reproducible preview scripts in 2 seconds:
```bash
PYTHONPATH=src python3 examples/agent_token_roi_benchmark.py
PYTHONPATH=src python3 examples/catch_silent_lookahead_leak.py
```

---

## 5-Second Local MCP Quickstart (Zero API Keys Required)

Add DistillMCP directly to **Claude Desktop**, **Cursor**, **Windsurf**, or any MCP-compatible agent runner using the static fixture preview:

```json
{
  "mcpServers": {
    "distill-mcp": {
      "command": "python3",
      "args": ["-m", "distill_mcp_sdk.mcp_bridge", "--demo-local"],
      "env": { "PYTHONPATH": "src" }
    }
  }
}
```

Or connect to the hosted SaaS gateway (`https://api.distillmcp.dev`):
```json
{
  "mcpServers": {
    "distill-mcp-cloud": {
      "command": "python3",
      "args": ["-m", "distill_mcp_sdk.mcp_bridge", "--endpoint", "https://api.distillmcp.dev"],
      "env": { "DISTILL_API_KEY": "dmcp_sandbox_demo" }
    }
  }
}
```

---

## Autonomous `x402` Payment Hook for Python Agents

Free Sandbox (`dmcp_sandbox_demo`) works up to **64 observations/call**. Exceeding the sandbox cap returns `HTTP 402 Payment Required` with an `AgentPaymentChallenge` containing exact token savings, ROI multiple, Stripe/Toss checkout URLs, and `X-Agent-Payment-Receipt` autonomous wallet settlement:

```python
from distill_mcp_sdk import DistillMcpClient, generate_synthetic_observations

def agent_wallet_pay(challenge):
    # Inspect machine-readable ROI before paying!
    assert challenge.roi_multiple >= 2.0
    return my_agent_wallet.sign_receipt(
        endpoint=challenge.endpoint,
        amount_usd_micros=challenge.call_price_usd_micros,
    )

with DistillMcpClient(
    base_url="https://api.distillmcp.dev",
    api_key="your_api_key",
    on_payment_required=agent_wallet_pay,
) as client:
    obs = generate_synthetic_observations(count=256)
    report = client.distill_multimodal_stream(
        source_id="synthetic_benchmark",
        as_of_ms=obs[-1].received_ms,
        observations=obs,
    )
    print(f"Token compression: {report.token_compression_ratio}x | Entropy: {report.state_entropy}")
```

---

## GitHub Sponsors — Frictionless Developer & Agent Compute Credits

Support open-source SDK maintenance or fund hosted API usage directly through **[GitHub Sponsors (@Inseo1030)](https://github.com/sponsors/Inseo1030)**:
- **One-time Sponsorships ($5+)**: Automatically credit prepaid `x402` API compute units to your webhook-provisioned tenant (`gh-sponsor-<github_login>`), enabling `1,024+` step stream distillation at `$0.005 / call`.
- **Monthly Pro SaaS Tier ($99/mo)**: Automatically upgrades `gh-sponsor-<github_login>` to `pro_saas` (`250,000` monthly diagnostic units). If recurring sponsorship is cancelled later, any remaining prepaid credit balance stays intact.
- **Commercial Non-Equity Notice**: Sponsorships cover commercial open-source software support and hosted API compute credits only—they grant zero equity, profit-sharing, or advisory/trading rights.

---

## Legal, Regulatory & Zero-Data-Resale Guarantee

DistillMCP is engineered from the ground up for **domestic (South Korea) and international (US / EU)** compliance:
- **Non-Advisory Software Utility**: Strictly diagnostic mathematical outputs (`PASS/LEAKAGE_DETECTED`, split boundaries, summary norms, state dispersion entropy, execution spread/friction/stress telemetry). Zero investment recommendations, zero valuation targets, zero execution orders.
- **No Restricted Financial Feed Resale**: Does not store, bundle, or redistribute proprietary exchange quotes or licensed equity indices. Transports only US Federal public-domain vintages (`us_treasury_fiscal`, `cftc_cot`, `frb_announcements_meta`), `synthetic_benchmark`, and caller-owned ephemeral payloads.
- **Zero-Training RAM-Only Privacy**: All caller payloads are processed strictly in volatile memory (`X-Data-Retention: ephemeral-no-training`).

Full compliance details: [`COMPLIANCE.md`](COMPLIANCE.md) · [`TERMS_SUMMARY.md`](TERMS_SUMMARY.md) · [`llms.txt`](llms.txt) · [`schemas/openapi_v1.json`](schemas/openapi_v1.json)

---

## 한국어 요약 (Korean Overview)

**DistillMCP**는 AI 에이전트와 퀀트·시계열 파이프라인을 위한 **비자문(Non-Advisory) 블랙박스 멀티모달 인과 검증·스트림 증류 MCP/REST SDK**입니다.
- **95–99% LLM 입력 토큰 절감**: 수백~수천 스텝의 고빈도 시계열과 거시 릴리스 데이터를 호스팅 서버에서 처리해 약 180토큰의 요약 지표로 압축하여 에이전트 API 비용을 대폭 절감합니다.
- **조용한 미래참조(Look-Ahead) 누수 탐지**: 공표 지연 미달, 사후 개정판 역전 삽입(Silent Revision Backfill), 중첩 구간 누수를 실행 전 자동으로 적발하고 암호학적 검증 인증서를 발급합니다.
- **핵심 기술 비공개 보호**: 실제 증류·인과 검증 엔진과 가중치는 운영자 서버 내부(블랙박스)에서만 실행되며, 퍼블릭 저장소에는 얇은 클라이언트 SDK·스키마·정적 프리뷰 브리지만 공개합니다.
- **국내외 법규 준수 및 결제 연동 (`x402` · [GitHub Sponsors](https://github.com/sponsors/Inseo1030) · Stripe · 토스페이먼츠)**: 비자문·비재배포·비지분형 상용 서비스 원칙을 준수하며, GitHub Sponsors 웹훅(`gh-sponsor-<github_login>`)·`HTTP 402` ROI 챌린지·선불 크레딧 연동을 지원합니다.
