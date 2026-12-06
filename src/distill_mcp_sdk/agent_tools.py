"""Framework-agnostic thin tool adapters for OpenAI, Anthropic, and custom AI agent loops.

Contains zero domain algorithms: exports only JSON schemas and dispatches either to
the local static fixture preview (`--demo-local`) or a remote `DistillMcpClient`.
"""
from __future__ import annotations

import json
from typing import Any, Sequence

from .client import DistillMcpClient
from .mcp_bridge import LocalDemoMcpServer, _local_preview_tools


def _select_tools(tool_names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    tools = _local_preview_tools()
    if tool_names is None:
        return tools
    wanted = set(tool_names)
    return [t for t in tools if t["name"] in wanted]


def export_openai_function_tools(tool_names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    """Export DistillMCP tool schemas formatted for OpenAI Chat Completions / Responses `tools=`."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["inputSchema"],
            },
        }
        for t in _select_tools(tool_names)
    ]


def export_anthropic_tools(tool_names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    """Export DistillMCP tool schemas formatted for Anthropic Messages API `tools=`."""
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["inputSchema"],
        }
        for t in _select_tools(tool_names)
    ]


class AgentToolDispatcher:
    """Routes LLM tool calls (`dict` or JSON string arguments) to local fixture preview or hosted client."""

    def __init__(self, *, demo_local: bool = True, client: DistillMcpClient | None = None) -> None:
        if not demo_local and client is None:
            raise ValueError("DistillMcpClient is required when demo_local=False")
        self.demo_local = demo_local
        self.client = client

    def call_tool(self, name: str, arguments: dict[str, Any] | str) -> dict[str, Any]:
        parsed = json.loads(arguments) if isinstance(arguments, str) else dict(arguments)
        rpc = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": parsed},
        }
        if self.demo_local:
            resp = LocalDemoMcpServer.handle_rpc(rpc)
        else:
            assert self.client is not None
            resp = self.client.mcp_call(rpc)

        if resp is None or "error" in resp:
            raise ValueError(f"MCP tool RPC failed for '{name}': {resp}")
        result = resp.get("result") or {}
        if result.get("isError"):
            raise ValueError(f"MCP tool '{name}' returned error: {result.get('content')}")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        content = result.get("content") or []
        if content and isinstance(content[0], dict) and "text" in content[0]:
            return json.loads(content[0]["text"])
        return dict(result)


__all__ = [
    "AgentToolDispatcher",
    "export_anthropic_tools",
    "export_openai_function_tools",
]
