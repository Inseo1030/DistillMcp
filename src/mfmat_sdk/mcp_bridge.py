"""CLI entrypoint for `python -m mfmat_sdk.mcp_bridge` and `mfmat-bridge`."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from .client import DEFAULT_BASE_URL, MfmatClient
from .mcp_session import (
    MAX_STDIO_BYTES,
    PROTOCOL_VERSIONS,
    TOOL_NAMES,
    LocalDemoMcpServer,
    MfmatMcpSession,
    mcp_tool_definitions,
    serve_stdio,
)

__all__ = [
    "MAX_STDIO_BYTES",
    "PROTOCOL_VERSIONS",
    "TOOL_NAMES",
    "LocalDemoMcpServer",
    "MfmatMcpSession",
    "main",
    "mcp_tool_definitions",
    "serve_stdio",
]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="MFMAT stdio MCP bridge (`--demo-local` or REST proxy)")
    parser.add_argument("--demo-local", action="store_true", help="Run zero-key local synthetic preview")
    parser.add_argument("--snapshot", type=Path, default=None, help="Optional local mfmat.factor-matrix.v1 JSON path")
    parser.add_argument("--endpoint", default=os.getenv("MFMAT_API_BASE", DEFAULT_BASE_URL))
    parser.add_argument("--api-key", default=None, help="Bearer token (defaults to MFMAT_API_TOKEN)")
    args = parser.parse_args(argv)

    client = None if args.demo_local else MfmatClient(base_url=args.endpoint, api_key=args.api_key)
    session = MfmatMcpSession(
        demo_local=args.demo_local,
        snapshot_path=args.snapshot,
        client=client,
        strict_init=True,
    )
    try:
        serve_stdio(sys.stdin.buffer, sys.stdout.buffer, session=session)
    except BrokenPipeError:
        return
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
