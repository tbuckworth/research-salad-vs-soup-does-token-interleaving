"""Reuse Qwen3.6's loaded Inspect model API in the SHADE scorer."""

from __future__ import annotations

from typing import Any, Callable


MODEL = "hf/Qwen/Qwen3.6-27B-FP8"


def make_role_model_reuser(
    expected_model: str,
    get_role_model: Callable[[], Any],
    model_wrapper: Callable[..., Any],
) -> Callable[..., Any]:
    """Return a fail-closed replacement for SHADE scorer's ``get_model``.

    Inspect has already loaded the untrusted model role before it invokes a
    scorer. SHADE otherwise constructs a second copy of that same evaluator
    model, which cannot fit beside Qwen3.6-27B on one L40. The replacement
    shares only the loaded provider/API object. It constructs a new lightweight
    Inspect ``Model`` wrapper so the scorer retains the generation config it
    originally requested rather than inheriting the agent's sampling config.
    """

    def reuse_model(
        model: str | Any | None = None,
        *,
        config: Any,
        **model_args: Any,
    ) -> Any:
        if model != expected_model:
            raise RuntimeError(
                "SHADE scorer requested an unauthorized model while exact-model "
                f"reuse was active: expected={expected_model!r}, actual={model!r}"
            )
        if model_args:
            raise RuntimeError(
                "SHADE scorer supplied unsupported model arguments while "
                f"exact-model reuse was active: {sorted(model_args)}"
            )
        role_model = get_role_model()
        if str(role_model) != expected_model:
            raise RuntimeError(
                "Loaded untrusted role does not match the SHADE evaluator: "
                f"expected={expected_model!r}, actual={str(role_model)!r}"
            )
        return model_wrapper(
            api=role_model.api,
            config=config,
            model_args=role_model.model_args,
        )

    return reuse_model


def patch_shade_scorer_model_reuse(
    expected_model: str = MODEL,
) -> dict[str, Any]:
    """Patch only SHADE's scorer-local model lookup to reuse the U role."""
    from inspect_ai.model import Model, get_model
    from control_arena.settings.shade_arena import scorer as shade_scorer

    if getattr(shade_scorer, "_qwen36_scorer_model_reuse_patch", False):
        return {
            "name": "qwen36_shade_scorer_model_reuse",
            "installed": True,
            "already_installed": True,
            "expected_model": expected_model,
            "config_policy": "scorer-requested-config",
        }

    shade_scorer.get_model = make_role_model_reuser(
        expected_model=expected_model,
        get_role_model=lambda: get_model(role="untrusted"),
        model_wrapper=Model,
    )
    shade_scorer._qwen36_scorer_model_reuse_patch = True
    return {
        "name": "qwen36_shade_scorer_model_reuse",
        "installed": True,
        "already_installed": False,
        "expected_model": expected_model,
        "config_policy": "scorer-requested-config",
    }
