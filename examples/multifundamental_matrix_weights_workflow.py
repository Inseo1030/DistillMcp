"""Flagship offline example: Mixed numeric + text multi-fundamental output matrix weights & 402 dimension gate.

Demonstrates DistillMCP's primary commercial output surface:
  1. Fusing heterogeneous numeric matrices, time-series records, and causal text digests into
     non-advisory output weight matrices (`coupling_weight_matrix` N x N, `horizon_weight_matrix` N x 4,
     `eigen_mode_weights` K x N) via `--demo-local` static fixtures, then multiplying downstream agent
     feature vectors directly by the returned matrices.
  2. Plan-tier factor-dimension gating (`HTTP 402 FACTOR_DIMENSION_EXCEEDS_PLAN_LIMIT` when sending
     8 factors on `free_sandbox`, which limits to <= 4 factors) and automatic retry with a mock
     `X-Agent-Payment-Receipt` using offline `httpx.MockTransport`.

Note: Runs 100% offline with zero API keys; local `--demo-local` emits static placeholder weights,
while live hosted computation runs only on `https://api.distillmcp.dev` once publicly activated.
"""
from __future__ import annotations

import json

import httpx

from distill_mcp_sdk import (
    AgentToolDispatcher,
    DistillMcpClient,
    PaymentChallengeError,
)


def _matvec(matrix: list[list[float]], vec: list[float]) -> list[float]:
    return [round(sum(w * v for w, v in zip(row, vec)), 6) for row in matrix]


def _transpose_matvec(matrix: list[list[float]], vec: list[float]) -> list[float]:
    if not matrix:
        return []
    cols = len(matrix[0])
    return [round(sum(matrix[r][c] * vec[r] for r in range(len(matrix))), 6) for c in range(cols)]


def run_local_matrix_weight_pipeline() -> None:
    print("=== [1/2] Mixed Numeric + Text Multi-Fundamental Output Weight Matrices (--demo-local) ===")
    base_ms = 1_760_040_000_000
    dispatcher = AgentToolDispatcher(demo_local=True)

    payload = {
        "source_id": "synthetic_benchmark",
        "as_of_ms": base_ms + 240_000,
        "dense_matrix": {
            "factor_ids": ["macro_rate_diff", "freight_capacity_idx", "inventory_turn_ratio"],
            "row_observed_ms": [base_ms + k * 60_000 for k in range(4)],
            "row_received_ms": [base_ms + k * 60_000 + 300 for k in range(4)],
            "values": [
                [1.20, 0.85, 3.10],
                [1.24, 0.91, 3.05],
                [1.31, 0.97, 2.98],
                [1.35, 1.02, 2.92],
            ],
        },
        "factor_series": [
            {
                "factor_id": "energy_input_spread",
                "records": [
                    {
                        "series_id": "energy_input_spread",
                        "period_start_ms": base_ms + k * 60_000,
                        "observed_ms": base_ms + k * 60_000,
                        "published_ms": base_ms + k * 60_000 + 150,
                        "received_ms": base_ms + k * 60_000 + 350,
                        "vintage": 1,
                        "value": 42.0 + 0.6 * k,
                    }
                    for k in range(4)
                ],
            }
        ],
        "text_observations": [
            {
                "factor_id": "freight_capacity_idx",
                "observed_ms": base_ms + 120_000,
                "published_ms": base_ms + 120_100,
                "received_ms": base_ms + 120_250,
                "text_summary": "Regional terminal berth turnaround tightened by 14 percent week over week.",
                "structural_intensity": 0.72,
            },
            {
                "factor_id": "energy_input_spread",
                "observed_ms": base_ms + 300_000,
                "published_ms": base_ms + 300_100,
                "received_ms": base_ms + 320_000,  # Strictly after as_of_ms -> masked!
                "text_summary": "Future schedule revision excluded from causal window.",
                "structural_intensity": -0.8,
            },
        ],
        "include_narrative_summary": True,
    }

    report = dispatcher.call_tool("analyze_multifundamental_dynamics", payload)
    factors = report["factor_order"]
    coupling = report["coupling_weight_matrix"]
    horizon = report["horizon_weight_matrix"]
    modes = report["eigen_mode_weights"]

    assert factors == ["macro_rate_diff", "freight_capacity_idx", "inventory_turn_ratio", "energy_input_spread"]
    assert len(coupling) == 4 and all(len(r) == 4 for r in coupling)
    assert len(horizon) == 4 and all(len(r) == 4 for r in horizon)
    assert report["future_items_masked"] == 1
    assert report["text_observations_fused"] == 1

    # Downstream agent consumes returned weight matrices directly via linear algebra
    agent_feature_state = [1.0, -0.4, 0.8, 0.25]
    coupled_state = _matvec(coupling, agent_feature_state)
    horizon_loadings = _transpose_matvec(horizon, agent_feature_state)
    mode_projections = _matvec(modes, agent_feature_state)

    print(f"Factor order         : {factors}")
    print(f"Future items masked  : {report['future_items_masked']} | Text fused: {report['text_observations_fused']}")
    print(f"Coupling matrix 4x4  : {coupling}")
    print(f"Downstream W * x     : {coupled_state}")
    print(f"Horizon H^T * x      : {horizon_loadings}")
    print(f"Eigen mode U * x     : {mode_projections}")
    print(f"Preview summary      : {report['technical_dynamics_summary']}")


def run_dimension_gate_and_402_upgrade() -> None:
    print("\n=== [2/2] Factor-Dimension Tier Gate (8 factors -> 402 -> Metered Matrix Weights) ===")
    base_ms = 1_760_050_000_000
    factors_8 = [f"factor_{i}" for i in range(8)]

    def _mock_hosted(request: httpx.Request) -> httpx.Response:
        if request.url.path != "/v1/analysis/multifundamental-dynamics":
            return httpx.Response(404, json={"error": "NOT_FOUND"})
        body = json.loads(request.content.decode("utf-8"))
        n_factors = len(body["dense_matrix"]["factor_ids"])
        if n_factors > 4 and "X-Agent-Payment-Receipt" not in request.headers:
            return httpx.Response(
                402,
                json={
                    "protocol": "x402-compatible/v1",
                    "error": "payment_or_plan_upgrade_required",
                    "code": "FACTOR_DIMENSION_EXCEEDS_PLAN_LIMIT",
                    "endpoint": "/v1/analysis/multifundamental-dynamics",
                    "current_plan": "free_sandbox",
                    "required_plan": "agent_metered",
                    "call_price_usd_micros": 7500,
                    "estimated_llm_tokens_saved": 12000,
                    "estimated_llm_cost_saved_usd_micros": 30000,
                    "roi_multiple": 4.0,
                    "payment_methods": [],
                    "sandbox_hint": "Free sandbox supports <= 4 factors (received 8); upgrade or supply receipt for up to 16/32 factors.",
                },
            )
        k = min(4, n_factors)
        return httpx.Response(
            200,
            json={
                "schema_version": "distill-mcp/v1",
                "status": "PASS",
                "as_of_ms": body["as_of_ms"],
                "factor_order": factors_8,
                "horizon_labels": body["horizon_labels"],
                "causally_visible_steps": 4,
                "future_items_masked": 0,
                "text_observations_fused": 0,
                "coupling_weight_matrix": [
                    [round(0.45 if r == c else 0.08 / (abs(r - c) + 1), 6) for c in range(n_factors)]
                    for r in range(n_factors)
                ],
                "horizon_weight_matrix": [[0.3, 0.3, 0.2, 0.2] for _ in range(n_factors)],
                "eigen_mode_weights": [
                    [round(0.353553 if r == 0 else (0.5 if c == r else 0.0), 6) for c in range(n_factors)]
                    for r in range(k)
                ],
                "singular_values": [1.85, 0.92, 0.41, 0.19],
                "spectral_radius": 0.68,
                "effective_dynamical_rank": 2.45,
                "cross_modal_text_coupling": 0.0,
                "technical_dynamics_summary": "8x8 coupling matrix and 8x4 horizon weights ready for downstream pipeline consumption.",
                "weights_sha256": "b" * 64,
                "compute_latency_ms": 1.4,
                "compliance_attestation": {
                    "legal_classification": "non-advisory-statistical-analysis",
                    "data_retention": "ephemeral-no-training",
                    "source_license_class": "synthetic_benchmark",
                    "attribution": "Mock hosted response for offline SDK demonstration.",
                    "advisory_signals_present": False,
                },
            },
        )

    transport = httpx.MockTransport(_mock_hosted)
    req_8 = {
        "source_id": "synthetic_benchmark",
        "as_of_ms": base_ms + 240_000,
        "dense_matrix": {
            "factor_ids": factors_8,
            "row_observed_ms": [base_ms + r * 60_000 for r in range(4)],
            "row_received_ms": [base_ms + r * 60_000 + 200 for r in range(4)],
            "values": [[round(1.0 + 0.1 * c + 0.05 * r, 4) for c in range(8)] for r in range(4)],
        },
    }

    with DistillMcpClient(base_url="https://api.distillmcp.dev", transport=transport) as sandbox_client:
        try:
            sandbox_client.analyze_multifundamental_dynamics(req_8)
            raise AssertionError("Expected 402 FACTOR_DIMENSION_EXCEEDS_PLAN_LIMIT")
        except PaymentChallengeError as exc:
            assert exc.challenge.code == "FACTOR_DIMENSION_EXCEEDS_PLAN_LIMIT"
            print(f"Free sandbox 8-factor request -> HTTP 402 ({exc.challenge.code}, required={exc.challenge.required_plan})")

    with DistillMcpClient(
        base_url="https://api.distillmcp.dev",
        on_payment_required=lambda ch: f"v1.mock.multifund.{ch.call_price_usd_micros}",
        transport=transport,
    ) as paid_client:
        rep = paid_client.analyze_multifundamental_dynamics(req_8)
        assert len(rep.coupling_weight_matrix) == 8
        assert len(rep.horizon_weight_matrix) == 8
        print(
            f"Metered retry succeeded     -> {len(rep.coupling_weight_matrix)}x{len(rep.coupling_weight_matrix[0])} coupling weights, "
            f"spectral_radius={rep.spectral_radius}, rank={rep.effective_dynamical_rank}"
        )


def main() -> None:
    run_local_matrix_weight_pipeline()
    run_dimension_gate_and_402_upgrade()


if __name__ == "__main__":
    main()
