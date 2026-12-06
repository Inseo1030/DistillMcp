"""CI/CD leakage gate CLI (`mfmat-ci-gate`) for GitHub Actions and enterprise build pipelines."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

from pydantic import ValidationError

from .client import DEFAULT_BASE_URL, MfmatApiError, MfmatClient
from .synthetic import (
    decode_strict_json,
    evaluate_point_in_time_local,
    evaluate_split_overlap_local,
    evaluate_vintage_asof_local,
)

AUDIT_TOOLS = ("audit_point_in_time", "audit_split_overlap", "audit_vintage_asof")
_SAFE_SLUG_RE = re.compile(r"[^A-Za-z0-9._:-]+")


def _detect_audit_tool(payload: dict[str, Any]) -> str:
    if "availability_basis" in payload:
        return "audit_vintage_asof"
    if "validation_start_ms" in payload:
        return "audit_split_overlap"
    if "as_of_ms" in payload and "rows" in payload:
        return "audit_point_in_time"
    raise ValueError("Cannot infer MFMAT audit tool from payload keys; pass --tool explicitly.")


def _canonical_sha256(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _make_idempotency_key(prefix: str, index: int, check_name: str, payload_sha256: str) -> str:
    slug = _SAFE_SLUG_RE.sub("-", check_name).strip("-")[:32] or f"check-{index}"
    clean_prefix = _SAFE_SLUG_RE.sub("-", prefix).strip("-")[:48] or "mfmat-ci"
    return f"{clean_prefix}:{index}:{slug}:{payload_sha256[:16]}"[:128]


def _load_checks(input_path: Path, explicit_tool: str) -> list[tuple[str, str, dict[str, Any]]]:
    raw = input_path.read_bytes()
    if len(raw) > 512 * 1024:
        raise ValueError("Gate input file exceeds 512 KiB safety bound")
    parsed = decode_strict_json(raw)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object at root of gate input file")

    if "checks" in parsed and isinstance(parsed["checks"], list):
        items = parsed["checks"]
        if not 1 <= len(items) <= 50:
            raise ValueError("'checks' array must contain between 1 and 50 items")
        checks: list[tuple[str, str, dict[str, Any]]] = []
        for idx, entry in enumerate(items, start=1):
            if not isinstance(entry, dict) or not isinstance(entry.get("request"), dict):
                raise ValueError(f"Check #{idx} must be an object with a 'request' mapping")
            req_dict = dict(entry["request"])
            name = str(entry.get("name") or f"check-{idx}")
            tool = str(entry.get("tool") or (explicit_tool if explicit_tool != "auto" else _detect_audit_tool(req_dict)))
            if tool not in AUDIT_TOOLS:
                raise ValueError(f"Unsupported audit tool {tool!r} in check {name!r}")
            checks.append((name, tool, req_dict))
        return checks

    tool = explicit_tool if explicit_tool != "auto" else _detect_audit_tool(parsed)
    if tool not in AUDIT_TOOLS:
        raise ValueError(f"Unsupported audit tool: {tool!r}")
    return [(input_path.stem or "default", tool, parsed)]


def _summarize_findings(tool: str, report: dict[str, Any]) -> str:
    if tool == "audit_point_in_time":
        return (
            f"visible={report['visible_rows']}/{report['total_rows']}, "
            f"future={report['future_rows']}, invalid_order={report['invalid_order_rows']}"
        )
    if tool == "audit_split_overlap":
        return (
            f"overlap_pairs={report['overlap_pairs']}, "
            f"train_boundary={report['train_boundary_rows']}, "
            f"train_embargo={report['train_embargo_rows']}, "
            f"val_boundary={report['validation_boundary_rows']}"
        )
    return (
        f"visible_selected={report['visible_selected_rows']}/{report['selected_rows']}, "
        f"future={report['future_rows']}, future_rev={report['future_revision_rows']}, "
        f"superseded={report['superseded_revision_rows']}, ambiguous={report['ambiguous_precision_rows']}"
    )


def _format_markdown_summary(results: list[dict[str, Any]], *, overall_passed: bool, demo_local: bool) -> str:
    mode_label = "Local Synthetic/Offline Engine" if demo_local else "Authorized MFMAT Server"
    headline = "PASS" if overall_passed else "FAIL"
    lines = [
        f"### MFMAT Point-in-Time & Vintage CI Gate — `{headline}`",
        "",
        f"- **Execution Mode**: {mode_label}",
        f"- **Total Checks**: `{len(results)}`",
        "",
        "| Check | Tool | Verdict | Key Aggregate Counts | Payload SHA-256 |",
        "|---|---|---|---|---|",
    ]
    for item in results:
        lines.append(
            f"| `{item['name']}` | `{item['tool']}` | **{item['status']}** | "
            f"{item['findings']} | `{item['request_sha256'][:12]}...` |"
        )
    lines.append("")
    return "\n".join(lines)


def run_ci_gate(
    *,
    input_path: str | Path,
    tool: str = "auto",
    demo_local: bool = False,
    endpoint: str | None = None,
    api_key: str | None = None,
    idempotency_prefix: str | None = None,
    summary_file: str | Path | None = None,
    output_json: str | Path | None = None,
    client: MfmatClient | None = None,
) -> dict[str, Any]:
    """Execute one or more MFMAT timing/vintage checks and return a structured gate verdict."""
    checks = _load_checks(Path(input_path), tool)
    prefix = idempotency_prefix or os.getenv("GITHUB_RUN_ID") or "mfmat-ci"

    owns_client = False
    active_client = client
    if not demo_local and active_client is None:
        active_client = MfmatClient(base_url=endpoint, api_key=api_key)
        owns_client = True

    results: list[dict[str, Any]] = []
    try:
        for idx, (check_name, tool_name, payload) in enumerate(checks, start=1):
            local_sha = _canonical_sha256(payload)
            idem_key = _make_idempotency_key(prefix, idx, check_name, local_sha)
            idempotent_replay = False

            if demo_local:
                if tool_name == "audit_point_in_time":
                    report = evaluate_point_in_time_local(payload).model_dump()
                elif tool_name == "audit_split_overlap":
                    report = evaluate_split_overlap_local(payload).model_dump()
                else:
                    report = evaluate_vintage_asof_local(payload).model_dump()
                req_sha = local_sha
            else:
                assert active_client is not None
                if tool_name == "audit_point_in_time":
                    report = active_client.audit_point_in_time(payload, idempotency_key=idem_key).model_dump()
                elif tool_name == "audit_split_overlap":
                    report = active_client.audit_split_overlap(payload, idempotency_key=idem_key).model_dump()
                else:
                    report = active_client.audit_vintage_asof(payload, idempotency_key=idem_key).model_dump()
                receipt = active_client.last_receipt
                req_sha = (receipt.request_sha256 if receipt and receipt.request_sha256 else local_sha)
                idempotent_replay = bool(receipt.idempotent_replay) if receipt else False

            passed = bool(report["passed"])
            status_str = str(report.get("status") or ("PASS" if passed else "FAIL"))
            results.append({
                "name": check_name,
                "tool": tool_name,
                "status": status_str,
                "passed": passed,
                "request_sha256": req_sha,
                "idempotent_replay": idempotent_replay,
                "findings": _summarize_findings(tool_name, report),
                "report": report,
            })
    finally:
        if owns_client and active_client is not None:
            active_client.close()

    overall_passed = all(r["passed"] for r in results)
    markdown = _format_markdown_summary(results, overall_passed=overall_passed, demo_local=demo_local)

    target_summary = summary_file or os.getenv("GITHUB_STEP_SUMMARY")
    if target_summary:
        summary_path = Path(target_summary)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with summary_path.open("a", encoding="utf-8") as handle:
            handle.write(markdown + "\n")

    bundle = {
        "overall_status": "PASS" if overall_passed else "FAIL",
        "passed": overall_passed,
        "demo_local": demo_local,
        "check_count": len(results),
        "checks": results,
        "markdown_summary": markdown,
    }
    if output_json:
        out_path = Path(output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(bundle, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return bundle


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="MFMAT CI/CD Temporal & Vintage Leakage Gate (`PASS` exits 0, `FAIL`/`UNKNOWN` exits 1)"
    )
    parser.add_argument("--input", required=True, help="Path to audit request JSON or {'checks': [...]} suite JSON")
    parser.add_argument(
        "--tool",
        default="auto",
        choices=["auto", *AUDIT_TOOLS],
        help="Audit tool name (defaults to automatic detection from request fields)",
    )
    parser.add_argument("--demo-local", action="store_true", help="Evaluate locally without calling a remote server")
    parser.add_argument("--endpoint", default=os.getenv("MFMAT_API_BASE", DEFAULT_BASE_URL))
    parser.add_argument("--api-key", default=None, help="Authorized Bearer token (defaults to MFMAT_API_TOKEN)")
    parser.add_argument("--idempotency-prefix", default=None, help="Optional CI run prefix for Idempotency-Key")
    parser.add_argument("--summary-file", default=None, help="Optional Markdown summary path (defaults to GITHUB_STEP_SUMMARY)")
    parser.add_argument("--output-json", default=None, help="Optional path to write full JSON gate output")
    args = parser.parse_args(argv)

    try:
        outcome = run_ci_gate(
            input_path=args.input,
            tool=args.tool,
            demo_local=args.demo_local,
            endpoint=args.endpoint,
            api_key=args.api_key,
            idempotency_prefix=args.idempotency_prefix,
            summary_file=args.summary_file,
            output_json=args.output_json,
        )
    except (ValidationError, MfmatApiError, ValueError, OSError) as exc:
        sys.stderr.write(f"mfmat-ci-gate error: {exc}\n")
        return 2

    sys.stdout.write(outcome["markdown_summary"])
    return 0 if outcome["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
