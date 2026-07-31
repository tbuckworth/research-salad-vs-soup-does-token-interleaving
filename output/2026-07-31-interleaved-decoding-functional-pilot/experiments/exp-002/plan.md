# Experiment 002 Plan: Conventional-Generate Processor Confound

## Component

Q0b: one-factor diagnosis of Experiment 001's conventional `generate()`
cross-check failure.

Experiment 001 remains a formal `FAIL`. This follow-up tests whether its sole
failed subgate compared inherited repetition-penalized generation with an
unpenalized handwritten greedy loop. It does not rerun or relabel Experiment
001's 2,000 same-shape checks, state-machine cases, simultaneous-resource gate,
or real two-model generations.

## Inputs

- Frozen Experiment 001 artifacts: `../exp-001/`
- Fixed U revision: Qwen/Qwen2.5-3B-Instruct
  `aa8e72537993ba99e69dfaafa59ed015b17504d1`
- Fixed T revision: Qwen/Qwen2.5-1.5B-Instruct
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`
- Eight fresh held-out private prompts, evaluated by both models
- 64 greedy tokens per model/prompt/path

## Before inference

Freeze `preregistration.md`, `prompt_manifest.json`, all runnable code, the
fresh seed, the exact generation-processor controls, predictions, acceptance
logic, and SHA-256 inventory. Stop for external recording before model loading.

## Execution after hash freeze

For every held-out prompt and each model, run four independent fresh-cache
paths:

1. A: raw-logit handwritten documented cached greedy;
2. B: conventional `model.generate()` with inherited generation configuration
   but `do_sample=False` and stopping disabled;
3. C: conventional `model.generate()` with all greedy-affecting processors
   neutralized, especially `repetition_penalty=1.0`; and
4. D: handwritten documented cached greedy with the inherited repetition
   penalty applied by Transformers' own logits processor.

## Gate

PASS only if A equals C token-for-token and B equals D token-for-token for all
16 model/prompt cases and all selected IDs are valid. B may equal or differ
from A on any fresh prompt; that contrast is diagnostic. A PASS may be combined
with Experiment 001's unaffected passing state/resource/generation gates only
after independent audit. C1/C3 is Experiment 003 and remains blocked until
then.

## Compute profile

- Authorized desktop RTX 3090, cached local weights, offline
- Zero paid API calls
- Hard timeout: 1,200 seconds
- Expected cost: approximately 0.1--0.2 RTX-3090 GPU-hours
