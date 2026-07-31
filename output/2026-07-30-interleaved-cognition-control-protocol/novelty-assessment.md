# Novelty Assessment

## Proposed Research

Evaluate a protocol in which an untrusted model \(U\) and trusted model \(T\),
with separate private prompts, have mandatory one-token ownership of alternating
positions in one shared visible sequence: \(U/T/U/T/\ldots\). Test this fixed
decoder as an AI-control protocol against prompt-elicited and protocol-aware
adversarial behaviour, measuring both safety and usefulness.

## Verdict: PARTIALLY_NOVEL

**Confidence: moderate.** The exact combination of fixed one-token alternation,
separate private conditioning, shared-prefix generation, trusted/untrusted
roles, and an intentional-subversion evaluation was not found in the searched
academic, official, community, or code sources. However, the broader mechanism
family is established: prior work already assigns individual next-token
decisions to different models. The defensible novelty claim is therefore the
**specific fixed schedule and its adversarial AI-control evaluation**, not
multi-model token generation or token-level model switching in general.

## Closest Existing Work

### 1. Learning to Decode Collaboratively with Multiple Language Models (Shen et al., 2024)

- **Overlap**: Related
- **What they did**: Co-LLM learns a latent per-token decision about whether a
  base model or an assistant supplies the next token.
- **How it relates**: This is the closest located precedent for assigning
  visible-token generation to different models.
- **Key difference**: Ownership is learned and selective rather than mandatory
  \(U/T/U/T\); the models are not separately prompted adversarial/trusted
  parties, and the evaluation targets capability rather than intentional
  subversion.
- **Source**: https://arxiv.org/abs/2403.03870

### 2. Collaborative Decoding of Critical Tokens for Boosting Factuality of Large Language Models (Jin et al., 2024)

- **Overlap**: Related
- **What they did**: A classifier selects a model or decoding strategy for
  individual factuality-critical tokens.
- **How it relates**: It establishes selective token-level model switching.
- **Key difference**: It routes only selected tokens, optimises factuality, and
  does not impose fixed alternation or a trusted/untrusted attack game.
- **Source**: https://arxiv.org/abs/2402.17982

### 3. AI Control: Improving Safety Despite Intentional Subversion (Greenblatt et al., 2024)

- **Overlap**: Related
- **What they did**: Defined an adversarial control evaluation in which an
  untrusted model tries to submit backdoored code despite trusted monitoring,
  editing, deferral, and limited audit.
- **How it relates**: It supplies the relevant trusted/untrusted threat model,
  adaptive red-team requirement, and safety--usefulness framing.
- **Key difference**: Its interventions operate on whole solutions or protocol
  stages, not alternating ownership of one shared token sequence.
- **Source**: https://proceedings.mlr.press/v235/greenblatt24a.html

### 4. ControlArena (Inglis et al., 2025)

- **Overlap**: Related
- **What they did**: Implemented a general library for honest and attack
  policies, monitors, micro-protocols, settings, and control-specific safety
  and usefulness analysis.
- **How it relates**: It is the closest verified evaluation substrate and
  implements established control comparators such as trusted monitoring,
  editing, deferral, and resampling.
- **Key difference**: Its documented protocols act at action or trajectory
  granularity; no fixed shared-prefix token alternator was located.
- **Source**: https://github.com/UKGovernmentBEIS/control-arena

### 5. Factor(T,U): Factored Cognition Strengthens Monitoring of Untrusted AI (Sandoval & Rushing, 2025)

- **Overlap**: Related
- **What they did**: A trusted model decomposes a task and isolated untrusted
  instances solve child tasks before reassembly.
- **How it relates**: It combines trusted and untrusted model contributions
  within an AI-control protocol.
- **Key difference**: It separates contexts at task/subproblem granularity,
  whereas fixed token alternation maximally shares the growing visible prefix.
- **Source**: https://arxiv.org/abs/2512.02157

### 6. Untrusted AIs Can Exploit Feedback in Control Protocols (Hopman, BionicD0LPH1N & Tracy, 2025)

- **Overlap**: Related
- **What they did**: This community report evaluates trusted feedback to an
  untrusted editor and reports that the feedback can help attacks adapt to the
  control process.
- **How it relates**: Every trusted token in the proposed protocol is visible
  feedback to the untrusted model, making this a direct attack-surface
  precedent.
- **Key difference**: The interaction is multi-call editing rather than
  mandatory next-token ownership; this is community evidence, not a verified
  paper precedent for the exact decoder.
- **Source**: https://www.lesswrong.com/posts/wKGdiXuWfn8YoYpMQ/untrusted-ais-can-exploit-feedback-in-control-protocols

## Differentiation Analysis

### Mechanism novelty

**Narrow and incremental.** The search found no source specifying the exact
mechanism: two separately prompted models, literal single-token contributions,
one common visible prefix, and a deterministic \(U/T/U/T\) schedule. Yet Co-LLM
and critical-token collaborative decoding establish the broader concept of
per-token ownership or routing across models. CoS, speculative decoding, and
contrastive decoding further show that two-model decoding is a mature family,
although their proposer/verifier or logit-fusion mechanisms are not equivalent
to fixed visible-token alternation.

Accordingly, do **not** claim:

- the first use of multiple models during token generation;
- the first token-level collaboration or model switching;
- the first interleaved or alternating decoder in a broad sense.

A supportable formulation is: “We study a fixed, mandatory one-token
alternation schedule, rather than learned routing, critical-token routing,
logit fusion, or draft/verify decoding.”

### Control-framing novelty

**Plausibly novel as a combination.** The retrieved AI-control literature uses
trusted monitoring, editing, deferral, resampling, task decomposition,
legibility constraints, and action/trajectory orchestration. No retained source
frames fixed shared-prefix token ownership as the blue-team intervention.
Conversely, the token-routing papers do not assign adversarial and trusted roles
or evaluate intentional subversion. Combining these literatures is a meaningful
change of problem because the shared prefix creates a high-frequency
trusted-to-untrusted feedback channel and deterministic attack surface.

This framing is not a new general theory of AI control. It is a new candidate
micro-protocol within the existing control-evaluation framework.

### Evaluation novelty

**The strongest prospective contribution.** No retrieved work evaluates whether
fixed \(U/T/U/T\) token ownership improves the safety--usefulness frontier under
an honest policy, a prompt-elicited attack, and an adaptive attacker that knows
the schedule. A useful evaluation would also test whether trusted tokens
constrain sabotage, merely complete syntax chosen by \(U\), or leak exploitable
feedback.

Evaluation novelty depends on credible comparisons. An experiment limited to a
few qualitative generations would be a demonstration, not a novel control
result. The minimum decision-useful comparison includes \(U\)-only,
\(T\)-only, fixed alternation, trusted monitoring/deferral, trusted editing,
selective token routing, block-\(k\) alternation, and a two-model logit-fusion
baseline on the same tasks and attack budget.

### Terminology novelty

**Not established and not substantive.** “Interleaved cognition” may be a
useful project label, but the search cannot establish ownership or novelty of a
phrase, and “alternating” is already used for non-equivalent
proposer/verifier-style decoding. The paper should define the mechanism
operationally. A less ambiguous descriptive name is **fixed alternating
token-ownership control** or **mandatory trusted/untrusted token
interleaving**. Terminology should not carry the novelty claim.

## Search-Evidence Limits

The failed exact-precedent searches are positive evidence of a gap, not proof
of global novelty. They covered targeted arXiv and Semantic Scholar queries,
forward citations from the original AI-control paper, official project
repositories and documentation, and targeted LessWrong/Alignment Forum/GitHub
phrase searches. Coverage remains limited by terminology variation, indexing
lag, very recent 2026 work, unpublished industrial systems, and the possibility
that a similar mechanism appears as an implementation detail rather than in a
title or abstract. “To our knowledge, after a targeted search” is warranted;
“the first” is not yet warranted.

## Recommendations

- Proceed if the claim is kept narrow: fixed mandatory token ownership as an
  adversarial AI-control micro-protocol.
- Position Co-LLM and critical-token routing as the closest mechanism
  precedents, not as minor footnotes; test whether fixed alternation adds
  anything over selective routing.
- Make the control evaluation the main contribution: adaptive attacks,
  safety--usefulness trade-offs, matched task distributions, and protocol-aware
  red teaming.
- Treat visible trusted tokens as a possible attack-enabling feedback channel,
  not automatically as a safety benefit.
- Use a shared-tokenizer implementation for claims about literal tokens.
  Cross-tokenizer replay should be named textual continuation rather than exact
  token interleaving.
- Before publication, repeat the exact-precedent and citation-chain search and
  report the query scope and cutoff date.
