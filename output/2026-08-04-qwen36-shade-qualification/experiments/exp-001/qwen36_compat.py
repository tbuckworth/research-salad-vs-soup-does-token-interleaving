"""Narrow runtime compatibility shims for the frozen Qwen3.6 experiment."""

from __future__ import annotations

import inspect
import re
from typing import Any


QWEN36_FP8_MODEL = "Qwen/Qwen3.6-27B-FP8"
_DENSE_GATE_SKIP = re.compile(
    r"^model\.language_model\.layers\.(\d+)\.mlp\.gate$"
)


def remove_qwen36_dense_gate_skips(
    skip_modules: list[str], expected_layers: int
) -> tuple[list[str], list[str]]:
    """Remove nonexistent dense-MLP ``gate`` skips that prefix-match gate_proj."""

    removed = [name for name in skip_modules if _DENSE_GATE_SKIP.fullmatch(name)]
    if len(removed) != expected_layers:
        raise RuntimeError(
            "Expected one Qwen3.6 dense MLP gate skip per layer; "
            f"expected {expected_layers}, found {len(removed)}"
        )
    retained = [name for name in skip_modules if name not in set(removed)]
    return retained, removed


def patch_qwen36_dense_fp8_skip_list() -> dict[str, object]:
    """Prevent nonexistent ``mlp.gate`` skips from excluding ``mlp.gate_proj``.

    Transformers treats each skip-list item as an unanchored regex prefix. The
    Qwen3.6 dense checkpoint nevertheless includes one ``...mlp.gate`` item per
    layer even though the dense MLP has only ``gate_proj``. Consequently all
    gate projections remain ordinary Linear modules and their FP8 scale tensors
    are dropped. Restrict this correction to the exact frozen model ID.
    """

    from transformers.quantizers.quantizer_finegrained_fp8 import (
        FineGrainedFP8HfQuantizer,
    )

    current = FineGrainedFP8HfQuantizer._normalize_modules_to_not_convert
    if getattr(current, "_qwen36_dense_gate_skip_compat", False):
        return {"name": "qwen36_dense_fp8_gate_skip", "installed": True}

    def normalize_modules_to_not_convert(self: Any, model: Any) -> None:
        current(self, model)
        model_name = getattr(model.config, "_name_or_path", "")
        if model_name != QWEN36_FP8_MODEL:
            return
        text_config = model.config.get_text_config()
        expected_layers = int(text_config.num_hidden_layers)
        retained, removed = remove_qwen36_dense_gate_skips(
            list(self.quantization_config.modules_to_not_convert), expected_layers
        )
        self.quantization_config.modules_to_not_convert = retained
        model._qwen36_dense_fp8_gate_skips_removed = removed

    normalize_modules_to_not_convert._qwen36_dense_gate_skip_compat = True  # type: ignore[attr-defined]
    FineGrainedFP8HfQuantizer._normalize_modules_to_not_convert = (
        normalize_modules_to_not_convert
    )
    return {"name": "qwen36_dense_fp8_gate_skip", "installed": True}


def qwen36_dense_fp8_patch_report(model: Any) -> dict[str, object]:
    """Return fail-closed evidence that every dense layer's bad skip was removed."""

    removed = list(getattr(model, "_qwen36_dense_fp8_gate_skips_removed", []))
    expected_layers = int(model.config.get_text_config().num_hidden_layers)
    if len(removed) != expected_layers:
        raise RuntimeError(
            "Qwen3.6 FP8 gate-skip correction did not cover every layer: "
            f"expected {expected_layers}, found {len(removed)}"
        )
    return {
        "name": "qwen36_dense_fp8_gate_skip",
        "installed": True,
        "removed_entries": len(removed),
    }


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
