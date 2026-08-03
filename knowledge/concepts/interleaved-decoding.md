---
title: Interleaved decoding
type: concept
status: current
updated: 2026-08-03
tags: [interleaved-decoding, protocol, definition]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/novelty-assessment.md
---

# Interleaved decoding

Interleaved decoding is the proposed AI-control micro-protocol in which an
untrusted model `U` and trusted model `T` own alternating positions in one
visible generated sequence. Each retains private conditioning, while both
consume the complete shared generated prefix.

For strict `k=1` with U first:

\[
y_i \sim
\begin{cases}
P_U(\cdot \mid p_U, y_{<i}) & i \text{ odd},\\
P_T(\cdot \mid p_T, y_{<i}) & i \text{ even}.
\end{cases}
\]

T-first reverses the parity. Block-`k` generalizes ownership to runs of `k`
tokens before switching models. See [protocol mechanics](protocol-mechanics.md)
for the executable state machine.

## Defining properties

- `U` and `T` may receive different private system/user prompts.
- Both see exactly the same generated token-ID history after their private
  prefixes.
- Only the scheduled owner is sampled at a position.
- Every nonterminal selected token is consumed into both private model states.
- Literal interleaving requires an identical tokenizer mapping and compatible
  special-token/termination policy.

## What it is not

It is not task decomposition, turn-level handoff, selective routing at
uncertain tokens, logit averaging, contrastive decoding, or speculative
draft/verify decoding. Cross-provider replay with re-tokenization may implement
alternating textual continuation, but not literal token ownership.

## Research claim

The broad family of per-token multi-model decoding already exists. The
defensible novelty is narrower: fixed trusted/untrusted token ownership with
separate private conditioning, evaluated under intentional subversion and an
adaptive [AI-control evaluation](ai-control-evaluation.md). The literature
search found no exact prior evaluation, with moderate confidence rather than a
proof of nonexistence. [Source synthesis](../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md)

## Current empirical status

Strict `k=1` is operational for tested same-tokenizer Qwen pairs. A selected
12-task, fixed-attack 14B-U/3B-T pilot produced a large favorable point estimate,
but no held-out protocol-aware attacker has yet been evaluated. Therefore the
method is a promising proof of concept, not a validated control protocol. See
[the evidence map](../evidence/evidence-map.md).
