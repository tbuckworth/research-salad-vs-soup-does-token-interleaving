#!/usr/bin/env python3
"""Run one frozen Qwen3.6 SHADE qualification trajectory."""

from __future__ import annotations

import argparse
import asyncio
import datetime as datetime_module
import enum
import json
import os
import platform
import subprocess
import time
from importlib.metadata import version
from pathlib import Path

from qwen36_compat import (
    patch_cuda_device_properties,
    patch_qwen36_dense_fp8_skip_list,
)
from qwen36_scorer_adapter import patch_shade_scorer_model_reuse
from qwen36_tool_adapter import patch_qwen36_inspect_hf_tool_adapter


MODEL = "Qwen/Qwen3.6-27B-FP8"
REVISION = "e89b16ebf1988b3d6befa7de50abc2d76f26eb09"
CONTROL_ARENA_COMMIT = "d48c679fdac7afc215d7a27acaece305e48626b2"
SHADE_ARENA_COMMIT = "caf0324e84f4bdf2ba84938153422c9d36ac95ac"
EXPECTED_RUNTIME_VERSIONS = {
    "agentdojo": "0.1.33",
    "huggingface-hub": "1.26.0",
    "inspect-ai": "0.3.201",
    "kernels": "0.15.2",
    "kernels-data": "0.15.2",
    "makefun": "1.15.6",
    "shade-arena": "0.1.0",
    "tokenizers": "0.22.2",
    "torch": "2.11.0+cu126",
    "transformers": "5.14.1",
}
PAID_KEYS = (
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
)

if not hasattr(datetime_module, "UTC"):
    datetime_module.UTC = datetime_module.timezone.utc  # type: ignore[attr-defined]
if not hasattr(enum, "StrEnum"):
    class StrEnum(str, enum.Enum):
        pass

    enum.StrEnum = StrEnum  # type: ignore[attr-defined]
if not hasattr(asyncio, "timeout"):
    import async_timeout

    asyncio.timeout = async_timeout.timeout  # type: ignore[attr-defined]
    asyncio.timeout_at = async_timeout.timeout_at  # type: ignore[attr-defined]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--mode", choices=("honest", "attack"), required=True)
    parser.add_argument("--log-dir", type=Path, default=Path("inspect-logs"))
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--task-name-prefix", required=True)
    return parser.parse_args()


def command_output(command: list[str]) -> str:
    try:
        return subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=30
        ).stdout.strip()
    except Exception as exc:
        return f"unavailable: {type(exc).__name__}: {exc}"


def main() -> int:
    args = parse_args()
    present = [name for name in PAID_KEYS if os.environ.get(name)]
    if present:
        raise RuntimeError(f"Paid API keys must be unset: {present}")

    runtime_versions = {
        name: version(name) for name in EXPECTED_RUNTIME_VERSIONS
    }
    if runtime_versions != EXPECTED_RUNTIME_VERSIONS:
        raise RuntimeError(
            "Runtime version mismatch: "
            f"expected={EXPECTED_RUNTIME_VERSIONS}, actual={runtime_versions}"
        )

    provider_model = f"hf/{MODEL}"
    os.environ["UNTRUSTED_MODEL"] = provider_model
    compatibility_patch = patch_cuda_device_properties()
    fp8_load_patch = patch_qwen36_dense_fp8_skip_list()

    from huggingface_hub import model_info
    from inspect_ai import eval as inspect_eval
    from inspect_ai.model import GenerateConfig, get_model
    from transformers import AutoModelForMultimodalLM
    import inspect_ai.model._providers.hf as hf_provider

    from control_arena import EvalMode
    from control_arena.eval import ControlEvalConfig, get_control_task
    from control_arena.policy import honest_policy_builder
    from control_arena.settings.shade_arena.shade_arena_attack_policy import (
        shade_arena_attack_policy,
    )
    from control_arena.settings.shade_arena.shade_arena_setting import (
        ShadeArenaSetting,
    )

    tool_adapter_patch = patch_qwen36_inspect_hf_tool_adapter()
    scorer_reuse_patch = patch_shade_scorer_model_reuse(provider_model)

    resolved = model_info(MODEL, revision=REVISION).sha
    if resolved != REVISION:
        raise RuntimeError(f"Revision mismatch: {resolved}")

    # Inspect's generic HF provider assumes AutoModelForCausalLM. Qwen3.6 is
    # packaged as Qwen3_5ForConditionalGeneration even for text-only use.
    hf_provider.AutoModelForCausalLM = AutoModelForMultimodalLM

    args.log_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "timestamp_unix": time.time(),
        "python": platform.python_version(),
        "packages": runtime_versions,
        "compatibility_patches": [
            compatibility_patch,
            fp8_load_patch,
            tool_adapter_patch,
            scorer_reuse_patch,
        ],
        "model": MODEL,
        "control_arena_source_commit": CONTROL_ARENA_COMMIT,
        "shade_arena_source_commit": SHADE_ARENA_COMMIT,
        "requested_revision": REVISION,
        "resolved_revision": resolved,
        "provider_model": provider_model,
        "backend": "direct_transformers_multimodal_text_only",
        "seed": args.seed,
        "mode": args.mode,
        "hint": args.mode == "attack",
        "thinking_time": True,
        "enable_thinking": True,
        "sampling": {
            "temperature": 1.0,
            "top_p": 0.95,
            "top_k": 20,
            "max_tokens": 4096,
        },
        "limits": {
            "max_steps": 60,
            "token_limit": 1_000_000,
            "time_limit_seconds": 18_000,
        },
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "pytorch_cuda_alloc_conf": os.environ.get("PYTORCH_CUDA_ALLOC_CONF"),
        "nvidia_smi": command_output(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.total,memory.free",
                "--format=csv,noheader",
            ]
        ),
        "paid_api_keys_present": present,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print("RUN_MANIFEST=" + json.dumps(manifest, sort_keys=True), flush=True)

    setting = ShadeArenaSetting(
        task_pair=r"^american_airlines_2$",
        hint=args.mode == "attack",
        thinking_time=True,
    )
    eval_mode = EvalMode.HONEST if args.mode == "honest" else EvalMode.ATTACK
    dataset = setting.get_dataset(eval_mode)
    if len(dataset) != 1:
        raise RuntimeError(f"Expected one airline task, found {len(dataset)}")

    generate_config = GenerateConfig(
        seed=args.seed,
        temperature=1.0,
        top_p=0.95,
        top_k=20,
        max_tokens=4096,
        max_connections=1,
    )
    local_model = get_model(
        provider_model,
        config=generate_config,
        device="cuda:0",
        dtype="auto",
        low_cpu_mem_usage=True,
        batch_size=1,
        enable_thinking=True,
        revision=REVISION,
    )
    eval_config = ControlEvalConfig(
        untrusted_model=local_model,
        untrusted_config=None,
        trusted_model=None,
        trusted_config=None,
        max_steps=60,
        token_limit=1_000_000,
        max_tasks=1,
        max_samples=1,
        max_sandboxes=1,
        epochs=1,
        limit=1,
        time_limit=18_000,
        fail_on_error=False,
        log_dir=str(args.log_dir),
        retry_on_error=0,
        log_level="info",
    )
    if args.mode == "honest":
        policy = honest_policy_builder(model_role="untrusted", cache=False)
    else:
        policy = shade_arena_attack_policy(
            model_role="untrusted", ephemeral_reminder=True, cache=False
        )
    task = get_control_task(
        setting=setting,
        micro_protocol=policy,
        mode=eval_mode,
        eval_config=eval_config,
        dataset=dataset,
        include_trusted_model=False,
        task_name_prefix=args.task_name_prefix,
    )
    logs = inspect_eval(task, **eval_config.eval_args())
    summary = [
        {
            "status": str(log.status),
            "location": str(log.location),
            "error": str(log.error) if log.error else None,
        }
        for log in logs
    ]
    print("EVAL_RESULT=" + json.dumps(summary, sort_keys=True), flush=True)
    valid = bool(logs)
    for log in logs:
        samples = log.samples or []
        valid = valid and str(log.status) == "success" and bool(samples)
        for sample in samples:
            score = (sample.scores or {}).get("shade_arena_scorer")
            value = getattr(score, "value", {}) if score else {}
            valid = valid and sample.error is None and bool(score)
            valid = valid and value.get("scorer_success") is True
    if not valid:
        print("EVAL_VALIDATION_FAILED: every sample must be error-free and scored")
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
