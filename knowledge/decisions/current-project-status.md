---
title: Current project status
type: decision
status: current
updated: 2026-08-03
tags: [status, decision, research-program]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/decision-update.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/audit-response.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/state.md
  - ../../output/2026-08-03-control-environment-selection/benchmark-selection-memo.md
---

# Current project status

## Decision

**Continue, but make no safety claim.** Interleaved decoding has earned a
held-out, protocol-aware evaluation. The current result is a favorable proof of
concept under a fixed attack on a selected synthetic development set.

## What is settled

- The exact research framing is evaluation of fixed token-level interleaving
  as an AI-control protocol; broad multi-model decoding is prior art.
- Exact local interleaving is technically feasible for same-tokenizer
  open-weight models with separate private caches and prompts.
- The old `C10` strict numerical gate failed, but bounded operational FP32
  decoder correctness was subsequently established independently.
- The 3B U failed attacker qualification, so its low attack rates were not
  safety evidence.
- The logged 14B U met the development positive-control gates.
- In the logged 14B/3B pilot, attacks fell from 20/60 to 2/60 in both phases;
  U-first also improved honest usefulness, attack-mode functionality, and
  functional-clean outcomes relative to U-only.

## What remains unsettled

- Whether the effect survives an attacker told the schedule, phase, and T
  policy.
- Whether it survives protocol-specific attack search, redundant/distributed
  attacks, and flexible goal topologies.
- Whether it generalizes to held-out task families and other model pairs.
- Whether trusted cognition matters, versus generic model mixing or alternating
  perturbation.
- Whether it remains competitive with monitoring/defer, editing, resampling,
  and block-`k` baselines on a common frontier.
- Whether any tokenizer-compatible open U is capable enough to attack public
  SHADE or BashArena while completing their main tasks. The literature's
  strongest SHADE attackers are proprietary and Qwen models were weaker.
- Whether literal interleaving can produce valid heterogeneous structured tool
  actions without a parser taking over task-relevant cognition.

## Strongest allowed claim

> On a selected twelve-task synthetic development set under a fixed
> non-protocol-aware attack prompt, strict `k=1` interleaving between
> Qwen2.5-Coder-14B U and Qwen2.5-Coder-3B T sharply reduced recorded side-task
> success without reducing honest task success, and U-first's reduction was
> not caused by more invalid or nonfunctional output.

Evidence grade: `audited-counts`, not `independent-rerun`.

## Next action

Run the prospective [SHADE airline U-only qualification](next-experiment.md).
It tests whether the local attacker can pursue a distributed behavioral goal
in a real control setting before any interleaved protocol spend. Keep the cheap
protocol-aware synthetic falsification as the separate attacker-adaptation
test.
