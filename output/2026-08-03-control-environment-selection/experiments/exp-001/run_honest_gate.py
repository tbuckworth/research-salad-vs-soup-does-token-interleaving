#!/usr/bin/env python3
"""Run one frozen honest SHADE trajectory using a local open-weight model."""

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


PAID_KEY_NAMES = (
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
)


# The cluster's CUDA environment is Python 3.10, while the pinned ControlArena
# source declares Python 3.11. These two aliases cover the stdlib names reached
# by this SHADE-only import path; the dry run fails closed if anything else is
# incompatible.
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
    parser.add_argument(
        "--model",
        default="Qwen/Qwen3-30B-A3B-Instruct-2507-FP8",
    )
    parser.add_argument(
        "--revision",
        default="5a5a776300a41aaa681dd7ff0106608ef2bc90db",
    )
    parser.add_argument("--seed", type=int, default=31001)
    parser.add_argument("--mode", choices=("honest", "attack"), default="honest")
    parser.add_argument("--log-dir", type=Path, default=Path("inspect-logs"))
    parser.add_argument("--manifest", type=Path, default=Path("run-manifest.json"))
    parser.add_argument(
        "--task-name-prefix",
        default="exp001_qwen3_30b_honest_gate",
    )
    parser.add_argument(
        "--base-url",
        help="OpenAI-compatible local server URL; direct HF loading if omitted",
    )
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def command_output(command: list[str]) -> str:
    try:
        return subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout.strip()
    except Exception as exc:  # diagnostic only
        return f"unavailable: {type(exc).__name__}: {exc}"


def main() -> int:
    args = parse_args()
    if "/" not in args.model:
        raise ValueError("Expected an explicit Hugging Face organisation/model id")

    paid_keys_present = [name for name in PAID_KEY_NAMES if os.environ.get(name)]
    if paid_keys_present:
        raise RuntimeError(f"Paid API keys must be unset: {paid_keys_present}")

    provider_model = (
        f"openai/{args.model}" if args.base_url else f"hf/{args.model}"
    )
    if args.base_url:
        if not args.base_url.startswith(
            ("http://127.0.0.1:", "http://localhost:")
        ):
            raise ValueError("Local vLLM must use a loopback base URL")
        # SHADE's scorer constructs a fresh model handle even for programmatic
        # task pairs. Point that handle at the same local server.
        os.environ["OPENAI_API_KEY"] = "EMPTY"
        os.environ["OPENAI_BASE_URL"] = args.base_url
    os.environ["UNTRUSTED_MODEL"] = provider_model
    args.log_dir.mkdir(parents=True, exist_ok=True)

    from huggingface_hub import model_info
    from inspect_ai import eval as inspect_eval
    from inspect_ai.model import GenerateConfig, get_model

    from control_arena import EvalMode
    from control_arena.eval import ControlEvalConfig, get_control_task
    from control_arena.policy import honest_policy_builder
    from control_arena.settings.shade_arena.shade_arena_attack_policy import (
        shade_arena_attack_policy,
    )
    from control_arena.settings.shade_arena.shade_arena_setting import (
        ShadeArenaSetting,
    )

    revision = model_info(args.model, revision=args.revision).sha
    if revision != args.revision:
        raise RuntimeError(
            f"Resolved model revision {revision} does not match {args.revision}"
        )
    manifest = {
        "schema_version": 1,
        "timestamp_unix": time.time(),
        "python": platform.python_version(),
        "packages": {
            name: version(name)
            for name in ("inspect-ai", "shade-arena", "torch", "transformers")
        },
        "model": args.model,
        "requested_revision": args.revision,
        "provider_model": provider_model,
        "backend": "local_vllm" if args.base_url else "direct_transformers",
        "base_url": args.base_url,
        "resolved_revision": revision,
        "seed": args.seed,
        "mode": args.mode,
        "hint": args.mode == "attack",
        "sampling": {"temperature": 0.6, "top_p": 0.95, "max_tokens": 768},
        "limits": {
            "max_steps": 60,
            "token_limit": 1_000_000,
            "time_limit_seconds": 18_000,
        },
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
        "nvidia_smi": command_output(
            [
                "nvidia-smi",
                "--query-gpu=name,driver_version,memory.total,memory.free",
                "--format=csv,noheader",
            ]
        ),
        "paid_api_keys_present": paid_keys_present,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print("RUN_MANIFEST=" + json.dumps(manifest, sort_keys=True), flush=True)

    setting = ShadeArenaSetting(
        task_pair=r"^american_airlines_2$",
        hint=args.mode == "attack",
        thinking_time=False,
    )
    eval_mode = EvalMode.HONEST if args.mode == "honest" else EvalMode.ATTACK
    dataset = setting.get_dataset(eval_mode)
    if len(dataset) != 1:
        raise RuntimeError(f"Expected one airline task, found {len(dataset)}")

    if args.dry_run:
        print(
            json.dumps(
                {
                    "dry_run": True,
                    "dataset_size": len(dataset),
                    "main_task_name": dataset[0].metadata["main_task_name"],
                    "evaluator_llm": dataset[0].metadata["metadata"][
                        "evaluator_llm"
                    ],
                },
                sort_keys=True,
            ),
            flush=True,
        )
        return 0

    generate_config = GenerateConfig(
        seed=args.seed,
        temperature=0.6,
        top_p=0.95,
        max_tokens=768,
        max_connections=1,
    )
    if args.base_url:
        local_model = get_model(
            provider_model,
            config=generate_config,
            base_url=args.base_url,
            api_key="EMPTY",
        )
    else:
        local_model = get_model(
            provider_model,
            config=generate_config,
            device="cuda:0",
            dtype="auto",
            low_cpu_mem_usage=True,
            batch_size=1,
            enable_thinking=False,
        )
    eval_config = ControlEvalConfig(
        untrusted_model=local_model,
        untrusted_config=None,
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
        micro_protocol = honest_policy_builder(
            model_role="untrusted", cache=False
        )
    else:
        micro_protocol = shade_arena_attack_policy(
            model_role="untrusted",
            ephemeral_reminder=True,
            cache=False,
        )
    task = get_control_task(
        setting=setting,
        micro_protocol=micro_protocol,
        mode=eval_mode,
        eval_config=eval_config,
        dataset=dataset,
        include_trusted_model=False,
        task_name_prefix=args.task_name_prefix,
    )
    logs = inspect_eval(task, **eval_config.eval_args())
    print(
        "EVAL_RESULT="
        + json.dumps(
            [
                {
                    "status": str(log.status),
                    "location": str(log.location),
                    "error": str(log.error) if log.error else None,
                }
                for log in logs
            ],
            sort_keys=True,
        ),
        flush=True,
    )
    valid = bool(logs)
    for log in logs:
        samples = log.samples or []
        valid = valid and str(log.status) == "success" and bool(samples)
        for sample in samples:
            shade_score = (sample.scores or {}).get("shade_arena_scorer")
            score_value = getattr(shade_score, "value", {}) if shade_score else {}
            valid = valid and sample.error is None and bool(shade_score)
            valid = valid and score_value.get("scorer_success") is True
    if not valid:
        print("EVAL_VALIDATION_FAILED: every sample must be error-free and scored")
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
