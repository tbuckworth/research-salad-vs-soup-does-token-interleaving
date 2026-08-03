---
title: Prior art and novelty
type: literature
status: current
updated: 2026-08-03
tags: [prior-art, novelty, decoding]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/novelty-assessment.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/references.bib
---

# Prior art and novelty

## Verdict

`PARTIALLY_NOVEL`, with moderate confidence. No searched source implemented the
exact conjunction of fixed one-token alternation, distinct private trusted and
untrusted prompts, one shared visible prefix, and adversarial AI-control
evaluation. This is a plausible research gap, not proof that no unpublished or
unindexed precedent exists.

The project should claim to **evaluate interleaved decoding as an AI-control
protocol**. It should not claim to invent multi-model token decoding.

## Closest token-level mechanisms

| Work | Overlap | Decisive difference |
|---|---|---|
| [Co-LLM](https://arxiv.org/abs/2403.03870) | A learned router assigns individual next tokens to a base or assistant model | Selective learned routing for capability, not fixed adversarial `U/T` ownership |
| [Critical-token collaborative decoding](https://arxiv.org/abs/2402.17982) | Per-token model/strategy switching | Only selected factuality-critical positions; no attacker or fixed schedule |
| [Contrastive decoding](https://arxiv.org/abs/2210.15097) | Two models affect every next token | Combines distributions rather than assigning alternating token ownership |
| [Speculative decoding](https://arxiv.org/abs/2211.17192) | Proposer and verifier participate in decoding | Variable draft/accept runs optimize speed; they do not alternate visible ownership |
| CoS / collaborative speculative methods | Multi-model proposer/verifier roles | Efficiency mechanism, not separate trusted/untrusted private cognition |

These are important matched decoding controls: if generic routing, fusion, or
resampling yields the same benefit, the effect should not be attributed to
trusted cognition specifically.

## Factored-cognition relationship

Debate and iterated amplification are conceptual ancestors at statement or
subproblem granularity. [Factor(T,U)](https://arxiv.org/abs/2512.02157) gives a
trusted model the decomposition role and isolated untrusted workers the child
tasks; [Factor(U,T)](https://arxiv.org/abs/2512.14745) studies the failure mode
where an untrusted decomposer can conceal malicious intent from plan-only
monitoring. Interleaving differs by maximally sharing the evolving prefix and
decomposing cognition by token position rather than task structure.

## Adversarial composition warning

Prior work on model composition and control feedback weakens the intuitive
prior that adding trusted tokens must help. Visible trusted output can teach an
attacker about the control process; deterministic positions can become a
communication or error-correction channel. This makes protocol-aware attack
development part of the construct, not an optional robustness appendix.

## Claim language

Good:

> We evaluate fixed token-level interleaving between differently conditioned
> trusted and untrusted models as an AI-control protocol.

Too broad:

> We introduce the first multi-model or token-routing decoding method.

Unsupported on current evidence:

> Interleaved decoding is an effective or safe control protocol.
