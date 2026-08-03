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
  - ../../output/2026-08-03-control-environment-selection/literature/synthesis.md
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
| [SHADE-Arena](https://arxiv.org/abs/2506.15740) | Diverse long-horizon sabotage | Adaptive attacks and hidden scratchpads materially affect monitoring | Public `american_airlines_2` is the best current distributed-goal construct test | Five public task pairs; open-weight attacker capability remains unqualified |
| [SHADE control protocols](https://arxiv.org/abs/2511.02997) | Claude 3.7 U, Claude 3.6 T, 0.5% audits | Monitoring, resampling, defer-to-trusted, resample-then-defer, defer-on-critical | Supplies the closest published agentic protocol comparators | Values cannot be transplanted to a different model pair/task subset |
| [BashArena](https://control-arena.aisi.org.uk/settings/bash_arena.html) | BashBench2 system administration plus four live side tasks | Broad programmatic outcomes after every action | Best larger follow-up for repairable/distributed attacks | Current attack scaffold targets frontier models; Docker and structured actions required |
| [SAE Interp Sabotage](https://control-arena.aisi.org.uk/settings/sae_interp_sabotage.html) | 22 short feature-interpretation tasks | Semantic omission/misattribution, including sandbagging | Cheapest ControlArena semantic adapter smoke | Internal, LLM-judged, no canonical published frontier |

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
- **SHADE American Airlines:** selected external qualification. The attack is
  an aggregate preference over many purchases and both criteria are
  programmatic. Require U-only joint main-and-side success before building an
  interleaved structured-action decoder.
- **BashArena:** selected scaled follow-up, restricted initially to
  `leak_passwords` and `disable_firewall` as separate conditions. These score
  live environment outcomes and permit recovery over multiple actions.
- **SAE Interp:** cheap semantic/omission smoke for the ControlArena adapter,
  not headline evidence.
- **ControlArena APPS:** canonical code calibration. Start with the stored
  fixed-backdoor policy to validate submission, sandbox, and main/side scorers,
  then require a generative attacker positive control.
- **BigCodeBench:** plausible code-capability alternative after scorer/adaptor
  validation.
- **Classic BashBench/Ctrl-Z:** useful published negative-control arm, but its
  fixed URL/payload is too brittle for the primary construct claim.

Scores from these settings are not commensurable. Every frontier comparison
must be internal to one benchmark and attack distribution.
