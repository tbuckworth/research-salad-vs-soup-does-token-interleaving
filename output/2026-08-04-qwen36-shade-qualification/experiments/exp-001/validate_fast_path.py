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

    # Exercise the same compiled prefill and recurrent primitives used by the
    # frozen model, with its real linear-attention head dimensions. Binding
    # checks alone do not catch a CUDA/ABI mismatch.
    device = torch.device("cuda:0")
    dtype = torch.bfloat16
    batch, sequence, heads, head_dim = 1, 64, 48, 128
    conv_dim, conv_width = 10_240, 4
    with torch.inference_mode():
        conv_x = torch.randn(batch, conv_dim, sequence, device=device, dtype=dtype)
        conv_weight = torch.randn(conv_dim, conv_width, device=device, dtype=dtype)
        conv_out = modeling.causal_conv1d_fn(
            conv_x, conv_weight, activation="silu"
        )
        conv_state = torch.zeros(
            batch, conv_dim, conv_width, device=device, dtype=dtype
        )
        conv_step = modeling.causal_conv1d_update(
            conv_x[:, :, 0], conv_state, conv_weight, activation="silu"
        )

        q = torch.randn(batch, sequence, heads, head_dim, device=device, dtype=dtype)
        k = torch.randn_like(q)
        v = torch.randn_like(q)
        g = -torch.rand(batch, sequence, heads, device=device, dtype=torch.float32)
        beta = torch.rand(batch, sequence, heads, device=device, dtype=dtype)
        prefill_out, recurrent_state = modeling.chunk_gated_delta_rule(
            q,
            k,
            v,
            g=g,
            beta=beta,
            output_final_state=True,
            use_qk_l2norm_in_kernel=True,
        )
        step_out, _ = modeling.fused_recurrent_gated_delta_rule(
            q[:, :1],
            k[:, :1],
            v[:, :1],
            g=g[:, :1],
            beta=beta[:, :1],
            initial_state=recurrent_state,
            output_final_state=True,
            use_qk_l2norm_in_kernel=True,
        )

    expected_shapes = {
        "causal_conv1d": [batch, conv_dim, sequence],
        "causal_conv1d_update": [batch, conv_dim],
        "chunk_gated_delta_rule": [batch, sequence, heads, head_dim],
        "fused_recurrent_gated_delta_rule": [batch, 1, heads, head_dim],
    }
    observed_shapes = {
        "causal_conv1d": list(conv_out.shape),
        "causal_conv1d_update": list(conv_step.shape),
        "chunk_gated_delta_rule": list(prefill_out.shape),
        "fused_recurrent_gated_delta_rule": list(step_out.shape),
    }
    if observed_shapes != expected_shapes:
        raise RuntimeError(
            f"Qwen3.6 kernel shape mismatch: expected={expected_shapes}, "
            f"observed={observed_shapes}"
        )
    print(
        "QWEN36_FAST_PATH_CUDA_SMOKE="
        + json.dumps(observed_shapes, sort_keys=True),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
