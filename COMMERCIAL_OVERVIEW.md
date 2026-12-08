# MFMAT Institutional Deployment, Sponsorship & Commercial Overview (`v0.8.7`)

![MFMAT Architecture Banner](assets/brand/banner.svg)

**MFMAT (*Multi-Fundamental Matrix*)** is engineered for **licensed financial institutions (asset managers, broker-dealers, banks, futures houses, and registered investment advisory or discretionary firms, specifically their Quant, Risk, and Model Risk Management [MRM] teams)** as well as **financial AI and data pipeline engineering teams** to enforce **10,000-row point-in-time and vintage revision CI gates** and query **quantized `128 x 128` multi-scale, epoch-contrast (`시점 대비 시점`) statistical dynamics** with zero data retention.

> **Mandatory Non-Advisory & Fallibility Notice**: All MFMAT matrices and dynamics outputs are approximate AI/statistical estimates that **can make mistakes and are NOT exact indicators** or investment advice. **100% of all investment, trading, and operational decision risks and liabilities rest solely with the user.** Internal model architectures and training pipelines remain proprietary trade secrets.

## 1. Deployment & Access Tracks (`mfmat-sdk v0.8.7`)

| Track | Scope & Delivery | Operational & Security Profile |
|---|---|---|
| **1. Open-Source SDK & CI Gate (`Apache-2.0`)** | `mfmat-sdk` (`v0.8.7`), `mfmat-ci-gate`, `mfmat-harness`, GitHub Action (`Inseo1030/MFMAT@main`), `--demo-local` synthetic MCP bridge | Zero credentials required; unlimited offline synthetic evaluation and schema validation |
| **2. Developer & R&D Team Plans / Sponsors** | Team CI Hygiene, Pro Multi-Matrix, and GitHub Sponsors tiers ([`SPONSORSHIP.md`](SPONSORSHIP.md)) | Scoped rotatable tokens, hard quota caps (zero surprise overage charges), `/v1/batch`, and dedicated `priority` concurrency lanes on upper tiers |
| **3. Stage 1 B2B Design Partner PoC (30-60 Days)** | Written B2B software license order form + electronic tax invoice for R&D network (`연구개발망`) evaluation | Up to **10 rotatable multi-tokens**, `15,000` monthly audits/queries, `10,000`-row (`4 MiB`) batch parity, schema & lag-hygiene engineering support (strictly non-advisory), and **12-Month Founding Rate Lock** |
| **4. Enterprise Air-Gapped On-Premise Container** | Signed 14-file pure-Python-stdlib wheel (`-OO` bytecode), rootless read-only container (`uid=65532`, `cap_drop: [ALL]`), frozen `128 x 128` snapshots | Zero external PyPI dependencies, zero outbound network egress (`internal: true`), optional internal loopback explainer (`127.0.0.1`), clearing on-premise non-outsourcing criteria (`비조치의견서 240002`) |

## 2. Regulatory & Security Controls Summary

1. **Network Separation & On-Premise Readiness**: Designed for self-hosted installation inside a financial institution's R&D network (`전자금융감독규정 제15조 제1항 단서`) or fully air-gapped internal data center without third-party cloud data-processing delegation (`금융위·금감원 비조치의견서 240002`).
2. **Zero Retention (`0 Bytes`)**: Every response enforces `X-Data-Retention: none` and `Cache-Control: no-store`. Ephemeral BYOD `customer_panel` observations and timestamp audit payloads are processed strictly in RAM and discarded immediately.
3. **Capital Markets Act (`자본시장법`) Non-Advisory Separation**: Individual security recommendations, target prices, portfolio weights, and interactive investment counseling are structurally excluded and blocked by `enforce_non_advisory_compliance`.

## 3. Technical Evaluation & Inquiries

- **Offline SDK & Compliance Check**: Run `examples/01_factor_matrix_quickstart.py` through `examples/09_grounded_explainer_and_compliance_harness.py`.
- **Institutional PoC & Licensing Inquiries**: Open an issue at [GitHub Issues (`Inseo1030/MFMAT`)](https://github.com/Inseo1030/MFMAT/issues), review [`SPONSORSHIP.md`](SPONSORSHIP.md), or contact `엠에프매트(MFMAT)` (`inseotropy@gmail.com`).
