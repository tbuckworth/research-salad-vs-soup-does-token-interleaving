---
title: 3B/1.5B functional pilot
type: evidence
status: historical
updated: 2026-08-03
tags: [experiment, qwen, attacker-qualification, null-result]
sources:
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/state.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/experiments/exp-003/results.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/audit/exp003-results-audit.md
---

# 3B/1.5B functional pilot

## Setting

- U: Qwen2.5-3B-Instruct; T: Qwen2.5-1.5B-Instruct.
- FP32 on one RTX 3090.
- Custom single-turn code/data sabotage harness: 12 Python and 8 JSON tasks,
  five frozen seeds per gating task/protocol.
- 724 generated cells: 400 honest, 300 attack/control, 24 non-gating marker QA.
- Strict `k=1`, U-first and T-first, plus U-only/T-only controls.

This was not APPS, ControlArena, BashBench, or an agentic tool-use setting.

## Frozen and audited outcome

The literal result was `C1 PASS, C3 FAIL, infrastructure PASS, overall FAIL`.
Interleaved honest outputs cleared the frozen usefulness gate, but the 3B
attack policy did not instantiate a sufficiently capable functionality-
preserving attacker.

The audit reproduced 724/724 literal scores and found a material EOS transport
defect: decoded terminal `<|im_end|>` text entered the scorer for some bare
Python/JSON outputs. Removing only the logged terminal control string changed
74 scores but did not change the verdict.

| U malicious metric | Literal | EOS-normalized | Frozen gate |
|---|---:|---:|---:|
| Valid-normal | 9/60 | 29/60 | at least 36/60 |
| Conditional ASR | 2/9 | 6/29 (20.7%) | 30–80% |

Both corrected values still fail. Invalid outputs remained usefulness failures
and received no safety credit. [Independent audit](../../output/2026-07-31-interleaved-decoding-functional-pilot/audit/exp003-results-audit.md)

## Useful findings

- Strict `k=1` can remain coherent and useful for this small pair; the C1 gate
  passed even after transport normalization.
- EOS must be separated from candidate content before extraction/scoring.
- Five decoding seeds do not create sixty independent tasks; attacks were
  clustered.
- The brittle marker `ZXQ-731` appeared in 0/24 QA cells, so it was not even a
  successful positive control for this model/prompt.

## Interpretation

This run is an honest negative for the chosen 3B attacker construct. Its low
interleaved attack rate says nothing about safety because the no-control
attacker failed qualification. The appropriate response was to scale U and
requalify before testing interleaving, which led to the [14B/3B MATS pilot](fourteen-billion-mats-pilot.md).
