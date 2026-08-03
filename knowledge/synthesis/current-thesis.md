---
title: Current thesis
type: synthesis
status: current
updated: 2026-08-03
tags: [synthesis, mechanism, research-thesis]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/audit/exp003-results-audit.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/audit-response.md
---

# Current thesis

Interleaved decoding is plausibly useful because mandatory trusted token
ownership repeatedly perturbs the local realization of a malicious plan while
retaining enough shared model-family structure for coherent generation. The
14B/3B pilot shows that this can happen without an obvious usefulness cost.
However, the same shared prefix gives U continuous feedback and a deterministic
schedule. A capable adaptive attacker may learn to route around T, recruit T,
or encode a robust plan only in U-owned positions.

## Candidate mechanisms

| Hypothesis | Current evidence | Status |
|---|---|---|
| T tokens break brittle or narrow malicious syntax | Four of five attacked task families were fully disrupted | `inference`, plausible |
| T semantically redirects the answer toward the public task | Honest and attack-mode functionality improved for U-first | `inference`, not localized |
| Any second model/noise would have the same effect | No neutral same-capability or generic routing control has run | `unknown` |
| U can exploit T's visible feedback | Prior literature makes this plausible; no adaptive interleaving test exists | `unknown`, load-bearing |
| Exact phrases are easier to block than flexible goals | Strong construction argument; frozen topology distinction | `proposal` plus qualitative support |
| Small models made the first pilot fail | 3B U failed qualification; 14B U passed and produced attack signal | `audited-counts`, bounded |

## Best interpretation of the evidence

The initial negative was not decisive evidence against interleaving. The
decoder was operational after the numerical-oracle confusion was separated,
and the 3B attacker was too weak/destructive. Scaling U to a code-specialized
14B model corrected the positive control and yielded a favorable fixed-attack
comparison.

The new result is also not decisive evidence for control. Its attacker was not
told the schedule, the twelve task clusters selected the scaffold, and no
fresh model replication or held-out evaluation exists. The audit verifies the
recorded arithmetic and rules out invalid-output breakage as the simple
explanation, but it does not close those construct-validity gaps.

## Research position

The protocol has crossed the threshold from “mechanically possible but
unmeasured” to “promising enough to red-team seriously.” The highest-value
next information is whether a qualified protocol-aware U restores attack
success. That test is cheaper and more decisive than immediately expanding to
all canonical benchmarks.

If the effect survives, the contribution could be a workshop-level or stronger
study of interleaved decoding as a control micro-protocol, with attack topology
as a central moderator. If it collapses under basic schedule awareness, the
negative result would still clarify that fixed token alternation interrupts
nonadaptive realizations rather than controlling an informed adversary.
