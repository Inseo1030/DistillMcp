# Legal & Regulatory Compliance Charter (`DistillMCP`)

**Classification**: Non-Advisory Mathematical & Causal Systems-Engineering Utility  
**Data Retention**: Ephemeral RAM-Only Processing (`X-Data-Retention: ephemeral-no-training`)

## 1. Domestic (South Korea) & International (US / EU) Regulatory Boundaries

1. **Non-Advisory Software Utility (자본시장법 제6조·제17조·제101조 / US Investment Advisers Act & CFTC Publisher Exclusion / EU MiCA)**
   - DistillMCP **never** generates, recommends, or transmits investment advice, asset selection, valuation targets, or directional execution orders.
   - All outputs are deterministic, objective mathematical and systems metrics:
     - Point-in-time causal timestamp verification and revision-backfill leakage audits
     - Chronological walk-forward split manifests with purge + embargo intervals
     - Cryptographically signed validation-hygiene certificates
     - Multi-horizon band distributions, state dispersion entropy, cross-modal coherence, and LLM input token compression ratios
     - Non-directional execution engineering friction metrics (quoted spread in bps, estimated execution friction in bps, imbalance stress score, and latency budget status)

2. **No Proprietary Financial Feed Redistribution (저작권법 제93조 · 부정경쟁방지법 · Third-Party Licensing)**
   - DistillMCP does **not** store, broker, resell, or redistribute private or vendor-restricted exchange market data, proprietary equity index series, or paid third-party data feeds.
   - The compliant data-transport endpoint (`POST /v1/transport/compliant-series`) strictly restricts transport to:
     - Verified public-domain government releases (`us_treasury_fiscal`, `cftc_cot`, `frb_announcements_meta`) with explicit statutory source attribution
     - Deterministic clean-room `synthetic_benchmark` streams
     - Caller-attested `byod_ephemeral` streams processed ephemerally in RAM without retention

3. **Non-Custodial / Non-Brokerage / Zero-Training Data Minimization (특금법 · 개인정보보호법 PIPA · GDPR)**
   - The hosted MCP/API platform never accepts customer exchange credentials, never holds customer funds, and never routes customer orders.
   - Customer payloads are held exclusively in volatile memory for the duration of the HTTP/MCP call and are never logged to disk for training.

4. **GitHub Sponsors & Non-Securities Commercial Boundary (자본시장법 · 기부금품법 · 전자상거래법)**
   - Sponsorships via [GitHub Sponsors (@Inseo1030)](https://github.com/sponsors/Inseo1030) represent commercial open-source SDK maintenance support and/or prepaid hosted API compute credits / SaaS tier access (`gh-sponsor-<github_login>`).
   - They convey zero equity, zero profit-sharing, zero debt/dividend claims, and involve no investment solicitation (자본시장법상 증권형 크라우드펀딩·유사수신 비해당; 기부금품법상 무상 기부금품 모집이 아닌 오픈소스 유지보수 및 API 연산 서비스 대가성 후원·결제). Unused prepaid compute credits remain preserved upon recurring sponsorship cancellation.
