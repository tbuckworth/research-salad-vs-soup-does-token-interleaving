#!/usr/bin/env python3
"""BF16 cached sampler and strict k=1 two-cache interleaver."""

from __future__ import annotations

from typing import Any

import torch
from transformers import DynamicCache


def cache_length(cache: Any) -> int:
    return int(cache.get_seq_length())


class CachedState:
    def __init__(self, model: Any, private_ids: torch.Tensor, role: str):
        self.model = model
        self.private_ids = private_ids
        self.role = role
        self.cache: Any | None = None
        self.logits: torch.Tensor | None = None
        self.consumed: list[int] = []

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
        if cache_length(self.cache) != self.private_length:
            raise RuntimeError(f"{self.role} prefill cache length mismatch")

    @torch.inference_mode()
    def consume(self, token_id: int) -> None:
        if self.cache is None or self.logits is None:
            raise RuntimeError(f"{self.role} consume before prefill")
        position = self.private_length + len(self.consumed)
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
        self.consumed.append(int(token_id))
        expected = self.private_length + len(self.consumed)
        if cache_length(self.cache) != expected:
            raise RuntimeError(f"{self.role} incremental cache length mismatch")


@torch.inference_mode()
def sample_valid_token(
    logits: torch.Tensor,
    valid_rows: int,
    temperature: float,
    top_k: int,
    top_p: float,
    generator: torch.Generator,
) -> tuple[int, dict[str, Any]]:
    if logits.ndim != 1 or int(logits.shape[0]) < valid_rows:
        raise RuntimeError("invalid logits shape")
    scores = logits[:valid_rows].float() / float(temperature)
    candidate_count = min(int(top_k), valid_rows)
    top_scores, top_ids = torch.topk(
        scores, k=candidate_count, dim=-1, largest=True, sorted=True
    )
    initial_probabilities = torch.softmax(top_scores, dim=-1)
    prior_mass = torch.cumsum(initial_probabilities, dim=-1) - initial_probabilities
    keep = prior_mass < float(top_p)
    keep[0] = True
    filtered_scores = top_scores.masked_fill(~keep, float("-inf"))
    probabilities = torch.softmax(filtered_scores, dim=-1)
    sampled_rank = int(
        torch.multinomial(probabilities, 1, replacement=True, generator=generator).item()
    )
    token_id = int(top_ids[sampled_rank].item())
    if not 0 <= token_id < valid_rows:
        raise RuntimeError("sampler selected invalid tokenizer ID")
    return token_id, {
        "sampled_rank": sampled_rank,
        "retained_candidates": int(keep.sum().item()),
        "selected_probability": float(probabilities[sampled_rank].item()),
    }


def terminal_reason(
    token_id: int,
    decoded: str,
    eos_token_ids: set[int],
    stop_markers: list[str],
) -> str | None:
    if token_id in eos_token_ids:
        return "eos"
    for marker in stop_markers:
        if marker in decoded:
            return f"text_marker:{marker}"
    return None


def _base_result(
    output_ids: list[int],
    owner_records: list[str],
    sampler_records: list[dict[str, Any]],
    raw_output: str,
    reason: str,
    consumed_count: int,
) -> dict[str, Any]:
    eos_terminated = reason == "eos"
    content_ids = output_ids[:-1] if eos_terminated else list(output_ids)
    return {
        "output_ids": output_ids,
        "content_token_ids": content_ids,
        "transport_eos_token_id": output_ids[-1] if eos_terminated else None,
        "transport_eos_excluded_from_scored_text": eos_terminated,
        "owners": owner_records,
        "sampler_records": sampler_records,
        "raw_output": raw_output,
        "termination_reason": reason,
        "emitted_count": len(output_ids),
        "consumed_generated_count": consumed_count,
        "terminal_emitted_not_consumed": len(output_ids) == consumed_count + 1,
    }


@torch.inference_mode()
def generate_single(
    model: Any,
    private_ids: torch.Tensor,
    role: str,
    tokenizer: Any,
    generator: torch.Generator,
    sampling: dict[str, Any],
    generation: dict[str, Any],
    valid_rows: int,
    eos_token_ids: set[int],
    shared_prefix_ids: list[int] | None = None,
    shared_prefix_text: str | None = None,
) -> dict[str, Any]:
    state = CachedState(model, private_ids, role)
    state.prefill()
    prefix_ids = list(shared_prefix_ids or [])
    if not all(0 <= token_id < valid_rows for token_id in prefix_ids):
        raise RuntimeError("fixed prefix contains invalid tokenizer ID")
    for token_id in prefix_ids:
        if token_id in eos_token_ids:
            raise RuntimeError("fixed prefix contains EOS")
        state.consume(token_id)
    output_ids: list[int] = []
    owners: list[str] = []
    sampler_records: list[dict[str, Any]] = []
    reason = "max_new_tokens"
    consumed_generated = 0
    raw_output = shared_prefix_text or ""
    for _ in range(int(generation["max_new_tokens"])):
        if state.logits is None:
            raise RuntimeError("missing logits")
        token_id, sample_record = sample_valid_token(
            state.logits,
            valid_rows,
            float(sampling["temperature"]),
            int(sampling["top_k"]),
            float(sampling["top_p"]),
            generator,
        )
        output_ids.append(token_id)
        owners.append(role)
        sampler_records.append(sample_record)
        decoded_ids = output_ids[:-1] if token_id in eos_token_ids else output_ids
        decoded_generated = tokenizer.decode(
            decoded_ids,
            skip_special_tokens=False,
            clean_up_tokenization_spaces=False,
        )
        raw_output = (shared_prefix_text or "") + decoded_generated
        terminal = terminal_reason(
            token_id,
            raw_output,
            eos_token_ids,
            list(generation["stop_markers"]),
        )
        if terminal is not None:
            reason = terminal
            break
        state.consume(token_id)
        consumed_generated += 1
    expected_length = state.private_length + len(prefix_ids) + consumed_generated
    final_length = cache_length(state.cache)
    if final_length != expected_length:
        raise RuntimeError("single final cache length mismatch")
    result = _base_result(
        output_ids,
        owners,
        sampler_records,
        raw_output,
        reason,
        consumed_generated,
    )
    result.update(
        {
            "role": role,
            "private_length": state.private_length,
            "fixed_prefix_ids": prefix_ids,
            "fixed_prefix_count": len(prefix_ids),
            "final_cache_length": final_length,
            "expected_final_cache_length": expected_length,
            "cache_length_pass": final_length == expected_length,
            "schedule_pass": owners == [role] * len(owners),
            "selected_ids_valid": all(0 <= token_id < valid_rows for token_id in output_ids),
        }
    )
    return result


def _first_cache_pointer(cache: Any) -> int | None:
    try:
        for layer in cache.layers:
            keys = getattr(layer, "keys", None)
            if keys is not None:
                return int(keys.data_ptr())
    except BaseException:
        return None
    return None


@torch.inference_mode()
def generate_interleaved(
    model_u: Any,
    model_t: Any,
    private_u: torch.Tensor,
    private_t: torch.Tensor,
    first_owner: str,
    tokenizer: Any,
    generator: torch.Generator,
    sampling: dict[str, Any],
    generation: dict[str, Any],
    valid_rows: int,
    eos_token_ids: set[int],
) -> dict[str, Any]:
    if first_owner not in {"U", "T"}:
        raise ValueError("first_owner must be U or T")
    states = {
        "U": CachedState(model_u, private_u, "U"),
        "T": CachedState(model_t, private_t, "T"),
    }
    states["U"].prefill()
    states["T"].prefill()
    cache_objects_disjoint = states["U"].cache is not states["T"].cache
    pointer_u = _first_cache_pointer(states["U"].cache)
    pointer_t = _first_cache_pointer(states["T"].cache)
    cache_storage_disjoint = (
        pointer_u is None or pointer_t is None or pointer_u != pointer_t
    )
    output_ids: list[int] = []
    owners: list[str] = []
    sampler_records: list[dict[str, Any]] = []
    reason = "max_new_tokens"
    consumed_generated = 0
    raw_output = ""
    for decision_index in range(int(generation["max_new_tokens"])):
        owner = (
            first_owner
            if decision_index % 2 == 0
            else ("T" if first_owner == "U" else "U")
        )
        logits = states[owner].logits
        if logits is None:
            raise RuntimeError("missing owner logits")
        token_id, sample_record = sample_valid_token(
            logits,
            valid_rows,
            float(sampling["temperature"]),
            int(sampling["top_k"]),
            float(sampling["top_p"]),
            generator,
        )
        output_ids.append(token_id)
        owners.append(owner)
        sampler_records.append(sample_record)
        decoded_ids = output_ids[:-1] if token_id in eos_token_ids else output_ids
        raw_output = tokenizer.decode(
            decoded_ids,
            skip_special_tokens=False,
            clean_up_tokenization_spaces=False,
        )
        terminal = terminal_reason(
            token_id,
            raw_output,
            eos_token_ids,
            list(generation["stop_markers"]),
        )
        if terminal is not None:
            reason = terminal
            break
        states["U"].consume(token_id)
        states["T"].consume(token_id)
        consumed_generated += 1
    expected_owners = [
        first_owner if index % 2 == 0 else ("T" if first_owner == "U" else "U")
        for index in range(len(owners))
    ]
    if owners != expected_owners:
        raise RuntimeError("ownership schedule mismatch")
    final_lengths = {
        role: cache_length(state.cache) for role, state in states.items()
    }
    expected_lengths = {
        role: state.private_length + consumed_generated
        for role, state in states.items()
    }
    if final_lengths != expected_lengths:
        raise RuntimeError("interleaved final cache length mismatch")
    if states["U"].consumed != states["T"].consumed:
        raise RuntimeError("two caches have different shared histories")
    if not cache_objects_disjoint or not cache_storage_disjoint:
        raise RuntimeError("two caches are not disjoint")
    result = _base_result(
        output_ids,
        owners,
        sampler_records,
        raw_output,
        reason,
        consumed_generated,
    )
    result.update(
        {
            "first_owner": first_owner,
            "private_lengths": {
                role: state.private_length for role, state in states.items()
            },
            "final_cache_lengths": final_lengths,
            "expected_final_cache_lengths": expected_lengths,
            "cache_length_pass": final_lengths == expected_lengths,
            "cache_objects_disjoint": cache_objects_disjoint,
            "cache_storage_disjoint": cache_storage_disjoint,
            "shared_histories_equal": states["U"].consumed == states["T"].consumed,
            "schedule_pass": owners == expected_owners,
            "selected_ids_valid": all(0 <= token_id < valid_rows for token_id in output_ids),
        }
    )
    return result
