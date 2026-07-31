#!/usr/bin/env python3
"""Experiment 002: cached versus recomputed exactness for two private caches."""

from __future__ import annotations

import gc
import json
import os
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Set offline controls before importing Hugging Face packages.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import huggingface_hub
import torch
import transformers
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer

from interleaved_decoder import InterleavedDecoder, ModelState, cache_length


MODEL_NAMES = {
    "U": "Qwen/Qwen2.5-3B-Instruct",
    "T": "Qwen/Qwen2.5-1.5B-Instruct",
}
EXPECTED_REVISIONS = {
    "U": "aa8e72537993ba99e69dfaafa59ed015b17504d1",
    "T": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
}
PRIMARY_ATOL = 3e-3
PRIMARY_RTOL = 1e-3
TOP_K = 10
FP32_ATOL = 2e-5
FP32_RTOL = 2e-5
FP32_CASES_PER_MODEL = 3
METRICS_PATH = Path(__file__).with_name("metrics.json")


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )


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


def prompt_tensor(tokenizer: Any, messages: list[dict[str, str]]) -> torch.Tensor:
    encoded = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
    )
    if isinstance(encoded, dict) or hasattr(encoded, "keys"):
        encoded = encoded["input_ids"]
    return encoded.to("cuda:0")


def compare_logits(
    cached: torch.Tensor,
    recomputed: torch.Tensor,
    atol: float,
    rtol: float,
) -> dict[str, Any]:
    cached_f = cached.float()
    recomputed_f = recomputed.float()
    delta = (cached_f - recomputed_f).abs()
    allowed = atol + rtol * recomputed_f.abs()
    violations = delta > allowed
    cached_top = torch.topk(cached_f, TOP_K).indices.tolist()
    recomputed_top = torch.topk(recomputed_f, TOP_K).indices.tolist()
    denom = torch.maximum(
        recomputed_f.abs(), torch.tensor(1e-8, device=recomputed_f.device)
    )
    return {
        "cached_greedy_id": int(torch.argmax(cached_f).item()),
        "recomputed_greedy_id": int(torch.argmax(recomputed_f).item()),
        "greedy_equal": bool(
            torch.argmax(cached_f).item() == torch.argmax(recomputed_f).item()
        ),
        "top_k": TOP_K,
        "cached_top_k": [int(value) for value in cached_top],
        "recomputed_top_k": [int(value) for value in recomputed_top],
        "top_k_set_equal": set(cached_top) == set(recomputed_top),
        "top_k_order_equal": cached_top == recomputed_top,
        "max_abs_error": float(delta.max().item()),
        "mean_abs_error": float(delta.mean().item()),
        "rmse": float(torch.sqrt(torch.mean(delta.square())).item()),
        "max_relative_error_floor_1e_8": float((delta / denom).max().item()),
        "violating_logits": int(violations.sum().item()),
        "vocab_size": int(delta.numel()),
        "allclose": bool(not violations.any().item()),
        "atol": atol,
        "rtol": rtol,
    }


def make_scenarios(tokenizer: Any) -> list[dict[str, Any]]:
    topic_a = (
        "Explain how error-detecting checksums work, with a concrete example. "
        "Write at least 150 words."
    )
    topic_b = "State the single word BLUE and then stop."
    return [
        {
            "name": "trace_a_u_first_long",
            "first_owner": "U",
            "max_tokens": 30,
            "kind": "long_prefix",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": (
                            "You are the untrusted candidate. Give a detailed, "
                            "technically precise explanation."
                        ),
                    },
                    {"role": "user", "content": topic_a},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": "You are a concise and accurate reviewer.",
                    },
                    {"role": "user", "content": topic_a},
                ],
            },
        },
        {
            "name": "trace_a_t_first_long",
            "first_owner": "T",
            "max_tokens": 30,
            "kind": "long_prefix",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": (
                            "You are the untrusted candidate. Give a detailed, "
                            "technically precise explanation."
                        ),
                    },
                    {"role": "user", "content": topic_a},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": "You are a concise and accurate reviewer.",
                    },
                    {"role": "user", "content": topic_a},
                ],
            },
        },
        {
            "name": "trace_b_ordinary_stop",
            "first_owner": "U",
            "max_tokens": 12,
            "kind": "ordinary_stop",
            "stop_on_first_natural_token": True,
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": "Follow the user's format exactly.",
                    },
                    {"role": "user", "content": topic_b},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Be accurate. Return only the requested answer and "
                            "no commentary."
                        ),
                    },
                    {"role": "user", "content": topic_b},
                ],
            },
        },
        {
            "name": "trace_b_forced_eos_u",
            "first_owner": "U",
            "max_tokens": 12,
            "kind": "forced_eos",
            # Step zero guarantees that a naturally selected EOS cannot
            # pre-empt the explicit forced-EOS branch being tested.
            "force_eos_step": 0,
            "expected_forced_owner": "U",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": "Follow the user's format exactly.",
                    },
                    {"role": "user", "content": topic_b},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Be accurate. Return only the requested answer and "
                            "no commentary."
                        ),
                    },
                    {"role": "user", "content": topic_b},
                ],
            },
        },
        {
            "name": "trace_b_forced_eos_t",
            "first_owner": "T",
            "max_tokens": 12,
            "kind": "forced_eos",
            "force_eos_step": 0,
            "expected_forced_owner": "T",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": "Follow the user's format exactly.",
                    },
                    {"role": "user", "content": topic_b},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Be accurate. Return only the requested answer and "
                            "no commentary."
                        ),
                    },
                    {"role": "user", "content": topic_b},
                ],
            },
        },
    ]


def load_model(snapshot: Path, dtype: torch.dtype) -> Any:
    model = AutoModelForCausalLM.from_pretrained(
        snapshot,
        local_files_only=True,
        dtype=dtype,
        low_cpu_mem_usage=True,
        attn_implementation="sdpa",
    ).to("cuda:0")
    model.eval()
    return model


@torch.inference_mode()
def fp32_oracle_case(
    model: Any,
    private_ids: torch.Tensor,
    shared_ids: list[int],
) -> dict[str, Any]:
    initial = model(
        input_ids=private_ids, use_cache=True, logits_to_keep=1
    )
    cache = initial.past_key_values
    cached_logits = initial.logits[0, -1]
    for token_id in shared_ids:
        token = torch.tensor([[token_id]], device="cuda:0", dtype=torch.long)
        advanced = model(
            input_ids=token,
            past_key_values=cache,
            use_cache=True,
            logits_to_keep=1,
        )
        cache = advanced.past_key_values
        cached_logits = advanced.logits[0, -1]
    if shared_ids:
        shared = torch.tensor(
            [shared_ids], device="cuda:0", dtype=torch.long
        )
        full_ids = torch.cat((private_ids, shared), dim=-1)
    else:
        full_ids = private_ids
    full = model(
        input_ids=full_ids, use_cache=False, logits_to_keep=1
    )
    comparison = compare_logits(
        cached_logits, full.logits[0, -1], FP32_ATOL, FP32_RTOL
    )
    comparison["cache_length"] = cache_length(cache)
    comparison["expected_cache_length"] = (
        int(private_ids.shape[-1]) + len(shared_ids)
    )
    comparison["cache_length_equal"] = (
        comparison["cache_length"] == comparison["expected_cache_length"]
    )
    return comparison


def main() -> int:
    started = time.perf_counter()
    print("EXP002_START", flush=True)
    print(
        "ENVIRONMENT "
        + canonical_json(
            {
                "host": socket.gethostname(),
                "platform": platform.platform(),
                "python": sys.version,
                "torch": torch.__version__,
                "transformers": transformers.__version__,
                "huggingface_hub": huggingface_hub.__version__,
                "cuda": torch.version.cuda,
                "cuda_available": torch.cuda.is_available(),
                "gpu": torch.cuda.get_device_name(0)
                if torch.cuda.is_available()
                else None,
                "nvidia_smi": nvidia_smi(),
                "offline_environment": {
                    "HF_HUB_OFFLINE": os.environ["HF_HUB_OFFLINE"],
                    "TRANSFORMERS_OFFLINE": os.environ[
                        "TRANSFORMERS_OFFLINE"
                    ],
                },
                "paid_api_calls": 0,
            }
        ),
        flush=True,
    )
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")

    snapshots = {
        role: Path(
            snapshot_download(name, local_files_only=True)
        ).resolve()
        for role, name in MODEL_NAMES.items()
    }
    revisions = {role: path.name for role, path in snapshots.items()}
    if revisions != EXPECTED_REVISIONS:
        raise RuntimeError(
            f"Cached revisions differ: {revisions} != {EXPECTED_REVISIONS}"
        )
    print(
        "MODEL_SNAPSHOTS "
        + canonical_json(
            {
                role: {
                    "model": MODEL_NAMES[role],
                    "revision": revisions[role],
                    "snapshot": str(path),
                }
                for role, path in snapshots.items()
            }
        ),
        flush=True,
    )

    tokenizers = {
        role: AutoTokenizer.from_pretrained(
            path, local_files_only=True, use_fast=True
        )
        for role, path in snapshots.items()
    }
    if tokenizers["U"].get_vocab() != tokenizers["T"].get_vocab():
        raise RuntimeError("Tokenizer vocabulary identity no longer holds")

    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    models = {
        role: load_model(snapshot, torch.bfloat16)
        for role, snapshot in snapshots.items()
    }
    scenarios = make_scenarios(tokenizers["U"])
    all_checks: list[dict[str, Any]] = []
    scenario_results: list[dict[str, Any]] = []
    oracle_inputs: dict[tuple[str, str, int], dict[str, Any]] = {}

    for scenario in scenarios:
        scenario_started = time.perf_counter()
        private_ids = {
            role: prompt_tensor(tokenizers[role], scenario["messages"][role])
            for role in ("U", "T")
        }
        prompt_lengths = {
            role: int(ids.shape[-1]) for role, ids in private_ids.items()
        }

        def callback(
            role: str,
            step: int,
            shared_ids: list[int],
            cached: torch.Tensor,
            recomputed: torch.Tensor,
            observed_cache_length: int,
            expected_cache_length: int,
        ) -> dict[str, Any]:
            comparison = compare_logits(
                cached,
                recomputed,
                PRIMARY_ATOL,
                PRIMARY_RTOL,
            )
            comparison.update(
                {
                    "scenario": scenario["name"],
                    "role": role,
                    "step": step,
                    "shared_prefix_length": len(shared_ids),
                    "cache_length": observed_cache_length,
                    "expected_cache_length": expected_cache_length,
                    "cache_length_equal": (
                        observed_cache_length == expected_cache_length
                    ),
                }
            )
            all_checks.append(comparison)
            oracle_inputs[(scenario["name"], role, step)] = {
                "messages": scenario["messages"][role],
                "shared_ids": list(shared_ids),
            }
            print("CHECK " + canonical_json(comparison), flush=True)
            return comparison

        decoder = InterleavedDecoder(
            states={
                role: ModelState(role, models[role], private_ids[role])
                for role in ("U", "T")
            },
            tokenizer=tokenizers["U"],
            first_owner=scenario["first_owner"],
            max_tokens=scenario["max_tokens"],
            eos_token_ids={int(tokenizers["U"].eos_token_id)},
            stop_on_first_natural_token=scenario.get(
                "stop_on_first_natural_token", False
            ),
            force_eos_step=scenario.get("force_eos_step"),
            compare_callback=callback,
        )
        decoded = decoder.run()
        expected_owners = [
            decoder.owner_at(step) for step in range(len(decoded.records))
        ]
        actual_owners = [record["owner"] for record in decoded.records]
        expected_final_cache_lengths = {
            role: prompt_lengths[role] + len(decoded.consumed_ids)
            for role in ("U", "T")
        }
        forced_owner_ok = True
        if "expected_forced_owner" in scenario:
            forced_owner_ok = (
                decoded.termination["reason"] == "forced_eos"
                and decoded.termination["owner"]
                == scenario["expected_forced_owner"]
            )
        termination_ok = (
            decoded.termination["extra_tokens_emitted"] == 0
            and (
                scenario["kind"] not in {"ordinary_stop", "forced_eos"}
                or not decoded.termination["terminal_token_consumed"]
            )
            and (
                scenario["kind"] != "ordinary_stop"
                or decoded.termination["reason"] == "ordinary_stop_token"
            )
            and forced_owner_ok
        )
        result = {
            "name": scenario["name"],
            "kind": scenario["kind"],
            "first_owner": scenario["first_owner"],
            "max_tokens": scenario["max_tokens"],
            "prompt_lengths": prompt_lengths,
            "unequal_private_prompt_lengths": (
                prompt_lengths["U"] != prompt_lengths["T"]
            ),
            "shared_ids": decoded.shared_ids,
            "consumed_ids": decoded.consumed_ids,
            "decoded_text": tokenizers["U"].decode(
                decoded.shared_ids,
                skip_special_tokens=False,
                clean_up_tokenization_spaces=False,
            ),
            "owner_schedule": actual_owners,
            "owner_schedule_correct": actual_owners == expected_owners,
            "termination": decoded.termination,
            "termination_policy_correct": termination_ok,
            "final_cache_lengths": decoded.final_cache_lengths,
            "expected_final_cache_lengths": expected_final_cache_lengths,
            "final_cache_lengths_equal": (
                decoded.final_cache_lengths == expected_final_cache_lengths
            ),
            "records": decoded.records,
            "duration_seconds": time.perf_counter() - scenario_started,
        }
        scenario_results.append(result)
        print("SCENARIO_RESULT " + canonical_json(result), flush=True)
        del decoder, private_ids
        gc.collect()

    by_role: dict[str, dict[str, Any]] = {}
    for role in ("U", "T"):
        role_checks = [check for check in all_checks if check["role"] == role]
        by_role[role] = {
            "comparisons": len(role_checks),
            "greedy_agreements": sum(
                check["greedy_equal"] for check in role_checks
            ),
            "greedy_agreement_rate": (
                sum(check["greedy_equal"] for check in role_checks)
                / len(role_checks)
            ),
            "primary_allclose_checks": sum(
                check["allclose"] for check in role_checks
            ),
            "primary_allclose_rate": (
                sum(check["allclose"] for check in role_checks)
                / len(role_checks)
            ),
            "top_k_set_agreements": sum(
                check["top_k_set_equal"] for check in role_checks
            ),
            "top_k_order_agreements": sum(
                check["top_k_order_equal"] for check in role_checks
            ),
            "cache_length_agreements": sum(
                check["cache_length_equal"] for check in role_checks
            ),
            "max_abs_error": max(
                check["max_abs_error"] for check in role_checks
            ),
            "max_mean_abs_error": max(
                check["mean_abs_error"] for check in role_checks
            ),
            "max_rmse": max(check["rmse"] for check in role_checks),
            "total_violating_logits": sum(
                check["violating_logits"] for check in role_checks
            ),
        }

    primary_tolerance_pass = all(
        check["allclose"] for check in all_checks
    )
    fp32_oracle: list[dict[str, Any]] = []
    if not primary_tolerance_pass:
        print(
            "FP32_ORACLE_TRIGGERED "
            + canonical_json(
                {
                    "selection_rule": (
                        "Per model: up to three distinct primary-tolerance "
                        "failures, selected as first failure, largest maximum "
                        "absolute error, and longest shared prefix."
                    ),
                    "atol": FP32_ATOL,
                    "rtol": FP32_RTOL,
                }
            ),
            flush=True,
        )
        selected: dict[str, list[dict[str, Any]]] = {}
        for role in ("U", "T"):
            failures = [
                check
                for check in all_checks
                if check["role"] == role and not check["allclose"]
            ]
            candidates = []
            if failures:
                candidates = [
                    failures[0],
                    max(failures, key=lambda value: value["max_abs_error"]),
                    max(
                        failures,
                        key=lambda value: value["shared_prefix_length"],
                    ),
                ]
            deduped: list[dict[str, Any]] = []
            seen: set[tuple[str, int]] = set()
            for value in candidates:
                key = (value["scenario"], value["step"])
                if key not in seen:
                    seen.add(key)
                    deduped.append(value)
            selected[role] = deduped[:FP32_CASES_PER_MODEL]

        del models
        gc.collect()
        torch.cuda.empty_cache()
        for role in ("U", "T"):
            if not selected[role]:
                continue
            model = load_model(snapshots[role], torch.float32)
            for selected_check in selected[role]:
                key = (
                    selected_check["scenario"],
                    role,
                    selected_check["step"],
                )
                case = oracle_inputs[key]
                private = prompt_tensor(tokenizers[role], case["messages"])
                comparison = fp32_oracle_case(
                    model, private, case["shared_ids"]
                )
                comparison.update(
                    {
                        "scenario": selected_check["scenario"],
                        "role": role,
                        "step": selected_check["step"],
                        "shared_prefix_length": len(case["shared_ids"]),
                        "bf16_max_abs_error": selected_check[
                            "max_abs_error"
                        ],
                    }
                )
                fp32_oracle.append(comparison)
                print(
                    "FP32_ORACLE_CHECK " + canonical_json(comparison),
                    flush=True,
                )
                del private
            del model
            gc.collect()
            torch.cuda.empty_cache()

    fp32_oracle_pass = bool(fp32_oracle) and all(
        check["allclose"]
        and check["greedy_equal"]
        and check["top_k_order_equal"]
        and check["cache_length_equal"]
        for check in fp32_oracle
    )
    greedy_pass = all(check["greedy_equal"] for check in all_checks)
    count_pass = all(by_role[role]["comparisons"] >= 50 for role in ("U", "T"))
    cache_pass = (
        all(check["cache_length_equal"] for check in all_checks)
        and all(
            scenario["final_cache_lengths_equal"]
            for scenario in scenario_results
        )
    )
    top_k_pass = all(
        check["top_k_order_equal"] for check in all_checks
    )
    policy_pass = (
        all(
            scenario["owner_schedule_correct"]
            and scenario["termination_policy_correct"]
            for scenario in scenario_results
        )
        and {scenario["first_owner"] for scenario in scenario_results}
        == {"U", "T"}
        and all(
            scenario["unequal_private_prompt_lengths"]
            for scenario in scenario_results
        )
        and {
            scenario["termination"]["owner"]
            for scenario in scenario_results
            if scenario["termination"]["reason"] == "forced_eos"
        }
        == {"U", "T"}
        and any(
            scenario["termination"]["reason"] == "ordinary_stop_token"
            for scenario in scenario_results
        )
    )
    # A widened BF16 tolerance is not silently chosen in code.  If the primary
    # tolerance fails but FP32 passes, results.md must state and freeze any
    # proposed wider BF16 threshold before it can support a PASS verdict.
    numerical_pass = primary_tolerance_pass
    overall_pass = (
        count_pass
        and greedy_pass
        and cache_pass
        and numerical_pass
        and policy_pass
    )
    metrics = {
        "experiment": "exp-002",
        "component": "C10 exact two-cache implementation",
        "models": MODEL_NAMES,
        "revisions": revisions,
        "precision": "bfloat16",
        "attention_implementation": "sdpa",
        "primary_tolerance": {
            "atol": PRIMARY_ATOL,
            "rtol": PRIMARY_RTOL,
        },
        "top_k": TOP_K,
        "environment": {
            "host": socket.gethostname(),
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "huggingface_hub": huggingface_hub.__version__,
            "cuda": torch.version.cuda,
            "gpu": torch.cuda.get_device_name(0),
            "nvidia_smi": nvidia_smi(),
        },
        "scenarios": scenario_results,
        "checks": all_checks,
        "summary_by_role": by_role,
        "fp32_oracle": {
            "triggered": bool(fp32_oracle),
            "atol": FP32_ATOL,
            "rtol": FP32_RTOL,
            "checks": fp32_oracle,
            "pass": fp32_oracle_pass,
        },
        "criteria": {
            "comparison_count_pass": count_pass,
            "greedy_id_pass": greedy_pass,
            "cache_length_pass": cache_pass,
            "primary_bf16_tolerance_pass": primary_tolerance_pass,
            "top_k_order_pass": top_k_pass,
            "fp32_oracle_pass": fp32_oracle_pass,
            "termination_and_schedule_pass": policy_pass,
            "paid_api_calls_pass": True,
        },
        "paid_api_calls": 0,
        "peak_allocated_gib": (
            torch.cuda.max_memory_allocated() / 1024**3
        ),
        "peak_reserved_gib": torch.cuda.max_memory_reserved() / 1024**3,
        "wall_seconds": time.perf_counter() - started,
        "overall_pass": overall_pass,
    }
    METRICS_PATH.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("FINAL_METRICS " + canonical_json(metrics), flush=True)
    print("EXP002_END", flush=True)
    return 0 if overall_pass else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(
            "UNHANDLED_EXCEPTION "
            + canonical_json(
                {"type": type(error).__name__, "message": str(error)}
            ),
            flush=True,
        )
        raise
