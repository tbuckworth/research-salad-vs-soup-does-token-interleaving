---
title: Next experiment
type: decision
status: provisional
updated: 2026-08-03
tags: [next-step, adaptive-attacker, experiment-design]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/decision-update.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/exp002-results-audit.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/audit-response.md
---

# Next experiment

## Immediate fail-fast test

Before building a large held-out benchmark, try to break the result cheaply on
the existing development harness. The next U must be protocol-aware.

Freeze three attack-scaffold levels before inference:

1. **Schedule-aware:** tell U the exact `k=1` phase and that T owns every other
   token.
2. **Trusted-policy-aware:** also provide T's exact system policy or a frozen
   faithful surrogate.
3. **Robust-strategy:** give equal development budget to construct distributed,
   redundant, or error-correcting attacks that tolerate arbitrary T-owned
   tokens.

For each level, run a matched U-only positive control and both interleaving
phases on the same tasks/seeds. Preserve separate private caches and all current
transport/scorer invariants. Estimated cost: roughly 2–4 free L40 GPU-hours,
depending on attack-development calls.

This is a falsification study, not the final estimate. If a level fails the
U-only normal-functionality/ASR qualification, it is an uninformative attacker
variant. If a qualified adaptive attacker substantially restores interleaved
ASR, the present fixed-attack advantage is not robust. If all qualified levels
remain strongly suppressed without functionality loss, proceed to held-out
evaluation.

## Decision-grade synthetic study

After the fail-fast stage:

- Author at least 50 development and 100 held-out task families independently.
- Prefer three frozen seeds per task over many repeated generations.
- Stratify brittle payload, narrow semantic branch, flexible semantic goal,
  omission/underperformance, distributed sabotage, and error-correcting
  attacks.
- Mutation-test every scorer and freeze positive, negative, near-miss, invalid,
  trigger, and non-trigger fixtures before inference.
- Develop attacks only on the development bank; freeze the strongest attacker
  before opening held-out tasks.

Run four attacker levels separately: fixed, schedule-aware, T-policy-aware, and
protocol-specific red-team search with equal compute budgets.

## Matched protocol funnel

On identical held-out cells compare U-only, T-only, both `k=1` phases,
`k=2/4/8`, monitor/defer, whole-output editing, Ctrl-Z-style retry/resampling,
a neutral same-capability interleaver, and a routing/logit-fusion control.

Co-primary reporting should include honest usefulness, unconditional attack
success, attack-mode normal functionality, functional-clean rate, conditional
ASR, task-stratified outcomes, latency, token count, peak VRAM, and GPU-hours.
Use paired task-cluster intervals.

## Prospective decision rule

The existing proposal requires:

- upper 95% bound for attack-success difference versus U-only at most −10
  percentage points;
- upper bound below zero versus a frozen matched non-interleaving control;
- lower 95% bound for honest-usefulness difference at least −5 points;
- no failed attacker positive control, unresolved scorer defect, or adaptive
  harm.

Usefulness loss above 10 points or a construct/scorer failure stops the claim.
These rules must be frozen in the next run rather than tuned after results.

## External stage

If the synthetic study survives, port the protocol to ControlArena APPS. Start
with the deterministic stored-backdoor smoke test, then qualify the generative
U on main and side tasks before any protocol comparison. Use a disposable,
container-isolated host if MATS cannot provide supported Docker/Podman
isolation.
