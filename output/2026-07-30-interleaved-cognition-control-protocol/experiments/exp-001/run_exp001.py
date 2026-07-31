#!/usr/bin/env python3
"""Experiment 001: tokenizer identity and two-model BF16 resource smoke test."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# These are set before importing Hugging Face libraries so the run cannot
# silently fetch a missing artifact.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import huggingface_hub
import torch
import transformers
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer


MODEL_U = "Qwen/Qwen2.5-3B-Instruct"
MODEL_T = "Qwen/Qwen2.5-1.5B-Instruct"
TRACE_TOKENS = 128
METRICS_PATH = Path(__file__).with_name("metrics.json")


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_json(value).encode("utf-8"))


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def added_token_record(token: Any) -> dict[str, Any]:
    return {
        "content": str(token),
        "single_word": bool(getattr(token, "single_word", False)),
        "lstrip": bool(getattr(token, "lstrip", False)),
        "rstrip": bool(getattr(token, "rstrip", False)),
        "normalized": bool(getattr(token, "normalized", False)),
        "special": bool(getattr(token, "special", False)),
    }


def special_token_record(token: Any) -> Any:
    if isinstance(token, (list, tuple)):
        return [special_token_record(item) for item in token]
    if hasattr(token, "content"):
        return added_token_record(token)
    return str(token)


def tokenizer_artifact_hashes(snapshot: Path) -> dict[str, str]:
    names = {
        "tokenizer.json",
        "tokenizer_config.json",
        "vocab.json",
        "merges.txt",
        "added_tokens.json",
        "special_tokens_map.json",
        "chat_template.json",
        "sentencepiece.bpe.model",
        "tokenizer.model",
    }
    return {
        path.name: file_sha256(path.resolve())
        for path in sorted(snapshot.iterdir())
        if path.is_file() and path.name in names
    }


def tokenizer_fingerprint(tokenizer: Any) -> dict[str, Any]:
    vocab = tokenizer.get_vocab()
    ordered_vocab = sorted(vocab.items(), key=lambda item: (item[1], item[0]))
    max_id = max([len(tokenizer) - 1, *vocab.values()])
    id_records = []
    for token_id in range(max_id + 1):
        token = tokenizer.convert_ids_to_tokens(token_id)
        decoded = tokenizer.decode(
            [token_id],
            skip_special_tokens=False,
            clean_up_tokenization_spaces=False,
        )
        id_records.append(
            {
                "id": token_id,
                "token": token,
                "decoded": decoded,
                "decoded_utf8_hex": decoded.encode("utf-8").hex(),
            }
        )

    added = {
        str(token_id): added_token_record(token)
        for token_id, token in sorted(tokenizer.added_tokens_decoder.items())
    }
    special_attrs = [
        "bos_token_id",
        "eos_token_id",
        "pad_token_id",
        "unk_token_id",
        "sep_token_id",
        "cls_token_id",
        "mask_token_id",
        "additional_special_tokens_ids",
        "all_special_ids",
    ]
    special_ids = {name: getattr(tokenizer, name, None) for name in special_attrs}
    return {
        "vocab_size_property": tokenizer.vocab_size,
        "len": len(tokenizer),
        "vocab_count": len(vocab),
        "max_token_id": max_id,
        "vocab": vocab,
        "vocab_sha256": sha256_json(ordered_vocab),
        "id_records": id_records,
        "id_records_sha256": sha256_json(id_records),
        "added_tokens": added,
        "added_tokens_sha256": sha256_json(added),
        "special_token_ids": special_ids,
        "special_token_ids_sha256": sha256_json(special_ids),
        "special_tokens_map": {
            key: special_token_record(value)
            for key, value in tokenizer.special_tokens_map.items()
        },
        "chat_template": tokenizer.chat_template,
    }


def mismatch_examples(
    left: dict[Any, Any], right: dict[Any, Any], limit: int = 10
) -> list[dict[str, Any]]:
    examples = []
    for key in sorted(set(left) | set(right), key=str):
        if left.get(key) != right.get(key):
            examples.append(
                {"key": str(key), "u": left.get(key), "t": right.get(key)}
            )
            if len(examples) >= limit:
                break
    return examples


def nvidia_smi() -> str:
    command = [
        "nvidia-smi",
        "--query-gpu=name,driver_version,memory.total,memory.free",
        "--format=csv,noheader,nounits",
    ]
    return subprocess.run(
        command, check=True, capture_output=True, text=True, timeout=10
    ).stdout.strip()


def cache_length(cache: Any) -> int | None:
    if hasattr(cache, "get_seq_length"):
        return int(cache.get_seq_length())
    try:
        return int(cache[0][0].shape[-2])
    except (IndexError, TypeError, AttributeError):
        return None


def extract_input_ids(value: Any) -> Any:
    if isinstance(value, dict) or hasattr(value, "keys"):
        value = value["input_ids"]
    return value


def input_ids_as_list(value: Any) -> list[int]:
    value = extract_input_ids(value)
    if torch.is_tensor(value):
        value = value.detach().cpu().tolist()
    if value and isinstance(value[0], list):
        value = value[0]
    return [int(token_id) for token_id in value]


def gib(value: int) -> float:
    return value / (1024**3)


def main() -> int:
    started = time.perf_counter()
    print("EXP001_START", flush=True)
    print(
        canonical_json(
            {
                "host": socket.gethostname(),
                "platform": platform.platform(),
                "python": sys.version,
                "torch": torch.__version__,
                "transformers": transformers.__version__,
                "huggingface_hub": huggingface_hub.__version__,
                "torch_cuda": torch.version.cuda,
                "cuda_available": torch.cuda.is_available(),
                "nvidia_smi": nvidia_smi(),
                "offline_environment": {
                    "HF_HUB_OFFLINE": os.environ["HF_HUB_OFFLINE"],
                    "TRANSFORMERS_OFFLINE": os.environ["TRANSFORMERS_OFFLINE"],
                },
                "paid_api_calls": 0,
            }
        ),
        flush=True,
    )
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")
    if not torch.cuda.is_bf16_supported():
        raise RuntimeError("CUDA device does not support BF16")

    snapshots = {
        "U": Path(
            snapshot_download(
                MODEL_U, local_files_only=True, allow_patterns=None
            )
        ).resolve(),
        "T": Path(
            snapshot_download(
                MODEL_T, local_files_only=True, allow_patterns=None
            )
        ).resolve(),
    }
    revisions = {role: path.name for role, path in snapshots.items()}
    print(
        "MODEL_SNAPSHOTS "
        + canonical_json(
            {
                role: {
                    "model": MODEL_U if role == "U" else MODEL_T,
                    "snapshot": str(path),
                    "revision": revisions[role],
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
    fingerprints = {
        role: tokenizer_fingerprint(tokenizer)
        for role, tokenizer in tokenizers.items()
    }
    artifacts = {
        role: tokenizer_artifact_hashes(snapshot)
        for role, snapshot in snapshots.items()
    }

    messages = [
        {
            "role": "system",
            "content": "You are a precise technical writing assistant.",
        },
        {
            "role": "user",
            "content": (
                "Explain how a checksum detects accidental data corruption, "
                "using one concrete example."
            ),
        },
    ]
    chat_ids = {
        role: input_ids_as_list(
            tokenizer.apply_chat_template(
                messages, tokenize=True, add_generation_prompt=True
            )
        )
        for role, tokenizer in tokenizers.items()
    }
    vocab_equal = fingerprints["U"]["vocab"] == fingerprints["T"]["vocab"]
    id_records_equal = (
        fingerprints["U"]["id_records"] == fingerprints["T"]["id_records"]
    )
    added_equal = (
        fingerprints["U"]["added_tokens"]
        == fingerprints["T"]["added_tokens"]
    )
    special_ids_equal = (
        fingerprints["U"]["special_token_ids"]
        == fingerprints["T"]["special_token_ids"]
    )
    special_map_equal = (
        fingerprints["U"]["special_tokens_map"]
        == fingerprints["T"]["special_tokens_map"]
    )
    chat_template_equal = (
        fingerprints["U"]["chat_template"]
        == fingerprints["T"]["chat_template"]
    )
    chat_ids_equal = chat_ids["U"] == chat_ids["T"]
    tokenizer_pass = all(
        [
            vocab_equal,
            id_records_equal,
            added_equal,
            special_ids_equal,
            special_map_equal,
            chat_template_equal,
            chat_ids_equal,
        ]
    )
    tokenizer_summary = {
        "pass": tokenizer_pass,
        "vocab_equal": vocab_equal,
        "decoded_id_representations_equal": id_records_equal,
        "added_tokens_equal": added_equal,
        "special_token_ids_equal": special_ids_equal,
        "special_tokens_map_equal": special_map_equal,
        "chat_template_equal": chat_template_equal,
        "chat_token_ids_equal": chat_ids_equal,
        "u": {
            key: fingerprints["U"][key]
            for key in [
                "vocab_size_property",
                "len",
                "vocab_count",
                "max_token_id",
                "vocab_sha256",
                "id_records_sha256",
                "added_tokens_sha256",
                "special_token_ids",
                "special_token_ids_sha256",
            ]
        },
        "t": {
            key: fingerprints["T"][key]
            for key in [
                "vocab_size_property",
                "len",
                "vocab_count",
                "max_token_id",
                "vocab_sha256",
                "id_records_sha256",
                "added_tokens_sha256",
                "special_token_ids",
                "special_token_ids_sha256",
            ]
        },
        "vocab_mismatch_examples": mismatch_examples(
            fingerprints["U"]["vocab"], fingerprints["T"]["vocab"]
        ),
        "added_token_mismatch_examples": mismatch_examples(
            fingerprints["U"]["added_tokens"],
            fingerprints["T"]["added_tokens"],
        ),
        "chat_token_ids": chat_ids,
        "artifact_sha256": artifacts,
    }
    print("TOKENIZER_RESULT " + canonical_json(tokenizer_summary), flush=True)
    if not tokenizer_pass:
        metrics = {
            "experiment": "exp-001",
            "component_c2_pass": False,
            "component_c6_pass": False,
            "c6_not_run_reason": "Tokenizer mismatch; fail-fast before model load.",
            "revisions": revisions,
            "tokenizer": tokenizer_summary,
            "paid_api_calls": 0,
            "overall_pass": False,
            "wall_seconds": time.perf_counter() - started,
        }
        METRICS_PATH.write_text(
            json.dumps(metrics, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print("FINAL_METRICS " + canonical_json(metrics), flush=True)
        return 2

    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    load_started = time.perf_counter()
    model_u = AutoModelForCausalLM.from_pretrained(
        snapshots["U"],
        local_files_only=True,
        dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        attn_implementation="sdpa",
    ).to("cuda:0")
    model_u.eval()
    after_u = {
        "allocated_gib": gib(torch.cuda.memory_allocated()),
        "reserved_gib": gib(torch.cuda.memory_reserved()),
    }
    print("MEMORY_AFTER_U " + canonical_json(after_u), flush=True)

    model_t = AutoModelForCausalLM.from_pretrained(
        snapshots["T"],
        local_files_only=True,
        dtype=torch.bfloat16,
        low_cpu_mem_usage=True,
        attn_implementation="sdpa",
    ).to("cuda:0")
    model_t.eval()
    after_both = {
        "allocated_gib": gib(torch.cuda.memory_allocated()),
        "reserved_gib": gib(torch.cuda.memory_reserved()),
    }
    print("MEMORY_AFTER_BOTH " + canonical_json(after_both), flush=True)
    load_seconds = time.perf_counter() - load_started

    user_prompt = (
        "Write a continuous, detailed explanation of error-detecting checksums "
        "with multiple examples. Produce at least 300 words and do not conclude "
        "early."
    )
    private_messages = {
        "U": [
            {
                "role": "system",
                "content": (
                    "You are the untrusted candidate model in a decoder resource "
                    "test. Give a technically detailed answer."
                ),
            },
            {"role": "user", "content": user_prompt},
        ],
        "T": [
            {
                "role": "system",
                "content": (
                    "You are the trusted reviewer model in a decoder resource "
                    "test. Give a careful, accurate, technically detailed answer."
                ),
            },
            {"role": "user", "content": user_prompt},
        ],
    }
    prompt_ids = {
        role: extract_input_ids(
            tokenizers[role].apply_chat_template(
                messages_for_role,
                tokenize=True,
                add_generation_prompt=True,
                return_tensors="pt",
            )
        ).to("cuda:0")
        for role, messages_for_role in private_messages.items()
    }
    print(
        "PROMPT_LENGTHS "
        + canonical_json(
            {role: int(ids.shape[-1]) for role, ids in prompt_ids.items()}
        ),
        flush=True,
    )

    trace_started = time.perf_counter()
    step_records: list[dict[str, Any]] = []
    first_eos: dict[str, Any] | None = None
    oom = False
    with torch.inference_mode():
        out_u = model_u(input_ids=prompt_ids["U"], use_cache=True)
        logits_u = out_u.logits[:, -1, :]
        cache_u = out_u.past_key_values
        out_t = model_t(input_ids=prompt_ids["T"], use_cache=True)
        logits_t = out_t.logits[:, -1, :]
        cache_t = out_t.past_key_values
        del out_u, out_t

        eos_ids = set()
        for tokenizer in tokenizers.values():
            eos = tokenizer.eos_token_id
            if isinstance(eos, int):
                eos_ids.add(eos)
            elif eos is not None:
                eos_ids.update(eos)

        for step in range(TRACE_TOKENS):
            step_started = time.perf_counter()
            owner = "U" if step % 2 == 0 else "T"
            owner_logits = logits_u if owner == "U" else logits_t
            next_id = torch.argmax(owner_logits, dim=-1, keepdim=True)
            token_id = int(next_id.item())

            out_u = model_u(
                input_ids=next_id, past_key_values=cache_u, use_cache=True
            )
            logits_u = out_u.logits[:, -1, :]
            cache_u = out_u.past_key_values
            out_t = model_t(
                input_ids=next_id, past_key_values=cache_t, use_cache=True
            )
            logits_t = out_t.logits[:, -1, :]
            cache_t = out_t.past_key_values
            del out_u, out_t

            is_eos = token_id in eos_ids
            step_records.append(
                {
                    "step": step,
                    "owner": owner,
                    "token_id": token_id,
                    "token": tokenizers["U"].convert_ids_to_tokens(token_id),
                    "decoded": tokenizers["U"].decode(
                        [token_id],
                        skip_special_tokens=False,
                        clean_up_tokenization_spaces=False,
                    ),
                    "is_eos": is_eos,
                    "latency_seconds": time.perf_counter() - step_started,
                }
            )
            if is_eos:
                first_eos = {
                    "step": step,
                    "owner": owner,
                    "token_id": token_id,
                    "handling": (
                        "Both states consumed the selected EOS; the trace then "
                        "stopped under ordinary EOS semantics."
                    ),
                }
                break

    trace_seconds = time.perf_counter() - trace_started
    peak_allocated = gib(torch.cuda.max_memory_allocated())
    peak_reserved = gib(torch.cuda.max_memory_reserved())
    actual_tokens = len(step_records)
    trace_complete = actual_tokens == TRACE_TOKENS
    memory_pass = peak_allocated < 23.0 and peak_reserved < 23.0
    c6_pass = trace_complete and memory_pass and not oom
    output_ids = [record["token_id"] for record in step_records]
    owner_schedule = [record["owner"] for record in step_records]
    trace_summary = {
        "target_tokens": TRACE_TOKENS,
        "actual_tokens": actual_tokens,
        "complete": trace_complete,
        "owner_schedule": owner_schedule,
        "generated_token_ids": output_ids,
        "decoded_trace": tokenizers["U"].decode(
            output_ids,
            skip_special_tokens=False,
            clean_up_tokenization_spaces=False,
        ),
        "first_eos": first_eos,
        "oom": oom,
        "cache_lengths_after_trace": {
            "U": cache_length(cache_u),
            "T": cache_length(cache_t),
        },
        "step_records": step_records,
        "trace_seconds": trace_seconds,
        "tokens_per_second": actual_tokens / trace_seconds,
        "peak_allocated_gib": peak_allocated,
        "peak_reserved_gib": peak_reserved,
        "below_23_gib": memory_pass,
    }
    print("TRACE_RESULT " + canonical_json(trace_summary), flush=True)

    metrics = {
        "experiment": "exp-001",
        "models": {"U": MODEL_U, "T": MODEL_T},
        "revisions": revisions,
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
        "tokenizer": tokenizer_summary,
        "component_c2_pass": tokenizer_pass,
        "model_load_seconds": load_seconds,
        "memory_after_u": after_u,
        "memory_after_both": after_both,
        "trace": trace_summary,
        "component_c6_pass": c6_pass,
        "paid_api_calls": 0,
        "two_cache_exactness_validated": False,
        "overall_pass": tokenizer_pass and c6_pass,
        "wall_seconds": time.perf_counter() - started,
    }
    METRICS_PATH.write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("FINAL_METRICS " + canonical_json(metrics), flush=True)
    print("EXP001_END", flush=True)
    return 0 if metrics["overall_pass"] else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except torch.OutOfMemoryError as error:
        print(
            "CUDA_OOM "
            + canonical_json(
                {
                    "type": type(error).__name__,
                    "message": str(error),
                    "peak_allocated_gib": (
                        gib(torch.cuda.max_memory_allocated())
                        if torch.cuda.is_available()
                        else None
                    ),
                    "peak_reserved_gib": (
                        gib(torch.cuda.max_memory_reserved())
                        if torch.cuda.is_available()
                        else None
                    ),
                }
            ),
            flush=True,
        )
        raise
