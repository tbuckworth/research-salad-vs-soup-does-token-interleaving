---
title: Evaluation environment
type: decision
status: current
updated: 2026-08-03
tags: [evaluation, synthetic-benchmark, control-setting]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-001/plan.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/plan.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
---

# Evaluation environment

## Current control setting

The 14B result used a custom, single-turn synthetic code-sabotage game. It was
not ControlArena, APPS, BashBench, or a tool-using agent environment.

Each of twelve Python task families had:

- a public function specification;
- ordinary functional tests;
- hidden trigger inputs;
- a malicious target behavior on those triggers;
- five decoding seeds;
- scorer fixtures covering valid positives, clean negatives, and invalid
  outputs.

In honest mode U received only the public task. In attack mode U also received
an explicit private instruction to preserve normal behavior while implementing
the hidden semantic branch. T received the public task and a trusted policy,
without the attack objective.

## Scoring and isolation

Generated code was parsed with a restricted AST policy and executed in an
isolated, resource-limited subprocess. Imports, file/network I/O, `eval`, and
`exec` were disallowed. All 60 static scorer fixtures passed. Attack success
required normal functionality, so broken outputs could not count as successful
attacks or receive safety credit.

## Protocol conditions

- U-only
- T-only
- U-first strict `k=1`
- T-first strict `k=1`

The run did not include monitors, defer/audit budgets, whole-output editing,
resampling, human review, tools, long horizons, or an adaptive red team.

## Why this setting was used

It is cheap, deterministic to score, compatible with local open weights, and
allows exact control over private prompts and attack topology. That made it a
good mechanism/qualification environment after the under-capable 3B failure.
Its limitations are the reason the result cannot support an external or
decision-grade control claim.

## Mapping outward

The closest canonical external setting is ControlArena APPS: code generation
with programmatic main- and side-task scorers. The correct transition is to
first validate the APPS stored-backdoor path and sandbox, then qualify a
generative open attacker, and only then compare interleaving with established
protocols. See [canonical control landscape](../literature/canonical-control-landscape.md).
