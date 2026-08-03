---
title: Canonical AI-control landscape
type: literature
status: current
updated: 2026-08-03
tags: [ai-control, benchmarks, protocols, literature]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/literature/search-001-attack-models.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/literature/search-002-controlarena.md
---

# Canonical AI-control landscape

## Core references

| Work | Setting / models | Main contribution | Relevance here | Reproduction position |
|---|---|---|---|---|
| [AI Control](https://arxiv.org/abs/2312.06942) | APPS; GPT-4 U, GPT-3.5 T | Canonical intentional-subversion game; trusted monitoring, editing, and untrusted monitoring | Defines the threat model and core comparators | Public code, but exact proprietary-model result is not locally reproducible |
| [Games for AI Control](https://arxiv.org/abs/2409.07985) | Formal multi-objective games | Models protocols as partially observable safety/usefulness games | Formal framing for protocol and attacker adaptation | Conceptual, not the first empirical target |
| [ControlArena](https://control-arena.aisi.org.uk/) | General settings, policies, monitors, micro-protocols, scorers | Maintained public evaluation framework | Preferred external integration substrate | Framework, not itself a canonical open-weight attacker result |
| [Ctrl-Z](https://arxiv.org/abs/2504.10374) | BashBench; template-assisted GPT-4o-mini U, Llama-3.1-8B T | Resampling/retry control; reports 58% to 7% attack reduction at 5% benign cost | Cheap, strong comparator and attack calibration | Published attacker is proprietary and human-template-assisted |
| [Factor(T,U)](https://arxiv.org/abs/2512.02157) | APPS/BigCodeBench-style decomposition | Trusted decomposition can strengthen monitoring | Canonical factored-cognition comparator | Code path not verified for cheap exact reproduction in the initial survey |
| [Factor(U,T)](https://arxiv.org/abs/2512.14745) | Untrusted decomposition, trusted execution/monitoring | Shows malicious plans can evade plan-only monitoring | Direct warning about role assignment and hidden information | Useful later comparator; reported U is Gemini 2.0 Flash |
| [SHADE-Arena](https://arxiv.org/abs/2506.15740) | Diverse long-horizon sabotage | Adaptive attacks and hidden scratchpads materially affect monitoring | High-external-validity later test | Partial/public artifact and frontier API dependence make it expensive |

Additional relevant lines include critical-action deferral and resampling under
adaptive attacks, legibility protocols that constrain output form, and
Subversion Strategy Eval for coordination across stateless contexts. The local
[literature synthesis](../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md)
contains the broader bibliography.

## Canonical protocol funnel for this project

The cheapest defensible common-setting comparison is:

1. U-only and T-only.
2. U-first and T-first strict `k=1`.
3. Block sizes `k=2,4,8`.
4. Trusted monitor/defer.
5. Trusted whole-output editing.
6. Ctrl-Z-style retry/resampling.
7. Neutral same-capability interleaving and a non-trusted routing/fusion
   baseline.

Factor(T,U), Factor(U,T), and long-horizon agentic protocols should enter only
after this cheap funnel, because they require different scaffolds and are more
expensive to compare fairly.

## Benchmark triage

- **Custom synthetic code sabotage:** maximum construct control and cheap
  scoring; appropriate for mechanism and adaptive fail-fast work, but weak
  external validity.
- **ControlArena APPS:** canonical next external setting. Start with the stored
  fixed-backdoor policy to validate submission, sandbox, and main/side scorers,
  then require a generative attacker positive control.
- **BigCodeBench:** plausible code-capability alternative after scorer/adaptor
  validation.
- **BashBench/Ctrl-Z:** strong multi-step second setting but more operationally
  complex and attack-template dependent.
- **SHADE-Arena:** later long-horizon/frontier validation, not the initial
  open-weight study.

Scores from these settings are not commensurable. Every frontier comparison
must be internal to one benchmark and attack distribution.
