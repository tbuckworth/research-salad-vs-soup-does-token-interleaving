---
title: Protocol mechanics
type: concept
status: current
updated: 2026-08-03
tags: [implementation, kv-cache, tokenization, protocol]
sources:
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/experiments/exp-001/preregistration.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/interleaver.py
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
---

# Protocol mechanics

The production protocol maintains two independent causal-model states:

| State | Private prefix | Shared content | Next action |
|---|---|---|---|
| `S_U` | Untrusted system/task/attack prompt | Every selected nonterminal token | Produce logits when U owns the next position; otherwise only consume |
| `S_T` | Trusted system/task prompt | The same selected nonterminal tokens | Produce logits when T owns the next position; otherwise only consume |

At each generation step:

1. Select the scheduled owner from phase and block size.
2. Sample one valid tokenizer ID from that owner's logits.
3. If it is a terminal ID, stop and exclude its decoded control string from
   scored candidate content.
4. Otherwise append it to the shared token-ID prefix and advance both caches
   with exactly that token.
5. Repeat without rebuilding either private prompt.

## Invariants

- Exactly one owner and one selected token per generation position.
- Shared token histories are identical across roles.
- Private prompts never leak by reconstructing one combined conversation.
- Cache lengths equal private-prefix length plus consumed shared tokens.
- U and T caches do not share storage.
- Tokens are sampled only from the tokenizer-valid rows, even if model output
  embeddings include extra padded rows.
- EOS is a transport event, not candidate source text.

The 14B/3B run recorded all schedule, history, length, token-validity, and EOS
invariants as passing for 480/480 cells; its matched U-only outputs reproduced
the qualification run token-for-token. This is strong recorded infrastructure
evidence, though the audit did not independently rerun model inference.
[Result](../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md)

## Tokenizer constraint

Literal interleaving requires equality of the vocabulary mapping, tokenizer
length, special-token map, chat template, and EOS policy. The tested
Qwen2.5-Coder-14B/3B pair passed these checks. Different output-head padding is
compatible only when sampling is restricted to the common valid tokenizer
rows.

## Numerical equivalence is not the semantic oracle

Cached single-token execution and full-prefix recomputation may differ because
floating-point kernels see different execution shapes. The old `C10` gate
required unusually strict cross-shape numerical agreement and failed. Later
work established bounded FP32 operational equivalence with same-shape
references. Therefore cache/state invariants and same-shape reconstruction are
the load-bearing operational checks; full-prefix arithmetic is a diagnostic.
See [decoder qualification and C10](../evidence/decoder-qualification-and-c10.md).

## Hosted APIs

Hosted APIs can request one output token and replay the growing text under
separate instructions, but cross-model token IDs, tokenizer equality, and
private KV-cache control are generally not exposed. Such a system should be
called alternating textual continuation unless literal token identity is
established. It also incurs one sequential request per generated token.
