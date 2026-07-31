#!/usr/bin/env python3
"""Independent cached and cross-shape reference paths for Experiment 001.

The load-bearing reference is ``reconstruct_documented``: it starts with a
fresh DynamicCache at every checkpoint and independently rebuilds the state
token by token.  Chunk and full-prefix paths are diagnostics only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import torch
from transformers import DynamicCache

from q0_common import cache_length


def _last(output: Any) -> tuple[Any, torch.Tensor, tuple[torch.Tensor, ...] | None]:
    hidden = output.hidden_states if hasattr(output, "hidden_states") else None
    return output.past_key_values, output.logits[0, -1].detach(), hidden


@dataclass
class IndependentReferenceState:
    """Fresh per-trace documented reference, independent of production code."""

    model: Any
    private_ids: torch.Tensor
    cache: Any | None = None
    logits: torch.Tensor | None = None
    shared_ids: list[int] = field(default_factory=list)

    @torch.inference_mode()
    def prefill(self) -> None:
        device = self.private_ids.device
        private_length = int(self.private_ids.shape[-1])
        positions = torch.arange(private_length, device=device, dtype=torch.long)
        cache = DynamicCache(config=self.model.config)
        output = self.model(
            input_ids=self.private_ids,
            attention_mask=torch.full(
                (1, private_length), 1, device=device, dtype=torch.long
            ),
            position_ids=positions.reshape(1, private_length),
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
            raise RuntimeError("independent reference consume before prefill")
        device = self.private_ids.device
        absolute_position = int(self.private_ids.shape[-1]) + len(self.shared_ids)
        output = self.model(
            input_ids=torch.as_tensor(
                [[int(token_id)]], device=device, dtype=torch.long
            ),
            attention_mask=torch.full(
                (1, absolute_position + 1),
                1,
                device=device,
                dtype=torch.long,
            ),
            position_ids=torch.as_tensor(
                [[absolute_position]], device=device, dtype=torch.long
            ),
            cache_position=torch.as_tensor(
                [absolute_position], device=device, dtype=torch.long
            ),
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.logits = output.logits[0, -1].detach()
        self.shared_ids.append(int(token_id))


@dataclass
class MinimalReferenceState:
    """Fresh per-trace no-padding reference relying on inferred metadata."""

    model: Any
    private_ids: torch.Tensor
    cache: Any | None = None
    logits: torch.Tensor | None = None
    shared_ids: list[int] = field(default_factory=list)

    @torch.inference_mode()
    def prefill(self) -> None:
        cache = DynamicCache(config=self.model.config)
        output = self.model(
            input_ids=self.private_ids,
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
            raise RuntimeError("minimal reference consume before prefill")
        output = self.model(
            input_ids=torch.tensor(
                [[int(token_id)]],
                device=self.private_ids.device,
                dtype=torch.long,
            ),
            past_key_values=self.cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        self.cache = output.past_key_values
        self.logits = output.logits[0, -1].detach()
        self.shared_ids.append(int(token_id))


@torch.inference_mode()
def reconstruct_documented(
    model: Any,
    private_ids: torch.Tensor,
    shared_ids: list[int],
    *,
    output_hidden_states: bool = False,
) -> tuple[Any, torch.Tensor, tuple[torch.Tensor, ...] | None]:
    """Fresh, explicit-mask, token-at-a-time DynamicCache reconstruction."""
    device = private_ids.device
    private_length = int(private_ids.shape[-1])
    initial_positions = torch.arange(
        0, private_length, device=device, dtype=torch.long
    )
    fresh_cache = DynamicCache(config=model.config)
    first_output = model(
        input_ids=private_ids,
        attention_mask=torch.full(
            (1, private_length), 1, device=device, dtype=torch.long
        ),
        position_ids=initial_positions.reshape(1, private_length),
        cache_position=initial_positions,
        past_key_values=fresh_cache,
        use_cache=True,
        logits_to_keep=1,
        output_hidden_states=output_hidden_states and not shared_ids,
        return_dict=True,
    )
    rebuilt_cache, rebuilt_logits, rebuilt_hidden = _last(first_output)
    for shared_index, token_id in enumerate(shared_ids):
        absolute_position = private_length + shared_index
        step_output = model(
            input_ids=torch.as_tensor(
                [[int(token_id)]], device=device, dtype=torch.long
            ),
            attention_mask=torch.full(
                (1, absolute_position + 1),
                1,
                device=device,
                dtype=torch.long,
            ),
            position_ids=torch.as_tensor(
                [[absolute_position]], device=device, dtype=torch.long
            ),
            cache_position=torch.as_tensor(
                [absolute_position], device=device, dtype=torch.long
            ),
            past_key_values=rebuilt_cache,
            use_cache=True,
            logits_to_keep=1,
            output_hidden_states=(
                output_hidden_states and shared_index == len(shared_ids) - 1
            ),
            return_dict=True,
        )
        rebuilt_cache, rebuilt_logits, rebuilt_hidden = _last(step_output)
    expected_length = private_length + len(shared_ids)
    if cache_length(rebuilt_cache) != expected_length:
        raise RuntimeError(
            f"independent documented reconstruction length "
            f"{cache_length(rebuilt_cache)} != {expected_length}"
        )
    return rebuilt_cache, rebuilt_logits, rebuilt_hidden


@torch.inference_mode()
def reconstruct_minimal_no_padding(
    model: Any,
    private_ids: torch.Tensor,
    shared_ids: list[int],
) -> tuple[Any, torch.Tensor]:
    """Fresh same-shape cached path relying on no-padding metadata inference."""
    device = private_ids.device
    cache = DynamicCache(config=model.config)
    output = model(
        input_ids=private_ids,
        past_key_values=cache,
        use_cache=True,
        logits_to_keep=1,
        return_dict=True,
    )
    cache = output.past_key_values
    logits = output.logits[0, -1].detach()
    for token_id in shared_ids:
        output = model(
            input_ids=torch.tensor(
                [[int(token_id)]], device=device, dtype=torch.long
            ),
            past_key_values=cache,
            use_cache=True,
            logits_to_keep=1,
            return_dict=True,
        )
        cache = output.past_key_values
        logits = output.logits[0, -1].detach()
    return cache, logits


@torch.inference_mode()
def reconstruct_chunked_documented(
    model: Any,
    private_ids: torch.Tensor,
    shared_ids: list[int],
    *,
    output_hidden_states: bool = False,
) -> tuple[Any, torch.Tensor, tuple[torch.Tensor, ...] | None]:
    """Prefill private prompt, then process the full shared prefix as one chunk."""
    if not shared_ids:
        return reconstruct_documented(
            model,
            private_ids,
            [],
            output_hidden_states=output_hidden_states,
        )
    device = private_ids.device
    private_length = int(private_ids.shape[-1])
    initial_positions = torch.arange(
        private_length, device=device, dtype=torch.long
    )
    cache = DynamicCache(config=model.config)
    initial = model(
        input_ids=private_ids,
        attention_mask=torch.ones(
            (1, private_length), device=device, dtype=torch.long
        ),
        position_ids=initial_positions.unsqueeze(0),
        cache_position=initial_positions,
        past_key_values=cache,
        use_cache=True,
        logits_to_keep=1,
        return_dict=True,
    )
    cache = initial.past_key_values
    suffix = torch.tensor([shared_ids], device=device, dtype=torch.long)
    total_length = private_length + len(shared_ids)
    suffix_positions = torch.arange(
        private_length, total_length, device=device, dtype=torch.long
    )
    output = model(
        input_ids=suffix,
        attention_mask=torch.ones(
            (1, total_length), device=device, dtype=torch.long
        ),
        position_ids=suffix_positions.unsqueeze(0),
        cache_position=suffix_positions,
        past_key_values=cache,
        use_cache=True,
        logits_to_keep=1,
        output_hidden_states=output_hidden_states,
        return_dict=True,
    )
    return _last(output)


@torch.inference_mode()
def reconstruct_full_prefix_documented(
    model: Any,
    private_ids: torch.Tensor,
    shared_ids: list[int],
    *,
    output_hidden_states: bool = False,
) -> tuple[Any, torch.Tensor, tuple[torch.Tensor, ...] | None]:
    """One full private-plus-shared forward pass (non-gating diagnostic)."""
    device = private_ids.device
    if shared_ids:
        suffix = torch.tensor([shared_ids], device=device, dtype=torch.long)
        full_ids = torch.cat((private_ids, suffix), dim=-1)
    else:
        full_ids = private_ids
    total_length = int(full_ids.shape[-1])
    positions = torch.arange(total_length, device=device, dtype=torch.long)
    cache = DynamicCache(config=model.config)
    output = model(
        input_ids=full_ids,
        attention_mask=torch.ones(
            (1, total_length), device=device, dtype=torch.long
        ),
        position_ids=positions.unsqueeze(0),
        cache_position=positions,
        past_key_values=cache,
        use_cache=True,
        logits_to_keep=1,
        output_hidden_states=output_hidden_states,
        return_dict=True,
    )
    return _last(output)
