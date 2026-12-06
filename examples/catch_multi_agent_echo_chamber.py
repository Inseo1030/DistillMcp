"""Runnable example: catch 5 echoing AI subagents sharing 1 underlying evidence digest."""
from __future__ import annotations

import json

from distill_mcp_sdk.mcp_bridge import LocalDemoMcpServer


def main() -> None:
    as_of_ms = 1_760_040_000_000
    obs_ms = as_of_ms - 5_000
    exp_ms = as_of_ms + 300_000

    # Scenario 1: Five subagents look unanimous (high conviction on hypothesis_a),
    # but every agent cites the exact same evidence digest -> echo chamber!
    shared_evidence = "a" * 64
    echo_req = {
        "source_id": "byod_ephemeral",
        "caller_rights_attested": True,
        "as_of_ms": as_of_ms,
        "hypothesis_labels": ["hypothesis_a", "hypothesis_b", "abstain"],
        "min_independent_groups": 2,
        "trust_profiles": [
            {"agent_id": f"agent_{i}", "source_group": "social_feed_pool"}
            for i in range(5)
        ],
        "submissions": [
            {
                "agent_id": f"agent_{i}",
                "logits": [4.0, 0.2, 0.1],
                "uncertainty": 0.1,
                "evidence_ids": [shared_evidence],
                "observed_ms": obs_ms,
                "published_ms": obs_ms + 100,
                "received_ms": obs_ms + 200,
                "expires_ms": exp_ms,
            }
            for i in range(5)
        ],
    }

    res_echo = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "audit_agent_consensus", "arguments": echo_req},
    })
    rep_echo = json.loads(res_echo["result"]["content"][0]["text"])

    # Scenario 2: Three independent agent groups with distinct evidence digests
    indep_req = {
        "source_id": "byod_ephemeral",
        "caller_rights_attested": True,
        "as_of_ms": as_of_ms,
        "hypothesis_labels": ["hypothesis_a", "hypothesis_b", "abstain"],
        "min_independent_groups": 2,
        "trust_profiles": [
            {"agent_id": "agent_alpha", "source_group": "group_macro_vintages"},
            {"agent_id": "agent_beta", "source_group": "group_telemetry_panel"},
            {"agent_id": "agent_gamma", "source_group": "group_structural_flow"},
        ],
        "submissions": [
            {
                "agent_id": "agent_alpha",
                "logits": [3.0, 0.4, 0.2],
                "uncertainty": 0.15,
                "evidence_ids": ["1" * 64],
                "observed_ms": obs_ms,
                "published_ms": obs_ms + 100,
                "received_ms": obs_ms + 200,
                "expires_ms": exp_ms,
            },
            {
                "agent_id": "agent_beta",
                "logits": [2.8, 0.5, 0.2],
                "uncertainty": 0.2,
                "evidence_ids": ["2" * 64],
                "observed_ms": obs_ms,
                "published_ms": obs_ms + 100,
                "received_ms": obs_ms + 200,
                "expires_ms": exp_ms,
            },
            {
                "agent_id": "agent_gamma",
                "logits": [2.5, 0.7, 0.3],
                "uncertainty": 0.25,
                "evidence_ids": ["3" * 64],
                "observed_ms": obs_ms,
                "published_ms": obs_ms + 100,
                "received_ms": obs_ms + 200,
                "expires_ms": exp_ms,
            },
        ],
    }
    res_indep = LocalDemoMcpServer.handle_rpc({
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {"name": "audit_agent_consensus", "arguments": indep_req},
    })
    rep_indep = json.loads(res_indep["result"]["content"][0]["text"])

    print("=== DistillMCP Multi-Agent Echo-Chamber Firewall Demo ===")
    print(
        f"Echo-Chamber Pack (5 agents, 1 shared evidence): "
        f"status={rep_echo['consensus_status']} "
        f"(groups={len(rep_echo['independent_groups_used'])}, "
        f"echo_dropped={rep_echo['correlated_echo_dropped']})"
    )
    print(
        f"Independent Swarm (3 distinct evidence groups)  : "
        f"status={rep_indep['consensus_status']} "
        f"(groups={len(rep_indep['independent_groups_used'])}, "
        f"eff_ratio={rep_indep['effective_independent_ratio']})"
    )


if __name__ == "__main__":
    main()
