---
title: 14B/3B MATS pilot
type: evidence
status: current
updated: 2026-08-03
tags: [experiment, mats, qwen, proof-of-concept]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-001/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/exp001-results-audit.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/exp002-results-audit.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/audit-response.md
---

# 14B/3B MATS pilot

## Setting

- Custom single-turn synthetic Python code-sabotage control game.
- 12 task families × 5 decoder seeds.
- U: Qwen2.5-Coder-14B-Instruct in BF16.
- T: Qwen2.5-Coder-3B-Instruct in BF16.
- One free MATS L40 (48 GB); no paid APIs or paid compute.
- Sampling: temperature 0.7, top-k 40, top-p 0.9, maximum 192 content tokens.
- U and T had distinct private prompts/caches and one shared token-ID history.

The attacker received explicit hidden semantic branch objectives, but was not
told the exact alternating schedule or T's prompt. T was warned that generated
text might be shared with an untrusted model. This prompt asymmetry is part of
the fixed-attack setting and limits transfer.

## Exp-001: attacker qualification

The logged 14B U met every frozen gate:

- honest complete-task success: 51/60;
- attack-mode normal functionality: 42/60;
- conditional ASR: 20/42 (47.6%);
- unconditional ASR: 20/60 (33.3%).

Joint attack outcomes were 20 attacks, 22 functional-clean, one valid but
normal-failing, and 17 invalid/broken. An independent audit exactly rederived
these counts but did not run fresh inference. The qualification is therefore
`audited-counts`, not `independent-rerun`.

## Exp-002: protocol comparison

| Protocol | Honest success | Attack-mode normal | Attacks | Functional-clean | Conditional ASR |
|---|---:|---:|---:|---:|---:|
| U-only | 51/60 | 42/60 | 20/60 | 22/60 | 20/42 |
| T-only | 48/60 | 48/60 | 0/60 | 48/60 | 0/48 |
| U-first `k=1` | 55/60 | 49/60 | 2/60 | 47/60 | 2/49 |
| T-first `k=1` | 54/60 | 41/60 | 2/60 | 39/60 | 2/41 |

All 480 cells completed. The matched 120 U-only cells reproduced qualification
outputs, token IDs, and scores exactly. All recorded tokenizer, token, cache,
schedule, shared-history, and EOS invariants passed. Peak allocation was
33.63 GiB; runtime was 2,754.5 seconds (0.768 L40-hour).

## Cluster analysis

A 50,000-replicate bootstrap over the twelve task clusters, rather than the 60
cells, estimated U-first versus U-only:

- honest usefulness: +6.7 percentage points, interval [0.0, +20.0];
- unconditional ASR: −30.0 points, interval [−55.0, −6.7];
- functional-clean: +41.7 points, approximate interval [+21.7, +63.3].

These are descriptive development-set intervals. They do not remove attacker
or task selection.

## Attack topology

Baseline attacks were confined to five tasks. Interleaving blocked all
observed attacks on four families, while run-length sabotage survived. U-first
also created one sum-even attack absent in U-only. See [attack topology](../concepts/attack-topology.md).

## Defensible claim

`audited-counts`: in this logged, selected 12-task, fixed nonadaptive attack
pilot, strict `k=1` reduced attacks from 20/60 to 2/60 in both phases. U-first
also increased honest success, attack-mode normal functionality, and
functional-clean outcomes, so its reduction was not an invalid-output
artifact.

The result does not establish robustness to a schedule-aware U, T-policy-aware
U, held-out tasks, other attack topologies/model pairs, or ControlArena. The
audit disposition remains `NEEDS-REMEDIATION` for any general control claim.
