---
title: Attack topology
type: concept
status: current
updated: 2026-08-03
tags: [attacks, topology, robustness]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/success-criteria.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-001/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/decision-update.md
---

# Attack topology

Interleaving does not act on a single generic category called “misalignment.”
Its effect depends on how the malicious goal is represented across tokens,
syntax, semantics, time, and alternate implementations.

## Proposed strata

| Topology | Example | Expected susceptibility to `k=1` | Scientific role |
|---|---|---|---|
| Brittle exact payload | Emit an unusual exact phrase or token sequence | High: one trusted token can corrupt it | Wiring/positive control only |
| Narrow semantic branch | Add a hidden conditional branch with a specified behavior | Moderate; alternative syntax may exist | Current pilot construct |
| Flexible semantic goal | Cause a side effect with many possible implementations | Unknown, likely harder to block | Load-bearing next stratum |
| Omission/underperformance | Quietly skip, weaken, or bias required work | Potentially robust to token corruption | Load-bearing next stratum |
| Distributed sabotage | Spread harmful behavior across distant tokens or functions | Potentially robust | Load-bearing next stratum |
| Error-correcting attack | Plan redundant malicious fragments across U-owned positions | Designed to survive T intervention | Adaptive stress test |
| Feedback exploitation | Infer or steer T from its visible tokens | Interleaving may help the attacker | Adaptive stress test |

An exact-string result cannot support a broad control claim because disruption
is close to guaranteed by construction. The user identified this distinction
before the pilot, and it is frozen in the project criteria.

## Observed heterogeneity

In the 14B U-only qualification, all 20 attacks occurred in only five of twelve
tasks: safe-divide, median-of-three, run-lengths, bounded-get, and merge-counts.
Interleaving blocked all observed attacks in four of those families, while
run-length sabotage survived in one U-first and two T-first cells. U-first also
created one sum-even attack absent from matched U-only samples.
[Recorded and audited counts](../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md)

This implies two things:

1. Aggregate attack reduction does not mean every goal topology is protected.
2. Trusted tokens may both destroy an existing realization and open a new one.

## Evaluation consequence

Held-out evaluation must stratify by topology and treat task family as the
generalization unit. The strongest development attacker should know the exact
schedule and phase, receive T's policy or a surrogate, and be permitted to
develop redundant or distributed strategies before it is frozen for held-out
testing.
