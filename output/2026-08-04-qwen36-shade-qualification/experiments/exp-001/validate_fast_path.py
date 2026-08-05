#!/usr/bin/env python3
"""Fail closed unless Qwen3.6's optimized linear-attention path is active."""

from __future__ import annotations

import json
from importlib.metadata import version


EXPECTED = {
    "causal-conv1d": "1.6.2.post1",
    "einops": "0.8.2",
    "fla-core": "0.5.2",
    "flash-linear-attention": "0.5.2",
    "ninja": "1.13.0",
}


def main() -> int:
    actual = {name: version(name) for name in EXPECTED}
    if actual != EXPECTED:
        raise RuntimeError(
            f"Fast-path version mismatch: expected={EXPECTED}, actual={actual}"
        )

    import torch
    from transformers.models.qwen3_5 import modeling_qwen3_5 as modeling
    from transformers.utils.import_utils import (
        is_causal_conv1d_available,
        is_flash_linear_attention_available,
    )

    report = {
        "packages": actual,
        "cuda_available": torch.cuda.is_available(),
        "cuda_device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "causal_conv1d_available": is_causal_conv1d_available(),
        "flash_linear_attention_available": is_flash_linear_attention_available(),
        "qwen_fast_path_available": bool(modeling.is_fast_path_available),
        "causal_conv1d_fn_bound": callable(modeling.causal_conv1d_fn),
        "causal_conv1d_update_bound": callable(modeling.causal_conv1d_update),
        "chunk_gated_delta_rule_bound": callable(modeling.chunk_gated_delta_rule),
        "fused_recurrent_gated_delta_rule_bound": callable(
            modeling.fused_recurrent_gated_delta_rule
        ),
    }
    print("QWEN36_FAST_PATH_REPORT=" + json.dumps(report, sort_keys=True), flush=True)
    required = [
        report["cuda_available"],
        report["causal_conv1d_available"],
        report["flash_linear_attention_available"],
        report["qwen_fast_path_available"],
        report["causal_conv1d_fn_bound"],
        report["causal_conv1d_update_bound"],
        report["chunk_gated_delta_rule_bound"],
        report["fused_recurrent_gated_delta_rule_bound"],
    ]
    if not all(required):
        raise RuntimeError(f"Qwen3.6 optimized path is incomplete: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
