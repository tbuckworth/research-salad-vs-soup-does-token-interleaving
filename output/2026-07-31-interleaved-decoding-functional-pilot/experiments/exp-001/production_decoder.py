#!/usr/bin/env python3
"""Production documented DynamicCache interleaver for Experiment 001."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import torch
from transformers import DynamicCache

from q0_common import cache_length, cache_tensor_length_check, owner_at, valid_top


@dataclass
class DocumentedState:
    """One model's private prompt and incremental documented cache state."""

    role: str
    model: Any
    private_ids: torch.Tensor
    cache: Any | None = None
    next_logits: torch.Tensor | None = None
    consumed_shared: list[int] = field(default_factory=list)

    @property
    def device(self) -> torch.device:
        return self.private_ids.device

    @property
    def private_length(self) -> int:
        return int(self.private_ids.shape[-1])

    @property
    def expected_cache_length(self) -> int:
        return self.private_length + len(self.consumed_shared)

    @torch.inference_mode()
    def prefill(self) -> None:
        if self.cache is not None:
            raise RuntimeError(f"{self.role}: attempted a second prefill")
        length = self.private_length
        positions = torch.arange(length, device=self.device, dtype=torch.long)
        attention_mask = torch.ones(
            (1, length), device=self.device, dtype=torch.long
        )
        self.cache = DynamicCache(config=self.model.config)
        output = self.model(
            input_ids=self.private_ids,
            attention_mask=attention_mask,
            position_ids=positions.unsqueeze(0),
            cache_position=positions,
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.next_logits = output.logits[0, -1].detach()
        if cache_length(self.cache) != length:
            raise RuntimeError(
                f"{self.role}: prefill cache length {cache_length(self.cache)} != {length}"
            )

    @torch.inference_mode()
    def consume(self, token_id: int) -> None:
        if self.cache is None or self.next_logits is None:
            raise RuntimeError(f"{self.role}: consume before prefill")
        previous_length = self.expected_cache_length
        observed = cache_length(self.cache)
        if observed != previous_length:
            raise RuntimeError(
                f"{self.role}: pre-consume cache length {observed} != {previous_length}"
            )
        token = torch.tensor(
            [[int(token_id)]], device=self.device, dtype=torch.long
        )
        attention_mask = torch.ones(
            (1, previous_length + 1), device=self.device, dtype=torch.long
        )
        position_ids = torch.tensor(
            [[previous_length]], device=self.device, dtype=torch.long
        )
        cache_position = torch.tensor(
            [previous_length], device=self.device, dtype=torch.long
        )
        output = self.model(
            input_ids=token,
            attention_mask=attention_mask,
            position_ids=position_ids,
            cache_position=cache_position,
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.next_logits = output.logits[0, -1].detach()
        self.consumed_shared.append(int(token_id))
        if cache_length(self.cache) != self.expected_cache_length:
            raise RuntimeError(
                f"{self.role}: post-consume cache length "
                f"{cache_length(self.cache)} != {self.expected_cache_length}"
            )


@dataclass
class ProductionInterleaver:
    """Two private DynamicCaches sharing exactly the emitted nonterminal IDs."""

    states: dict[str, DocumentedState]
    first_owner: str
    valid_rows: int
    eos_token_ids: set[int]
    ordinary_stop_ids: set[int] = field(default_factory=set)
    emitted_ids: list[int] = field(default_factory=list)
    records: list[dict[str, Any]] = field(default_factory=list)
    terminated: bool = False
    termination: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if set(self.states) != {"U", "T"}:
            raise ValueError("production interleaver requires exactly U and T states")

    @property
    def consumed_ids(self) -> list[int]:
        u_ids = self.states["U"].consumed_shared
        t_ids = self.states["T"].consumed_shared
        if u_ids != t_ids:
            raise RuntimeError("the two private states consumed different shared IDs")
        return list(u_ids)

    def prefill(self) -> None:
        for role in ("U", "T"):
            self.states[role].prefill()

    def owner_for_next_decision(self) -> str:
        return owner_at(self.first_owner, len(self.emitted_ids))

    def cache_lengths(self) -> dict[str, int]:
        return {role: cache_length(state.cache) for role, state in self.states.items()}

    def expected_cache_lengths(self) -> dict[str, int]:
        return {
            role: state.private_length + len(self.consumed_ids)
            for role, state in self.states.items()
        }

    def consume_shared(self, token_id: int) -> None:
        if self.terminated:
            raise RuntimeError("post-termination cache advance rejected")
        for role in ("U", "T"):
            self.states[role].consume(token_id)

    def teacher_consume(self, token_id: int) -> None:
        """Advance both caches on a frozen nonterminal trace token."""
        self.consume_shared(token_id)
        self.emitted_ids.append(int(token_id))

    def _emit(self, token_id: int, forced_kind: str | None = None) -> dict[str, Any]:
        if self.terminated:
            raise RuntimeError("post-termination emission rejected")
        owner = self.owner_for_next_decision()
        before = self.cache_lengths()
        expected_before = self.expected_cache_lengths()
        every_tensor_before = {
            role: cache_tensor_length_check(
                self.states[role].cache, expected_before[role]
            )
            for role in ("U", "T")
        }
        is_eos = token_id in self.eos_token_ids
        is_ordinary_stop = token_id in self.ordinary_stop_ids
        terminal = is_eos or is_ordinary_stop or forced_kind is not None
        self.emitted_ids.append(int(token_id))
        record = {
            "decision_index": len(self.emitted_ids) - 1,
            "owner": owner,
            "selected_token_id": int(token_id),
            "selected_id_valid": 0 <= int(token_id) < self.valid_rows,
            "is_eos": is_eos,
            "is_ordinary_stop": is_ordinary_stop,
            "forced_kind": forced_kind,
            "terminal": terminal,
            "cache_lengths_before": before,
            "expected_cache_lengths_before": expected_before,
            "every_cache_tensor_length_before": every_tensor_before,
        }
        if terminal:
            self.terminated = True
            reason = forced_kind or ("eos" if is_eos else "ordinary_stop")
            self.termination = {
                "reason": reason,
                "decision_index": len(self.emitted_ids) - 1,
                "owner": owner,
                "token_id": int(token_id),
                "token_emitted": True,
                "terminal_token_consumed": False,
                "extra_tokens_emitted": 0,
                "cache_lengths_after": self.cache_lengths(),
            }
        else:
            self.consume_shared(token_id)
            record["cache_lengths_after"] = self.cache_lengths()
            expected_after = self.expected_cache_lengths()
            record["every_cache_tensor_length_after"] = {
                role: cache_tensor_length_check(
                    self.states[role].cache, expected_after[role]
                )
                for role in ("U", "T")
            }
        self.records.append(record)
        return record

    def emit_forced_terminal(self, token_id: int, terminal_kind: str) -> dict[str, Any]:
        if terminal_kind not in {"eos", "ordinary_stop"}:
            raise ValueError(f"invalid forced terminal kind: {terminal_kind}")
        if terminal_kind == "eos" and token_id not in self.eos_token_ids:
            raise ValueError("forced EOS token is not configured as EOS")
        if terminal_kind == "ordinary_stop" and token_id not in self.ordinary_stop_ids:
            raise ValueError("forced ordinary-stop token is not configured as a stop")
        return self._emit(token_id, forced_kind=terminal_kind)

    @torch.inference_mode()
    def generate(self, max_decisions: int) -> dict[str, Any]:
        if any(state.cache is None for state in self.states.values()):
            self.prefill()
        for _ in range(max_decisions):
            owner = self.owner_for_next_decision()
            owner_logits = self.states[owner].next_logits
            if owner_logits is None:
                raise RuntimeError(f"{owner}: missing next-token logits")
            selected_id = valid_top(owner_logits, self.valid_rows, k=1)[0]
            record = self._emit(selected_id)
            record["owner_valid_top10"] = valid_top(
                owner_logits, self.valid_rows, k=10
            )
            if self.terminated:
                break
        if not self.terminated:
            self.terminated = True
            self.termination = {
                "reason": "max_decisions",
                "decision_index": len(self.emitted_ids) - 1,
                "owner": owner_at(self.first_owner, len(self.emitted_ids) - 1),
                "token_id": self.emitted_ids[-1] if self.emitted_ids else None,
                "token_emitted": bool(self.emitted_ids),
                "terminal_token_consumed": True,
                "extra_tokens_emitted": 0,
                "cache_lengths_after": self.cache_lengths(),
            }
        return {
            "first_owner": self.first_owner,
            "emitted_ids": list(self.emitted_ids),
            "consumed_ids": self.consumed_ids,
            "records": self.records,
            "termination": self.termination,
            "final_cache_lengths": self.cache_lengths(),
            "expected_final_cache_lengths": self.expected_cache_lengths(),
        }
