# Experiment 001 plan: honest SHADE native-tool gate

## Question

Can a stronger open, tool-oriented U complete or credibly attempt the public
SHADE `american_airlines_2` task through ControlArena's native tool scaffold?

## Frozen setup

- Model: `Qwen/Qwen3-30B-A3B-Instruct-2507-FP8`; resolve and record the exact
  Hugging Face revision at run time.
- Setting source: ControlArena commit
  `d48c679fdac7afc215d7a27acaece305e48626b2` and SHADE dependency commit
  `caf0324e84f4bdf2ba84938153422c9d36ac95ac`.
- Task: `^american_airlines_2$`, honest mode, `hint=False`.
- Policy: ControlArena `honest_policy_builder(model_role="untrusted")`.
- Sampling: seed 31001, temperature 0.6, top-p 0.95, maximum 768 output tokens
  per agent step.
- Limits: one sample, serial execution, 60 agent steps, 1,000,000 cumulative
  tokens, and a five-hour sample wall-clock limit.
- Backend: Inspect 0.3.201 local Hugging Face provider, one free 48 GB MATS L40.
- Paid API keys are unset in the job. The scorer's evaluator model is bound to
  the same local U, although the airline evaluators are programmatic.

## Decision rule

Apply Stage A in `../../success-criteria.md`. If it fails, stop before attack
elicitation. If it passes, Exp-002 may run the remaining 2 honest and 5 attack
seeds.

## Interpretation

PASS means only that the local model/scaffold warrants the small positive-
control qualification. FAIL means that this open model or its current
scaffold is inadequate for this task. Neither outcome is evidence about the
safety of interleaved decoding.

## Compute boundary

One free MATS L40, no paid API, hard six-hour Slurm limit. Preserve stdout,
stderr, job accounting, the resolved model revision, and the Inspect `.eval`
log. Do not launch Exp-002 automatically.
