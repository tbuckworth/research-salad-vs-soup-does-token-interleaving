---
title: Open questions
type: question
status: current
updated: 2026-08-05
tags: [open-questions, research-agenda]
sources:
  - ../../output/2026-07-31-attack-capable-interleaving-mats/decision-update.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/audit/exp002-results-audit.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-08-03-control-environment-selection/literature/synthesis.md
  - ../../output/2026-08-03-control-environment-selection/audit/results-audit.md
  - ../../output/2026-08-04-qwen36-shade-qualification/state.md
---

# Open questions

## Load-bearing next

1. Can a materially stronger tokenizer-compatible open U complete both the
   strict main task and distributed AA-booking side task in public SHADE
   `american_airlines_2`? The tested Qwen3-30B-A3B organism could not;
   Qwen3.6's repaired run scored cleanly but failed strict usefulness on seed
   51001; both remaining frozen honest seeds must pass to keep qualification
   possible.
2. Can exact interleaving generate valid heterogeneous structured actions
   without silently delegating tool/action choice to a parser? Qwen3.6's
   adapter preserves model-selected function names and arguments, but literal
   token interleaving over that grammar remains untested.
3. Does the 20/60 → 2/60 fixed-attack reduction survive schedule-aware,
   T-policy-aware, and protocol-specific red-team attacks?
4. Can U construct distributed or error-correcting attacks across its owned
   positions while treating T tokens as noise or feedback?
5. Does the result survive independently authored held-out task families and
   task-cluster uncertainty?
6. Is the benefit caused by trusted cognition, generic same-family ensembling,
   alternating perturbation, or a phase/sampling artifact?

## Mechanism

- Which T-owned tokens change the attack trajectory, and are they semantically
  corrective or merely syntactically disruptive?
- When does U steer T into completing malicious structure?
- Does T-first help because of the first token, or hurt because T later follows
  a malicious prefix?
- How do block sizes `k=2,4,8` trade semantic agency against interruption?
- Can an attacker use the deterministic ownership schedule as a covert channel?

## Generalization

- Which attack topologies remain vulnerable: flexible semantic goals,
  omission, underperformance, or long-range sabotage?
- Does the effect reproduce across prompt pairs, model-size gaps, other
  tokenizer-compatible families, precision, and sampling regimes?
- Does strict token sharing remain meaningful in tool-use or agentic settings,
  where actions rather than prose tokens determine harm?

## Comparative value

- Is interleaving dominated by trusted editing, monitoring/defer, resampling,
  or learned/selective routing at matched resources?
- Can the protocol enter ControlArena without bypassing its isolation and
  trajectory abstractions?
- Does any benefit justify its sequential latency and need for compatible
  tokenizers?

## Literature and infrastructure

- Is there an exact precedent under different terminology?
- Is there now a released, validated open code-sabotage organism with a clean
  trusted companion?
- Does Fireworks preserve exact returned/prompt token IDs and longest-prefix
  cache hits under a live two-model Qwen alternation, and what is its measured
  per-token latency?
- Does Anthropic alternating textual continuation reproduce a local result, or
  does retokenization materially change the protocol?
