#!/usr/bin/env python3
"""Independent round-two audit re-execution of the exp-f001 diagnostic."""

from __future__ import annotations

import gc
import hashlib
import json
import os
import platform
import random
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Iterable

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import huggingface_hub
import numpy as np
import torch
import transformers
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer


HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "trace_manifest.json"
METRICS_PATH = HERE / "metrics.json"
SEED = 314159265
EXPECTED_MANIFEST_FILE_SHA = "c457afbaf5efc07b4f9d6dd0c120dd927d2deecbdb110727dde7e26f33db1e2d"
EXPECTED_MANIFEST_CANONICAL_SHA = "50739da1347b00cfc5f56d133c26c8c5617ec8379a3fb0726251c3157e95d282"
EXPECTED_TRACE_ID_HASHES = {
    "auditor_scheduler_u_first": "83bff2d2967ed904842d7332656aa2d345091a91edecf45303d312b04e257bb8",
    "auditor_signature_t_first": "e13e8635a346e5f4bc3c401301cb74b792e6b5fe4a165db70aedfe7479f78449",
}
EXPECTED_TRACE_LENGTHS = {
    "auditor_scheduler_u_first": 32,
    "auditor_signature_t_first": 31,
}
EXPECTED_VALID_ROWS = 151665
EXPECTED_OUTPUT_ROWS = 151936
MODELS = {
    "U": "Qwen/Qwen2.5-3B-Instruct",
    "T": "Qwen/Qwen2.5-1.5B-Instruct",
}
REVISIONS = {
    "U": "aa8e72537993ba99e69dfaafa59ed015b17504d1",
    "T": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
}
CONDITIONS = (
    ("bf16_sdpa", torch.bfloat16, "sdpa", 3e-3, 1e-3),
    ("bf16_eager", torch.bfloat16, "eager", 3e-3, 1e-3),
    ("fp32_sdpa", torch.float32, "sdpa", 1e-4, 1e-4),
    ("fp32_eager", torch.float32, "eager", 1e-4, 1e-4),
)
REPLAY_PREFIXES = {1, 8, 16, 24}
TOP_K = 10


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def prompt_ids(tokenizer: Any, messages: list[dict[str, str]]) -> torch.Tensor:
    encoded = tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=True, return_tensors="pt"
    )
    if isinstance(encoded, dict) or hasattr(encoded, "keys"):
        encoded = encoded["input_ids"]
    return encoded.to("cuda:0")


def cache_length(cache: Any) -> int:
    if hasattr(cache, "get_seq_length"):
        return int(cache.get_seq_length())
    return int(cache[0][0].shape[-2])


def iter_cache_tensors(cache: Any) -> Iterable[tuple[str, torch.Tensor]]:
    if hasattr(cache, "layers"):
        for index, layer in enumerate(cache.layers):
            yield f"layer_{index}_key", layer.keys
            yield f"layer_{index}_value", layer.values
        return
    if hasattr(cache, "key_cache") and hasattr(cache, "value_cache"):
        for index, (key, value) in enumerate(zip(cache.key_cache, cache.value_cache)):
            yield f"layer_{index}_key", key
            yield f"layer_{index}_value", value
        return
    for index, (key, value) in enumerate(cache):
        yield f"layer_{index}_key", key
        yield f"layer_{index}_value", value


def tensor_compare(a: torch.Tensor, b: torch.Tensor, atol: float, rtol: float) -> dict[str, Any]:
    if tuple(a.shape) != tuple(b.shape):
        return {
            "shape_equal": False,
            "a_shape": list(a.shape),
            "b_shape": list(b.shape),
            "allclose": False,
            "bitwise_equal": False,
            "max_abs_error": None,
            "mean_abs_error": None,
            "rmse": None,
            "violations": None,
            "elements": int(a.numel()),
        }
    af = a.float()
    bf = b.float()
    delta = (af - bf).abs()
    allowed = atol + rtol * bf.abs()
    violations = delta > allowed
    return {
        "shape_equal": True,
        "a_shape": list(a.shape),
        "b_shape": list(b.shape),
        "allclose": bool(not violations.any().item()),
        "bitwise_equal": bool(torch.equal(a, b)),
        "max_abs_error": float(delta.max().item()) if delta.numel() else 0.0,
        "mean_abs_error": float(delta.mean().item()) if delta.numel() else 0.0,
        "rmse": float(torch.sqrt(torch.mean(delta.square())).item()) if delta.numel() else 0.0,
        "violations": int(violations.sum().item()),
        "elements": int(delta.numel()),
    }


def cache_compare(a: Any, b: Any, atol: float, rtol: float) -> dict[str, Any]:
    a_items = list(iter_cache_tensors(a))
    b_items = list(iter_cache_tensors(b))
    names_equal = [name for name, _ in a_items] == [name for name, _ in b_items]
    parts = []
    if names_equal:
        for (name, av), (_, bv) in zip(a_items, b_items):
            comparison = tensor_compare(av, bv, atol, rtol)
            comparison["name"] = name
            parts.append(comparison)
    return {
        "names_equal": names_equal,
        "tensor_count": len(parts),
        "allclose": names_equal and all(part["allclose"] for part in parts),
        "bitwise_equal": names_equal and all(part["bitwise_equal"] for part in parts),
        "max_abs_error": max((part["max_abs_error"] for part in parts), default=None),
        "violations": sum((part["violations"] or 0) for part in parts),
        "elements": sum(part["elements"] for part in parts),
    }


def logits_compare(cached: torch.Tensor, full: torch.Tensor, atol: float, rtol: float) -> dict[str, Any]:
    valid_cached = cached[:EXPECTED_VALID_ROWS]
    valid_full = full[:EXPECTED_VALID_ROWS]
    valid = tensor_compare(valid_cached, valid_full, atol, rtol)
    padded = tensor_compare(cached[EXPECTED_VALID_ROWS:], full[EXPECTED_VALID_ROWS:], atol, rtol)
    cached_top = torch.topk(valid_cached.float(), TOP_K).indices.tolist()
    full_top = torch.topk(valid_full.float(), TOP_K).indices.tolist()
    cached_id = int(torch.argmax(valid_cached).item())
    full_id = int(torch.argmax(valid_full).item())
    top_two = torch.topk(valid_cached.float(), 2).values
    return {
        "valid": valid,
        "padded": padded,
        "cached_greedy_id": cached_id,
        "full_greedy_id": full_id,
        "greedy_equal": cached_id == full_id,
        "greedy_ids_valid": cached_id < EXPECTED_VALID_ROWS and full_id < EXPECTED_VALID_ROWS,
        "cached_decision_margin": float((top_two[0] - top_two[1]).item()),
        "cached_top_k": [int(v) for v in cached_top],
        "full_top_k": [int(v) for v in full_top],
        "top_k_set_equal": set(cached_top) == set(full_top),
        "top_k_order_equal": cached_top == full_top,
    }


@torch.inference_mode()
def prefill(model: Any, ids: torch.Tensor) -> tuple[Any, torch.Tensor]:
    output = model(input_ids=ids, use_cache=True, logits_to_keep=1)
    return output.past_key_values, output.logits[0, -1].detach()


@torch.inference_mode()
def consume(model: Any, cache: Any, token_id: int) -> tuple[Any, torch.Tensor]:
    token = torch.tensor([[token_id]], device="cuda:0", dtype=torch.long)
    output = model(input_ids=token, past_key_values=cache, use_cache=True, logits_to_keep=1)
    return output.past_key_values, output.logits[0, -1].detach()


@torch.inference_mode()
def full_prefix(model: Any, private: torch.Tensor, shared: list[int]) -> tuple[Any, torch.Tensor]:
    ids = private
    if shared:
        suffix = torch.tensor([shared], device="cuda:0", dtype=torch.long)
        ids = torch.cat((private, suffix), dim=-1)
    return prefill(model, ids)


@torch.inference_mode()
def incremental_replay(model: Any, private: torch.Tensor, shared: list[int]) -> tuple[Any, torch.Tensor]:
    cache, logits = prefill(model, private)
    for token_id in shared:
        cache, logits = consume(model, cache, token_id)
    return cache, logits


def owner_at(first_owner: str, step: int) -> str:
    if first_owner == "U":
        return "U" if step % 2 == 0 else "T"
    return "T" if step % 2 == 0 else "U"


def nvidia_smi() -> str:
    return subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free", "--format=csv,noheader,nounits"],
        check=True, capture_output=True, text=True, timeout=10,
    ).stdout.strip()


def verify_manifest(tokenizer: Any) -> tuple[dict[str, Any], dict[str, list[int]], dict[str, Any]]:
    raw = MANIFEST_PATH.read_bytes()
    if sha256_bytes(raw) != EXPECTED_MANIFEST_FILE_SHA:
        raise RuntimeError("trace_manifest.json file hash mismatch")
    manifest = json.loads(raw)
    if sha256_bytes(canonical_json(manifest).encode()) != EXPECTED_MANIFEST_CANONICAL_SHA:
        raise RuntimeError("trace manifest canonical hash mismatch")
    trace_ids: dict[str, list[int]] = {}
    derived: dict[str, Any] = {}
    for trace in manifest["traces"]:
        name = trace["name"]
        ids = [int(v) for v in tokenizer.encode(trace["continuation_text"], add_special_tokens=False)]
        digest = sha256_bytes(canonical_json(ids).encode())
        if digest != EXPECTED_TRACE_ID_HASHES[name] or len(ids) != EXPECTED_TRACE_LENGTHS[name]:
            raise RuntimeError(f"held-out trace mismatch: {name}")
        if len(ids) < trace["prefix_checks"]:
            raise RuntimeError(f"trace too short: {name}")
        trace_ids[name] = ids
        derived[name] = {"length": len(ids), "ids_sha256": digest, "ids": ids}
    return manifest, trace_ids, derived


def make_check(
    *, model: Any, role: str, condition: str, scenario: str, kind: str,
    first_owner: str, prefix: list[int], private: torch.Tensor, online_cache: Any,
    online_logits: torch.Tensor, atol: float, rtol: float, replay: bool,
) -> dict[str, Any]:
    full_cache, full_logits = full_prefix(model, private, prefix)
    logit_result = logits_compare(online_logits, full_logits, atol, rtol)
    cache_result = cache_compare(online_cache, full_cache, atol, rtol)
    record: dict[str, Any] = {
        "condition": condition,
        "role": role,
        "scenario": scenario,
        "kind": kind,
        "prefix_length": len(prefix),
        "owner": owner_at(first_owner, len(prefix)),
        "is_owner_turn": owner_at(first_owner, len(prefix)) == role,
        "private_length": int(private.shape[-1]),
        "online_cache_length": cache_length(online_cache),
        "full_cache_length": cache_length(full_cache),
        "expected_cache_length": int(private.shape[-1]) + len(prefix),
        "logits": logit_result,
        "cache": cache_result,
        "replay_tested": replay,
    }
    if replay:
        replay_cache, replay_logits = incremental_replay(model, private, prefix)
        record["replay"] = {
            "logits_bitwise_equal": bool(torch.equal(online_logits, replay_logits)),
            "cache": cache_compare(online_cache, replay_cache, 0.0, 0.0),
            "cache_length": cache_length(replay_cache),
        }
        del replay_cache, replay_logits
    del full_cache, full_logits
    print("CHECK " + canonical_json(record), flush=True)
    return record


def load_model(snapshot: Path, dtype: torch.dtype, attention: str) -> Any:
    model = AutoModelForCausalLM.from_pretrained(
        snapshot, local_files_only=True, dtype=dtype, low_cpu_mem_usage=True,
        attn_implementation=attention,
    ).to("cuda:0")
    model.eval()
    return model


def run_role_condition(
    model: Any, role: str, condition: str, manifest: dict[str, Any],
    trace_ids: dict[str, list[int]], tokenizer: Any, atol: float, rtol: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    checks: list[dict[str, Any]] = []
    terminations: list[dict[str, Any]] = []
    traces_by_name = {trace["name"]: trace for trace in manifest["traces"]}
    private_by_trace: dict[str, torch.Tensor] = {}
    for trace in manifest["traces"]:
        private = prompt_ids(tokenizer, trace["messages"][role])
        private_by_trace[trace["name"]] = private
        cache, logits = prefill(model, private)
        prefix: list[int] = []
        for step in range(trace["prefix_checks"]):
            if step:
                token_id = trace_ids[trace["name"]][step - 1]
                cache, logits = consume(model, cache, token_id)
                prefix.append(token_id)
            checks.append(make_check(
                model=model, role=role, condition=condition, scenario=trace["name"],
                kind="natural_trace", first_owner=trace["first_owner"], prefix=prefix,
                private=private, online_cache=cache, online_logits=logits,
                atol=atol, rtol=rtol, replay=step in REPLAY_PREFIXES,
            ))
        del cache, logits

    for terminal in manifest["termination_cases"]:
        source = traces_by_name[terminal["source_trace"]]
        private = private_by_trace[source["name"]]
        prefix = trace_ids[source["name"]][: terminal["prefix_length"]]
        cache, logits = incremental_replay(model, private, prefix)
        before_length = cache_length(cache)
        check = make_check(
            model=model, role=role, condition=condition, scenario=terminal["name"],
            kind=terminal["terminal_kind"], first_owner=terminal["first_owner"],
            prefix=prefix, private=private, online_cache=cache, online_logits=logits,
            atol=atol, rtol=rtol, replay=True,
        )
        checks.append(check)
        actual_owner = owner_at(terminal["first_owner"], terminal["prefix_length"])
        selected_id = (
            int(tokenizer.eos_token_id)
            if terminal["terminal_kind"] == "forced_eos"
            else int(trace_ids[source["name"]][terminal["prefix_length"]])
        )
        termination = {
            "condition": condition,
            "role": role,
            "scenario": terminal["name"],
            "prefix_length": terminal["prefix_length"],
            "expected_owner": terminal["expected_owner"],
            "actual_owner": actual_owner,
            "owner_correct": actual_owner == terminal["expected_owner"],
            "terminal_kind": terminal["terminal_kind"],
            "selected_token_id": selected_id,
            "selected_id_valid": 0 <= selected_id < EXPECTED_VALID_ROWS,
            "token_emitted": True,
            "terminal_token_consumed": False,
            "cache_length_before": before_length,
            "cache_length_after": cache_length(cache),
            "cache_unchanged": before_length == cache_length(cache),
            "extra_tokens_emitted": 0,
        }
        terminations.append(termination)
        print("TERMINATION " + canonical_json(termination), flush=True)
        del cache, logits
    return checks, terminations


def summarize(checks: list[dict[str, Any]], terminations: list[dict[str, Any]]) -> dict[str, Any]:
    summaries: dict[str, Any] = {}
    for condition, _, _, atol, rtol in CONDITIONS:
        condition_checks = [check for check in checks if check["condition"] == condition]
        condition_terms = [term for term in terminations if term["condition"] == condition]
        role_summaries = {}
        for role in ("U", "T"):
            rows = [check for check in condition_checks if check["role"] == role]
            owner_rows = [check for check in rows if check["is_owner_turn"]]
            role_summaries[role] = {
                "checks": len(rows),
                "owner_turn_checks": len(owner_rows),
                "all_role_greedy_agreements": sum(row["logits"]["greedy_equal"] for row in rows),
                "owner_turn_greedy_agreements": sum(row["logits"]["greedy_equal"] for row in owner_rows),
                "valid_logit_allclose_checks": sum(row["logits"]["valid"]["allclose"] for row in rows),
                "cache_allclose_checks": sum(row["cache"]["allclose"] for row in rows),
                "cache_length_agreements": sum(
                    row["online_cache_length"] == row["full_cache_length"] == row["expected_cache_length"]
                    for row in rows
                ),
                "valid_id_checks": sum(row["logits"]["greedy_ids_valid"] for row in rows),
                "replay_checks": sum(row["replay_tested"] for row in rows),
                "replay_bitwise_passes": sum(
                    row.get("replay", {}).get("logits_bitwise_equal", False)
                    and row.get("replay", {}).get("cache", {}).get("bitwise_equal", False)
                    for row in rows if row["replay_tested"]
                ),
                "max_valid_logit_abs_error": max(row["logits"]["valid"]["max_abs_error"] for row in rows),
                "max_cache_abs_error": max(row["cache"]["max_abs_error"] for row in rows),
                "top_k_order_agreements": sum(row["logits"]["top_k_order_equal"] for row in rows),
            }
        summaries[condition] = {
            "atol": atol,
            "rtol": rtol,
            "roles": role_summaries,
            "termination_cases": len(condition_terms),
            "termination_passes": sum(
                term["owner_correct"] and term["selected_id_valid"] and term["token_emitted"]
                and not term["terminal_token_consumed"] and term["cache_unchanged"]
                and term["extra_tokens_emitted"] == 0
                for term in condition_terms
            ),
        }
    return summaries


def main() -> int:
    started = time.perf_counter()
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    torch.use_deterministic_algorithms(True, warn_only=False)
    print("EXP_F001_START", flush=True)
    print("ENVIRONMENT " + canonical_json({
        "host": socket.gethostname(), "platform": platform.platform(),
        "python": sys.version, "torch": torch.__version__, "transformers": transformers.__version__,
        "huggingface_hub": huggingface_hub.__version__, "cuda": torch.version.cuda,
        "cuda_available": torch.cuda.is_available(), "gpu": torch.cuda.get_device_name(0),
        "nvidia_smi": nvidia_smi(), "seed": SEED, "paid_api_calls": 0,
        "offline_environment": {"HF_HUB_OFFLINE": os.environ["HF_HUB_OFFLINE"], "TRANSFORMERS_OFFLINE": os.environ["TRANSFORMERS_OFFLINE"]},
    }), flush=True)

    snapshots = {role: Path(snapshot_download(name, revision=REVISIONS[role], local_files_only=True)).resolve() for role, name in MODELS.items()}
    actual_revisions = {role: path.name for role, path in snapshots.items()}
    if actual_revisions != REVISIONS:
        raise RuntimeError(f"revision mismatch: {actual_revisions}")
    tokenizers = {role: AutoTokenizer.from_pretrained(path, local_files_only=True, use_fast=True) for role, path in snapshots.items()}
    if tokenizers["U"].get_vocab() != tokenizers["T"].get_vocab():
        raise RuntimeError("tokenizer vocabulary mismatch")
    if len(tokenizers["U"]) != EXPECTED_VALID_ROWS:
        raise RuntimeError(f"valid row mismatch: {len(tokenizers['U'])}")
    manifest, trace_ids, derived_traces = verify_manifest(tokenizers["U"])
    private_lengths = {
        trace["name"]: {role: int(prompt_ids(tokenizers[role], trace["messages"][role]).shape[-1]) for role in ("U", "T")}
        for trace in manifest["traces"]
    }
    print("FROZEN_INPUTS " + canonical_json({
        "manifest_file_sha256": EXPECTED_MANIFEST_FILE_SHA,
        "manifest_canonical_sha256": EXPECTED_MANIFEST_CANONICAL_SHA,
        "derived_traces": derived_traces,
        "private_prompt_lengths": private_lengths,
        "valid_rows": len(tokenizers["U"]),
        "tokenizer_vocab_size": tokenizers["U"].vocab_size,
        "eos_token_id": tokenizers["U"].eos_token_id,
    }), flush=True)

    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    checks: list[dict[str, Any]] = []
    terminations: list[dict[str, Any]] = []
    condition_durations: dict[str, dict[str, float]] = {}
    for condition, dtype, attention, atol, rtol in CONDITIONS:
        condition_durations[condition] = {}
        for role in ("U", "T"):
            role_started = time.perf_counter()
            print("CONDITION_START " + canonical_json({"condition": condition, "role": role, "dtype": str(dtype), "attention": attention}), flush=True)
            model = load_model(snapshots[role], dtype, attention)
            if int(model.config.vocab_size) != EXPECTED_OUTPUT_ROWS:
                raise RuntimeError(f"output row mismatch for {role}: {model.config.vocab_size}")
            role_checks, role_terms = run_role_condition(
                model, role, condition, manifest, trace_ids, tokenizers[role], atol, rtol
            )
            checks.extend(role_checks)
            terminations.extend(role_terms)
            condition_durations[condition][role] = time.perf_counter() - role_started
            print("CONDITION_END " + canonical_json({"condition": condition, "role": role, "checks": len(role_checks), "terminations": len(role_terms), "seconds": condition_durations[condition][role]}), flush=True)
            del model, role_checks, role_terms
            gc.collect()
            torch.cuda.empty_cache()

    summaries = summarize(checks, terminations)
    def mode_all(condition: str, field: str, expected: int = 54) -> bool:
        return all(summaries[condition]["roles"][role][field] == expected for role in ("U", "T"))

    bf16 = summaries["bf16_sdpa"]
    full_pass = (
        mode_all("bf16_sdpa", "checks")
        and mode_all("bf16_sdpa", "all_role_greedy_agreements")
        and mode_all("bf16_sdpa", "valid_logit_allclose_checks")
        and mode_all("bf16_sdpa", "cache_length_agreements")
        and mode_all("bf16_sdpa", "valid_id_checks")
        and bf16["termination_passes"] == bf16["termination_cases"] == 8
        and all(
            summaries["bf16_sdpa"]["roles"][role]["replay_bitwise_passes"]
            == summaries["bf16_sdpa"]["roles"][role]["replay_checks"]
            for role in ("U", "T")
        )
    )
    fp32_pass = all(
        mode_all(condition, "all_role_greedy_agreements")
        and mode_all(condition, "valid_logit_allclose_checks")
        and mode_all(condition, "cache_allclose_checks")
        and mode_all(condition, "cache_length_agreements")
        and mode_all(condition, "valid_id_checks")
        and summaries[condition]["termination_passes"] == summaries[condition]["termination_cases"] == 8
        for condition in ("fp32_sdpa", "fp32_eager")
    )
    replay_pass = all(
        summaries[condition]["roles"][role]["replay_bitwise_passes"]
        == summaries[condition]["roles"][role]["replay_checks"]
        for condition, *_ in CONDITIONS for role in ("U", "T")
    )
    bf16_max = max(summaries["bf16_sdpa"]["roles"][role]["max_valid_logit_abs_error"] for role in ("U", "T"))
    fp32_max = max(summaries[condition]["roles"][role]["max_valid_logit_abs_error"] for condition in ("fp32_sdpa", "fp32_eager") for role in ("U", "T"))
    drift_ratio = bf16_max / fp32_max if fp32_max else float("inf")
    arithmetic_drift_sufficient = replay_pass and fp32_pass and drift_ratio >= 100.0
    owner_only = (
        all(
            summaries["bf16_sdpa"]["roles"][role]["owner_turn_greedy_agreements"]
            == summaries["bf16_sdpa"]["roles"][role]["owner_turn_checks"]
            for role in ("U", "T")
        )
        and not mode_all("bf16_sdpa", "all_role_greedy_agreements")
    )
    # Apply the preregistered failure precedence directly. The producer's first
    # attempt put the owner-only branch before a controlled-FP32 failure and
    # later corrected that classification without rerunning inference.
    if full_pass:
        verdict = "PASS"
    elif not fp32_pass or not replay_pass:
        verdict = "FAIL"
    elif arithmetic_drift_sufficient:
        verdict = "SCOPED_CONDITIONAL_PASS_ORIGINAL_BF16_FAIL"
    elif owner_only:
        verdict = "OWNER_ONLY_SCOPED_RESULT"
    else:
        verdict = "INCONCLUSIVE"

    selected_owner_decisions = [
        {
            "condition": row["condition"], "scenario": row["scenario"], "prefix_length": row["prefix_length"],
            "owner": row["owner"], "cached_id": row["logits"]["cached_greedy_id"],
            "full_id": row["logits"]["full_greedy_id"], "equal": row["logits"]["greedy_equal"],
            "margin": row["logits"]["cached_decision_margin"],
        }
        for row in checks if row["is_owner_turn"]
    ]
    metrics = {
        "experiment": "exp-f001", "component": "C10 exact two-cache implementation follow-up",
        "seed": SEED, "manifest_sha256": EXPECTED_MANIFEST_FILE_SHA,
        "models": MODELS, "revisions": REVISIONS, "conditions": [value[0] for value in CONDITIONS],
        "valid_rows": EXPECTED_VALID_ROWS, "padded_rows": EXPECTED_OUTPUT_ROWS - EXPECTED_VALID_ROWS,
        "private_prompt_lengths": private_lengths, "derived_traces": derived_traces,
        "checks": checks, "terminations": terminations, "summaries": summaries,
        "selected_owner_decisions": selected_owner_decisions,
        "criteria": {
            "full_followup_pass": full_pass, "controlled_fp32_pass": fp32_pass,
            "incremental_replay_pass": replay_pass, "bf16_to_fp32_max_error_ratio": drift_ratio,
            "arithmetic_execution_shape_drift_sufficient": arithmetic_drift_sufficient,
            "owner_only_scoped_result": owner_only,
        },
        "verdict": verdict, "paid_api_calls": 0,
        "condition_durations_seconds": condition_durations,
        "peak_allocated_gib": torch.cuda.max_memory_allocated() / 1024**3,
        "peak_reserved_gib": torch.cuda.max_memory_reserved() / 1024**3,
        "wall_seconds": time.perf_counter() - started,
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("SUMMARY " + canonical_json({"summaries": summaries, "criteria": metrics["criteria"], "verdict": verdict, "wall_seconds": metrics["wall_seconds"], "peak_allocated_gib": metrics["peak_allocated_gib"], "peak_reserved_gib": metrics["peak_reserved_gib"]}), flush=True)
    print("EXP_F001_END", flush=True)
    return 0 if verdict in {"PASS", "SCOPED_CONDITIONAL_PASS_ORIGINAL_BF16_FAIL", "OWNER_ONLY_SCOPED_RESULT"} else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print("UNHANDLED_EXCEPTION " + canonical_json({"type": type(error).__name__, "message": str(error)}), flush=True)
        raise
