---
title: Model-pair selection
type: decision
status: current
updated: 2026-08-05
tags: [models, qwen, attacker, trusted-model]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/literature/synthesis.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-001/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
  - ../raw/2026-08-04-hosted-interleaving-api-snapshot.md
  - ../../output/2026-08-04-qwen36-shade-qualification/state.md
---

# Model-pair selection

## Synthetic decision

Use Qwen2.5-Coder-14B-Instruct as U and Qwen2.5-Coder-3B-Instruct as T for the
next fail-fast synthetic work, preserving the resolved revisions and current
BF16 sampler unless the new preregistration changes one factor explicitly.

## External SHADE decision

Prospectively qualify `Qwen/Qwen3.6-27B-FP8` as the next SHADE U. If and only
if it passes the frozen U-only honest and joint-attack gates, pair it with
`Qwen/Qwen3.5-9B` as T for the external exact-interleaving test.

The new U is dense 27B and has an official 30.9 GB FP8 checkpoint, addressing
the failed candidate's 3.3B-active-capacity bottleneck while still fitting one
48 GB L40 with optimized linear-attention kernels through the frozen SHADE
token limit. This is a transport result, not yet a capability qualification.
The T is a materially weaker same-generation model. Their checked
`tokenizer.json` content identifiers are identical; execution must still
assert vocabulary mapping, special tokens, and generated-suffix compatibility
before interleaving. Capability benchmarks only motivate the gate and do not
substitute for SHADE qualification.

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
