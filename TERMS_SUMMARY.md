# DistillMCP Commercial Terms Summary

- **SDK License**: This client repository (`distill-mcp-sdk`) is licensed under `Apache-2.0` and contains thin API/MCP wrappers, schema contracts, and static preview fixtures only.
- **Hosted Black-Box Engine & SaaS API**: The proprietary server-side multimodal distillation and causal verification engine executes exclusively on hosted DistillMCP infrastructure under commercial SaaS / Enterprise agreements; model internals, weights, and server heuristics are never disclosed or distributed in this SDK.
- **Metered Agent Billing (`x402-compatible/v1`) & GitHub Sponsors**:
  - Free Sandbox tier permits up to **64 observations/records per call** and **250 monthly diagnostic units** at **$0**.
  - High-volume payloads or exhausted sandbox quotas return `HTTP 402 Payment Required` with an `AgentPaymentChallenge` JSON object detailing exact LLM token savings, dollar ROI multiple, GitHub Sponsors (`https://github.com/sponsors/Inseo1030`), Stripe/Toss checkout URLs, and `X-Agent-Payment-Receipt` autonomous credit settlement.
  - **GitHub Sponsors Legal Framing**: Sponsorships via `https://github.com/sponsors/Inseo1030` constitute commercial open-source SDK maintenance support and/or prepaid hosted API compute credits / SaaS access (`gh-sponsor-<github_login>`), with zero equity, profit-sharing, or investment rights. Unused prepaid credits remain preserved even if recurring sponsorship is cancelled.
- **Zero-Training Guarantee**: Caller inputs are never retained or incorporated into proprietary model training (`X-Data-Retention: ephemeral-no-training`).
- **Disclaimer**: Software is provided as a mathematical data-integrity and compression utility only; callers remain solely responsible for their downstream models, compliance obligations, and upstream data rights.
