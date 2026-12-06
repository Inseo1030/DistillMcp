"""Example 06: Vintage/revision counterexamples (S1-S3), Idempotency-Key replay, and CI Gate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile

import httpx

from mfmat_sdk import (
    MfmatClient,
    MfmatConflictError,
    evaluate_vintage_asof_local,
    run_ci_gate,
    synthetic_point_in_time_cases,
    synthetic_vintage_asof_cases,
)


def main() -> None:
    cases = synthetic_vintage_asof_cases()

    s1_pub = evaluate_vintage_asof_local(cases["s1_published_pass"])
    s1_rec = evaluate_vintage_asof_local(cases["s1_received_fail"])
    s2_rev = evaluate_vintage_asof_local(cases["s2_future_revision_fail"])
    s3_unk = evaluate_vintage_asof_local(cases["s3_date_precision_unknown"])

    assert s1_pub.status == "PASS" and s1_pub.passed is True
    assert s1_rec.status == "FAIL" and s1_rec.future_rows == 1 and s1_rec.passed is False
    assert s2_rev.status == "FAIL" and s2_rev.future_revision_rows == 1 and s2_rev.passed is False
    assert s3_unk.status == "UNKNOWN" and s3_unk.ambiguous_precision_rows == 1 and s3_unk.passed is False

    print("[S1 Published vs Received Clock]", f"published={s1_pub.status}", f"received={s1_rec.status}")
    print("[S2 Future Revision Backfill]   ", f"status={s2_rev.status}", f"future_revision_rows={s2_rev.future_revision_rows}")
    print("[S3 Date-Only Intraday Cutoff]  ", f"status={s3_unk.status}", f"ambiguous_precision_rows={s3_unk.ambiguous_precision_rows}")

    # Demonstrate Idempotency-Key zero-cost replay and 409 Conflict guard via mock transport
    cache: dict[str, tuple[str, dict[str, object]]] = {}
    quota = {"remaining": 10}

    def _mock_server(req: httpx.Request) -> httpx.Response:
        idem = req.headers.get("Idempotency-Key", "")
        body_sha = hashlib.sha256(req.content).hexdigest()
        payload = json.loads(req.content.decode("utf-8"))
        if idem in cache:
            prev_sha, prev_body = cache[idem]
            if prev_sha != body_sha:
                return httpx.Response(409, json={"error": "Idempotency key conflict"})
            return httpx.Response(
                200,
                headers={
                    "X-Engine-Version": "0.3.0",
                    "X-Request-SHA256": body_sha,
                    "X-Idempotent-Replay": "true",
                    "X-Quota-Remaining": str(quota["remaining"]),
                    "X-Data-Retention": "none",
                },
                json=prev_body,
            )
        quota["remaining"] -= 1
        report = evaluate_vintage_asof_local(payload).model_dump()
        cache[idem] = (body_sha, report)
        return httpx.Response(
            200,
            headers={
                "X-Engine-Version": "0.3.0",
                "X-Request-SHA256": body_sha,
                "X-Quota-Remaining": str(quota["remaining"]),
                "X-Data-Retention": "none",
            },
            json=report,
        )

    with MfmatClient(api_key="demo-token", transport=httpx.MockTransport(_mock_server)) as client:
        first = client.audit_vintage_asof(cases["s1_published_pass"], idempotency_key="ci-run-42:step-1")
        assert first.passed is True
        assert client.last_receipt is not None
        assert client.last_receipt.idempotent_replay is False
        assert client.last_receipt.quota_remaining == 9

        replay = client.audit_vintage_asof(cases["s1_published_pass"], idempotency_key="ci-run-42:step-1")
        assert replay == first
        assert client.last_receipt.idempotent_replay is True
        assert client.last_receipt.quota_remaining == 9  # Zero extra quota consumed on retry

        try:
            client.audit_vintage_asof(cases["s1_received_fail"], idempotency_key="ci-run-42:step-1")
        except MfmatConflictError as exc:
            print("[Idempotency 409 Guard]         ", f"Blocked mismatched payload reuse ({exc.status_code})")
        else:
            raise AssertionError("Expected MfmatConflictError on mismatched payload reuse")

    # Run multi-check CI Gate offline on a clean suite
    clean_pit, _ = synthetic_point_in_time_cases()
    with tempfile.TemporaryDirectory() as tmp:
        suite_path = Path(tmp) / "ci_suite.json"
        summary_md = Path(tmp) / "step_summary.md"
        suite_path.write_text(
            json.dumps({
                "checks": [
                    {"name": "pit-feed-hygiene", "request": clean_pit.model_dump()},
                    {"name": "vintage-s1-published", "request": cases["s1_published_pass"].model_dump()},
                ]
            }),
            encoding="utf-8",
        )
        verdict = run_ci_gate(input_path=suite_path, demo_local=True, summary_file=summary_md)
        assert verdict["passed"] is True and summary_md.is_file()
        print("[CI Gate Suite Verdict]         ", verdict["overall_status"], f"({verdict['check_count']} checks)")


if __name__ == "__main__":
    main()
