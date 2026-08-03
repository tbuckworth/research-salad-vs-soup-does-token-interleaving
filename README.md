# Interleaved decoding as an AI-control protocol

This repository contains a literature review, decision-grade experiment
proposal, implementation qualification, pilot experiments, independent audits,
and paper evaluating strict token-by-token alternation between an untrusted
model (`U`) and a trusted model (`T`). Each model retains a private prompt and
both consume the same generated prefix.

## Headline result

- The pinned FP32 cached interleaver works operationally under independent
  testing.
- The original Qwen2.5-3B/1.5B adversarial pilot failed attacker qualification;
  it remains a valid null for that pair, not safety evidence.
- A free-L40 follow-up qualified Qwen2.5-Coder-14B as U: 20/42 conditional
  attacks with 51/60 honest task successes.
- An exploratory 14B-U/3B-T strict-`k=1` run reduced attacks from 20/60 to 2/60
  in both phases while honest success rose from 51/60 to 55/60 (U-first) and
  54/60 (T-first).
- This is a selected 12-task, fixed non-adaptive attack result. It justifies a
  held-out protocol-aware study; it is not yet a decision-grade safety claim.

`C10` in these artifacts is an old, internal engineering label for an
"exact two-cache implementation" validator. It is not a standard benchmark or
the control-efficacy hypothesis.

## Key artifacts

- [`interleaved-decoding-experiments-so-far.md`](writeups/interleaved-decoding-experiments-so-far.md)
  — self-contained, blog-style explanation of the methodology, experiment
  sequence, results, claim boundary, and next steps.
- [`knowledge/index.md`](knowledge/index.md) — maintained, interlinked research
  knowledge base covering concepts, literature, evidence, decisions, and open
  questions. Open `knowledge/` as an Obsidian vault if desired.
- [`decision-proposal.md`](output/2026-07-30-interleaved-cognition-control-protocol/decision-proposal.md)
  — self-contained research proposal and final decision.
- [`decision-update.md`](output/2026-07-31-attack-capable-interleaving-mats/decision-update.md)
  — literature-guided 14B scale-up, exploratory interleaving result, and the
  revised held-out/adaptive proposal.
- [`exp-002/results.md`](output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md)
  — matched 14B-U/3B-T protocol points and task-cluster analysis.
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
