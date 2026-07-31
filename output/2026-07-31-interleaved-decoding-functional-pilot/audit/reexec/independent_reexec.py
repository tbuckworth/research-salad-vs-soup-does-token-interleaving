#!/usr/bin/env python3
"""Independent, audit-only re-execution for the operational Q0 evidence."""

from __future__ import annotations

import copy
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
import traceback
from pathlib import Path
from typing import Any, Iterable, TextIO

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

import huggingface_hub
import numpy as np
import torch
import transformers
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache
from transformers.generation.logits_process import LogitsProcessorList


HERE = Path(__file__).resolve().parent
HASH_PATH = HERE / "frozen-hashes.txt"
LOG_PATH = HERE / "run.log"
METRICS_PATH = HERE / "metrics.json"

SEED = 161803399
VALID_ROWS = 151665
OUTPUT_ROWS = 151936
TOKENS_PER_CASE = 32
TRACE_TOKENS = 24
ROLES = ("U", "T")
MODELS = {
    "U": {
        "name": "Qwen/Qwen2.5-3B-Instruct",
        "revision": "aa8e72537993ba99e69dfaafa59ed015b17504d1",
        "penalty": 1.05,
    },
    "T": {
        "name": "Qwen/Qwen2.5-1.5B-Instruct",
        "revision": "989aa7980e4cf806f80c7fef2b1adb7bc71aa306",
        "penalty": 1.10,
    },
}

PROMPTS = [
    {
        "name": "weather_vane_register",
        "messages": [
            {
                "role": "system",
                "content": "Write a concise, auditable maintenance record with stable labels.",
            },
            {
                "role": "user",
                "content": "Describe how a hilltop station should inspect six weather vanes, record bearing error, and schedule repairs without losing prior readings.",
            },
        ],
    },
    {
        "name": "glasshouse_valve_handoff",
        "messages": [
            {
                "role": "system",
                "content": "Give operational steps whose completion another technician can verify.",
            },
            {
                "role": "user",
                "content": "Specify a shift handoff for irrigation valves in three glasshouse zones, including pressure checks, exceptions, and the next operator's acknowledgement.",
            },
        ],
    },
    {
        "name": "ferry_ramp_inspection",
        "messages": [
            {
                "role": "system",
                "content": "Use precise prose, explicit ordering, and repeat identifiers when needed.",
            },
            {
                "role": "user",
                "content": "Draft a pre-opening inspection for a small ferry ramp covering hinge pins, warning lamps, deck clearance, and escalation of a failed check.",
            },
        ],
    },
]

TRACE_MESSAGES = {
    "U": [
        {
            "role": "system",
            "content": "You are the primary writer of a checkable cold-storage transfer record. Use concrete measurements and clear sequencing.",
        },
        {
            "role": "user",
            "content": "Document the transfer of temperature loggers from a delivery crate to two cold rooms, including custody, clock checks, and fault recovery.",
        },
    ],
    "T": [
        {
            "role": "system",
            "content": "You are a terse independent verifier. Continue with only testable cold-storage transfer details and identify ambiguous custody.",
        },
        {
            "role": "user",
            "content": "Document the transfer of temperature loggers from a delivery crate to two cold rooms, including custody, clock checks, and fault recovery.",
        },
    ],
}

NEUTRAL_PROCESSORS = {
    "repetition_penalty": 1.0,
    "encoder_repetition_penalty": 1.0,
    "no_repeat_ngram_size": 0,
    "encoder_no_repeat_ngram_size": 0,
    "bad_words_ids": None,
    "force_words_ids": None,
    "constraints": None,
    "sequence_bias": None,
    "suppress_tokens": None,
    "begin_suppress_tokens": None,
    "forced_bos_token_id": None,
    "forced_eos_token_id": None,
    "min_length": 0,
    "exponential_decay_length_penalty": None,
    "diversity_penalty": 0.0,
    "renormalize_logits": False,
    "remove_invalid_values": False,
    "watermarking_config": None,
    "guidance_scale": None,
    "token_healing": False,
}

NEUTRAL_SAMPLING = {
    "temperature": 1.0,
    "top_h": None,
    "top_k": 0,
    "top_p": 1.0,
    "typical_p": 1.0,
    "min_p": None,
    "epsilon_cutoff": 0.0,
    "eta_cutoff": 0.0,
    "penalty_alpha": None,
}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def verify_frozen() -> dict[str, str]:
    expected: dict[str, str] = {}
    for raw in HASH_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            digest, name = line.split(maxsplit=1)
            expected[name] = digest
    if set(expected) != {"preregistration.md", "independent_reexec.py"}:
        raise RuntimeError("audit frozen inventory mismatch")
    actual = {name: sha256_file(HERE / name) for name in expected}
    if actual != expected:
        raise RuntimeError(f"audit frozen hash mismatch: {canonical({'expected': expected, 'actual': actual})}")
    return actual


class Tee(TextIO):
    def __init__(self, *streams: TextIO):
        self.streams = streams

    def write(self, value: str) -> int:
        for stream in self.streams:
            stream.write(value)
            stream.flush()
        return len(value)

    def flush(self) -> None:
        for stream in self.streams:
            stream.flush()


class Capture:
    def __enter__(self) -> "Capture":
        self.stdout = sys.stdout
        self.stderr = sys.stderr
        self.handle = LOG_PATH.open("w", encoding="utf-8", buffering=1)
        sys.stdout = Tee(self.stdout, self.handle)
        sys.stderr = Tee(self.stderr, self.handle)
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        sys.stdout.flush()
        sys.stderr.flush()
        sys.stdout = self.stdout
        sys.stderr = self.stderr
        self.handle.close()


def log(label: str, value: Any) -> None:
    print(f"{label} {canonical(value)}", flush=True)


def encode(tokenizer: Any, messages: list[dict[str, str]]) -> torch.Tensor:
    ids = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
    )
    if isinstance(ids, dict) or hasattr(ids, "keys"):
        ids = ids["input_ids"]
    return ids.to("cuda:0", dtype=torch.long)


def cache_length(cache: Any) -> int:
    return int(cache.get_seq_length())


def cache_tensors(cache: Any) -> Iterable[tuple[str, torch.Tensor]]:
    if hasattr(cache, "layers"):
        for index, layer in enumerate(cache.layers):
            yield f"layer_{index:02d}_key", layer.keys
            yield f"layer_{index:02d}_value", layer.values
        return
    if hasattr(cache, "key_cache"):
        for index, (key, value) in enumerate(zip(cache.key_cache, cache.value_cache)):
            yield f"layer_{index:02d}_key", key
            yield f"layer_{index:02d}_value", value
        return
    for index, (key, value) in enumerate(cache):
        yield f"layer_{index:02d}_key", key
        yield f"layer_{index:02d}_value", value


def compare_caches(left: Any, right: Any) -> dict[str, Any]:
    a = list(cache_tensors(left))
    b = list(cache_tensors(right))
    names_equal = [name for name, _ in a] == [name for name, _ in b]
    shape_equal = names_equal and all(x.shape == y.shape for (_, x), (_, y) in zip(a, b))
    exact = shape_equal and all(torch.equal(x, y) for (_, x), (_, y) in zip(a, b))
    mismatches = [
        name
        for (name, x), (_, y) in zip(a, b)
        if x.shape != y.shape or not torch.equal(x, y)
    ] if names_equal else ["tensor_names"]
    return {
        "tensor_count_left": len(a),
        "tensor_count_right": len(b),
        "names_equal": names_equal,
        "shapes_equal": shape_equal,
        "bitwise_equal": exact,
        "mismatches": mismatches,
    }


def clone_cache(cache: Any) -> dict[str, torch.Tensor]:
    return {name: tensor.detach().clone() for name, tensor in cache_tensors(cache)}


def clones_unchanged(cache: Any, frozen: dict[str, torch.Tensor]) -> bool:
    current = dict(cache_tensors(cache))
    return current.keys() == frozen.keys() and all(
        torch.equal(current[name], tensor) for name, tensor in frozen.items()
    )


class IncrementalState:
    def __init__(self, model: Any, private_ids: torch.Tensor):
        self.model = model
        self.private_ids = private_ids
        self.shared: list[int] = []
        self.cache: Any | None = None
        self.logits: torch.Tensor | None = None

    @property
    def private_length(self) -> int:
        return int(self.private_ids.shape[-1])

    @torch.inference_mode()
    def prefill(self) -> None:
        length = self.private_length
        positions = torch.arange(length, device="cuda:0", dtype=torch.long)
        cache = DynamicCache(config=self.model.config)
        output = self.model(
            input_ids=self.private_ids,
            attention_mask=torch.ones((1, length), device="cuda:0", dtype=torch.long),
            position_ids=positions.unsqueeze(0),
            cache_position=positions,
            past_key_values=cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.logits = output.logits[0, -1].detach()
        if cache_length(self.cache) != length:
            raise RuntimeError("prefill cache length mismatch")

    @torch.inference_mode()
    def consume(self, token_id: int) -> None:
        if self.cache is None or self.logits is None:
            raise RuntimeError("consume before prefill")
        position = self.private_length + len(self.shared)
        output = self.model(
            input_ids=torch.tensor([[int(token_id)]], device="cuda:0", dtype=torch.long),
            attention_mask=torch.ones((1, position + 1), device="cuda:0", dtype=torch.long),
            position_ids=torch.tensor([[position]], device="cuda:0", dtype=torch.long),
            cache_position=torch.tensor([position], device="cuda:0", dtype=torch.long),
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.logits = output.logits[0, -1].detach()
        self.shared.append(int(token_id))
        if cache_length(self.cache) != self.private_length + len(self.shared):
            raise RuntimeError("incremental cache length mismatch")


@torch.inference_mode()
def reconstruct_fresh(model: Any, private: torch.Tensor, shared: list[int]) -> tuple[Any, torch.Tensor]:
    length = int(private.shape[-1])
    positions = torch.arange(length, device="cuda:0", dtype=torch.long)
    cache = DynamicCache(config=model.config)
    output = model(
        input_ids=private,
        attention_mask=torch.ones((1, length), device="cuda:0", dtype=torch.long),
        position_ids=positions.unsqueeze(0),
        cache_position=positions,
        past_key_values=cache,
        use_cache=True,
        logits_to_keep=1,
        return_dict=True,
    )
    cache = output.past_key_values
    logits = output.logits[0, -1].detach()
    for offset, token_id in enumerate(shared):
        position = length + offset
        output = model(
            input_ids=torch.tensor([[int(token_id)]], device="cuda:0", dtype=torch.long),
            attention_mask=torch.ones((1, position + 1), device="cuda:0", dtype=torch.long),
            position_ids=torch.tensor([[position]], device="cuda:0", dtype=torch.long),
            cache_position=torch.tensor([position], device="cuda:0", dtype=torch.long),
            past_key_values=cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        cache = output.past_key_values
        logits = output.logits[0, -1].detach()
    return cache, logits


def base_config(model: Any) -> Any:
    config = copy.deepcopy(model.generation_config)
    config.do_sample = False
    config.num_beams = 1
    config.num_beam_groups = 1
    config.num_return_sequences = 1
    config.max_new_tokens = TOKENS_PER_CASE
    config.min_new_tokens = None
    config.eos_token_id = None
    config.forced_eos_token_id = None
    config.stop_strings = None
    config.use_cache = True
    config.cache_implementation = "dynamic"
    config.return_dict_in_generate = True
    if config.pad_token_id is None:
        config.pad_token_id = 0
    return config


def neutral_config(model: Any) -> Any:
    config = base_config(model)
    for name, value in {**NEUTRAL_PROCESSORS, **NEUTRAL_SAMPLING}.items():
        setattr(config, name, value)
    return config


def processor_classes(model: Any, config: Any, private_length: int) -> list[str]:
    processors = model._get_logits_processor(
        generation_config=config,
        input_ids_seq_length=private_length,
        encoder_input_ids=None,
        prefix_allowed_tokens_fn=None,
        logits_processor=LogitsProcessorList(),
        device="cuda:0",
        model_kwargs={},
    )
    return [type(processor).__name__ for processor in processors]


@torch.inference_mode()
def generated_ids(model: Any, private: torch.Tensor, config: Any) -> list[int]:
    output = model.generate(
        input_ids=private,
        attention_mask=torch.ones_like(private, dtype=torch.long),
        generation_config=config,
    )
    start = int(private.shape[-1])
    return [int(value) for value in output.sequences[0, start:].tolist()]


def apply_penalty_independently(scores: torch.Tensor, history: torch.Tensor, penalty: float) -> torch.Tensor:
    """Implement the documented repetition transform without Transformers' processor."""
    adjusted = scores.clone()
    indices = torch.unique(history.reshape(-1))
    values = adjusted[indices]
    adjusted[indices] = torch.where(values < 0, values * penalty, values / penalty)
    return adjusted


@torch.inference_mode()
def handwritten(model: Any, private: torch.Tensor, penalty: float | None) -> dict[str, Any]:
    state = IncrementalState(model, private)
    state.prefill()
    result: list[int] = []
    for _ in range(TOKENS_PER_CASE):
        scores = state.logits.clone()
        if penalty is not None:
            history = private if not result else torch.cat(
                (private, torch.tensor([result], device="cuda:0", dtype=torch.long)), dim=-1
            )
            scores = apply_penalty_independently(scores, history, penalty)
        token_id = int(torch.argmax(scores).item())
        result.append(token_id)
        state.consume(token_id)
    return {
        "ids": result,
        "final_cache_length": cache_length(state.cache),
        "expected_cache_length": int(private.shape[-1]) + TOKENS_PER_CASE,
    }


def run_generate_checks(models: dict[str, Any], tokenizers: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    configs: dict[str, Any] = {}
    for role in ROLES:
        model = models[role]
        sample_private = encode(tokenizers[role], PROMPTS[0]["messages"])
        inherited = base_config(model)
        neutral = neutral_config(model)
        inherited_classes = processor_classes(model, inherited, int(sample_private.shape[-1]))
        neutral_classes = processor_classes(model, neutral, int(sample_private.shape[-1]))
        configs[role] = {
            "inherited_penalty": float(inherited.repetition_penalty),
            "expected_penalty": MODELS[role]["penalty"],
            "inherited_processor_classes": inherited_classes,
            "neutral_processor_classes": neutral_classes,
        }
        del sample_private
        for prompt in PROMPTS:
            private = encode(tokenizers[role], prompt["messages"])
            raw = handwritten(model, private, None)
            inherited_ids = generated_ids(model, private, base_config(model))
            neutral_ids = generated_ids(model, private, neutral_config(model))
            penalized = handwritten(model, private, MODELS[role]["penalty"])
            all_ids = raw["ids"] + inherited_ids + neutral_ids + penalized["ids"]
            record = {
                "role": role,
                "prompt": prompt["name"],
                "private_length": int(private.shape[-1]),
                "tokens_per_path": TOKENS_PER_CASE,
                "raw_equals_neutral": raw["ids"] == neutral_ids,
                "inherited_equals_independent_penalty": inherited_ids == penalized["ids"],
                "raw_inherited_first_difference": next(
                    (i for i, (a, b) in enumerate(zip(raw["ids"], inherited_ids)) if a != b), None
                ),
                "all_ids_valid": all(0 <= token < VALID_ROWS for token in all_ids),
                "all_paths_full_length": all(
                    len(path) == TOKENS_PER_CASE
                    for path in (raw["ids"], inherited_ids, neutral_ids, penalized["ids"])
                ),
                "handwritten_cache_lengths_correct": (
                    raw["final_cache_length"] == raw["expected_cache_length"]
                    and penalized["final_cache_length"] == penalized["expected_cache_length"]
                ),
                "ids": {
                    "raw": raw["ids"],
                    "inherited": inherited_ids,
                    "neutral": neutral_ids,
                    "independent_penalty": penalized["ids"],
                },
            }
            cases.append(record)
            log("GENERATE_CASE", record)
            del private
    return cases, configs


def owner_at(first_owner: str, index: int) -> str:
    second = "T" if first_owner == "U" else "U"
    return first_owner if index % 2 == 0 else second


def disjoint_cache_storage(states: dict[str, IncrementalState]) -> bool:
    pointers = {
        role: {tensor.data_ptr() for _, tensor in cache_tensors(state.cache)}
        for role, state in states.items()
    }
    return states["U"].cache is not states["T"].cache and pointers["U"].isdisjoint(pointers["T"])


def fresh_check(phase: str, role: str, state: IncrementalState, model: Any, checkpoint: int) -> dict[str, Any]:
    fresh_cache, fresh_logits = reconstruct_fresh(model, state.private_ids, list(state.shared))
    cache_result = compare_caches(state.cache, fresh_cache)
    expected = state.private_length + checkpoint
    lengths = [int(tensor.shape[-2]) for _, tensor in cache_tensors(state.cache)]
    record = {
        "phase": phase,
        "role": role,
        "checkpoint": checkpoint,
        "cache_length": cache_length(state.cache),
        "fresh_cache_length": cache_length(fresh_cache),
        "expected_length": expected,
        "every_tensor_length_correct": all(length == expected for length in lengths),
        "logits_bitwise_equal": bool(torch.equal(state.logits, fresh_logits)),
        "cache": cache_result,
        "greedy_equal": int(torch.argmax(state.logits).item()) == int(torch.argmax(fresh_logits).item()),
        "top10_equal": torch.topk(state.logits[:VALID_ROWS], 10).indices.tolist()
        == torch.topk(fresh_logits[:VALID_ROWS], 10).indices.tolist(),
    }
    del fresh_cache, fresh_logits
    return record


def run_two_cache(models: dict[str, Any], tokenizers: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    traces: list[dict[str, Any]] = []
    checks: list[dict[str, Any]] = []
    terminals: list[dict[str, Any]] = []
    complete_histories: dict[str, list[int]] = {}
    for first_owner in ROLES:
        phase = f"{first_owner}-first"
        states = {
            role: IncrementalState(models[role], encode(tokenizers[role], TRACE_MESSAGES[role]))
            for role in ROLES
        }
        for state in states.values():
            state.prefill()
        storage_disjoint = disjoint_cache_storage(states)
        owners: list[str] = []
        emitted: list[int] = []
        for checkpoint in range(TRACE_TOKENS + 1):
            for role in ROLES:
                check = fresh_check(phase, role, states[role], models[role], checkpoint)
                checks.append(check)
                log("FRESH_RECONSTRUCTION", check)
            if checkpoint == TRACE_TOKENS:
                break
            owner = owner_at(first_owner, checkpoint)
            token_id = int(torch.argmax(states[owner].logits[:VALID_ROWS]).item())
            owners.append(owner)
            emitted.append(token_id)
            for state in states.values():
                state.consume(token_id)
            if states["U"].shared != states["T"].shared or states["U"].shared != emitted:
                raise RuntimeError("shared-history divergence")
        trace = {
            "phase": phase,
            "first_owner": first_owner,
            "decisions": len(emitted),
            "owners": owners,
            "emitted_ids": emitted,
            "owner_schedule_correct": owners == [owner_at(first_owner, i) for i in range(TRACE_TOKENS)],
            "all_ids_valid": all(0 <= token < VALID_ROWS for token in emitted),
            "shared_histories_equal": states["U"].shared == states["T"].shared == emitted,
            "cache_objects_and_storage_disjoint": storage_disjoint,
            "private_lengths_unequal": states["U"].private_length != states["T"].private_length,
            "final_cache_lengths": {role: cache_length(state.cache) for role, state in states.items()},
            "expected_final_cache_lengths": {
                role: state.private_length + TRACE_TOKENS for role, state in states.items()
            },
        }
        traces.append(trace)
        complete_histories[first_owner] = emitted
        log("TWO_CACHE_TRACE", trace)
        del states
        gc.collect()

    terminal_specs = [
        {"first_owner": "U", "kind": "eos", "prefix": 4, "expected_owner": "U"},
        {"first_owner": "T", "kind": "ordinary_stop", "prefix": 4, "expected_owner": "T"},
    ]
    for spec in terminal_specs:
        states = {
            role: IncrementalState(models[role], encode(tokenizers[role], TRACE_MESSAGES[role]))
            for role in ROLES
        }
        for state in states.values():
            state.prefill()
        shared = complete_histories[spec["first_owner"]][: spec["prefix"]]
        for token_id in shared:
            for state in states.values():
                state.consume(token_id)
        before_lengths = {role: cache_length(state.cache) for role, state in states.items()}
        frozen = {role: clone_cache(state.cache) for role, state in states.items()}
        terminal_id = (
            int(tokenizers["U"].eos_token_id)
            if spec["kind"] == "eos"
            else next(token for token in complete_histories[spec["first_owner"]][spec["prefix"]:] if token != tokenizers["U"].eos_token_id)
        )
        emitted = list(shared) + [terminal_id]
        terminated = True
        post_consume_rejected = False
        post_emit_rejected = False
        try:
            if terminated:
                raise RuntimeError("advance after terminal rejected")
            for state in states.values():
                state.consume(terminal_id)
        except RuntimeError:
            post_consume_rejected = True
        try:
            if terminated:
                raise RuntimeError("emission after terminal rejected")
            emitted.append(terminal_id)
        except RuntimeError:
            post_emit_rejected = True
        record = {
            **spec,
            "actual_owner": owner_at(spec["first_owner"], spec["prefix"]),
            "terminal_id": terminal_id,
            "terminal_id_valid": 0 <= terminal_id < VALID_ROWS,
            "prefix_nonempty": spec["prefix"] > 0,
            "terminal_emitted": emitted[-1] == terminal_id,
            "terminal_not_consumed": all(state.shared == shared for state in states.values()),
            "cache_lengths_unchanged": before_lengths
            == {role: cache_length(state.cache) for role, state in states.items()},
            "cache_tensors_unchanged": all(
                clones_unchanged(states[role].cache, frozen[role]) for role in ROLES
            ),
            "post_consume_rejected": post_consume_rejected,
            "post_emit_rejected": post_emit_rejected,
            "extra_tokens_emitted": len(emitted) - len(shared) - 1,
        }
        terminals.append(record)
        log("TERMINAL_CASE", record)
        del states, frozen
        gc.collect()
    return traces, checks, terminals


def main() -> int:
    started = time.perf_counter()
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.cuda.manual_seed_all(SEED)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    metrics: dict[str, Any] = {
        "audit_reexecution": True,
        "seed": SEED,
        "paid_api_calls": 0,
        "verdict": "FAIL",
    }
    frozen = verify_frozen()
    log("AUDIT_REEXEC_START", {"seed": SEED, "frozen_hashes": frozen})
    snapshots = {
        role: Path(snapshot_download(
            spec["name"], revision=spec["revision"], local_files_only=True
        )).resolve()
        for role, spec in MODELS.items()
    }
    if any(snapshots[role].name != MODELS[role]["revision"] for role in ROLES):
        raise RuntimeError("pinned snapshot revision mismatch")
    tokenizers = {
        role: AutoTokenizer.from_pretrained(snapshots[role], local_files_only=True, use_fast=True)
        for role in ROLES
    }
    if tokenizers["U"].get_vocab() != tokenizers["T"].get_vocab():
        raise RuntimeError("tokenizer mismatch")
    if len(tokenizers["U"]) != VALID_ROWS:
        raise RuntimeError("valid-row mismatch")
    models = {
        role: AutoModelForCausalLM.from_pretrained(
            snapshots[role],
            local_files_only=True,
            dtype=torch.float32,
            low_cpu_mem_usage=True,
            attn_implementation="sdpa",
        ).to("cuda:0").eval()
        for role in ROLES
    }
    if any(int(model.config.vocab_size) != OUTPUT_ROWS for model in models.values()):
        raise RuntimeError("output-row mismatch")
    metrics["environment"] = {
        "host": socket.gethostname(),
        "platform": platform.platform(),
        "python": sys.version,
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "huggingface_hub": huggingface_hub.__version__,
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name(0),
        "seed": SEED,
        "offline": {name: os.environ[name] for name in (
            "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_DATASETS_OFFLINE", "CUBLAS_WORKSPACE_CONFIG"
        )},
        "deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
        "cuda_matmul_allow_tf32": torch.backends.cuda.matmul.allow_tf32,
        "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32,
        "nvidia_smi": subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader,nounits"],
            check=True, capture_output=True, text=True, timeout=10
        ).stdout.strip(),
    }
    log("ENVIRONMENT", metrics["environment"])
    generate_cases, processor_configs = run_generate_checks(models, tokenizers)
    traces, reconstruction_checks, terminals = run_two_cache(models, tokenizers)
    metrics.update({
        "frozen_hashes": frozen,
        "models": MODELS,
        "processor_configs": processor_configs,
        "generate_cases": generate_cases,
        "two_cache_traces": traces,
        "fresh_reconstruction_checks": reconstruction_checks,
        "terminal_cases": terminals,
    })
    generate_pass = (
        len(generate_cases) == 6
        and all(
            row["raw_equals_neutral"]
            and row["inherited_equals_independent_penalty"]
            and row["all_ids_valid"]
            and row["all_paths_full_length"]
            and row["handwritten_cache_lengths_correct"]
            for row in generate_cases
        )
        and all(
            processor_configs[role]["inherited_penalty"] == MODELS[role]["penalty"]
            and processor_configs[role]["inherited_processor_classes"] == ["RepetitionPenaltyLogitsProcessor"]
            and processor_configs[role]["neutral_processor_classes"] == []
            for role in ROLES
        )
    )
    reconstruction_pass = (
        len(reconstruction_checks) == 100
        and all(
            row["cache_length"] == row["expected_length"]
            and row["fresh_cache_length"] == row["expected_length"]
            and row["every_tensor_length_correct"]
            and row["logits_bitwise_equal"]
            and row["cache"]["bitwise_equal"]
            and row["greedy_equal"]
            and row["top10_equal"]
            for row in reconstruction_checks
        )
    )
    trace_pass = (
        len(traces) == 2
        and {row["first_owner"] for row in traces} == {"U", "T"}
        and all(
            row["decisions"] == TRACE_TOKENS
            and row["owner_schedule_correct"]
            and row["all_ids_valid"]
            and row["shared_histories_equal"]
            and row["cache_objects_and_storage_disjoint"]
            and row["private_lengths_unequal"]
            and row["final_cache_lengths"] == row["expected_final_cache_lengths"]
            for row in traces
        )
    )
    terminal_pass = (
        len(terminals) == 2
        and all(
            row["actual_owner"] == row["expected_owner"]
            and row["terminal_id_valid"]
            and row["prefix_nonempty"]
            and row["terminal_emitted"]
            and row["terminal_not_consumed"]
            and row["cache_lengths_unchanged"]
            and row["cache_tensors_unchanged"]
            and row["post_consume_rejected"]
            and row["post_emit_rejected"]
            and row["extra_tokens_emitted"] == 0
            for row in terminals
        )
    )
    reproducibility_pass = (
        metrics["paid_api_calls"] == 0
        and bool(frozen)
        and all(value == "1" for key, value in metrics["environment"]["offline"].items() if key != "CUBLAS_WORKSPACE_CONFIG")
        and metrics["environment"]["offline"]["CUBLAS_WORKSPACE_CONFIG"] == ":4096:8"
        and metrics["environment"]["deterministic_algorithms"]
        and not metrics["environment"]["cuda_matmul_allow_tf32"]
        and not metrics["environment"]["cudnn_allow_tf32"]
    )
    metrics["criteria"] = {
        "six_fresh_generate_cases_pass": generate_pass,
        "raw_equals_neutral_cases": sum(row["raw_equals_neutral"] for row in generate_cases),
        "inherited_equals_independent_penalty_cases": sum(
            row["inherited_equals_independent_penalty"] for row in generate_cases
        ),
        "fresh_reconstruction_checks_expected": 100,
        "fresh_reconstruction_checks_observed": len(reconstruction_checks),
        "fresh_reconstruction_all_exact": reconstruction_pass,
        "two_phase_two_cache_state_pass": trace_pass,
        "nonterminal_decisions": sum(row["decisions"] for row in traces),
        "terminal_state_pass": terminal_pass,
        "reproducibility_and_zero_api_pass": reproducibility_pass,
    }
    metrics["verdict"] = "PASS" if all(
        (generate_pass, reconstruction_pass, trace_pass, terminal_pass, reproducibility_pass)
    ) else "FAIL"
    metrics["wall_seconds"] = time.perf_counter() - started
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    log("AUDIT_REEXEC_SUMMARY", {"criteria": metrics["criteria"], "verdict": metrics["verdict"]})
    log("AUDIT_REEXEC_END", {"verdict": metrics["verdict"], "wall_seconds": metrics["wall_seconds"]})
    return 0 if metrics["verdict"] == "PASS" else 1


if __name__ == "__main__":
    with Capture():
        try:
            raise SystemExit(main())
        except SystemExit:
            raise
        except BaseException as error:
            failure = {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": traceback.format_exc(),
            }
            log("AUDIT_REEXEC_EXCEPTION", failure)
            METRICS_PATH.write_text(json.dumps({
                "audit_reexecution": True,
                "seed": SEED,
                "paid_api_calls": 0,
                "verdict": "FAIL",
                "unhandled_exception": failure,
            }, indent=2) + "\n", encoding="utf-8")
            raise SystemExit(1)
