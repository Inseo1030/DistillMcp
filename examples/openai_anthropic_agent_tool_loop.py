"""Runnable example: OpenAI / Anthropic tool-schema export and 3-step autonomous tool loop.

Offline static-fixture preview only (--demo-local schemas & LocalDemoMcpServer); requires no API key.
"""
from __future__ import annotations

import json

from distill_mcp_sdk import (
    AgentToolDispatcher,
    export_anthropic_tools,
    export_openai_function_tools,
    generate_clean_and_leaky_vintages,
    generate_synthetic_observations,
)


def main() -> None:
    print("Note: Local static fixture preview (--demo-local); no hosted engine or live API keys used.")

    selected = ["audit_point_in_time", "distill_multimodal_stream", "audit_agent_consensus"]
    openai_tools = export_openai_function_tools(selected)
    anthropic_tools = export_anthropic_tools(selected)
    assert len(openai_tools) == 3 and openai_tools[0]["type"] == "function"
    assert len(anthropic_tools) == 3 and "input_schema" in anthropic_tools[0]

    dispatcher = AgentToolDispatcher(demo_local=True)

    # Simulated tool-call #1: JSON string arguments as produced by OpenAI/Anthropic function calling
    as_of_ms, _clean, leaky = generate_clean_and_leaky_vintages()
    pit_args_json = json.dumps({
        "source_id": "us_treasury_fiscal",
        "as_of_ms": as_of_ms,
        "records": [r.model_dump() for r in leaky],
    })
    pit_report = dispatcher.call_tool("audit_point_in_time", pit_args_json)

    # Simulated tool-call #2: compress a 128-step multimodal observation batch
    obs = generate_synthetic_observations(count=128)
    distill_report = dispatcher.call_tool(
        "distill_multimodal_stream",
        {
            "source_id": "synthetic_benchmark",
            "as_of_ms": obs[-1].received_ms,
            "observations": [o.model_dump() for o in obs],
        },
    )

    # Simulated tool-call #3: catch correlated multi-agent echo chamber
    t0 = 1_760_040_000_000
    consensus_report = dispatcher.call_tool(
        "audit_agent_consensus",
        {
            "source_id": "synthetic_benchmark",
            "as_of_ms": t0 + 5_000,
            "hypothesis_labels": ["hypothesis_a", "hypothesis_b", "abstain"],
            "min_independent_groups": 2,
            "trust_profiles": [
                {"agent_id": "agent_1", "source_group": "feed_group_a"},
                {"agent_id": "agent_2", "source_group": "feed_group_b"},
            ],
            "submissions": [
                {
                    "agent_id": aid,
                    "logits": [3.5, 0.2, 0.1],
                    "uncertainty": 0.1,
                    "evidence_ids": ["shared_digest_001"],
                    "observed_ms": t0,
                    "published_ms": t0 + 100,
                    "received_ms": t0 + 200,
                    "expires_ms": t0 + 60_000,
                }
                for aid in ("agent_1", "agent_2")
            ],
        },
    )

    print(f"OpenAI tools exported    : {[t['function']['name'] for t in openai_tools]}")
    print(f"Anthropic tools exported : {[t['name'] for t in anthropic_tools]}")
    print(f"Step 1 (PIT audit)       : status={pit_report['audit_status']} violations={len(pit_report['violations'])}")
    print(
        f"Step 2 (Distill preview) : raw_est_tokens={distill_report['raw_estimated_llm_tokens']} "
        f"fixture_tokens={distill_report['distilled_response_tokens']} "
        f"ratio={distill_report['token_compression_ratio']}x"
    )
    print(
        f"Step 3 (Echo firewall)   : status={consensus_report['consensus_status']} "
        f"dropped={consensus_report['correlated_echo_dropped']}"
    )

    assert pit_report["audit_status"] == "LEAKAGE_DETECTED"
    assert distill_report["token_compression_ratio"] > 10.0
    assert consensus_report["consensus_status"] == "ABSTAIN_INSUFFICIENT_INDEPENDENT_GROUPS"


if __name__ == "__main__":
    main()
