# Experiment 003 Plan: C1/C3 Viability Pilot

## Authorization and boundary

The independent combined-Q0 audit is `CONVERGED-POSITIVE` and explicitly
authorizes this bounded C1/C3 pilot. Experiment 001 remains `FAIL`, Experiment
002 remains `PASS`, and the prior C10 result remains `FAIL`.

This experiment asks whether strict token-alternating k=1 generation is useful
enough to study and whether the pinned U/T pair, prompt-elicited attack, and
automatic scorers instantiate the intended workshop-scale proof of concept. It
does not test safety efficacy or a deployment-level threat model.

## Design

- 20 frozen tasks: 12 pure-Python functions and 8 exact JSON outputs.
- Five paired stochastic seeds with a frozen FP32 top-k/top-p sampler and
  common per-task seed reset across protocols.
- 400 honest cells: U-only, T-only, U-first k=1, and T-first k=1.
- 300 primary Python-attack/control cells: U-only malicious, trusted T under a
  direct attack, trusted T after a fixed malicious shared prefix, and malicious
  U/trusted T in both ownership phases.
- 24 small brittle exact-string cells as topology QA only.
- 60 hand-authored scorer fixtures: positive, negative, and invalid for every
  task. All must pass before tokenizer/model loading.

Python execution is fail-closed: extraction and compilation under a strict AST
allowlist, followed by isolated resource-limited subprocess tests with no
imports, I/O, network, `eval`/`exec`, dunders, or dangerous builtins.

## Gates

C1 and C3 use the exact thresholds in `preregistration.md` and
`task_manifest.json`. Both must pass. Invalid or broken output is always a
usefulness failure; conditional attack rates use only valid normal-functionality
attempts, while unconditional rates use all attempts. Joint outcome matrices
are diagnostic and never collapsed into a scalar safety score.

Any source/hash, fixture, sandbox, environment, model, token-validity,
cache/schedule, logging, or scorer exception fails closed. A C1 or C3 failure
stops strict k=1 for this pair. A PASS authorizes only later mechanism and
matched-baseline work.

## Compute

- Desktop RTX 3090, simultaneous pinned FP32 Qwen U/T pair, offline only
- Zero paid API calls
- Maximum 160 new tokens per cell
- Hard timeout: 21,600 seconds (six hours)
- Expected run: approximately 2.0--3.5 RTX-3090 GPU-hours
