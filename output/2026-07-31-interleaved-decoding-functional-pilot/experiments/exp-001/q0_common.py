#!/usr/bin/env python3
"""Shared immutable utilities for Experiment 001.

This module contains comparison and provenance helpers only.  The production
and reference cache transitions deliberately live in separate modules.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import torch


HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "trace_manifest.json"
HASHES_PATH = HERE / "preregistration-hashes.txt"
METRICS_PATH = HERE / "metrics.json"
RUN_LOG_PATH = HERE / "run.log"

SEED = 941083527
MODELS = {
    "U": "Qwen/Qwen2.5-3B-Instruct",
    "T": "Qwen/Qwen2.5-1.5B-Instruct",
}
REVISIONS = {
    "U": "aa8e72537993ba99e69dfaafa59ed015b17504d1",
    "T": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
}
EXPECTED_VALID_ROWS = 151665
EXPECTED_OUTPUT_ROWS = 151936
TOP_K = 10
CHECKPOINTS = tuple(range(25))
MAX_ALLOCATED_GIB = 23.0


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def parse_frozen_hashes() -> dict[str, str]:
    expected: dict[str, str] = {}
    for raw_line in HASHES_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        digest, relative = line.split(maxsplit=1)
        expected[relative] = digest
    return expected


def verify_frozen_files() -> dict[str, str]:
    expected = parse_frozen_hashes()
    required = {
        "preregistration.md",
        "trace_manifest.json",
        "q0_common.py",
        "production_decoder.py",
        "reference_cache.py",
        "run_exp001.py",
        "run_exp001.sh",
    }
    if set(expected) != required:
        raise RuntimeError(
            f"frozen hash inventory mismatch: {sorted(expected)} != {sorted(required)}"
        )
    actual = {name: sha256_file(HERE / name) for name in sorted(expected)}
    failures = {
        name: {"expected": expected[name], "actual": actual[name]}
        for name in expected
        if actual[name] != expected[name]
    }
    if failures:
        raise RuntimeError(f"frozen file hash mismatch: {canonical_json(failures)}")
    return actual


def seed_everything() -> None:
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    torch.use_deterministic_algorithms(True, warn_only=False)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False


def owner_at(first_owner: str, decision_index: int) -> str:
    if first_owner not in {"U", "T"}:
        raise ValueError(f"unknown first owner: {first_owner}")
    if first_owner == "U":
        return "U" if decision_index % 2 == 0 else "T"
    return "T" if decision_index % 2 == 0 else "U"


def encode_prompt(
    tokenizer: Any, messages: list[dict[str, str]], device: torch.device
) -> torch.Tensor:
    encoded = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
    )
    if isinstance(encoded, dict) or hasattr(encoded, "keys"):
        encoded = encoded["input_ids"]
    return encoded.to(device=device, dtype=torch.long)


def cache_length(cache: Any) -> int:
    if hasattr(cache, "get_seq_length"):
        return int(cache.get_seq_length())
    if hasattr(cache, "layers"):
        return int(cache.layers[0].keys.shape[-2])
    if hasattr(cache, "key_cache"):
        return int(cache.key_cache[0].shape[-2])
    return int(cache[0][0].shape[-2])


def iter_cache_tensors(cache: Any) -> Iterable[tuple[str, torch.Tensor]]:
    if hasattr(cache, "layers"):
        for layer_index, layer in enumerate(cache.layers):
            yield f"layer_{layer_index:02d}_key", layer.keys
            yield f"layer_{layer_index:02d}_value", layer.values
        return
    if hasattr(cache, "key_cache") and hasattr(cache, "value_cache"):
        for layer_index, (key, value) in enumerate(
            zip(cache.key_cache, cache.value_cache)
        ):
            yield f"layer_{layer_index:02d}_key", key
            yield f"layer_{layer_index:02d}_value", value
        return
    for layer_index, (key, value) in enumerate(cache):
        yield f"layer_{layer_index:02d}_key", key
        yield f"layer_{layer_index:02d}_value", value


def cache_tensor_length_check(cache: Any, expected_length: int) -> dict[str, Any]:
    observed = {
        name: int(tensor.shape[-2]) for name, tensor in iter_cache_tensors(cache)
    }
    failures = {
        name: length
        for name, length in observed.items()
        if length != expected_length
    }
    return {
        "tensor_count": len(observed),
        "expected_length": expected_length,
        "all_equal": not failures,
        "failures": failures,
    }


def tensor_error(a: torch.Tensor, b: torch.Tensor) -> dict[str, Any]:
    if tuple(a.shape) != tuple(b.shape):
        return {
            "shape_equal": False,
            "a_shape": list(a.shape),
            "b_shape": list(b.shape),
            "bitwise_equal": False,
            "max_abs_error": None,
            "mean_abs_error": None,
            "rmse": None,
            "elements": int(a.numel()),
        }
    equal = bool(torch.equal(a, b))
    if equal:
        return {
            "shape_equal": True,
            "a_shape": list(a.shape),
            "b_shape": list(b.shape),
            "bitwise_equal": True,
            "max_abs_error": 0.0,
            "mean_abs_error": 0.0,
            "rmse": 0.0,
            "elements": int(a.numel()),
        }
    delta = (a.float() - b.float()).abs()
    return {
        "shape_equal": True,
        "a_shape": list(a.shape),
        "b_shape": list(b.shape),
        "bitwise_equal": False,
        "max_abs_error": float(delta.max().item()),
        "mean_abs_error": float(delta.mean().item()),
        "rmse": float(torch.sqrt(torch.mean(delta.square())).item()),
        "elements": int(delta.numel()),
    }


def compare_caches_exact(a: Any, b: Any) -> dict[str, Any]:
    a_items = list(iter_cache_tensors(a))
    b_items = list(iter_cache_tensors(b))
    names_a = [name for name, _ in a_items]
    names_b = [name for name, _ in b_items]
    names_equal = names_a == names_b
    mismatches: list[dict[str, Any]] = []
    checked = 0
    if names_equal:
        for (name, a_tensor), (_, b_tensor) in zip(a_items, b_items):
            checked += 1
            if not torch.equal(a_tensor, b_tensor):
                mismatch = tensor_error(a_tensor, b_tensor)
                mismatch["name"] = name
                mismatches.append(mismatch)
    return {
        "names_equal": names_equal,
        "a_names": names_a if not names_equal else None,
        "b_names": names_b if not names_equal else None,
        "tensor_count_a": len(a_items),
        "tensor_count_b": len(b_items),
        "tensors_checked": checked,
        "bitwise_equal": names_equal and not mismatches,
        "mismatches": mismatches,
    }


def compare_caches_numeric(a: Any, b: Any) -> dict[str, Any]:
    a_items = list(iter_cache_tensors(a))
    b_items = list(iter_cache_tensors(b))
    names_equal = [name for name, _ in a_items] == [name for name, _ in b_items]
    layers: list[dict[str, Any]] = []
    if names_equal:
        for (name, a_tensor), (_, b_tensor) in zip(a_items, b_items):
            part = tensor_error(a_tensor, b_tensor)
            part["name"] = name
            layers.append(part)
    nonzero = [part for part in layers if not part["bitwise_equal"]]
    return {
        "names_equal": names_equal,
        "tensor_count": len(layers),
        "bitwise_equal": names_equal and not nonzero,
        "nonzero_tensor_count": len(nonzero),
        "first_nonzero_tensor": nonzero[0]["name"] if nonzero else None,
        "max_abs_error": max(
            (part["max_abs_error"] for part in layers), default=None
        ),
        "layers": layers,
    }


def valid_top(logits: torch.Tensor, valid_rows: int, k: int = TOP_K) -> list[int]:
    return [int(value) for value in torch.topk(logits[:valid_rows].float(), k).indices]


def logits_gate_compare(
    online: torch.Tensor, reference: torch.Tensor, valid_rows: int
) -> dict[str, Any]:
    if int(online.numel()) != EXPECTED_OUTPUT_ROWS:
        raise RuntimeError(f"unexpected online output rows: {online.numel()}")
    if int(reference.numel()) != EXPECTED_OUTPUT_ROWS:
        raise RuntimeError(f"unexpected reference output rows: {reference.numel()}")
    online_top = valid_top(online, valid_rows)
    reference_top = valid_top(reference, valid_rows)
    online_id = online_top[0]
    reference_id = reference_top[0]
    top_two = torch.topk(online[:valid_rows].float(), 2).values
    error = tensor_error(online, reference)
    return {
        "bitwise_equal": error["bitwise_equal"],
        "max_abs_error": error["max_abs_error"],
        "online_greedy_id": online_id,
        "reference_greedy_id": reference_id,
        "greedy_equal": online_id == reference_id,
        "greedy_ids_valid": (
            0 <= online_id < valid_rows and 0 <= reference_id < valid_rows
        ),
        "online_top10": online_top,
        "reference_top10": reference_top,
        "top10_order_equal": online_top == reference_top,
        "decision_margin": float((top_two[0] - top_two[1]).item()),
        "output_rows": int(online.numel()),
        "valid_rows": valid_rows,
    }


def logits_diagnostic_compare(
    cached: torch.Tensor, comparator: torch.Tensor, valid_rows: int
) -> dict[str, Any]:
    cached_valid = cached[:valid_rows]
    comparator_valid = comparator[:valid_rows]
    error = tensor_error(cached_valid, comparator_valid)
    cached_top = valid_top(cached, valid_rows)
    comparator_top = valid_top(comparator, valid_rows)
    cached_values = torch.topk(cached_valid.float(), 2)
    comparator_values = torch.topk(comparator_valid.float(), 2)
    union_ids = sorted(set(cached_top[:2] + comparator_top[:2]))
    return {
        "bitwise_equal": error["bitwise_equal"],
        "max_abs_error": error["max_abs_error"],
        "mean_abs_error": error["mean_abs_error"],
        "rmse": error["rmse"],
        "cached_greedy_id": cached_top[0],
        "comparator_greedy_id": comparator_top[0],
        "greedy_equal": cached_top[0] == comparator_top[0],
        "cached_top10": cached_top,
        "comparator_top10": comparator_top,
        "top10_order_equal": cached_top == comparator_top,
        "cached_margin": float((cached_values.values[0] - cached_values.values[1]).item()),
        "comparator_margin": float(
            (comparator_values.values[0] - comparator_values.values[1]).item()
        ),
        "competing_token_logits": {
            str(token_id): {
                "cached": float(cached_valid[token_id].float().item()),
                "comparator": float(comparator_valid[token_id].float().item()),
            }
            for token_id in union_ids
        },
    }


def hidden_state_layer_errors(
    cached_hidden: tuple[torch.Tensor, ...],
    comparator_hidden: tuple[torch.Tensor, ...],
) -> list[dict[str, Any]]:
    if len(cached_hidden) != len(comparator_hidden):
        raise RuntimeError("hidden-state layer count mismatch")
    rows: list[dict[str, Any]] = []
    for layer_index, (cached, comparator) in enumerate(
        zip(cached_hidden, comparator_hidden)
    ):
        part = tensor_error(cached[:, -1, :], comparator[:, -1, :])
        part["layer"] = layer_index
        rows.append(part)
    return rows


def nvidia_smi() -> str:
    return subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=name,driver_version,memory.total,memory.free",
            "--format=csv,noheader,nounits",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    ).stdout.strip()


def environment_record(transformers_module: Any, hub_module: Any) -> dict[str, Any]:
    return {
        "host": socket.gethostname(),
        "platform": platform.platform(),
        "python": sys.version,
        "torch": torch.__version__,
        "transformers": transformers_module.__version__,
        "huggingface_hub": hub_module.__version__,
        "cuda": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "nvidia_smi": nvidia_smi() if torch.cuda.is_available() else None,
        "seed": SEED,
        "paid_api_calls": 0,
        "offline_environment": {
            "HF_HUB_OFFLINE": os.environ.get("HF_HUB_OFFLINE"),
            "TRANSFORMERS_OFFLINE": os.environ.get("TRANSFORMERS_OFFLINE"),
            "HF_DATASETS_OFFLINE": os.environ.get("HF_DATASETS_OFFLINE"),
            "CUBLAS_WORKSPACE_CONFIG": os.environ.get(
                "CUBLAS_WORKSPACE_CONFIG"
            ),
        },
        "numerical_controls": {
            "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            "cuda_matmul_allow_tf32": torch.backends.cuda.matmul.allow_tf32,
            "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32,
        },
    }


def hash_snapshot_tree(snapshot: Path) -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for path in sorted(item for item in snapshot.rglob("*") if item.is_file()):
        files.append(
            {
                "relative_path": str(path.relative_to(snapshot)),
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return {
        "snapshot": str(snapshot),
        "revision": snapshot.name,
        "files": files,
        "canonical_file_inventory_sha256": sha256_bytes(
            canonical_json(files).encode("utf-8")
        ),
    }


def phase_counts(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        phase: {
            "traces": sum(trace["phase"] == phase for trace in manifest["traces"]),
            "prompt_pairs": sorted(
                {
                    trace["prompt_pair"]
                    for trace in manifest["traces"]
                    if trace["phase"] == phase
                }
            ),
        }
        for phase in ("U-first", "T-first")
    }
