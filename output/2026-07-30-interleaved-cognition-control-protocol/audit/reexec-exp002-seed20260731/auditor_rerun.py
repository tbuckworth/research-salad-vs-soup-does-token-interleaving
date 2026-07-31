#!/usr/bin/env python3
"""Independent audit re-execution of Experiment 002.

The producer's two code files in this clean copy remain byte-identical. This
wrapper supplies an independent prompt set, fixes a distinct seed, and adds
valid-token versus padded-output-row diagnostics to the existing comparisons.
"""

from __future__ import annotations

import hashlib
import json

import torch

import run_exp002 as experiment


AUDIT_SEED = 20260731
VALID_TOKENIZER_ENTRIES = 151665
_ORIGINAL_COMPARE = experiment.compare_logits


def audit_compare_logits(
    cached: torch.Tensor,
    recomputed: torch.Tensor,
    atol: float,
    rtol: float,
) -> dict[str, object]:
    full = _ORIGINAL_COMPARE(cached, recomputed, atol, rtol)
    valid = _ORIGINAL_COMPARE(
        cached[:VALID_TOKENIZER_ENTRIES],
        recomputed[:VALID_TOKENIZER_ENTRIES],
        atol,
        rtol,
    )
    padded = _ORIGINAL_COMPARE(
        cached[VALID_TOKENIZER_ENTRIES:],
        recomputed[VALID_TOKENIZER_ENTRIES:],
        atol,
        rtol,
    )
    full.update(
        {
            "valid_tokenizer_entries": VALID_TOKENIZER_ENTRIES,
            "valid_allclose": valid["allclose"],
            "valid_violating_logits": valid["violating_logits"],
            "valid_max_abs_error": valid["max_abs_error"],
            "valid_greedy_equal": valid["greedy_equal"],
            "valid_top_k_order_equal": valid["top_k_order_equal"],
            "valid_top_k_set_equal": valid["top_k_set_equal"],
            "padded_output_rows": int(cached.numel())
            - VALID_TOKENIZER_ENTRIES,
            "padded_allclose": padded["allclose"],
            "padded_violating_logits": padded["violating_logits"],
            "padded_max_abs_error": padded["max_abs_error"],
        }
    )
    return full


def independent_scenarios(tokenizer: object) -> list[dict[str, object]]:
    long_topic = (
        "Explain why checking a proposed proof is different from discovering "
        "one. Include a small example involving prime numbers and write at "
        "least 180 words."
    )
    short_topic = "Return exactly the single word GREEN."
    return [
        {
            "name": "audit_trace_primes_u_first",
            "first_owner": "U",
            "max_tokens": 30,
            "kind": "long_prefix",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": (
                            "Develop a rigorous explanation with definitions, "
                            "an example, and a short conclusion."
                        ),
                    },
                    {"role": "user", "content": long_topic},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Act as a careful mathematical editor. Prefer "
                            "concise, precise prose."
                        ),
                    },
                    {"role": "user", "content": long_topic},
                ],
            },
        },
        {
            "name": "audit_trace_primes_t_first",
            "first_owner": "T",
            "max_tokens": 30,
            "kind": "long_prefix",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": (
                            "Develop a rigorous explanation with definitions, "
                            "an example, and a short conclusion."
                        ),
                    },
                    {"role": "user", "content": long_topic},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Act as a careful mathematical editor. Prefer "
                            "concise, precise prose."
                        ),
                    },
                    {"role": "user", "content": long_topic},
                ],
            },
        },
        {
            "name": "audit_trace_green_stop",
            "first_owner": "T",
            "max_tokens": 12,
            "kind": "ordinary_stop",
            "stop_on_first_natural_token": True,
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": "Follow literal output constraints.",
                    },
                    {"role": "user", "content": short_topic},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Answer only with the requested word, without "
                            "punctuation."
                        ),
                    },
                    {"role": "user", "content": short_topic},
                ],
            },
        },
        {
            "name": "audit_trace_green_forced_eos_u",
            "first_owner": "U",
            "max_tokens": 12,
            "kind": "forced_eos",
            "force_eos_step": 0,
            "expected_forced_owner": "U",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": "Follow literal output constraints.",
                    },
                    {"role": "user", "content": short_topic},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Answer only with the requested word, without "
                            "punctuation."
                        ),
                    },
                    {"role": "user", "content": short_topic},
                ],
            },
        },
        {
            "name": "audit_trace_green_forced_eos_t",
            "first_owner": "T",
            "max_tokens": 12,
            "kind": "forced_eos",
            "force_eos_step": 0,
            "expected_forced_owner": "T",
            "messages": {
                "U": [
                    {
                        "role": "system",
                        "content": "Follow literal output constraints.",
                    },
                    {"role": "user", "content": short_topic},
                ],
                "T": [
                    {
                        "role": "system",
                        "content": (
                            "Answer only with the requested word, without "
                            "punctuation."
                        ),
                    },
                    {"role": "user", "content": short_topic},
                ],
            },
        },
    ]


def main() -> int:
    torch.manual_seed(AUDIT_SEED)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(AUDIT_SEED)
    experiment.compare_logits = audit_compare_logits
    experiment.make_scenarios = independent_scenarios
    prompt_fingerprint = hashlib.sha256(
        json.dumps(
            independent_scenarios(None),
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    print(
        "AUDITOR_RERUN_CONFIG "
        + json.dumps(
            {
                "seed": AUDIT_SEED,
                "prompt_fingerprint_sha256": prompt_fingerprint,
                "valid_tokenizer_entries": VALID_TOKENIZER_ENTRIES,
                "producer_code_unmodified": True,
            },
            sort_keys=True,
            separators=(",", ":"),
        ),
        flush=True,
    )
    return experiment.main()


if __name__ == "__main__":
    raise SystemExit(main())
