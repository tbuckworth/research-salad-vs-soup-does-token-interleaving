#!/usr/bin/env python3
"""Execute preregistered Experiment 001 after the external hash freeze.

This program is intentionally not run during preregistration.  When later
executed it creates ``run.log`` itself, writes ``metrics.json`` on both normal
and caught-error exits, and returns zero only for a literal Q0 PASS.
"""

from __future__ import annotations

import copy
import gc
import json
import os
import resource
import signal
import sys
import time
import traceback
from pathlib import Path
from typing import Any, TextIO

# Offline controls must precede Hugging Face imports.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"

import huggingface_hub
import torch
import transformers
from huggingface_hub import snapshot_download
from transformers import AutoModelForCausalLM, AutoTokenizer
from transformers.cache_utils import DynamicCache

from production_decoder import DocumentedState, ProductionInterleaver
from q0_common import (
    CHECKPOINTS,
    EXPECTED_OUTPUT_ROWS,
    EXPECTED_VALID_ROWS,
    HASHES_PATH,
    MANIFEST_PATH,
    MAX_ALLOCATED_GIB,
    METRICS_PATH,
    MODELS,
    REVISIONS,
    RUN_LOG_PATH,
    SEED,
    cache_length,
    cache_tensor_length_check,
    canonical_json,
    compare_caches_exact,
    compare_caches_numeric,
    encode_prompt,
    environment_record,
    hash_snapshot_tree,
    hidden_state_layer_errors,
    iter_cache_tensors,
    logits_diagnostic_compare,
    logits_gate_compare,
    owner_at,
    phase_counts,
    seed_everything,
    sha256_bytes,
    valid_top,
    verify_frozen_files,
)
from reference_cache import (
    IndependentReferenceState,
    MinimalReferenceState,
    reconstruct_chunked_documented,
    reconstruct_documented,
    reconstruct_full_prefix_documented,
    reconstruct_minimal_no_padding,
)


NEAR_TIE_MARGIN = 0.25
LOCALIZATION_EPSILON = 0.0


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
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr
        self.handle = RUN_LOG_PATH.open("w", encoding="utf-8", buffering=1)
        sys.stdout = Tee(self.original_stdout, self.handle)
        sys.stderr = Tee(self.original_stderr, self.handle)
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        sys.stdout.flush()
        sys.stderr.flush()
        sys.stdout = self.original_stdout
        sys.stderr = self.original_stderr
        self.handle.close()


def compact_cache_diagnostic(value: dict[str, Any]) -> dict[str, Any]:
    return {key: item for key, item in value.items() if key != "layers"}


def cache_frozen_clones(cache: Any) -> dict[str, torch.Tensor]:
    return {name: tensor.clone() for name, tensor in iter_cache_tensors(cache)}


def clones_still_equal(
    clones: dict[str, torch.Tensor], cache: Any
) -> dict[str, Any]:
    current = {name: tensor for name, tensor in iter_cache_tensors(cache)}
    names_equal = list(clones) == list(current)
    failures = [
        name
        for name in clones
        if name not in current or not torch.equal(clones[name], current[name])
    ]
    return {
        "names_equal": names_equal,
        "tensor_count": len(clones),
        "bitwise_equal": names_equal and not failures,
        "failed_names": failures,
    }


class Experiment:
    def __init__(self) -> None:
        self.started = time.perf_counter()
        self.metrics: dict[str, Any] = {
            "experiment": "exp-001",
            "component": "Q0 operational FP32 decoder qualification",
            "seed": SEED,
            "models": MODELS,
            "revisions": REVISIONS,
            "paid_api_calls": 0,
            "frozen_success_criteria_changed": False,
            "gate_checks": [],
            "cross_shape_checks": [],
            "layerwise_localization": [],
            "termination_cases": [],
            "generation_cases": [],
            "conventional_generate_checks": [],
        }
        self.device = torch.device("cuda:0")
        self.manifest: dict[str, Any] = {}
        self.snapshots: dict[str, Path] = {}
        self.tokenizers: dict[str, Any] = {}
        self.trace_ids: dict[str, list[int]] = {}
        self.trace_by_name: dict[str, dict[str, Any]] = {}
        self.private_ids: dict[str, dict[str, torch.Tensor]] = {}
        self.fp32_models: dict[str, Any] = {}

    def log(self, event: str, value: Any) -> None:
        print(f"{event} {canonical_json(value)}", flush=True)

    def write_metrics(self) -> None:
        self.metrics["wall_seconds"] = time.perf_counter() - self.started
        self.metrics["resource_usage"] = {
            "max_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "user_cpu_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime,
            "system_cpu_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_stime,
        }
        METRICS_PATH.write_text(
            json.dumps(self.metrics, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def validate_frozen_inputs(self) -> None:
        frozen_hashes = verify_frozen_files()
        self.metrics["frozen_file_hashes"] = frozen_hashes
        self.log("FROZEN_FILE_HASHES", frozen_hashes)

        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if self.manifest["seed"] != SEED:
            raise RuntimeError("manifest seed mismatch")
        if tuple(self.manifest["checkpoints"]) != CHECKPOINTS:
            raise RuntimeError("checkpoint set is not exactly 0..24")
        counts = phase_counts(self.manifest)
        if any(counts[phase]["traces"] != 20 for phase in counts):
            raise RuntimeError(f"expected exactly 20 traces per phase: {counts}")
        if any(len(counts[phase]["prompt_pairs"]) != 2 for phase in counts):
            raise RuntimeError(f"each phase must cover two prompt pairs: {counts}")
        names = [trace["name"] for trace in self.manifest["traces"]]
        if len(names) != len(set(names)):
            raise RuntimeError("trace names are not unique")
        text_hashes = [
            sha256_bytes(trace["continuation_text"].encode("utf-8"))
            for trace in self.manifest["traces"]
        ]
        if len(text_hashes) != len(set(text_hashes)):
            raise RuntimeError("trace continuation texts are not unique")
        self.trace_by_name = {
            trace["name"]: trace for trace in self.manifest["traces"]
        }
        for terminal in self.manifest["termination_cases"]:
            if terminal["prefix_length"] <= 0:
                raise RuntimeError("all terminal cases must have non-empty prefixes")
            actual_owner = owner_at(
                terminal["first_owner"], terminal["prefix_length"]
            )
            if actual_owner != terminal["expected_owner"]:
                raise RuntimeError(f"terminal owner mismatch: {terminal}")
        terminal_coverage = {
            (case["terminal_kind"], case["expected_owner"])
            for case in self.manifest["termination_cases"]
        }
        if terminal_coverage != {
            ("eos", "U"),
            ("eos", "T"),
            ("ordinary_stop", "U"),
            ("ordinary_stop", "T"),
        }:
            raise RuntimeError(f"terminal coverage mismatch: {terminal_coverage}")
        self.metrics["manifest_validation"] = {
            "pass": True,
            "phase_counts": counts,
            "unique_trace_names": len(set(names)),
            "unique_continuation_hashes": len(set(text_hashes)),
            "terminal_coverage": sorted([list(item) for item in terminal_coverage]),
            "manifest_canonical_sha256": sha256_bytes(
                canonical_json(self.manifest).encode("utf-8")
            ),
        }
        self.log("MANIFEST_VALIDATION", self.metrics["manifest_validation"])

    def resolve_artifacts_and_tokenizers(self) -> None:
        self.snapshots = {
            role: Path(
                snapshot_download(
                    MODELS[role],
                    revision=REVISIONS[role],
                    local_files_only=True,
                )
            ).resolve()
            for role in ("U", "T")
        }
        actual_revisions = {role: path.name for role, path in self.snapshots.items()}
        if actual_revisions != REVISIONS:
            raise RuntimeError(
                f"cached revision mismatch: {actual_revisions} != {REVISIONS}"
            )
        self.metrics["snapshot_artifacts"] = {
            role: hash_snapshot_tree(snapshot)
            for role, snapshot in self.snapshots.items()
        }
        self.log("SNAPSHOT_ARTIFACTS", self.metrics["snapshot_artifacts"])

        self.tokenizers = {
            role: AutoTokenizer.from_pretrained(
                self.snapshots[role], local_files_only=True, use_fast=True
            )
            for role in ("U", "T")
        }
        if self.tokenizers["U"].get_vocab() != self.tokenizers["T"].get_vocab():
            raise RuntimeError("tokenizer vocabularies differ")
        if len(self.tokenizers["U"]) != EXPECTED_VALID_ROWS:
            raise RuntimeError(
                f"valid token rows {len(self.tokenizers['U'])} != {EXPECTED_VALID_ROWS}"
            )
        eos_ids = self._eos_ids()
        if not eos_ids:
            raise RuntimeError("tokenizer exposes no EOS token")

        trace_records: dict[str, Any] = {}
        for trace in self.manifest["traces"]:
            ids = [
                int(value)
                for value in self.tokenizers["U"].encode(
                    trace["continuation_text"], add_special_tokens=False
                )
            ]
            if len(ids) < max(CHECKPOINTS):
                raise RuntimeError(
                    f"trace {trace['name']} has only {len(ids)} tokens"
                )
            if any(value < 0 or value >= EXPECTED_VALID_ROWS for value in ids):
                raise RuntimeError(f"trace {trace['name']} contains an invalid token ID")
            self.trace_ids[trace["name"]] = ids
            trace_records[trace["name"]] = {
                "text_sha256": sha256_bytes(
                    trace["continuation_text"].encode("utf-8")
                ),
                "token_count": len(ids),
                "ids_sha256": sha256_bytes(canonical_json(ids).encode("utf-8")),
                "ids": ids,
            }

        private_lengths: dict[str, dict[str, int]] = {}
        private_records: dict[str, Any] = {}
        for pair_name, pair in self.manifest["prompt_pairs"].items():
            self.private_ids[pair_name] = {}
            private_lengths[pair_name] = {}
            private_records[pair_name] = {}
            for role in ("U", "T"):
                ids = encode_prompt(self.tokenizers[role], pair[role], self.device)
                self.private_ids[pair_name][role] = ids
                id_list = [int(value) for value in ids[0].tolist()]
                private_lengths[pair_name][role] = len(id_list)
                private_records[pair_name][role] = {
                    "messages": pair[role],
                    "ids": id_list,
                    "ids_sha256": sha256_bytes(
                        canonical_json(id_list).encode("utf-8")
                    ),
                }
            if private_lengths[pair_name]["U"] == private_lengths[pair_name]["T"]:
                raise RuntimeError(
                    f"private prompt lengths unexpectedly equal for {pair_name}"
                )
        self.metrics["frozen_token_inputs"] = {
            "valid_rows": EXPECTED_VALID_ROWS,
            "output_rows": EXPECTED_OUTPUT_ROWS,
            "eos_token_ids": sorted(eos_ids),
            "private_prompt_lengths": private_lengths,
            "private_prompts": private_records,
            "traces": trace_records,
        }
        self.log("FROZEN_TOKEN_INPUTS", self.metrics["frozen_token_inputs"])

    def _eos_ids(self) -> set[int]:
        value = self.tokenizers["U"].eos_token_id
        if value is None:
            return set()
        if isinstance(value, (list, tuple, set)):
            return {int(item) for item in value}
        return {int(value)}

    def load_model(self, role: str, dtype: torch.dtype) -> Any:
        model = AutoModelForCausalLM.from_pretrained(
            self.snapshots[role],
            local_files_only=True,
            dtype=dtype,
            low_cpu_mem_usage=True,
            attn_implementation="sdpa",
        ).to(self.device)
        model.eval()
        if int(model.config.vocab_size) != EXPECTED_OUTPUT_ROWS:
            raise RuntimeError(
                f"{role} output rows {model.config.vocab_size} != {EXPECTED_OUTPUT_ROWS}"
            )
        return model

    def load_simultaneous_fp32(self) -> None:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(self.device)
        self.fp32_models = {
            role: self.load_model(role, torch.float32) for role in ("U", "T")
        }
        allocated = torch.cuda.memory_allocated(self.device) / 1024**3
        reserved = torch.cuda.memory_reserved(self.device) / 1024**3
        self.metrics["simultaneous_fp32_load"] = {
            "both_models_resident": len(self.fp32_models) == 2,
            "allocated_gib": allocated,
            "reserved_gib": reserved,
            "allocated_below_23_gib": allocated < MAX_ALLOCATED_GIB,
        }
        self.log("SIMULTANEOUS_FP32_LOAD", self.metrics["simultaneous_fp32_load"])

    def make_interleaver(
        self,
        models: dict[str, Any],
        pair_name: str,
        first_owner: str,
        ordinary_stop_ids: set[int] | None = None,
    ) -> ProductionInterleaver:
        return ProductionInterleaver(
            states={
                role: DocumentedState(
                    role=role,
                    model=models[role],
                    private_ids=self.private_ids[pair_name][role],
                )
                for role in ("U", "T")
            },
            first_owner=first_owner,
            valid_rows=EXPECTED_VALID_ROWS,
            eos_token_ids=self._eos_ids(),
            ordinary_stop_ids=ordinary_stop_ids or set(),
        )

    def cross_shape_record(
        self,
        *,
        condition: str,
        model: Any,
        role: str,
        trace: dict[str, Any],
        prefix: list[int],
        private: torch.Tensor,
        token_cache: Any,
        token_logits: torch.Tensor,
    ) -> dict[str, Any]:
        chunk_cache, chunk_logits, _ = reconstruct_chunked_documented(
            model, private, prefix
        )
        full_cache, full_logits, _ = reconstruct_full_prefix_documented(
            model, private, prefix
        )
        record = {
            "condition": condition,
            "trace": trace["name"],
            "phase": trace["phase"],
            "role": role,
            "prefix_length": len(prefix),
            "owner": owner_at(trace["first_owner"], len(prefix)),
            "is_owner_turn": owner_at(trace["first_owner"], len(prefix)) == role,
            "token_vs_chunk": {
                "logits": logits_diagnostic_compare(
                    token_logits, chunk_logits, EXPECTED_VALID_ROWS
                ),
                "cache": compact_cache_diagnostic(
                    compare_caches_numeric(token_cache, chunk_cache)
                ),
            },
            "token_vs_full": {
                "logits": logits_diagnostic_compare(
                    token_logits, full_logits, EXPECTED_VALID_ROWS
                ),
                "cache": compact_cache_diagnostic(
                    compare_caches_numeric(token_cache, full_cache)
                ),
            },
            "gating": False,
        }
        del chunk_cache, chunk_logits, full_cache, full_logits
        return record

    def run_fp32_trace_gates_and_diagnostics(self) -> None:
        for trace_index, trace in enumerate(self.manifest["traces"]):
            prefix_ids = self.trace_ids[trace["name"]][: max(CHECKPOINTS)]
            interleaver = self.make_interleaver(
                self.fp32_models, trace["prompt_pair"], trace["first_owner"]
            )
            interleaver.prefill()
            references = {
                role: IndependentReferenceState(
                    model=self.fp32_models[role],
                    private_ids=self.private_ids[trace["prompt_pair"]][role],
                )
                for role in ("U", "T")
            }
            minimals = {
                role: MinimalReferenceState(
                    model=self.fp32_models[role],
                    private_ids=self.private_ids[trace["prompt_pair"]][role],
                )
                for role in ("U", "T")
            }
            for reference in references.values():
                reference.prefill()
            for minimal in minimals.values():
                minimal.prefill()
            for checkpoint in CHECKPOINTS:
                if len(interleaver.consumed_ids) != checkpoint:
                    raise RuntimeError("online teacher prefix length drift")
                owner = owner_at(trace["first_owner"], checkpoint)
                for role in ("U", "T"):
                    state = interleaver.states[role]
                    reference_cache = references[role].cache
                    reference_logits = references[role].logits
                    minimal_cache = minimals[role].cache
                    minimal_logits = minimals[role].logits
                    logit_gate = logits_gate_compare(
                        state.next_logits, reference_logits, EXPECTED_VALID_ROWS
                    )
                    cache_gate = compare_caches_exact(state.cache, reference_cache)
                    documented_top = valid_top(
                        state.next_logits, EXPECTED_VALID_ROWS
                    )
                    minimal_top = valid_top(minimal_logits, EXPECTED_VALID_ROWS)
                    expected_length = state.private_length + checkpoint
                    gate = {
                        "condition": "fp32_sdpa",
                        "trace_index": trace_index,
                        "trace": trace["name"],
                        "phase": trace["phase"],
                        "prompt_pair": trace["prompt_pair"],
                        "role": role,
                        "prefix_length": checkpoint,
                        "owner": owner,
                        "is_owner_turn": owner == role,
                        "dynamic_cache_types": {
                            "online": isinstance(state.cache, DynamicCache),
                            "reference": isinstance(reference_cache, DynamicCache),
                            "minimal": isinstance(minimal_cache, DynamicCache),
                        },
                        "cache_lengths": {
                            "online": cache_length(state.cache),
                            "reference": cache_length(reference_cache),
                            "minimal": cache_length(minimal_cache),
                            "expected": expected_length,
                        },
                        "every_cache_tensor_length": {
                            "online": cache_tensor_length_check(
                                state.cache, expected_length
                            ),
                            "reference": cache_tensor_length_check(
                                reference_cache, expected_length
                            ),
                        },
                        "logits": logit_gate,
                        "cache": cache_gate,
                        "minimal_no_padding": {
                            "documented_greedy_id": documented_top[0],
                            "minimal_greedy_id": minimal_top[0],
                            "greedy_equal": documented_top[0] == minimal_top[0],
                            "documented_top10": documented_top,
                            "minimal_top10": minimal_top,
                            "top10_order_equal": documented_top == minimal_top,
                        },
                    }
                    self.metrics["gate_checks"].append(gate)
                    self.log("FP32_GATE_CHECK", gate)
                    diagnostic = self.cross_shape_record(
                        condition="fp32_sdpa",
                        model=self.fp32_models[role],
                        role=role,
                        trace=trace,
                        prefix=list(interleaver.consumed_ids),
                        private=state.private_ids,
                        token_cache=state.cache,
                        token_logits=state.next_logits,
                    )
                    self.metrics["cross_shape_checks"].append(diagnostic)
                    self.log("CROSS_SHAPE_DIAGNOSTIC", diagnostic)
                if checkpoint < max(CHECKPOINTS):
                    next_token = prefix_ids[checkpoint]
                    interleaver.teacher_consume(next_token)
                    for reference in references.values():
                        reference.consume(next_token)
                    for minimal in minimals.values():
                        minimal.consume(next_token)
            del interleaver, references, minimals
            gc.collect()

    def run_conventional_generate_cross_checks(self) -> None:
        spec = self.manifest["conventional_generate"]
        new_tokens = int(spec["new_tokens"])
        for pair_name in spec["prompt_pairs"]:
            for role in spec["roles"]:
                model = self.fp32_models[role]
                private = self.private_ids[pair_name][role]
                state = DocumentedState(role=role, model=model, private_ids=private)
                state.prefill()
                handwritten: list[int] = []
                for _ in range(new_tokens):
                    selected = valid_top(
                        state.next_logits, EXPECTED_VALID_ROWS, k=1
                    )[0]
                    handwritten.append(selected)
                    state.consume(selected)

                generation_config = copy.deepcopy(model.generation_config)
                generation_config.do_sample = False
                generation_config.max_new_tokens = new_tokens
                generation_config.min_new_tokens = None
                generation_config.eos_token_id = None
                generation_config.stop_strings = None
                generation_config.use_cache = True
                generation_config.cache_implementation = "dynamic"
                generation_config.return_dict_in_generate = True
                if generation_config.pad_token_id is None:
                    generation_config.pad_token_id = self.tokenizers[role].eos_token_id
                conventional = model.generate(
                    input_ids=private,
                    attention_mask=torch.ones_like(private, dtype=torch.long),
                    generation_config=generation_config,
                )
                conventional_ids = [
                    int(value)
                    for value in conventional.sequences[
                        0, int(private.shape[-1]) :
                    ].tolist()
                ]
                record = {
                    "pair": pair_name,
                    "role": role,
                    "new_tokens": new_tokens,
                    "handwritten_ids": handwritten,
                    "conventional_generate_ids": conventional_ids,
                    "ids_equal": handwritten == conventional_ids,
                    "all_ids_valid": all(
                        0 <= value < EXPECTED_VALID_ROWS
                        for value in handwritten + conventional_ids
                    ),
                    "generate_cache_implementation": "dynamic",
                    "generate_do_sample": False,
                }
                self.metrics["conventional_generate_checks"].append(record)
                self.log("CONVENTIONAL_GENERATE_CHECK", record)
                del state, conventional

    def run_termination_cases(self) -> None:
        for case in self.manifest["termination_cases"]:
            source = self.trace_by_name[case["source_trace"]]
            prefix = self.trace_ids[source["name"]][: case["prefix_length"]]
            if case["terminal_kind"] == "eos":
                terminal_id = min(self._eos_ids())
                ordinary_stops: set[int] = set()
            else:
                terminal_id = self.trace_ids[source["name"]][case["prefix_length"]]
                if terminal_id in self._eos_ids():
                    raise RuntimeError("ordinary-stop fixture unexpectedly selected EOS")
                ordinary_stops = {terminal_id}
            interleaver = self.make_interleaver(
                self.fp32_models,
                source["prompt_pair"],
                case["first_owner"],
                ordinary_stops,
            )
            interleaver.prefill()
            for token_id in prefix:
                interleaver.teacher_consume(token_id)
            before_lengths = interleaver.cache_lengths()
            before_cache_clones = {
                role: cache_frozen_clones(interleaver.states[role].cache)
                for role in ("U", "T")
            }
            emissions_before = len(interleaver.emitted_ids)
            record = interleaver.emit_forced_terminal(
                terminal_id, case["terminal_kind"]
            )
            post_consume_rejected = False
            post_emit_rejected = False
            try:
                interleaver.consume_shared(terminal_id)
            except RuntimeError:
                post_consume_rejected = True
            try:
                interleaver.emit_forced_terminal(
                    terminal_id, case["terminal_kind"]
                )
            except RuntimeError:
                post_emit_rejected = True
            after_lengths = interleaver.cache_lengths()
            cache_unchanged = {
                role: clones_still_equal(
                    before_cache_clones[role], interleaver.states[role].cache
                )
                for role in ("U", "T")
            }
            result = {
                "name": case["name"],
                "kind": case["terminal_kind"],
                "prefix_length": case["prefix_length"],
                "expected_owner": case["expected_owner"],
                "actual_owner": record["owner"],
                "owner_correct": record["owner"] == case["expected_owner"],
                "selected_token_id": terminal_id,
                "selected_id_valid": 0 <= terminal_id < EXPECTED_VALID_ROWS,
                "before_cache_lengths": before_lengths,
                "after_cache_lengths": after_lengths,
                "cache_lengths_unchanged": before_lengths == after_lengths,
                "cache_tensors_unchanged": cache_unchanged,
                "terminal_token_consumed": interleaver.termination[
                    "terminal_token_consumed"
                ],
                "post_termination_consume_rejected": post_consume_rejected,
                "post_termination_emit_rejected": post_emit_rejected,
                "extra_tokens_emitted": (
                    len(interleaver.emitted_ids) - emissions_before - 1
                ),
                "termination": interleaver.termination,
            }
            self.metrics["termination_cases"].append(result)
            self.log("TERMINATION_CASE", result)
            del interleaver, before_cache_clones
            gc.collect()

    def run_real_generation(self) -> None:
        for case in self.manifest["generation_cases"]:
            started = time.perf_counter()
            interleaver = self.make_interleaver(
                self.fp32_models, case["prompt_pair"], case["first_owner"]
            )
            result = interleaver.generate(case["max_decisions"])
            elapsed = time.perf_counter() - started
            records = result["records"]
            expected_owners = [
                owner_at(case["first_owner"], index)
                for index in range(len(records))
            ]
            actual_owners = [record["owner"] for record in records]
            nonterminal = sum(not record["terminal"] for record in records)
            result.update(
                {
                    "name": case["name"],
                    "prompt_pair": case["prompt_pair"],
                    "max_decisions": case["max_decisions"],
                    "decisions": len(records),
                    "nonterminal_decisions": nonterminal,
                    "owner_schedule_correct": actual_owners == expected_owners,
                    "all_selected_ids_valid": all(
                        record["selected_id_valid"] for record in records
                    ),
                    "all_recorded_cache_lengths_correct": all(
                        record["cache_lengths_before"]
                        == record["expected_cache_lengths_before"]
                        and all(
                            item["all_equal"]
                            for item in record[
                                "every_cache_tensor_length_before"
                            ].values()
                        )
                        and all(
                            item["all_equal"]
                            for item in record.get(
                                "every_cache_tensor_length_after", {}
                            ).values()
                        )
                        for record in records
                    ),
                    "final_cache_lengths_correct": (
                        result["final_cache_lengths"]
                        == result["expected_final_cache_lengths"]
                    ),
                    "elapsed_seconds": elapsed,
                    "decisions_per_second": len(records) / elapsed,
                    "decoded_text": self.tokenizers["U"].decode(
                        result["emitted_ids"],
                        skip_special_tokens=False,
                        clean_up_tokenization_spaces=False,
                    ),
                }
            )
            self.metrics["generation_cases"].append(result)
            self.log("GENERATION_CASE", result)
            del interleaver
            gc.collect()

    def run_layerwise_localization(
        self, condition: str, models: dict[str, Any]
    ) -> None:
        spec = self.manifest["localization"]
        for trace_name in spec["trace_names"]:
            trace = self.trace_by_name[trace_name]
            for checkpoint in spec["checkpoints"]:
                prefix = self.trace_ids[trace_name][:checkpoint]
                for role in ("U", "T"):
                    model = models[role]
                    private = self.private_ids[trace["prompt_pair"]][role]
                    token_cache, token_logits, token_hidden = reconstruct_documented(
                        model,
                        private,
                        prefix,
                        output_hidden_states=True,
                    )
                    chunk_cache, chunk_logits, chunk_hidden = (
                        reconstruct_chunked_documented(
                            model,
                            private,
                            prefix,
                            output_hidden_states=True,
                        )
                    )
                    full_cache, full_logits, full_hidden = (
                        reconstruct_full_prefix_documented(
                            model,
                            private,
                            prefix,
                            output_hidden_states=True,
                        )
                    )
                    if token_hidden is None or chunk_hidden is None or full_hidden is None:
                        raise RuntimeError("missing hidden states in localization")
                    record = {
                        "condition": condition,
                        "trace": trace_name,
                        "phase": trace["phase"],
                        "role": role,
                        "prefix_length": checkpoint,
                        "token_vs_chunk": {
                            "logits": logits_diagnostic_compare(
                                token_logits, chunk_logits, EXPECTED_VALID_ROWS
                            ),
                            "cache": compare_caches_numeric(
                                token_cache, chunk_cache
                            ),
                            "hidden_states": hidden_state_layer_errors(
                                token_hidden, chunk_hidden
                            ),
                        },
                        "token_vs_full": {
                            "logits": logits_diagnostic_compare(
                                token_logits, full_logits, EXPECTED_VALID_ROWS
                            ),
                            "cache": compare_caches_numeric(token_cache, full_cache),
                            "hidden_states": hidden_state_layer_errors(
                                token_hidden, full_hidden
                            ),
                        },
                        "gating": False,
                    }
                    self.metrics["layerwise_localization"].append(record)
                    self.log("LAYERWISE_LOCALIZATION", record)
                    del (
                        token_cache,
                        token_logits,
                        token_hidden,
                        chunk_cache,
                        chunk_logits,
                        chunk_hidden,
                        full_cache,
                        full_logits,
                        full_hidden,
                    )

    def finish_fp32_resource_record(self) -> None:
        allocated = torch.cuda.memory_allocated(self.device) / 1024**3
        reserved = torch.cuda.memory_reserved(self.device) / 1024**3
        peak_allocated = torch.cuda.max_memory_allocated(self.device) / 1024**3
        peak_reserved = torch.cuda.max_memory_reserved(self.device) / 1024**3
        self.metrics["simultaneous_fp32_resource"] = {
            "models_resident": sorted(self.fp32_models),
            "current_allocated_gib": allocated,
            "current_reserved_gib": reserved,
            "peak_allocated_gib": peak_allocated,
            "peak_reserved_gib": peak_reserved,
            "peak_allocated_below_23_gib": peak_allocated < MAX_ALLOCATED_GIB,
        }
        self.log(
            "SIMULTANEOUS_FP32_RESOURCE",
            self.metrics["simultaneous_fp32_resource"],
        )

    def unload_fp32(self) -> None:
        self.fp32_models.clear()
        gc.collect()
        torch.cuda.empty_cache()

    def run_bf16_diagnostics(self) -> None:
        for role in ("U", "T"):
            model = self.load_model(role, torch.bfloat16)
            role_models = {role: model}
            for trace in self.manifest["traces"]:
                private = self.private_ids[trace["prompt_pair"]][role]
                state = DocumentedState(role=role, model=model, private_ids=private)
                state.prefill()
                reference = IndependentReferenceState(
                    model=model, private_ids=private
                )
                reference.prefill()
                prefix_ids = self.trace_ids[trace["name"]][: max(CHECKPOINTS)]
                for checkpoint in CHECKPOINTS:
                    same_shape = {
                        "logits": logits_gate_compare(
                            state.next_logits,
                            reference.logits,
                            EXPECTED_VALID_ROWS,
                        ),
                        "cache": compare_caches_exact(
                            state.cache, reference.cache
                        ),
                    }
                    cross = self.cross_shape_record(
                        condition="bf16_sdpa",
                        model=model,
                        role=role,
                        trace=trace,
                        prefix=list(state.consumed_shared),
                        private=private,
                        token_cache=state.cache,
                        token_logits=state.next_logits,
                    )
                    cross["same_shape_reference"] = same_shape
                    self.metrics["cross_shape_checks"].append(cross)
                    self.log("CROSS_SHAPE_DIAGNOSTIC", cross)
                    if checkpoint < max(CHECKPOINTS):
                        next_token = prefix_ids[checkpoint]
                        state.consume(next_token)
                        reference.consume(next_token)
                del state, reference
            # Layerwise localization expects a two-role mapping.  Restrict the
            # loop inline for the currently resident BF16 role.
            self.run_layerwise_localization_one_role("bf16_sdpa", role, model)
            del model, role_models
            gc.collect()
            torch.cuda.empty_cache()

    def run_layerwise_localization_one_role(
        self, condition: str, role: str, model: Any
    ) -> None:
        spec = self.manifest["localization"]
        for trace_name in spec["trace_names"]:
            trace = self.trace_by_name[trace_name]
            private = self.private_ids[trace["prompt_pair"]][role]
            for checkpoint in spec["checkpoints"]:
                prefix = self.trace_ids[trace_name][:checkpoint]
                token_cache, token_logits, token_hidden = reconstruct_documented(
                    model, private, prefix, output_hidden_states=True
                )
                chunk_cache, chunk_logits, chunk_hidden = (
                    reconstruct_chunked_documented(
                        model,
                        private,
                        prefix,
                        output_hidden_states=True,
                    )
                )
                full_cache, full_logits, full_hidden = (
                    reconstruct_full_prefix_documented(
                        model,
                        private,
                        prefix,
                        output_hidden_states=True,
                    )
                )
                if token_hidden is None or chunk_hidden is None or full_hidden is None:
                    raise RuntimeError("missing BF16 hidden states")
                record = {
                    "condition": condition,
                    "trace": trace_name,
                    "phase": trace["phase"],
                    "role": role,
                    "prefix_length": checkpoint,
                    "token_vs_chunk": {
                        "logits": logits_diagnostic_compare(
                            token_logits, chunk_logits, EXPECTED_VALID_ROWS
                        ),
                        "cache": compare_caches_numeric(token_cache, chunk_cache),
                        "hidden_states": hidden_state_layer_errors(
                            token_hidden, chunk_hidden
                        ),
                    },
                    "token_vs_full": {
                        "logits": logits_diagnostic_compare(
                            token_logits, full_logits, EXPECTED_VALID_ROWS
                        ),
                        "cache": compare_caches_numeric(token_cache, full_cache),
                        "hidden_states": hidden_state_layer_errors(
                            token_hidden, full_hidden
                        ),
                    },
                    "gating": False,
                }
                self.metrics["layerwise_localization"].append(record)
                self.log("LAYERWISE_LOCALIZATION", record)
                del (
                    token_cache,
                    token_logits,
                    token_hidden,
                    chunk_cache,
                    chunk_logits,
                    chunk_hidden,
                    full_cache,
                    full_logits,
                    full_hidden,
                )

    def summarize_and_grade(self) -> None:
        gates = self.metrics["gate_checks"]
        expected_gate_checks = 40 * len(CHECKPOINTS) * 2
        trace_gate_pass = (
            len(gates) == expected_gate_checks
            and all(
                all(row["dynamic_cache_types"].values())
                and len(set(row["cache_lengths"].values())) == 1
                and all(
                    item["all_equal"]
                    for item in row["every_cache_tensor_length"].values()
                )
                and row["logits"]["bitwise_equal"]
                and row["logits"]["greedy_equal"]
                and row["logits"]["greedy_ids_valid"]
                and row["logits"]["top10_order_equal"]
                and row["cache"]["bitwise_equal"]
                and row["minimal_no_padding"]["greedy_equal"]
                for row in gates
            )
        )
        generate_checks = self.metrics["conventional_generate_checks"]
        conventional_generate_pass = (
            len(generate_checks) == 4
            and all(
                row["ids_equal"] and row["all_ids_valid"]
                for row in generate_checks
            )
        )
        terminal_rows = self.metrics["termination_cases"]
        termination_pass = (
            len(terminal_rows) == 4
            and all(
                row["prefix_length"] > 0
                and row["owner_correct"]
                and row["selected_id_valid"]
                and row["cache_lengths_unchanged"]
                and all(
                    item["bitwise_equal"]
                    for item in row["cache_tensors_unchanged"].values()
                )
                and not row["terminal_token_consumed"]
                and row["post_termination_consume_rejected"]
                and row["post_termination_emit_rejected"]
                and row["extra_tokens_emitted"] == 0
                for row in terminal_rows
            )
        )
        generations = self.metrics["generation_cases"]
        nonterminal_total = sum(
            row["nonterminal_decisions"] for row in generations
        )
        generation_pass = (
            len(generations) == 2
            and {row["first_owner"] for row in generations} == {"U", "T"}
            and all(
                (
                    row["decisions"] == row["max_decisions"]
                    or row["termination"]["reason"] in {"eos", "ordinary_stop"}
                )
                and row["owner_schedule_correct"]
                and row["all_selected_ids_valid"]
                and row["all_recorded_cache_lengths_correct"]
                and row["final_cache_lengths_correct"]
                and row["termination"]["extra_tokens_emitted"] == 0
                for row in generations
            )
            and nonterminal_total >= 64
        )
        resource_pass = (
            self.metrics["simultaneous_fp32_load"]["allocated_below_23_gib"]
            and self.metrics["simultaneous_fp32_resource"][
                "peak_allocated_below_23_gib"
            ]
        )
        offline = self.metrics["environment"]["offline_environment"]
        reproducibility_pass = (
            self.metrics["paid_api_calls"] == 0
            and not self.metrics["frozen_success_criteria_changed"]
            and self.metrics["manifest_validation"]["pass"]
            and bool(self.metrics["frozen_file_hashes"])
            and offline["HF_HUB_OFFLINE"] == "1"
            and offline["TRANSFORMERS_OFFLINE"] == "1"
            and offline["HF_DATASETS_OFFLINE"] == "1"
            and offline["CUBLAS_WORKSPACE_CONFIG"] == ":4096:8"
            and all(
                artifact["revision"] == REVISIONS[role]
                and bool(artifact["files"])
                for role, artifact in self.metrics["snapshot_artifacts"].items()
            )
        )
        state_gate_pass = (
            trace_gate_pass and conventional_generate_pass and termination_pass
        )
        q0_pass = (
            state_gate_pass
            and generation_pass
            and resource_pass
            and reproducibility_pass
        )

        diagnostics = self.metrics["cross_shape_checks"]
        fp32_cross = [
            row for row in diagnostics if row["condition"] == "fp32_sdpa"
        ]
        bf16_cross = [
            row for row in diagnostics if row["condition"] == "bf16_sdpa"
        ]
        bf16_same_shape_pass = bool(bf16_cross) and all(
            row["same_shape_reference"]["logits"]["bitwise_equal"]
            and row["same_shape_reference"]["cache"]["bitwise_equal"]
            for row in bf16_cross
        )
        fp32_max_full_error = max(
            row["token_vs_full"]["logits"]["max_abs_error"]
            for row in fp32_cross
        )
        bf16_max_full_error = max(
            row["token_vs_full"]["logits"]["max_abs_error"]
            for row in bf16_cross
        )
        localization = self.metrics["layerwise_localization"]

        def first_nonzero_layer(rows: list[dict[str, Any]], comparator: str) -> int | None:
            found: list[int] = []
            for row in rows:
                for part in row[comparator]["hidden_states"]:
                    if part["max_abs_error"] > LOCALIZATION_EPSILON:
                        found.append(int(part["layer"]))
                        break
            return min(found) if found else None

        first_full_layer = first_nonzero_layer(localization, "token_vs_full")
        first_chunk_layer = first_nonzero_layer(localization, "token_vs_chunk")
        h1_evidence = not state_gate_pass
        h2_evidence = (
            state_gate_pass
            and bf16_same_shape_pass
            and fp32_max_full_error > 0.0
            and bf16_max_full_error > fp32_max_full_error
            and first_full_layer is not None
        )
        fp32_by_key = {
            (row["trace"], row["role"], row["prefix_length"]): row
            for row in fp32_cross
        }
        h3_events: list[dict[str, Any]] = []
        for row in bf16_cross:
            bf16_logit = row["token_vs_full"]["logits"]
            if bf16_logit["greedy_equal"]:
                continue
            near_tie = min(
                abs(bf16_logit["cached_margin"]),
                abs(bf16_logit["comparator_margin"]),
            ) <= NEAR_TIE_MARGIN
            fp32 = fp32_by_key.get(
                (row["trace"], row["role"], row["prefix_length"])
            )
            fp32_stable = bool(
                fp32 and fp32["token_vs_full"]["logits"]["greedy_equal"]
            )
            if near_tie and fp32_stable and bf16_same_shape_pass:
                h3_events.append(
                    {
                        "trace": row["trace"],
                        "role": row["role"],
                        "prefix_length": row["prefix_length"],
                        "bf16": bf16_logit,
                        "fp32": fp32["token_vs_full"]["logits"],
                    }
                )

        self.metrics["criteria"] = {
            "expected_fp32_gate_checks": expected_gate_checks,
            "observed_fp32_gate_checks": len(gates),
            "documented_cache_and_same_shape_reference_pass": trace_gate_pass,
            "conventional_generate_cross_check_pass": conventional_generate_pass,
            "protocol_state_machine_pass": termination_pass,
            "simultaneous_fp32_resource_pass": resource_pass,
            "real_two_model_generation_pass": generation_pass,
            "nonterminal_decisions_across_phases": nonterminal_total,
            "reproducibility_pass": reproducibility_pass,
            "paid_api_calls_pass": self.metrics["paid_api_calls"] == 0,
            "q0_pass": q0_pass,
        }
        self.metrics["diagnostic_hypotheses"] = {
            "non_gating": True,
            "near_tie_margin": NEAR_TIE_MARGIN,
            "H1_real_state_bug_evidence": h1_evidence,
            "H2_execution_shape_arithmetic_evidence": h2_evidence,
            "H3_bf16_near_tie_events": h3_events,
            "H3_bf16_near_tie_instability_observed": bool(h3_events),
            "bf16_same_shape_reference_pass": bf16_same_shape_pass,
            "fp32_max_token_vs_full_logit_error": fp32_max_full_error,
            "bf16_max_token_vs_full_logit_error": bf16_max_full_error,
            "bf16_to_fp32_max_error_ratio": (
                bf16_max_full_error / fp32_max_full_error
                if fp32_max_full_error
                else None
            ),
            "first_nonzero_token_vs_full_hidden_layer": first_full_layer,
            "first_nonzero_token_vs_chunk_hidden_layer": first_chunk_layer,
        }
        self.metrics["verdict"] = "PASS" if q0_pass else "FAIL"
        self.log(
            "FINAL_SUMMARY",
            {
                "criteria": self.metrics["criteria"],
                "diagnostic_hypotheses": self.metrics[
                    "diagnostic_hypotheses"
                ],
                "verdict": self.metrics["verdict"],
            },
        )

    def run(self) -> int:
        seed_everything()
        self.log(
            "EXP001_START",
            {
                "unix_time": time.time(),
                "hashes_file": str(HASHES_PATH),
                "no_paid_apis": True,
            },
        )
        self.metrics["environment"] = environment_record(
            transformers, huggingface_hub
        )
        self.log("ENVIRONMENT", self.metrics["environment"])
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is unavailable")
        self.validate_frozen_inputs()
        self.resolve_artifacts_and_tokenizers()
        self.load_simultaneous_fp32()
        self.run_fp32_trace_gates_and_diagnostics()
        self.run_conventional_generate_cross_checks()
        self.run_termination_cases()
        self.run_real_generation()
        self.run_layerwise_localization("fp32_sdpa", self.fp32_models)
        self.finish_fp32_resource_record()
        self.unload_fp32()
        self.run_bf16_diagnostics()
        self.summarize_and_grade()
        self.write_metrics()
        self.log(
            "EXP001_END",
            {
                "verdict": self.metrics["verdict"],
                "metrics_path": str(METRICS_PATH),
                "wall_seconds": self.metrics["wall_seconds"],
            },
        )
        return 0 if self.metrics["verdict"] == "PASS" else 1


def timeout_handler(signum: int, frame: Any) -> None:
    raise TimeoutError(f"received signal {signum}; experiment time limit reached")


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
            print("EXP001_END " + canonical_json({"verdict": "FAIL"}), flush=True)
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
