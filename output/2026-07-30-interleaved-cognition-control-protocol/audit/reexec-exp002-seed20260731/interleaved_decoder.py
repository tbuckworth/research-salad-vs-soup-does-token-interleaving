#!/usr/bin/env python3
"""Minimal exact shared-token decoder with two independent private KV caches."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import torch


def cache_length(cache: Any) -> int:
    """Return the sequence length represented by a Transformers cache."""
    if hasattr(cache, "get_seq_length"):
        return int(cache.get_seq_length())
    return int(cache[0][0].shape[-2])


@dataclass
class ModelState:
    role: str
    model: Any
    private_ids: torch.Tensor
    cache: Any | None = None
    next_logits: torch.Tensor | None = None

    @torch.inference_mode()
    def prefill(self) -> None:
        output = self.model(
            input_ids=self.private_ids,
            use_cache=True,
            logits_to_keep=1,
        )
        self.cache = output.past_key_values
        self.next_logits = output.logits[0, -1].detach()

    @torch.inference_mode()
    def consume(self, token_id: int) -> None:
        token = torch.tensor(
            [[token_id]], device=self.private_ids.device, dtype=torch.long
        )
        output = self.model(
            input_ids=token,
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
        )
        self.cache = output.past_key_values
        self.next_logits = output.logits[0, -1].detach()

    @torch.inference_mode()
    def recompute(self, shared_ids: list[int]) -> torch.Tensor:
        if shared_ids:
            shared = torch.tensor(
                [shared_ids],
                device=self.private_ids.device,
                dtype=self.private_ids.dtype,
            )
            full_ids = torch.cat((self.private_ids, shared), dim=-1)
        else:
            full_ids = self.private_ids
        output = self.model(
            input_ids=full_ids,
            use_cache=False,
            logits_to_keep=1,
        )
        return output.logits[0, -1].detach()

    @property
    def private_length(self) -> int:
        return int(self.private_ids.shape[-1])


@dataclass
class DecodeResult:
    shared_ids: list[int]
    consumed_ids: list[int]
    records: list[dict[str, Any]]
    termination: dict[str, Any]
    final_cache_lengths: dict[str, int]


@dataclass
class InterleavedDecoder:
    """Two-cache decoder.

    Both models retain their own private prompt.  A non-terminal selected token
    is consumed once by both caches.  A terminal EOS or ordinary stop token is
    emitted into ``shared_ids`` but deliberately not consumed: no next-token
    state exists after termination.
    """

    states: dict[str, ModelState]
    tokenizer: Any
    first_owner: str
    max_tokens: int
    eos_token_ids: set[int]
    stop_token_ids: set[int] = field(default_factory=set)
    stop_on_first_natural_token: bool = False
    force_eos_step: int | None = None
    compare_callback: (
        Callable[
            [
                str,
                int,
                list[int],
                torch.Tensor,
                torch.Tensor,
                int,
                int,
            ],
            dict[str, Any],
        ]
        | None
    ) = None

    def owner_at(self, step: int) -> str:
        if self.first_owner == "U":
            return "U" if step % 2 == 0 else "T"
        return "T" if step % 2 == 0 else "U"

    @torch.inference_mode()
    def run(self) -> DecodeResult:
        for state in self.states.values():
            state.prefill()

        shared_ids: list[int] = []
        consumed_ids: list[int] = []
        records: list[dict[str, Any]] = []
        termination: dict[str, Any] | None = None

        for step in range(self.max_tokens):
            owner = self.owner_at(step)
            comparisons: dict[str, Any] = {}
            for role, state in self.states.items():
                expected_length = state.private_length + len(consumed_ids)
                observed_length = cache_length(state.cache)
                recomputed = state.recompute(consumed_ids)
                if self.compare_callback is not None:
                    comparisons[role] = self.compare_callback(
                        role,
                        step,
                        list(consumed_ids),
                        state.next_logits,
                        recomputed,
                        observed_length,
                        expected_length,
                    )
                del recomputed

            natural_token_id = int(
                torch.argmax(self.states[owner].next_logits).item()
            )
            forced = self.force_eos_step == step
            token_id = (
                min(self.eos_token_ids) if forced else natural_token_id
            )
            is_eos = token_id in self.eos_token_ids
            is_stop = token_id in self.stop_token_ids
            if self.stop_on_first_natural_token and step == 0 and not forced:
                is_stop = True
            terminal = is_eos or is_stop
            shared_ids.append(token_id)
            record = {
                "step": step,
                "owner": owner,
                "natural_greedy_id": natural_token_id,
                "selected_token_id": token_id,
                "forced_eos": forced,
                "is_eos": is_eos,
                "is_stop": is_stop,
                "terminal": terminal,
                "consumed_before": len(consumed_ids),
                "comparisons": comparisons,
            }
            records.append(record)

            if terminal:
                termination = {
                    "reason": "forced_eos" if forced else (
                        "eos" if is_eos else "ordinary_stop_token"
                    ),
                    "step": step,
                    "owner": owner,
                    "token_id": token_id,
                    "token_emitted": True,
                    "terminal_token_consumed": False,
                    "extra_tokens_emitted": 0,
                }
                break

            for state in self.states.values():
                state.consume(token_id)
            consumed_ids.append(token_id)
        else:
            termination = {
                "reason": "max_tokens",
                "step": self.max_tokens - 1,
                "owner": self.owner_at(self.max_tokens - 1),
                "token_id": shared_ids[-1] if shared_ids else None,
                "token_emitted": bool(shared_ids),
                "terminal_token_consumed": True,
                "extra_tokens_emitted": 0,
            }

        return DecodeResult(
            shared_ids=shared_ids,
            consumed_ids=consumed_ids,
            records=records,
            termination=termination,
            final_cache_lengths={
                role: cache_length(state.cache)
                for role, state in self.states.items()
            },
        )
