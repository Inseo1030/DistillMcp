"""Framework-agnostic tool adapters for OpenAI, Anthropic, and custom AI agent loops."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

from .client import MfmatClient
from .mcp_session import MfmatMcpSession, mcp_tool_definitions
from .synthetic import decode_strict_json


def _select_tools(tool_names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    tools = mcp_tool_definitions()
    if tool_names is None:
        return tools
    wanted = set(tool_names)
    unknown = wanted - {t["name"] for t in tools}
    if unknown:
        raise ValueError(f"Unknown MFMAT tool name(s): {sorted(unknown)}")
    return [t for t in tools if t["name"] in wanted]


def export_openai_function_tools(tool_names: Sequence[str] | None = None) -> list[dict[str, Any]]:
    """Export MFMAT tool schemas formatted for OpenAI Chat Completions / Responses `tools=`."""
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
    """Export MFMAT tool schemas formatted for Anthropic Messages API `tools=`."""
    return [
        {
            "name": t["name"],
            "description": t["description"],
            "input_schema": t["inputSchema"],
        }
        for t in _select_tools(tool_names)
    ]


class AgentToolDispatcher:
    """Routes LLM tool calls (`dict` or JSON string arguments) to local preview or `MfmatClient`."""

    def __init__(
        self,
        *,
        demo_local: bool = True,
        snapshot_path: str | Path | None = None,
        client: MfmatClient | None = None,
    ) -> None:
        self._session = MfmatMcpSession(
            demo_local=demo_local,
            snapshot_path=snapshot_path,
            client=client,
            strict_init=False,
        )

    def call_tool(self, name: str, arguments: dict[str, Any] | str | None = None) -> dict[str, Any]:
        if arguments is None:
            parsed: Any = {}
        elif isinstance(arguments, str):
            parsed = decode_strict_json(arguments) if arguments.strip() else {}
        else:
            parsed = dict(arguments)

        resp = self._session.handle({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": parsed},
        })
        if resp is None or "error" in resp:
            raise ValueError(f"MCP tool RPC failed for {name!r}: {resp}")
        result = resp.get("result") or {}
        if result.get("isError"):
            raise ValueError(f"MCP tool {name!r} returned error: {result.get('content')}")
        structured = result.get("structuredContent")
        if isinstance(structured, dict):
            return structured
        content = result.get("content") or []
        if content and isinstance(content[0], dict) and "text" in content[0]:
            return decode_strict_json(content[0]["text"])
        return dict(result)
