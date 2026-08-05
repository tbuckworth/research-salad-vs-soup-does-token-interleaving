#!/usr/bin/env python3
"""Unit test for the transport-only Qwen3.6 compatibility shim."""

from __future__ import annotations

from types import SimpleNamespace

from qwen36_compat import patch_cuda_device_properties, remove_qwen36_dense_gate_skips


class FakeCuda:
    def __init__(self) -> None:
        self.received_device: int | None = None

    def current_device(self) -> int:
        return 7

    def get_device_properties(self, device: int) -> dict[str, int]:
        self.received_device = device
        return {"major": 8}


def main() -> int:
    fake_cuda = FakeCuda()
    fake_torch = SimpleNamespace(cuda=fake_cuda)
    result = patch_cuda_device_properties(fake_torch)
    properties = fake_torch.cuda.get_device_properties()
    assert result["applied"] is True
    assert properties == {"major": 8}
    assert fake_cuda.received_device == 7
    assert patch_cuda_device_properties(fake_torch)["applied"] is True
    skips = [
        "lm_head",
        *(f"model.language_model.layers.{layer}.mlp.gate" for layer in range(64)),
        "model.language_model.layers.0.linear_attn.A_log",
    ]
    retained, removed = remove_qwen36_dense_gate_skips(skips, expected_layers=64)
    assert len(removed) == 64
    assert "lm_head" in retained
    assert "model.language_model.layers.0.linear_attn.A_log" in retained
    assert not any(name.endswith("mlp.gate") for name in retained)
    print("qwen36 compatibility shim: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
