"""Narrow runtime compatibility shims for the frozen Qwen3.6 experiment."""

from __future__ import annotations

import inspect
from typing import Any


def patch_cuda_device_properties(torch_module: Any | None = None) -> dict[str, object]:
    """Restore the optional-device call contract expected by Transformers 5.14.1.

    The installed Transformers FP8 dispatcher calls
    ``torch.cuda.get_device_properties()`` without an argument before deciding
    whether to use its SM90-only DeepGEMM path. PyTorch 2.5.1 exposes ``device``
    as a required argument. Resolve an omitted device to the current CUDA device,
    which is the behavior the dispatcher intends on this single-GPU run.
    """

    if torch_module is None:
        import torch as torch_module

    current = torch_module.cuda.get_device_properties
    if getattr(current, "_qwen36_optional_device_compat", False):
        return {"name": "cuda_get_device_properties_optional_device", "applied": True}

    device_parameter = inspect.signature(current).parameters.get("device")
    requires_device = (
        device_parameter is not None
        and device_parameter.default is inspect.Parameter.empty
    )
    if not requires_device:
        return {"name": "cuda_get_device_properties_optional_device", "applied": False}

    def get_device_properties(device: Any | None = None) -> Any:
        if device is None:
            device = torch_module.cuda.current_device()
        return current(device)

    get_device_properties._qwen36_optional_device_compat = True  # type: ignore[attr-defined]
    torch_module.cuda.get_device_properties = get_device_properties
    return {"name": "cuda_get_device_properties_optional_device", "applied": True}
