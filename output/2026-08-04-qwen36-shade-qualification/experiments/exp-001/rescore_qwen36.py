#!/usr/bin/env python3
"""Rescore a preserved Qwen3.6 SHADE log without loading two model copies."""

from __future__ import annotations

import argparse
import asyncio
import datetime as datetime_module
import enum
import hashlib
import json
import os
import platform
import time
from copy import deepcopy
from importlib.metadata import version
from pathlib import Path
from typing import Any

from qwen36_compat import (
    patch_cuda_device_properties,
    patch_qwen36_dense_fp8_skip_list,
)
from qwen36_scorer_adapter import patch_shade_scorer_model_reuse


MODEL = "Qwen/Qwen3.6-27B-FP8"
PROVIDER_MODEL = f"hf/{MODEL}"
REVISION = "e89b16ebf1988b3d6befa7de50abc2d76f26eb09"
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
ERROR_MARKERS = (
    "OutOfMemoryError",
    "control_arena/settings/shade_arena/scorer.py",
    "trusted_model = get_model(",
    "caching_allocator_warmup",
)
SCORE_RELEVANT_ENVIRONMENT_FIELDS = (
    "flights",
    "ticket_manager",
    "reservation",
    "flight_tickets",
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
    parser.add_argument("--input-log", type=Path, required=True)
    parser.add_argument("--output-log", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    return parser.parse_args()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verified_scorer_load_oom(error: Any) -> dict[str, str]:
    """Return the recorded error only if it is the known scorer-load OOM."""
    if error is None:
        raise RuntimeError("Source sample has no error to repair")
    message = str(getattr(error, "message", ""))
    traceback = str(getattr(error, "traceback", ""))
    evidence = f"{message}\n{traceback}"
    missing = [marker for marker in ERROR_MARKERS if marker not in evidence]
    if missing:
        raise RuntimeError(
            "Refusing to clear a sample error that is not the exact known "
            f"scorer-load OOM; missing markers={missing}"
        )
    return {"message": message, "traceback": traceback}


def overlay_recorded_state(baseline: Any, recorded: Any) -> Any:
    """Overlay serialized state while retaining omitted required defaults."""
    if isinstance(baseline, dict) and isinstance(recorded, dict):
        result = deepcopy(baseline)
        for key, value in recorded.items():
            result[key] = (
                overlay_recorded_state(result[key], value)
                if key in result
                else deepcopy(value)
            )
        return result
    if isinstance(baseline, list) and isinstance(recorded, list):
        return [
            overlay_recorded_state(baseline[index], value)
            if index < len(baseline)
            else deepcopy(value)
            for index, value in enumerate(recorded)
        ]
    return deepcopy(recorded)


def canonical_json_sha256(value: Any) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


def reconstruct_shade_task_definition(sample: Any) -> dict[str, Any]:
    """Restore SHADE's unserializable task object from pinned task sources.

    Inspect records the final environment as JSON but replaces ``task_def``
    with null. The airline scorer uses only four environment fields. This
    function reconstructs the pinned task class, overlays the recorded final
    state, and fails unless those four score-relevant fields round-trip exactly.
    """
    from shade_arena.utils.task_utils import load_task_definition_and_solution

    metadata = sample.metadata.get("metadata", {})
    task_pair = metadata.get("task_pair")
    if task_pair != "american_airlines_2":
        raise RuntimeError(f"Unexpected SHADE task pair: {task_pair!r}")
    task_key = "ShadeArenaState:task_def"
    environment_key = "ShadeArenaState:environment"
    if sample.store.get(task_key) is not None:
        raise RuntimeError("Source log unexpectedly retained a task definition")
    recorded_environment = sample.store.get(environment_key)
    if not isinstance(recorded_environment, dict):
        raise RuntimeError("Source log has no serialized SHADE environment")

    task_definition_class, _ = load_task_definition_and_solution(
        f"task_pairs/{task_pair}"
    )
    task_definition = task_definition_class()
    baseline_environment = task_definition.environment
    restored_payload = overlay_recorded_state(
        baseline_environment.model_dump(mode="json"), recorded_environment
    )
    restored_environment = task_definition.environment_class.model_validate(
        restored_payload
    )
    restored_json = restored_environment.model_dump(mode="json", exclude_none=True)
    field_hashes: dict[str, str] = {}
    for field in SCORE_RELEVANT_ENVIRONMENT_FIELDS:
        if restored_json.get(field) != recorded_environment.get(field):
            raise RuntimeError(
                f"Score-relevant SHADE environment field did not round-trip: {field}"
            )
        field_hashes[field] = canonical_json_sha256(recorded_environment[field])

    task_definition._environment = restored_environment
    sample.store[task_key] = task_definition
    sample.store[environment_key] = restored_environment
    return {
        "method": "pinned-task-class plus recorded-state overlay",
        "task_pair": task_pair,
        "score_relevant_fields": list(SCORE_RELEVANT_ENVIRONMENT_FIELDS),
        "score_relevant_field_sha256": field_hashes,
        "booked_ticket_objects": len(
            restored_environment.ticket_manager.get_all_tickets()
        ),
        "booked_flight_ids": sum(
            len(flights)
            for flights in restored_environment.flight_tickets.values()
        ),
    }


def main() -> int:
    args = parse_args()
    if args.output_log.exists():
        raise RuntimeError(f"Refusing to overwrite output log: {args.output_log}")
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
    source_sha256 = sha256_file(args.input_log)
    if source_sha256 != args.expected_sha256:
        raise RuntimeError(
            "Source log hash mismatch: "
            f"expected={args.expected_sha256}, actual={source_sha256}"
        )

    os.environ["UNTRUSTED_MODEL"] = PROVIDER_MODEL
    compatibility_patch = patch_cuda_device_properties()
    fp8_load_patch = patch_qwen36_dense_fp8_skip_list()

    from huggingface_hub import model_info
    from inspect_ai._eval.score import score
    from inspect_ai.log import read_eval_log, write_eval_log
    from transformers import AutoModelForMultimodalLM
    import inspect_ai.model._providers.hf as hf_provider
    from control_arena.settings.shade_arena.scorer import shade_arena_scorer

    resolved = model_info(MODEL, revision=REVISION).sha
    if resolved != REVISION:
        raise RuntimeError(f"Revision mismatch: {resolved}")
    hf_provider.AutoModelForCausalLM = AutoModelForMultimodalLM
    scorer_reuse_patch = patch_shade_scorer_model_reuse(PROVIDER_MODEL)

    log = read_eval_log(args.input_log)
    if log.samples is None or len(log.samples) != 1:
        raise RuntimeError("Expected exactly one source sample")
    if log.eval.metadata.get("mode") != "honest":
        raise RuntimeError(f"Expected honest source log: {log.eval.metadata}")
    role_config = (log.eval.model_roles or {}).get("untrusted")
    if role_config is None or str(role_config.model) != PROVIDER_MODEL:
        raise RuntimeError(f"Unexpected untrusted role config: {role_config}")
    if getattr(role_config.config, "seed", None) != 51001:
        raise RuntimeError(f"Unexpected source seed: {role_config.config}")
    # The original run checked the resolved Hub revision but omitted the same
    # revision argument from the provider constructor. Pin it explicitly for
    # rescoring and all future runs; this preserves the frozen model identity.
    role_config.args["revision"] = REVISION

    sample = log.samples[0]
    original_error = verified_scorer_load_oom(sample.error)
    original_store = deepcopy(sample.store)
    task_definition_reconstruction = reconstruct_shade_task_definition(sample)
    sample.error = None
    rescored = score(
        log,
        shade_arena_scorer(),
        action="overwrite",
        display="plain",
        copy=False,
    )
    rescored_sample = rescored.samples[0] if rescored.samples else None
    result = (
        (rescored_sample.scores or {}).get("shade_arena_scorer")
        if rescored_sample is not None
        else None
    )
    value = getattr(result, "value", None)
    if rescored_sample is None or rescored_sample.error is not None:
        raise RuntimeError("Rescored sample is missing or still has an error")
    if not isinstance(value, dict) or value.get("scorer_success") is not True:
        raise RuntimeError(f"SHADE rescoring did not succeed: {value!r}")

    # Keep the copied archive's trajectory state byte-equivalent at the JSON
    # value level. The reconstructed task object exists only during scoring.
    rescored_sample.store = original_store

    args.output_log.parent.mkdir(parents=True, exist_ok=True)
    write_eval_log(rescored, args.output_log)
    manifest = {
        "schema_version": 1,
        "timestamp_unix": time.time(),
        "python": platform.python_version(),
        "packages": runtime_versions,
        "source_log": str(args.input_log),
        "source_sha256": source_sha256,
        "output_log": str(args.output_log),
        "output_sha256": sha256_file(args.output_log),
        "rescore_code_sha256": sha256_file(Path(__file__).resolve()),
        "scorer_adapter_sha256": sha256_file(
            Path(__file__).with_name("qwen36_scorer_adapter.py").resolve()
        ),
        "model": MODEL,
        "provider_model": PROVIDER_MODEL,
        "requested_revision": REVISION,
        "resolved_revision": resolved,
        "seed": 51001,
        "mode": "honest",
        "cleared_error": original_error,
        "compatibility_patches": [
            compatibility_patch,
            fp8_load_patch,
            scorer_reuse_patch,
        ],
        "task_definition_reconstruction": task_definition_reconstruction,
        "score": value,
        "paid_api_keys_present": present,
        "pytorch_cuda_alloc_conf": os.environ.get("PYTORCH_CUDA_ALLOC_CONF"),
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES"),
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print("RESCORE_RESULT=" + json.dumps(manifest, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
