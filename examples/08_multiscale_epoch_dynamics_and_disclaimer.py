"""Example 08: Multi-scale, Macro:Macro, Micro:Micro, Epoch-vs-Epoch (`시점 대비 시점`) & AI Disclaimers."""
from __future__ import annotations

import hashlib
import json

import httpx

from mfmat_sdk import MfmatClient, query_multi_dynamics_local


def main() -> None:
    # 1. Epoch-vs-Epoch (`시점 대비 시점`) Macro-to-Macro structural shift
    epoch_shift = query_multi_dynamics_local({
        "domain_pair": "macro_to_macro",
        "epoch_id": "epoch_current",
        "compare_epoch_id": "epoch_prior",
        "horizons": [1],
    })
    v_mm = epoch_shift.matched_views[0]
    assert v_mm.epoch_contrast is not None
    cur_val = v_mm.cell(1, "yield_change_index", "yield_change_index")
    delta_val = v_mm.delta_cell(1, "yield_change_index", "yield_change_index")
    print(
        "[Epoch-vs-Epoch Macro:Macro]",
        f"current={cur_val:+.4f}",
        f"delta_vs_prior={delta_val:+.4f}",
        f"max_abs_delta={v_mm.epoch_contrast.max_abs_delta:.4f}",
    )

    # 2. Multi-scale simultaneous query (`daily` + `intraday`) including Micro:Micro stress dispersion
    multiscale = query_multi_dynamics_local({
        "scales": ["daily", "intraday"],
        "epoch_id": "epoch_current",
    })
    assert {v.scale for v in multiscale.matched_views} == {"daily", "intraday"}
    assert {v.domain_pair for v in multiscale.matched_views} == {"macro_to_macro", "micro_to_micro"}
    print("[Multi-Scale Query]         ", [(v.view_id, v.scale, v.context_regime) for v in multiscale.matched_views])

    # 3. Verify mandatory AI fallibility & 100% user investment responsibility disclaimer over HTTP
    def _mock_dynamics_server(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        out = query_multi_dynamics_local(body).model_dump()
        return httpx.Response(
            200,
            headers={
                "X-Engine-Version": "0.5.0",
                "X-Request-SHA256": hashlib.sha256(req.content).hexdigest(),
                "X-AI-Disclaimer": (
                    "Approximate AI/statistical estimate; may contain errors and is not an exact indicator. "
                    "Not investment advice. All investment and decision liabilities rest 100% with the user."
                ),
            },
            json=out,
        )

    with MfmatClient(api_key="demo-key", transport=httpx.MockTransport(_mock_dynamics_server)) as client:
        resp = client.query_multi_dynamics({"domain_pair": "micro_to_micro", "context_regime": "stress_volatility"})
        assert "정확한 지표가 아닙니다" in resp.disclaimer.ai_fallibility
        assert "전적으로 사용자 본인" in resp.disclaimer.user_liability
        assert client.last_receipt is not None and client.last_receipt.ai_disclaimer is not None
        print("[Mandatory AI Disclaimer]   ", resp.disclaimer.user_liability)


if __name__ == "__main__":
    main()
