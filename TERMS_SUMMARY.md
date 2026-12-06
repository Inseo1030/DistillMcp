# MFMAT Commercial & Open-Source Terms Summary

- **Open-Source Client SDK (`Apache-2.0`)**: Everything in this public repository (`mfmat-sdk`, `schemas/`, `examples/`, and `assets/brand/`) is provided under `Apache-2.0` (with attribution notices in [`NOTICE`](NOTICE)). It includes thin HTTP/MCP client wrappers, wire-format validators, and synthetic preview fixtures only.
- **Server Runtime & Frozen Factor Snapshots (Separate Commercial License)**: The MFMAT serving runtime, offline training pipeline, and operator-certified factor weight snapshots (`mfmat.factor-matrix.v1`) are proprietary assets licensed separately under individual written B2B evaluation, SaaS, or air-gapped on-premise agreements.
- **Current Availability**:
  - Local preview (`python -m mfmat_sdk.mcp_bridge --demo-local`) works offline immediately with zero API keys or fees using synthetic data.
  - Public self-serve checkout and automated GitHub Sponsors compute-credit webhooks are **not active**. No hosted credits or SLAs are promised without a signed order form.
- **No Training on Caller Inputs**: Timestamp audit payloads are evaluated ephemerally in memory (`Cache-Control: no-store`) and are never logged or used to train models.
- **Warranty & Liability**: The public SDK is provided `"AS IS"` under `Apache-2.0` Section 7–8. Callers remain solely responsible for upstream data permissions, downstream modeling decisions, and regulatory compliance in their jurisdiction.
