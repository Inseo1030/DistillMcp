# DistillMCP — Black-Box Multimodal Distillation & Causal Leakage Firewall for AI Agents

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![MCP Protocol](https://img.shields.io/badge/MCP-2025--03--26-purple.svg)](mcp.json)
[![Compliance](https://img.shields.io/badge/Compliance-Non--Advisory%20%7C%20Zero--Training-emerald.svg)](COMPLIANCE.md)

DistillMCP is an Apache-2.0 Python SDK and Model Context Protocol (MCP) bridge for time-series diagnostics. The public repository contains the client, request and response schemas, and a local preview using bundled synthetic fixtures. It does not include the hosted analysis engine.

## Local MCP quickstart (no API key)

From the repository root, install the SDK with Python 3.10 or newer:

```sh
python -m pip install .
```

Add the bridge to your MCP runner. Set `command` to the Python interpreter where you installed the SDK (use its absolute path if the runner has a different environment):

```json
{
  "mcpServers": {
    "distill-mcp": {
      "command": "python",
      "args": [
        "-m",
        "distill_mcp_sdk.mcp_bridge",
        "--demo-local"
      ]
    }
  }
}
```

The local bridge shows request and response shapes for multi-fundamental output weight matrices, stream distillation, point-in-time audits, chronological splits, multi-agent consensus, stream-burst conflation, cross-sectional panel hygiene, execution-friction metrics, and data transport. It returns fixture results; it does not run the hosted algorithms or audit real datasets.

## Synthetic token and cost example

Run the local examples from the repository root:

```sh
python examples/multifundamental_matrix_weights_workflow.py
python examples/agent_token_roi_benchmark.py
python examples/catch_silent_lookahead_leak.py
python examples/catch_multi_agent_echo_chamber.py
python examples/openai_anthropic_agent_tool_loop.py
python examples/autonomous_402_budget_and_compliance_guard.py
python examples/event_burst_shaper_and_panel_hygiene.py
python examples/walk_forward_purged_splits_pipeline.py
python examples/why_distillmcp_vs_raw_api.py
```

See [`examples/README.md`](examples/README.md) for OpenAI (`export_openai_function_tools`), Anthropic (`export_anthropic_tools`), and MCP wiring recipes.
The benchmark estimates raw input tokens by dividing the compact JSON character count by four and uses a fixed 180-token fixture response. This is not a tokenizer measurement. The dollar figures assume $2.50 per million LLM input tokens and an illustrative $0.005 analysis fee. The last column divides estimated LLM savings by that fee; it is not net ROI. None of these figures are hosted measurements, actual costs, or live pricing.

| Observations | Estimated raw tokens | Fixed fixture tokens | Raw / fixture tokens | Estimated LLM savings before fee | Savings / assumed fee |
|---:|---:|---:|---:|---:|---:|
| 128 | 6,782 | 180 | 37.68× | $0.0165 | 3.30× |
| 256 | 13,536 | 180 | 75.20× | $0.0334 | 6.68× |
| 512 | 27,045 | 180 | 150.25× | $0.0672 | 13.43× |
| 1,024 | 54,056 | 180 | 300.31× | $0.1347 | 26.94× |

The [public request schema](src/distill_mcp_sdk/schemas.py) accepts **4 to 1,024 observations per distillation call**. Hosted plans may impose lower limits.

## Hosted SDK example (availability pending)

Use this example only after hosted sandbox access is confirmed. This sample sends bundled synthetic data and does not configure automatic payment.

```python
from distill_mcp_sdk import DistillMcpClient, generate_synthetic_observations

obs = generate_synthetic_observations(count=64)
with DistillMcpClient(
    base_url="https://api.distillmcp.dev",
    api_key="dmcp_sandbox_demo",
) as client:
    report = client.distill_multimodal_stream({
        "source_id": "synthetic_benchmark",
        "as_of_ms": obs[-1].received_ms,
        "observations": obs,
    })
    print(f"Token compression: {report.token_compression_ratio}x | Entropy: {report.state_entropy}")
```

The SDK can surface a DistillMCP `HTTP 402` payment challenge. The optional payment callback retries with a DistillMCP-specific `X-Agent-Payment-Receipt` header. Compatibility with generic x402 clients or wallets has not been verified.

## GitHub Sponsors and hosted credits

The [GitHub Sponsors profile](https://github.com/sponsors/Inseo1030) is pending public approval. Automatic hosted credits for the proposed one-time $5+ and monthly $99 tiers are not active. The webhook and end-to-end credit delivery must be verified before these benefits are offered. This README does not promise credits for a sponsorship made before activation.

---

## Legal, Regulatory & Zero-Data-Resale Guarantee

DistillMCP is engineered from the ground up for **domestic (South Korea) and international (US / EU)** compliance:
- **Non-Advisory Software Utility**: Strictly diagnostic mathematical outputs (`PASS/LEAKAGE_DETECTED`, split boundaries, summary norms, state dispersion entropy, execution spread/friction/stress telemetry). Zero investment recommendations, zero valuation targets, zero execution orders.
- **No Restricted Financial Feed Resale**: Does not store, bundle, or redistribute proprietary exchange quotes or licensed equity indices. Transports only US Federal public-domain vintages (`us_treasury_fiscal`, `cftc_cot`, `frb_announcements_meta`), `synthetic_benchmark`, and caller-owned ephemeral payloads.
- **Zero-Training RAM-Only Privacy**: All caller payloads are processed strictly in volatile memory (`X-Data-Retention: ephemeral-no-training`).

Full compliance details: [`COMPLIANCE.md`](COMPLIANCE.md) · [`TERMS_SUMMARY.md`](TERMS_SUMMARY.md) · [`FUNDING_AND_ROADMAP.md`](FUNDING_AND_ROADMAP.md) · [`llms.txt`](llms.txt) · [`schemas/openapi_v1.json`](schemas/openapi_v1.json)

---

## 한국어 요약 (Korean Overview)

DistillMCP는 시계열 진단용 Apache-2.0 Python SDK 및 MCP 브리지입니다. 공개 저장소의 `--demo-local`은 API 키 없이 합성 예제의 입력·출력 형식을 보여줍니다. 실제 시계열을 검증하는 운영 엔진은 포함하지 않습니다.

- 표의 토큰·비용 절감 수치는 고정 180토큰 응답을 사용한 로컬 예제 추정치입니다. 운영 실측이나 확정 요금이 아닙니다.
- 공개 요청 스키마는 호출당 관측값 4~1,024개를 허용합니다. 호스팅 플랜의 한도는 더 낮을 수 있습니다.
- 호스팅 샌드박스와 GitHub Sponsors의 $5 이상 일회성·월 $99 후원 자동 크레딧은 아직 이용할 수 없습니다. 공개 승인과 실제 연동을 확인한 뒤 안내합니다. 표준 x402 지갑과의 호환성은 검증 전입니다.
