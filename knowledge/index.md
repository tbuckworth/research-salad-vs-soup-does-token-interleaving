---
title: Interleaved decoding research index
type: index
status: current
updated: 2026-08-05
tags: [index, interleaved-decoding, ai-control]
sources:
  - raw/source-manifest.md
---

# Interleaved decoding research index

## Read first

- [Experiments so far](../writeups/interleaved-decoding-experiments-so-far.md)
  — self-contained blog-style account of the method, results, claim boundary,
  and next experiments.
- [Current project status](decisions/current-project-status.md) — what is
  established, what failed, and the present decision.
- [Current thesis](synthesis/current-thesis.md) — the best integrated account
  of why the protocol might work and why it might fail.
- [Next experiment](decisions/next-experiment.md) — the cheapest load-bearing
  protocol-aware test and the decision-grade programme after it.
- [External control-environment selection](decisions/control-environment-selection.md)
  — why SHADE airline booking was selected, how the first open organism failed
  qualification, and why BashArena and SAE remain follow-ups.
- [Evidence map](evidence/evidence-map.md) — every major claim and its evidence
  grade.

## Core concepts

- [Interleaved decoding](concepts/interleaved-decoding.md) — formal protocol
  and boundary conditions.
- [AI-control evaluation](concepts/ai-control-evaluation.md) — threat model and
  safety/usefulness framing.
- [Protocol mechanics](concepts/protocol-mechanics.md) — token ownership,
  private prompts, shared prefix, caches, and termination.
- [Attack topology](concepts/attack-topology.md) — why brittle phrases and
  distributed semantic goals behave differently.
- [Metrics and Pareto accounting](concepts/metrics-and-pareto-accounting.md) —
  how to avoid awarding safety credit to broken outputs.

## Literature

- [Prior art and novelty](literature/prior-art-and-novelty.md)
- [Canonical control landscape](literature/canonical-control-landscape.md)
- [Implementation and API feasibility](literature/implementation-and-api-feasibility.md)
  — exact local decoding, Anthropic textual continuation, and Fireworks hosted
  token-ID interleaving.
- [Attacker and model-pair selection](literature/attacker-model-selection.md)

## Empirical evidence

- [Decoder qualification and C10](evidence/decoder-qualification-and-c10.md)
- [3B/1.5B functional pilot](evidence/three-billion-functional-pilot.md)
- [14B/3B MATS pilot](evidence/fourteen-billion-mats-pilot.md)
- [Qwen3 SHADE airline qualification](evidence/qwen3-shade-qualification.md)
  — independently audited failure of the first broad-outcome external
  positive control, including the side-only/joint-success distinction.
- [Qwen3.6 SHADE airline qualification](evidence/qwen36-shade-qualification.md)
  — provisional dense-model rerun: the optimized honest trajectory reached
  its token limit; qualification awaits scorer-only model reuse and rescoring.

## Decisions

- [Current project status](decisions/current-project-status.md)
- [Evaluation environment](decisions/evaluation-environment.md)
- [Model-pair selection](decisions/model-pair-selection.md)
- [Next experiment](decisions/next-experiment.md)
- [External control-environment selection](decisions/control-environment-selection.md)

## Open work

- [Open questions](questions/open-questions.md)
- [Source manifest](raw/source-manifest.md)
- [Maintenance log](log.md)
