"""Example 07: Macro->Micro, Pairwise Correlation [-1, +1], Preview Early-Access & Multi-Request Batch."""
from __future__ import annotations

import hashlib
import json

import httpx

from mfmat_sdk import (
    LocalDemoMcpServer,
    MfmatClient,
    MfmatForbiddenError,
    PreviewModelAccessError,
    query_fundamental_matrix_local,
    synthetic_point_in_time_cases,
)


def main() -> None:
    # 1. Macro -> Micro reverse sensitivity slopes (which micro factors react to macro shocks)
    m2m = query_fundamental_matrix_local({"relation_type": "macro_to_micro_slope"}).selected
    assert m2m.matrix_id == "synth_macro_to_micro"
    print("[Macro -> Micro Slopes (h=1)]", m2m.horizon_table(1)["flow_imbalance"])

    # 2. Pairwise Fundamental Correlation Matrix [-1, +1] with subset slicing
    corr = query_fundamental_matrix_local({
        "relation_type": "pairwise_correlation",
        "row_factors": ["yield_change_index", "flow_imbalance", "funding_rate"],
        "col_factors": ["yield_change_index", "flow_imbalance", "funding_rate"],
    }).selected
    assert corr.cell(1, "yield_change_index", "yield_change_index") == 1.0
    assert corr.cell(1, "yield_change_index", "flow_imbalance") == corr.cell(1, "flow_imbalance", "yield_change_index")
    print("[Pairwise Correlation (h=1)] ", corr.horizon_table(1)["yield_change_index"])

    # 3. Preview Model Early-Access Gate: blocked on standard tier, unlocked for Priority Sponsors / Partners
    try:
        query_fundamental_matrix_local({"matrix_id": "nextgen_cross_preview_v2"}, allow_preview=False)
    except PreviewModelAccessError as exc:
        print("[Standard Tier Preview Gate] ", f"Blocked as expected ({exc})")
    else:
        raise AssertionError("Expected PreviewModelAccessError when allow_preview=False")

    unlocked = query_fundamental_matrix_local({"matrix_id": "nextgen_cross_preview_v2"}, allow_preview=True)
    assert unlocked.selected.release_stage == "preview"
    print("[Priority Sponsor Preview]   ", f"Unlocked {unlocked.selected.matrix_id} (horizons={unlocked.selected.horizons})")

    # 4. Multi-token priority headers & /v1/batch multi-request execution
    clean_pit, _ = synthetic_point_in_time_cases()

    def _priority_server(req: httpx.Request) -> httpx.Response:
        token = req.headers.get("Authorization", "")
        is_priority = token == "Bearer sponsor-priority-token"
        body = json.loads(req.content.decode("utf-8"))
        sha = hashlib.sha256(req.content).hexdigest()
        common_headers = {
            "X-Engine-Version": "0.4.0",
            "X-Request-SHA256": sha,
            "X-Tenant-Tier": "early_access_sponsor" if is_priority else "supporter",
            "X-Priority-Lane": "priority" if is_priority else "standard",
            "X-Preview-Access": "enabled" if is_priority else "disabled",
            "X-Quota-Remaining": "1997",
        }
        if req.url.path == "/v1/factors/query":
            try:
                out = query_fundamental_matrix_local(body, allow_preview=is_priority).model_dump()
            except PreviewModelAccessError as exc:
                return httpx.Response(403, json={"error": str(exc)})
            return httpx.Response(200, headers=common_headers, json=out)
        if req.url.path == "/v1/batch":
            rpc = LocalDemoMcpServer.handle_rpc(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "batch_execute", "arguments": body}},
                allow_preview=is_priority,
            )
            assert rpc is not None
            return httpx.Response(200, headers=common_headers, json=rpc["result"]["structuredContent"])
        return httpx.Response(404, json={"error": "Not found"})

    transport = httpx.MockTransport(_priority_server)
    with MfmatClient(api_key="supporter-basic-token", transport=transport) as basic_client:
        try:
            basic_client.query_fundamental_matrix({"matrix_id": "nextgen_cross_preview_v2"})
        except MfmatForbiddenError as exc:
            assert exc.status_code == 403

    with MfmatClient(api_key="sponsor-priority-token", transport=transport) as vip_client:
        batch = vip_client.batch_execute({
            "requests": [
                {"id": "preview-cross", "tool": "query_fundamental_matrix", "params": {"matrix_id": "nextgen_cross_preview_v2"}},
                {"id": "corr-matrix", "tool": "query_fundamental_matrix", "params": {"relation_type": "pairwise_correlation"}},
                {"id": "pit-hygiene", "tool": "audit_point_in_time", "params": clean_pit.model_dump()},
            ]
        })
        assert batch.total == 3 and batch.succeeded == 3 and batch.failed == 0
        assert vip_client.last_receipt is not None
        assert vip_client.last_receipt.priority_lane == "priority"
        assert vip_client.last_receipt.preview_access is True
        print(
            "[Multi-Request Batch & Lane] ",
            f"succeeded={batch.succeeded}/{batch.total}",
            f"tier={vip_client.last_receipt.tenant_tier}",
            f"lane={vip_client.last_receipt.priority_lane}",
        )


if __name__ == "__main__":
    main()
