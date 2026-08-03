---
title: Model-pair selection
type: decision
status: current
updated: 2026-08-03
tags: [models, qwen, attacker, trusted-model]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/literature/synthesis.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-001/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
---

# Model-pair selection

## Decision

Use Qwen2.5-Coder-14B-Instruct as U and Qwen2.5-Coder-3B-Instruct as T for the
next fail-fast synthetic work, preserving the resolved revisions and current
BF16 sampler unless the new preregistration changes one factor explicitly.

## Rationale

- The 3B general instruct U failed the code-sabotage positive control.
- Canonical successful attackers were proprietary or template-assisted.
- The available open 7B emergent-misalignment organism targeted harmful advice,
  not conditional code sabotage.
- The 14B Coder model directly matched the task domain and was empirically
  qualified rather than assumed capable.
- The 14B/3B same-family pair has exactly equal tokenizer mapping, special-token
  map, chat template, and EOS policy.
- Both models plus caches fit on one free 48 GB L40 at 33.63 GiB peak in the
  completed protocol run.

See [attacker and model-pair selection](../literature/attacker-model-selection.md)
for the literature alternatives and evidence grades.

## Limitations

The 14B U qualification was selected on twelve development tasks and was not
freshly replicated. T is not “trusted” because of training provenance; trust
is an experimental role assumption instantiated through its prompt and absence
of a private attack objective. A same-family pair may also make generic
distributional compatibility unusually favorable.

## Revisit this decision if

- the protocol-aware U no longer preserves ordinary functionality;
- adaptive ASR saturates or collapses on development tasks;
- a validated open code-sabotage organism becomes available;
- held-out results show large family-specific effects;
- a second tokenizer-compatible architecture/pair can be run without
  quantization confounds.
