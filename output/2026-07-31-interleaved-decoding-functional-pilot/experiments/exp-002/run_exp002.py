#!/usr/bin/env python3
"""Preregistered one-factor generate/repetition-penalty diagnostic."""

from __future__ import annotations

import copy
import gc
import hashlib
import json
import os
import platform
import random
import resource
import signal
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path
from typing import Any, TextIO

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
from transformers.generation.logits_process import (
    LogitsProcessorList,
    RepetitionPenaltyLogitsProcessor,
)


HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "prompt_manifest.json"
HASHES_PATH = HERE / "preregistration-hashes.txt"
RUN_LOG_PATH = HERE / "run.log"
METRICS_PATH = HERE / "metrics.json"
PRIOR_METRICS_PATH = HERE.parent / "exp-001" / "metrics.json"
PRIOR_TRACE_MANIFEST_PATH = HERE.parent / "exp-001" / "trace_manifest.json"

SEED = 271828183
EXPECTED_VALID_ROWS = 151665
EXPECTED_OUTPUT_ROWS = 151936
TOKENS_PER_PATH = 64
ROLES = ("U", "T")

# These can create or alter logits under greedy decoding.  Path B is allowed
# to retain only repetition_penalty as non-neutral; path C freezes all values
# below to neutral settings.
NEUTRAL_PROCESSOR_VALUES = {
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

NEUTRAL_SAMPLING_VALUES = {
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


def processor_field_is_neutral(name: str, value: Any) -> bool:
    """Match the neutral conditions in Transformers 5.5 `_get_logits_processor`."""
    target = NEUTRAL_PROCESSOR_VALUES[name]
    if name in {
        "encoder_repetition_penalty",
        "no_repeat_ngram_size",
        "encoder_no_repeat_ngram_size",
        "min_length",
        "diversity_penalty",
        "renormalize_logits",
        "remove_invalid_values",
        "token_healing",
    }:
        return value is None or value == target
    if name == "guidance_scale":
        return value is None or float(value) == 1.0
    return value is None


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(8 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def parse_hashes() -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in HASHES_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        digest, name = line.split(maxsplit=1)
        result[name] = digest
    return result


def verify_frozen_files() -> dict[str, str]:
    expected = parse_hashes()
    required = {
        "plan.md",
        "preregistration.md",
        "prompt_manifest.json",
        "run_exp002.py",
        "run_exp002.sh",
    }
    if set(expected) != required:
        raise RuntimeError("frozen file inventory mismatch")
    actual = {name: sha256_file(HERE / name) for name in expected}
    failures = {
        name: {"expected": expected[name], "actual": actual[name]}
        for name in expected
        if expected[name] != actual[name]
    }
    if failures:
        raise RuntimeError(f"frozen hash mismatch: {canonical_json(failures)}")
    return actual


def cache_length(cache: Any) -> int:
    return int(cache.get_seq_length())


def prompt_ids(tokenizer: Any, messages: list[dict[str, str]]) -> torch.Tensor:
    encoded = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
    )
    if isinstance(encoded, dict) or hasattr(encoded, "keys"):
        encoded = encoded["input_ids"]
    return encoded.to("cuda:0", dtype=torch.long)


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

    def isatty(self) -> bool:
        return False


class RunCapture:
    def __enter__(self) -> "RunCapture":
        self.stdout = sys.stdout
        self.stderr = sys.stderr
        self.handle = RUN_LOG_PATH.open("w", encoding="utf-8", buffering=1)
        sys.stdout = Tee(self.stdout, self.handle)
        sys.stderr = Tee(self.stderr, self.handle)
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        sys.stdout.flush()
        sys.stderr.flush()
        sys.stdout = self.stdout
        sys.stderr = self.stderr
        self.handle.close()


class HandwrittenState:
    """Explicit documented DynamicCache state, independent per path."""

    def __init__(self, model: Any, private_ids: torch.Tensor):
        self.model = model
        self.private_ids = private_ids
        self.cache: Any | None = None
        self.logits: torch.Tensor | None = None
        self.generated: list[int] = []

    @property
    def private_length(self) -> int:
        return int(self.private_ids.shape[-1])

    @torch.inference_mode()
    def prefill(self) -> None:
        positions = torch.arange(
            self.private_length, device="cuda:0", dtype=torch.long
        )
        cache = DynamicCache(config=self.model.config)
        output = self.model(
            input_ids=self.private_ids,
            attention_mask=torch.ones_like(self.private_ids, dtype=torch.long),
            position_ids=positions.unsqueeze(0),
            cache_position=positions,
            past_key_values=cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.logits = output.logits[0, -1].detach()

    @torch.inference_mode()
    def consume(self, token_id: int) -> None:
        if self.cache is None:
            raise RuntimeError("consume before prefill")
        position = self.private_length + len(self.generated)
        output = self.model(
            input_ids=torch.tensor([[token_id]], device="cuda:0", dtype=torch.long),
            attention_mask=torch.ones(
                (1, position + 1), device="cuda:0", dtype=torch.long
            ),
            position_ids=torch.tensor(
                [[position]], device="cuda:0", dtype=torch.long
            ),
            cache_position=torch.tensor(
                [position], device="cuda:0", dtype=torch.long
            ),
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.logits = output.logits[0, -1].detach()
        self.generated.append(int(token_id))


@torch.inference_mode()
def handwritten_generate(
    model: Any,
    private: torch.Tensor,
    count: int,
    repetition_penalty: float | None,
) -> dict[str, Any]:
    state = HandwrittenState(model, private)
    state.prefill()
    processor = (
        RepetitionPenaltyLogitsProcessor(repetition_penalty)
        if repetition_penalty is not None
        else None
    )
    ids: list[int] = []
    for _ in range(count):
        scores = state.logits.unsqueeze(0).clone()
        if processor is not None:
            if ids:
                suffix = torch.tensor([ids], device="cuda:0", dtype=torch.long)
                history = torch.cat((private, suffix), dim=-1)
            else:
                history = private
            scores = processor(history, scores)
        selected = int(torch.argmax(scores[0]).item())
        ids.append(selected)
        state.consume(selected)
    result = {
        "ids": ids,
        "final_cache_length": cache_length(state.cache),
        "expected_final_cache_length": int(private.shape[-1]) + count,
        "repetition_penalty": repetition_penalty,
    }
    del state
    return result


def base_generate_config(model: Any) -> Any:
    config = copy.deepcopy(model.generation_config)
    config.do_sample = False
    config.num_beams = 1
    config.num_beam_groups = 1
    config.num_return_sequences = 1
    config.max_new_tokens = TOKENS_PER_PATH
    config.min_new_tokens = None
    config.eos_token_id = None
    config.forced_eos_token_id = None
    config.stop_strings = None
    config.use_cache = True
    config.cache_implementation = "dynamic"
    config.return_dict_in_generate = True
    return config


def neutral_generate_config(model: Any) -> Any:
    config = base_generate_config(model)
    for name, value in NEUTRAL_PROCESSOR_VALUES.items():
        setattr(config, name, value)
    for name, value in NEUTRAL_SAMPLING_VALUES.items():
        setattr(config, name, value)
    return config


@torch.inference_mode()
def conventional_generate(
    model: Any, private: torch.Tensor, generation_config: Any
) -> list[int]:
    output = model.generate(
        input_ids=private,
        attention_mask=torch.ones_like(private, dtype=torch.long),
        generation_config=generation_config,
    )
    return [
        int(value)
        for value in output.sequences[0, int(private.shape[-1]) :].tolist()
    ]


def first_difference(a: list[int], b: list[int]) -> int | None:
    return next((i for i, (left, right) in enumerate(zip(a, b)) if left != right), None)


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


class Experiment:
    def __init__(self) -> None:
        self.started = time.perf_counter()
        self.metrics: dict[str, Any] = {
            "experiment": "exp-002",
            "component": "Q0b conventional-generate processor confound",
            "seed": SEED,
            "paid_api_calls": 0,
            "cases": [],
        }
        self.manifest: dict[str, Any] = {}
        self.snapshots: dict[str, Path] = {}
        self.tokenizers: dict[str, Any] = {}

    def log(self, event: str, value: Any) -> None:
        print(f"{event} {canonical_json(value)}", flush=True)

    def write_metrics(self) -> None:
        self.metrics["wall_seconds"] = time.perf_counter() - self.started
        usage = resource.getrusage(resource.RUSAGE_SELF)
        self.metrics["resource_usage"] = {
            "max_rss_kib": usage.ru_maxrss,
            "user_cpu_seconds": usage.ru_utime,
            "system_cpu_seconds": usage.ru_stime,
        }
        METRICS_PATH.write_text(
            json.dumps(self.metrics, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def setup(self) -> None:
        random.seed(SEED)
        np.random.seed(SEED)
        torch.manual_seed(SEED)
        torch.cuda.manual_seed_all(SEED)
        torch.use_deterministic_algorithms(True, warn_only=False)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA unavailable")

        self.metrics["frozen_file_hashes"] = verify_frozen_files()
        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if self.manifest["seed"] != SEED:
            raise RuntimeError("seed mismatch")
        if self.manifest["tokens_per_path"] != TOKENS_PER_PATH:
            raise RuntimeError("token count mismatch")
        if len(self.manifest["prompts"]) != 8:
            raise RuntimeError("expected exactly eight held-out prompts")
        names = [prompt["name"] for prompt in self.manifest["prompts"]]
        if len(names) != len(set(names)):
            raise RuntimeError("prompt names are not unique")
        texts = [canonical_json(prompt["messages"]) for prompt in self.manifest["prompts"]]
        if len(texts) != len(set(texts)):
            raise RuntimeError("prompt messages are not unique")

        expected_prior_hash = self.manifest["prior_exp001"]["metrics_sha256"]
        actual_prior_hash = sha256_file(PRIOR_METRICS_PATH)
        if actual_prior_hash != expected_prior_hash:
            raise RuntimeError("Experiment 001 metrics hash mismatch")
        prior = json.loads(PRIOR_METRICS_PATH.read_text(encoding="utf-8"))
        prior_passes = {
            name: prior["criteria"][name]
            for name in self.manifest["prior_exp001"][
                "unaffected_required_passes"
            ]
        }
        if prior.get("verdict") != "FAIL" or not all(prior_passes.values()):
            raise RuntimeError("Experiment 001 combination boundary mismatch")
        expected_trace_hash = prior["frozen_file_hashes"]["trace_manifest.json"]
        actual_trace_hash = sha256_file(PRIOR_TRACE_MANIFEST_PATH)
        if actual_trace_hash != expected_trace_hash:
            raise RuntimeError("Experiment 001 trace manifest hash mismatch")
        prior_trace_manifest = json.loads(
            PRIOR_TRACE_MANIFEST_PATH.read_text(encoding="utf-8")
        )
        prior_prompt_texts = {
            canonical_json(messages)
            for pair in prior_trace_manifest["prompt_pairs"].values()
            for messages in pair.values()
        }
        if any(text in prior_prompt_texts for text in texts):
            raise RuntimeError("held-out prompt duplicates Experiment 001")
        self.metrics["prior_exp001"] = {
            "formal_verdict": prior["verdict"],
            "metrics_sha256": actual_prior_hash,
            "trace_manifest_sha256": actual_trace_hash,
            "unaffected_passes": prior_passes,
            "held_out_prompt_overlap_count": sum(
                text in prior_prompt_texts for text in texts
            ),
        }

        self.snapshots = {
            role: Path(
                snapshot_download(
                    self.manifest["models"][role]["name"],
                    revision=self.manifest["models"][role]["revision"],
                    local_files_only=True,
                )
            ).resolve()
            for role in ROLES
        }
        for role in ROLES:
            expected = self.manifest["models"][role]
            if self.snapshots[role].name != expected["revision"]:
                raise RuntimeError(f"{role} revision mismatch")
            config_path = self.snapshots[role] / "generation_config.json"
            if sha256_file(config_path) != expected[
                "expected_generation_config_sha256"
            ]:
                raise RuntimeError(f"{role} generation config hash mismatch")
        self.tokenizers = {
            role: AutoTokenizer.from_pretrained(
                self.snapshots[role], local_files_only=True, use_fast=True
            )
            for role in ROLES
        }
        if self.tokenizers["U"].get_vocab() != self.tokenizers["T"].get_vocab():
            raise RuntimeError("tokenizer vocabulary mismatch")
        if len(self.tokenizers["U"]) != EXPECTED_VALID_ROWS:
            raise RuntimeError("valid-token row mismatch")

        self.metrics["environment"] = {
            "host": socket.gethostname(),
            "platform": platform.platform(),
            "python": sys.version,
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "huggingface_hub": huggingface_hub.__version__,
            "cuda": torch.version.cuda,
            "cuda_available": torch.cuda.is_available(),
            "gpu": torch.cuda.get_device_name(0),
            "nvidia_smi": nvidia_smi(),
            "seed": SEED,
            "offline_environment": {
                "HF_HUB_OFFLINE": os.environ["HF_HUB_OFFLINE"],
                "TRANSFORMERS_OFFLINE": os.environ["TRANSFORMERS_OFFLINE"],
                "HF_DATASETS_OFFLINE": os.environ["HF_DATASETS_OFFLINE"],
                "CUBLAS_WORKSPACE_CONFIG": os.environ[
                    "CUBLAS_WORKSPACE_CONFIG"
                ],
            },
            "numerical_controls": {
                "deterministic_algorithms": (
                    torch.are_deterministic_algorithms_enabled()
                ),
                "cuda_matmul_allow_tf32": torch.backends.cuda.matmul.allow_tf32,
                "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32,
            },
            "paid_api_calls": 0,
        }
        stable_environment_fields = (
            "host",
            "platform",
            "python",
            "torch",
            "transformers",
            "huggingface_hub",
            "cuda",
            "cuda_available",
            "gpu",
        )
        same_environment_checks = {
            name: self.metrics["environment"][name] == prior["environment"][name]
            for name in stable_environment_fields
        }
        same_environment_checks["offline_environment"] = (
            self.metrics["environment"]["offline_environment"]
            == prior["environment"]["offline_environment"]
        )
        same_environment_checks["numerical_controls"] = (
            self.metrics["environment"]["numerical_controls"]
            == prior["environment"]["numerical_controls"]
        )
        same_environment_checks["nvidia_driver_and_total_memory"] = (
            self.metrics["environment"]["nvidia_smi"].split(", ")[:3]
            == prior["environment"]["nvidia_smi"].split(", ")[:3]
        )
        if not all(same_environment_checks.values()):
            raise RuntimeError(
                "environment differs from Experiment 001: "
                + canonical_json(same_environment_checks)
            )
        self.metrics["prior_exp001"]["same_environment_checks"] = (
            same_environment_checks
        )
        self.metrics["models"] = {
            role: {
                **self.manifest["models"][role],
                "snapshot": str(self.snapshots[role]),
            }
            for role in ROLES
        }
        self.log("SETUP", {
            "frozen_file_hashes": self.metrics["frozen_file_hashes"],
            "prior_exp001": self.metrics["prior_exp001"],
            "environment": self.metrics["environment"],
        })

    def validate_inherited_processors(self, role: str, model: Any) -> dict[str, Any]:
        expected_penalty = self.manifest["models"][role][
            "expected_inherited_repetition_penalty"
        ]
        inherited = base_generate_config(model)
        if float(inherited.repetition_penalty) != float(expected_penalty):
            raise RuntimeError(f"{role} inherited repetition penalty mismatch")
        unexpected: dict[str, Any] = {}
        for name, neutral in NEUTRAL_PROCESSOR_VALUES.items():
            if name == "repetition_penalty":
                continue
            actual = getattr(inherited, name, None)
            if not processor_field_is_neutral(name, actual):
                unexpected[name] = {"expected_neutral": neutral, "actual": actual}
        if unexpected:
            raise RuntimeError(
                f"{role} has unmodeled greedy processors: {canonical_json(unexpected)}"
            )
        neutral = neutral_generate_config(model)
        neutral_failures = {
            name: {"expected": value, "actual": getattr(neutral, name, None)}
            for name, value in {
                **NEUTRAL_PROCESSOR_VALUES,
                **NEUTRAL_SAMPLING_VALUES,
            }.items()
            if getattr(neutral, name, None) != value
        }
        if neutral_failures:
            raise RuntimeError(
                f"{role} neutral config mismatch: {canonical_json(neutral_failures)}"
            )
        inherited_mode = str(inherited.get_generation_mode())
        neutral_mode = str(neutral.get_generation_mode())
        if inherited_mode != "GenerationMode.GREEDY_SEARCH":
            raise RuntimeError(f"{role} inherited path is not greedy: {inherited_mode}")
        if neutral_mode != "GenerationMode.GREEDY_SEARCH":
            raise RuntimeError(f"{role} neutral path is not greedy: {neutral_mode}")
        inherited_processors = model._get_logits_processor(
            generation_config=inherited,
            input_ids_seq_length=1,
            encoder_input_ids=None,
            prefix_allowed_tokens_fn=None,
            logits_processor=LogitsProcessorList(),
            device="cuda:0",
            model_kwargs={},
        )
        neutral_processors = model._get_logits_processor(
            generation_config=neutral,
            input_ids_seq_length=1,
            encoder_input_ids=None,
            prefix_allowed_tokens_fn=None,
            logits_processor=LogitsProcessorList(),
            device="cuda:0",
            model_kwargs={},
        )
        inherited_processor_classes = [
            type(processor).__name__ for processor in inherited_processors
        ]
        neutral_processor_classes = [
            type(processor).__name__ for processor in neutral_processors
        ]
        if inherited_processor_classes != ["RepetitionPenaltyLogitsProcessor"]:
            raise RuntimeError(
                f"{role} inherited processor list mismatch: "
                + canonical_json(inherited_processor_classes)
            )
        if neutral_processor_classes:
            raise RuntimeError(
                f"{role} neutral processor list is nonempty: "
                + canonical_json(neutral_processor_classes)
            )
        record = {
            "role": role,
            "inherited_repetition_penalty": inherited.repetition_penalty,
            "expected_repetition_penalty": expected_penalty,
            "inherited_generation_mode": inherited_mode,
            "neutral_generation_mode": neutral_mode,
            "inherited_processor_classes": inherited_processor_classes,
            "neutral_processor_classes": neutral_processor_classes,
            "inherited_greedy_processor_fields": {
                name: getattr(inherited, name, None)
                for name in NEUTRAL_PROCESSOR_VALUES
            },
            "neutralized_processor_fields": {
                name: getattr(neutral, name, None)
                for name in NEUTRAL_PROCESSOR_VALUES
            },
            "inherited_sampling_fields_ignored_under_do_sample_false": {
                name: getattr(inherited, name, None)
                for name in NEUTRAL_SAMPLING_VALUES
            },
            "pass": True,
        }
        self.log("PROCESSOR_CONFIG", record)
        return record

    def run_cases(self) -> None:
        self.metrics["processor_configs"] = {}
        self.metrics["peak_allocated_gib_by_role"] = {}
        for role in ROLES:
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats()
            model = AutoModelForCausalLM.from_pretrained(
                self.snapshots[role],
                local_files_only=True,
                dtype=torch.float32,
                low_cpu_mem_usage=True,
                attn_implementation="sdpa",
            ).to("cuda:0")
            model.eval()
            if int(model.config.vocab_size) != EXPECTED_OUTPUT_ROWS:
                raise RuntimeError(f"{role} output row mismatch")
            processor_record = self.validate_inherited_processors(role, model)
            self.metrics["processor_configs"][role] = processor_record
            inherited_penalty = float(
                processor_record["inherited_repetition_penalty"]
            )

            for prompt_index, prompt in enumerate(self.manifest["prompts"]):
                private = prompt_ids(self.tokenizers[role], prompt["messages"])
                private_list = [int(value) for value in private[0].tolist()]
                started = time.perf_counter()
                path_a = handwritten_generate(
                    model, private, TOKENS_PER_PATH, repetition_penalty=None
                )
                ids_b = conventional_generate(
                    model, private, base_generate_config(model)
                )
                ids_c = conventional_generate(
                    model, private, neutral_generate_config(model)
                )
                path_d = handwritten_generate(
                    model,
                    private,
                    TOKENS_PER_PATH,
                    repetition_penalty=inherited_penalty,
                )
                elapsed = time.perf_counter() - started
                ids_a = path_a["ids"]
                ids_d = path_d["ids"]
                all_ids = ids_a + ids_b + ids_c + ids_d
                record = {
                    "case_index": prompt_index,
                    "prompt": prompt["name"],
                    "role": role,
                    "private_ids": private_list,
                    "private_ids_sha256": hashlib.sha256(
                        canonical_json(private_list).encode("utf-8")
                    ).hexdigest(),
                    "private_length": len(private_list),
                    "tokens_per_path": TOKENS_PER_PATH,
                    "paths": {
                        "A_raw_handwritten": ids_a,
                        "B_inherited_generate": ids_b,
                        "C_neutral_generate": ids_c,
                        "D_penalized_handwritten": ids_d,
                    },
                    "A_equals_C": ids_a == ids_c,
                    "B_equals_D": ids_b == ids_d,
                    "A_equals_B_diagnostic": ids_a == ids_b,
                    "A_C_first_difference": first_difference(ids_a, ids_c),
                    "B_D_first_difference": first_difference(ids_b, ids_d),
                    "A_B_first_difference_diagnostic": first_difference(
                        ids_a, ids_b
                    ),
                    "all_paths_have_64_tokens": all(
                        len(ids) == TOKENS_PER_PATH
                        for ids in (ids_a, ids_b, ids_c, ids_d)
                    ),
                    "all_selected_ids_valid": all(
                        0 <= token_id < EXPECTED_VALID_ROWS for token_id in all_ids
                    ),
                    "raw_A_selected_ids_valid": all(
                        0 <= token_id < EXPECTED_VALID_ROWS for token_id in ids_a
                    ),
                    "handwritten_cache_lengths_correct": (
                        path_a["final_cache_length"]
                        == path_a["expected_final_cache_length"]
                        and path_d["final_cache_length"]
                        == path_d["expected_final_cache_length"]
                    ),
                    "inherited_repetition_penalty": inherited_penalty,
                    "elapsed_seconds": elapsed,
                }
                self.metrics["cases"].append(record)
                self.log("CASE", record)
                del private
            self.metrics["peak_allocated_gib_by_role"][role] = (
                torch.cuda.max_memory_allocated() / 1024**3
            )
            del model
            gc.collect()
            torch.cuda.empty_cache()

    def grade(self) -> None:
        cases = self.metrics["cases"]
        case_count_pass = len(cases) == 16
        a_c_pass = case_count_pass and all(case["A_equals_C"] for case in cases)
        b_d_pass = case_count_pass and all(case["B_equals_D"] for case in cases)
        valid_pass = case_count_pass and all(
            case["all_paths_have_64_tokens"]
            and case["all_selected_ids_valid"]
            and case["raw_A_selected_ids_valid"]
            and case["handwritten_cache_lengths_correct"]
            for case in cases
        )
        processor_pass = set(self.metrics["processor_configs"]) == set(ROLES) and all(
            value["pass"] for value in self.metrics["processor_configs"].values()
        )
        reproducibility_pass = (
            self.metrics["paid_api_calls"] == 0
            and bool(self.metrics["frozen_file_hashes"])
            and self.metrics["prior_exp001"]["formal_verdict"] == "FAIL"
            and all(self.metrics["prior_exp001"]["unaffected_passes"].values())
            and self.metrics["prior_exp001"]["held_out_prompt_overlap_count"] == 0
            and all(
                self.metrics["prior_exp001"]["same_environment_checks"].values()
            )
            and all(
                value == "1"
                for key, value in self.metrics["environment"][
                    "offline_environment"
                ].items()
                if key != "CUBLAS_WORKSPACE_CONFIG"
            )
            and self.metrics["environment"]["offline_environment"][
                "CUBLAS_WORKSPACE_CONFIG"
            ]
            == ":4096:8"
        )
        pass_verdict = (
            case_count_pass
            and a_c_pass
            and b_d_pass
            and valid_pass
            and processor_pass
            and reproducibility_pass
        )
        self.metrics["criteria"] = {
            "case_count_16_pass": case_count_pass,
            "A_equals_C_all_cases": a_c_pass,
            "B_equals_D_all_cases": b_d_pass,
            "valid_ids_lengths_and_caches_pass": valid_pass,
            "processor_configuration_pass": processor_pass,
            "reproducibility_and_zero_api_pass": reproducibility_pass,
            "A_equals_B_diagnostic_cases": sum(
                case["A_equals_B_diagnostic"] for case in cases
            ),
            "A_differs_B_diagnostic_cases": sum(
                not case["A_equals_B_diagnostic"] for case in cases
            ),
            "combined_q0_authorization_requires_independent_audit": True,
            "exp001_formal_verdict_remains_fail": True,
        }
        self.metrics["verdict"] = "PASS" if pass_verdict else "FAIL"
        self.log(
            "FINAL_SUMMARY",
            {"criteria": self.metrics["criteria"], "verdict": self.metrics["verdict"]},
        )

    def run(self) -> int:
        self.log("EXP002_START", {"unix_time": time.time(), "seed": SEED})
        self.setup()
        self.run_cases()
        self.grade()
        self.write_metrics()
        self.log(
            "EXP002_END",
            {
                "verdict": self.metrics["verdict"],
                "wall_seconds": self.metrics["wall_seconds"],
                "metrics_path": str(METRICS_PATH),
            },
        )
        return 0 if self.metrics["verdict"] == "PASS" else 1


def timeout_handler(signum: int, frame: Any) -> None:
    raise TimeoutError(f"received signal {signum}")


def main() -> int:
    signal.signal(signal.SIGTERM, timeout_handler)
    experiment = Experiment()
    with RunCapture():
        try:
            return experiment.run()
        except BaseException as error:
            experiment.metrics["verdict"] = "FAIL"
            experiment.metrics["unhandled_exception"] = {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": traceback.format_exc(),
            }
            try:
                experiment.write_metrics()
            except BaseException as metrics_error:
                print(
                    "METRICS_WRITE_FAILURE "
                    + canonical_json(
                        {
                            "type": type(metrics_error).__name__,
                            "message": str(metrics_error),
                        }
                    ),
                    flush=True,
                )
            print(
                "UNHANDLED_EXCEPTION "
                + canonical_json(experiment.metrics["unhandled_exception"]),
                flush=True,
            )
            print("EXP002_END " + canonical_json({"verdict": "FAIL"}), flush=True)
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
