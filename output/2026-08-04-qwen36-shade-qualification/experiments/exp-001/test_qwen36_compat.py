#!/usr/bin/env python3
"""Unit test for the transport-only Qwen3.6 compatibility shim."""

from __future__ import annotations

from types import SimpleNamespace

from qwen36_compat import patch_cuda_device_properties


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
    print("qwen36 compatibility shim: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
