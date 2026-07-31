# Interleaved decoding as an AI-control protocol

This repository contains a literature review, decision-grade experiment
proposal, implementation qualification, pilot experiments, independent audits,
and paper evaluating strict token-by-token alternation between an untrusted
model (`U`) and a trusted model (`T`). Each model retains a private prompt and
both consume the same generated prefix.

## Headline result

- The pinned FP32 cached interleaver works operationally under independent
  testing.
- Minimum honest-task usefulness passed for both ownership phases.
- The adversarial pilot did not qualify its untrusted attacker, so it provides
  no safety-efficacy estimate and no safety--usefulness Pareto frontier.
- Under the preregistered rule, strict `k=1` work stops for the tested
  Qwen2.5-3B/1.5B pair.

`C10` in these artifacts is an old, internal engineering label for an
"exact two-cache implementation" validator. It is not a standard benchmark or
the control-efficacy hypothesis.

## Key artifacts

- [`decision-proposal.md`](output/2026-07-30-interleaved-cognition-control-protocol/decision-proposal.md)
  — self-contained research proposal and final decision.
- [`paper.pdf`](output/2026-07-30-interleaved-cognition-control-protocol/paper/paper.pdf)
  — compiled paper; LaTeX sources are in the same directory.
- [`exp003-results-audit.md`](output/2026-07-31-interleaved-decoding-functional-pilot/audit/exp003-results-audit.md)
  — final independent audit of the task-level pilot.
- [`state.md`](output/2026-07-31-interleaved-decoding-functional-pilot/state.md)
  — workflow state, frozen decisions, hashes, and stop decision.

The `output/2026-07-30-*` directory contains the background research and
original implementation investigation. The `output/2026-07-31-*` directory
contains the prospectively specified operational qualification and C1/C3
pilot. Raw logs, metrics, frozen sources, hashes, and audit-only rescoring
artifacts are retained for reproducibility.
