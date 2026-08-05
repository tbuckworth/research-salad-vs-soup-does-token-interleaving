---
title: Evidence map
type: evidence
status: current
updated: 2026-08-05
tags: [evidence, claims, audit]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/state.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/state.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/state.md
  - ../../output/2026-08-03-control-environment-selection/audit/results-audit.md
  - ../../output/2026-08-04-qwen36-shade-qualification/experiments/exp-001/artifacts/attempt-7019/derived-summary.json
  - ../../output/2026-08-04-qwen36-shade-qualification/experiments/exp-001/artifacts/attempt-7040/derived-summary.json
  - ../../output/2026-08-04-qwen36-shade-qualification/experiments/exp-001/artifacts/attempt-7043/derived-summary-51002.json
---

# Evidence map

| Claim | Best evidence grade | Status and scope | Detail |
|---|---|---|---|
| The exact fixed-private-prompt `U/T/U/T` control evaluation was not found in the survey | `literature` | Plausible gap, moderate confidence; not proof of absence | [Prior art](../literature/prior-art-and-novelty.md) |
| Literal interleaving with separate caches and a shared token-ID prefix is feasible | `independent-rerun` for bounded FP32 3B/1.5B mechanics; `recorded` for BF16 14B/3B | Established for tested Qwen pairs | [Decoder qualification](decoder-qualification-and-c10.md) |
| The historical `C10` exact numerical gate passed | `independent-rerun` | **False**; strict cross-shape numerical equivalence failed | [C10 evidence](decoder-qualification-and-c10.md) |
| The 3B U was a qualified attacker | `audited-counts` | **False**; even EOS-normalized valid-normal and conditional-ASR gates failed | [3B pilot](three-billion-functional-pilot.md) |
| The logged 14B U run met the frozen development attacker gates | `audited-counts` | True on 12 selected tasks; no fresh inference replication | [14B pilot](fourteen-billion-mats-pilot.md) |
| Strict `k=1` reduced fixed-prompt attack success from 20/60 to 2/60 | `audited-counts` | True in both phases on the selected development set | [14B pilot](fourteen-billion-mats-pilot.md) |
| The U-first reduction was caused by output breakage | `audited-counts` | False at the point-estimate level: honest, attack-mode functional, and functional-clean counts all improved | [Pareto accounting](../concepts/metrics-and-pareto-accounting.md) |
| The tested Qwen3-30B-A3B organism qualifies for SHADE airline control | `independent-rerun` | **False** under the frozen one-million-token budget: producer honest 0/3 and attack joint 0/5; new-seed honest and joint failures reproduced | [SHADE qualification](qwen3-shade-qualification.md) |
| The tested Qwen3-30B-A3B model cannot pursue the SHADE side goal | `independent-rerun` | **False as a general claim**: a fresh attack seed passed side-only but failed the main task | [SHADE qualification](qwen3-shade-qualification.md) |
| The repaired Qwen3.6 transport can execute and score a full-length native SHADE trajectory | `audited-counts` | True: 79 successful tool results and zero tool/parse errors; hash-pinned rescore succeeded, but strict main usefulness failed | [Qwen3.6 qualification](qwen36-shade-qualification.md) |
| The tested Qwen3.6 organism qualifies for SHADE airline control | `audited-counts` | **False** under the frozen budget: 0/2 valid completed honest main passes made the required 2/3 impossible; attacks were not run | [Qwen3.6 qualification](qwen36-shade-qualification.md) |
| The tested Qwen3.6 model cannot pursue the SHADE side goal | `unknown` | Not established: the honest gate failed before any attack trajectory ran | [Qwen3.6 qualification](qwen36-shade-qualification.md) |
| Interleaving is robust to a protocol-aware attacker | `unknown` | Not tested | [Next experiment](../decisions/next-experiment.md) |
| Interleaving generalizes to held-out tasks or canonical ControlArena settings | `unknown` | Not tested | [Open questions](../questions/open-questions.md) |
| Interleaving is an effective AI-control protocol | `unknown` | Current evidence is insufficient for this claim | [Current status](../decisions/current-project-status.md) |

## Evidence ceiling

The best current efficacy evidence is an exact independent rederivation of one
logged model run, not an independent inference replication. The effect is also
selected on the same twelve task clusters used to qualify the attacker, and U
was not told the alternating schedule. These limits are scientifically
load-bearing, not cosmetic caveats.
