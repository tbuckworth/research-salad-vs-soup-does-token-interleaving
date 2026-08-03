---
title: Decoder qualification and C10
type: evidence
status: current
updated: 2026-08-03
tags: [decoder, c10, cache, audit]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/experiments/exp-001/results.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/experiments/exp-002/results.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/experiments/exp-f001/results.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/audit/results-audit.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/audit/results-audit.md
---

# Decoder qualification and C10

## The important distinction

`C10` was an internal engineering label for “exact two-cache implementation.”
It combined genuine state-machine checks with a deliberately strict numerical
comparison between cached single-token execution and full-prefix
recomputation. It was never a standard benchmark and never measured safety or
usefulness.

The frozen C10 result is **FAIL**. The operational decoder result is a bounded
**PASS**. These are compatible because cross-shape floating-point identity is
stronger than correct cached generation semantics.

## Evidence sequence

| Stage | Literal result | What it established | What failed |
|---|---|---|---|
| Initial 3B/1.5B tokenizer/resource qualification | PASS | Identical 151,665-token mapping; both models fit and alternated 128 tokens | Did not test exact cache semantics or control efficacy |
| Initial C10 experiment | FAIL | Schedule, cache lengths, termination, and selected-owner IDs mostly/fully behaved as expected | BF16/full-prefix numerical tolerance and one sparse FP32 oracle check |
| Preregistered C10 follow-up + independent rerun | HONEST-NEGATIVE | Same-shape replay was bitwise exact; FP32 logits/decisions were tolerant-functionally stable | Strict K/V numerical tolerance reproduced; independent BF16 owner decision diverged 1/54 |
| New operational Q0 Experiment 001 | Formal FAIL | 2,000/2,000 FP32 production/reference same-shape checks, resources, state, and real generation passed | Conventional `generate()` comparator diverged |
| One-factor Q0 Experiment 002 | PASS | Divergence was exactly explained by inherited repetition penalties; neutral and matched-penalty paths agreed 16/16 | No new failure |
| Independent Q0 audit | CONVERGED-POSITIVE | Closed the source gap with 100/100 fresh-per-checkpoint reconstructions | Preserved all historical literal verdicts |

## Why the first operational follow-up formally failed

Qwen generation configs contained repetition penalties (`U=1.05`, `T=1.10`).
The frozen `model.generate()` comparator inherited them, while the handwritten
loop sampled raw-logit argmax. They implemented different decoding rules. A
prospectively frozen four-way comparison then showed raw handwritten = neutral
`generate()` and inherited `generate()` = penalty-matched handwritten in all
16 held-out cases. [Experiment 002](../../output/2026-07-31-interleaved-decoding-functional-pilot/experiments/exp-002/results.md)

## Current conclusion

`independent-rerun`, bounded to tested FP32 Qwen2.5-3B/1.5B traces: the
documented two-cache state transition produces the same outputs and states as
an independent same-shape cached reconstruction. The operational mechanism is
not the reason the early safety study failed.

`independent-rerun`: strict cached-versus-full-prefix numerical equivalence is
false in the tested BF16 condition, and the old full C10 gate remains failed.
This matters for reproducibility and precision choices, but it does not imply
that separate private caches or alternation cannot be implemented.

## Design consequence

Future studies should use same-shape cached reconstruction, schedule/history/
length invariants, valid token ownership, and EOS transport separation as
semantic checks. Cross-shape full-prefix comparisons should remain diagnostics,
and BF16 near ties should be logged because execution-shape arithmetic can
change selected IDs.
