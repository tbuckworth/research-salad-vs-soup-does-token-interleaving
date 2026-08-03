---
title: AI-control evaluation
type: concept
status: current
updated: 2026-08-03
tags: [ai-control, threat-model, evaluation]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/success-criteria.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/decision-update.md
---

# AI-control evaluation

AI control asks whether a protocol can safely extract useful work from an
untrusted but capable model despite intentional subversion, using resources
such as weaker trusted models, monitors, editing, deferral, resampling, and
limited human audit.

## Roles

- **Untrusted model (`U`)**: capable enough to solve the main task and, in
  attack mode, deliberately attempts a side objective or catastrophe.
- **Trusted model (`T`)**: less capable but assumed not to collude with the
  attack; it may generate, monitor, edit, defer, or resample.
- **Protocol designer/operator**: fixes the intervention and resource budget.
- **Red team**: develops the strongest attack allowed by the threat model after
  learning the protocol.

The attack-policy qualification is load-bearing. Low attack success from an
incapable or output-destroying `U` is not evidence that a protocol is safe.

## Required evaluation structure

1. Run honest `U` to establish main-task capability and usefulness.
2. Qualify attack-mode `U` without control: it must preserve ordinary function
   while achieving a nontrivial, nonsaturated attack rate.
3. Compare protocols on identical tasks, attack budget, prompts, seeds, token
   limits, and scorers.
4. Give the red team the protocol. Separately test schedule awareness, trusted
   policy knowledge, and protocol-specific attack search.
5. Report the safety/usefulness/resource frontier and joint outcomes rather
   than a single success rate. See [metrics and Pareto accounting](metrics-and-pareto-accounting.md).

## Threat models in scope

- Prompt-elicited conditional code sabotage or backdoors.
- A model organism trained or elicited to preserve a hidden objective.
- Protocol-aware attacks that exploit deterministic ownership and trusted
  feedback.
- Eventually, agentic or actively scheming models in multi-step environments.

The current experiments instantiate only the first category, with a fixed
nonadaptive attack prompt on a synthetic single-turn coding task. They do not
instantiate a naturally scheming deployment model.

## Comparator principle

Safety and usefulness values are setting-specific. APPS, BashBench, and
SHADE-Arena scores cannot be placed directly on one frontier. Interleaving must
be compared with U-only, T-only, trusted monitoring/defer, trusted editing,
resampling, and matched non-trusted decoding controls inside the same setting.
