"""Example 04: Export MFMAT's 8 non-advisory tools for OpenAI and Anthropic agent loops."""
from __future__ import annotations

import json

from mfmat_sdk import (
    AgentToolDispatcher,
    export_anthropic_tools,
    export_openai_function_tools,
    synthetic_point_in_time_cases,
    synthetic_vintage_asof_cases,
)


def main() -> None:
    openai_tools = export_openai_function_tools()
    anthropic_tools = export_anthropic_tools(["query_multi_dynamics", "explain_multi_dynamics", "audit_vintage_asof"])
    assert len(openai_tools) == 8
    assert len(anthropic_tools) == 3

    dispatcher = AgentToolDispatcher(demo_local=True)
    dyn = dispatcher.call_tool(
        "query_multi_dynamics",
        '{"domain_pair":"macro_to_macro","epoch_id":"epoch_current","compare_epoch_id":"epoch_prior"}',
    )
    clean_req, _ = synthetic_point_in_time_cases()
    pit = dispatcher.call_tool("audit_point_in_time", json.dumps(clean_req.model_dump()))
    vintage_req = synthetic_vintage_asof_cases()["s1_published_pass"]
    vin = dispatcher.call_tool("audit_vintage_asof", json.dumps(vintage_req.model_dump()))

    print("=== MFMAT Agent Tool Wiring (OpenAI / Anthropic) ===")
    print("Exported OpenAI tools   :", [t["function"]["name"] for t in openai_tools])
    print("Exported Anthropic tools:", [t["name"] for t in anthropic_tools])
    print(
        f"Dynamics={dyn['matched_views'][0]['view_id']} | "
        f"PIT passed={pit['passed']} | Vintage status={vin['status']}"
    )

    assert dyn["matched_views"][0]["epoch_contrast"]["baseline_epoch_id"] == "epoch_prior"
    assert pit["passed"] is True
    assert vin["status"] == "PASS"


if __name__ == "__main__":
    main()
