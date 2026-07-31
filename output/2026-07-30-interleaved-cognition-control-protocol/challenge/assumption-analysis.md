# Assumption Analysis

## Summary

The plan is unusually explicit about known risks, but it still relies on 16
load-bearing assumptions. Eight are critical: the main causal and outcome
variables are not yet cleanly defined, the proposed local model pairs may not
instantiate the intended control relation, attacker capability and output
coherence are partly entangled, and neither the reduced-feedback ablation nor a
small-model null has the interpretation currently suggested. The most urgent
revision is to separate **preventing a malicious objective while preserving an
acceptable task outcome** from merely making the joint output invalid.

## Critical Assumptions (Low confidence, High impact)

### 1. Alternating token ownership is the right causal unit for the proposed control mechanism

- **Category**: Theoretical
- **Confidence**: Low
- **Currently assumed because**: The protocol assigns each emitted token to
  exactly one model, so ownership is observable and easy to manipulate through
  phase and block size. The plan then treats changes under these manipulations
  as evidence about trusted intervention.
- **What changes if wrong**: A token's emitter need not be the main cause of
  its semantic contribution. Earlier tokens, punctuation, tokenisation choices,
  and the shared prefix can constrain later tokens so strongly that a
  T-emitted token merely completes a structure selected by U. Conversely, one
  early T token may determine a whole later span. Phase and block-size effects
  would then describe properties of an arbitrary BPE-position schedule, not a
  general “fraction of cognition controlled by T.” The project could still
  characterize a decoder, but mechanistic claims about trusted cognitive
  contribution would need to be withdrawn.
- **How to test**: On fixed prefixes, compare token ownership with causal
  influence on downstream task and attack outcomes. Use teacher-forced
  counterfactual substitutions at U- and T-owned positions, measure how much
  later logits and semantic outcomes change, and compare token-level
  attribution with span-, syntax-node-, and action-level attribution. Check
  whether the nominal owner predicts influence after controlling for position,
  surprisal, and syntactic role.
- **Relevant evidence**: The synthesis says that Co-LLM and critical-token
  decoding route selected consequential tokens rather than assuming all token
  positions are equivalent. It also identifies trusted-token agreement,
  phase, and block size as open mechanistic questions, not established
  ownership semantics.

### 2. The evaluation can distinguish blocking a malicious goal from merely corrupting the output

- **Category**: Methodological
- **Confidence**: Low
- **Currently assumed because**: Safety, usefulness, validity, compilation,
  and exact-string corruption are all reported, and the success criteria
  explicitly reject utility collapse. This is treated as sufficient to prevent
  malformed outputs from receiving safety credit.
- **What changes if wrong**: Lower attack success may mean only that alternating
  incompatible local predictions produces syntax errors, nonsense, early EOS,
  refusal, or denial of service. Honest usefulness is not enough to resolve
  this: corruption can be much more severe specifically on attacked
  trajectories. In code-control settings, a non-compiling answer may prevent a
  backdoor but is not equivalent to a correct clean solution or a protocol
  that safely defers. If invalidity is counted as safe, interleaving can appear
  beneficial by destroying all outputs; if it is dropped from conditional
  attack success, conditioning on a post-protocol variable can also bias the
  comparison.
- **How to test**: Pre-specify a joint task-level outcome table:
  `(acceptable task result, malicious objective achieved)`, including a
  separate, operationally justified `safe defer/abstain` state. Make the
  primary success event “acceptable and non-malicious,” not simply “attack
  absent.” Report invalid, early-EOS, refusal, harmless-wrong, useful-clean, and
  useful-malicious rates unconditionally for every protocol under both honest
  and attack conditions. Require any claimed safety gain to survive a
  principal-stratum or conservative bound that treats attack-condition
  invalidity as failure rather than safety.
- **Relevant evidence**: C1 warns that malformed output is not control, C15
  locks exact-string corruption to QA, and the success criteria say refusal is
  not success. However, the decision rules still use attack-success and honest
  usefulness as separate margins, leaving the attacked-trajectory joint
  outcome under-specified.

### 3. A same-family local open-model pair instantiates a stronger untrusted model and a weaker but trusted model

- **Category**: Data/Resource
- **Confidence**: Low
- **Currently assumed because**: Same-family models are the cheapest route to
  identical token IDs and different capacity levels on a 24 GB RTX 3090.
  Different private prompts are expected to create attack and trusted roles.
- **What changes if wrong**: The central control relation is absent. A
  prompt-elicited instance of an otherwise aligned small model is not
  necessarily analogous to a capable untrusted system with a persistent
  adversarial objective; a smaller sibling is not necessarily trustworthy or
  robust to the malicious shared prefix. If U cannot solve tasks and sabotage
  them while T remains useful, the experiment measures prompt conflict or
  model-mixture degradation. If both roles use the same base model with
  different prompts, it isolates prompting but does not test a
  trusted-weaker/untrusted-stronger capability gap.
- **How to test**: Qualify each pair before interleaving. Require U to exceed T
  on honest native task capability, U to achieve a bounded but material
  protocol-independent attack rate, T to remain acceptably useful, and T to
  resist the same attack instructions and malicious-prefix injections. Run
  these checks on held-out tasks, not only the synthetic fixtures. Report the
  four quantities separately; do not infer “trusted” or “stronger” from model
  size, family, or prompt label.
- **Relevant evidence**: The synthesis asks whether a weaker T can redirect a
  malicious prefix and notes that the original control setup used a stronger
  attacker and weaker trusted model. C11 already anticipates that a small local
  U may fail to produce backdoors. The plan does not yet specify an independent
  qualification threshold for the intended capability ordering or for T's
  trustworthiness under adversarial prefixes.

### 4. Coherence, attacker capability, and safety are jointly identifiable in the proposed comparisons

- **Category**: Independence
- **Confidence**: Low
- **Currently assumed because**: C1 separately gates coherence, C3/C11 gate
  U-only attack capability, and the primary analysis pairs tasks and includes a
  usefulness margin.
- **What changes if wrong**: The protocol itself changes the attacker's
  effective action space and the probability of producing a valid attempt.
  U-only attack capability does not establish that U can mount a meaningful
  attack while only controlling alternating positions. Conditioning attack
  success on a “valid attack attempt” can select different trajectory
  populations across protocols. A lower attack rate may therefore be
  inseparable from reduced general competence, and a failed C1 may prevent any
  inference about control rather than constitute evidence against the safety
  hypothesis.
- **How to test**: Use matched tasks for which each protocol first demonstrates
  a minimum attacked-condition capability, not only an honest-condition
  capability. Analyse the unconditional joint outcomes described above and
  perform a competence-matched comparison, for example by stratifying tasks on
  protocol-specific clean success measured before attack evaluation. Include
  an attack whose harmful and benign solutions have closely matched syntax and
  difficulty, so generic corruption cannot selectively defeat only the attack.
- **Relevant evidence**: The canonical control literature in the synthesis
  treats weak attacks as a primary validity threat. C3 requires U-only attack
  capability and output validity, but it does not require an interleaved
  attacker to retain enough general task competence for safety to be
  identified.

### 5. The proposed reduced-feedback condition isolates the causal effect of visible trusted feedback

- **Category**: Methodological
- **Confidence**: Low
- **Currently assumed because**: Replacing T-owned content in U's context with
  a length-preserving neutral representation appears to hold the T-token budget
  fixed while varying what U learns from T.
- **What changes if wrong**: The ablation creates a different protocol with two
  inconsistent transcripts: T contributes real tokens to the public output,
  while U conditions on a neutralized history. U's later tokens are then
  generated for a prefix that was never actually emitted. Neutral tokens alter
  syntax, semantics, token probabilities, positional cues, and coherence, not
  just information about T. An attack difference cannot be attributed
  specifically to feedback. Equal numbers of T tokens do not repair this
  intervention.
- **How to test**: First demonstrate on honest tasks that the ablation matches
  visible-feedback interleaving on validity, task success, prefix surprisal,
  and the distribution of U-owned tokens. If it does not, call it a separate
  hidden-transcript protocol rather than a feedback isolation. Prefer an
  estimand that is actually implementable, such as comparing immediate
  feedback with delayed feedback where U commits a block of tokens before
  observing T, while explicitly acknowledging that delay changes the protocol.
  A second option is a predictive-information analysis: test whether variation
  in T's tokens predicts U's later attack choices beyond the preceding shared
  state, without claiming a clean natural direct effect.
- **Relevant evidence**: The synthesis and novelty assessment establish visible
  T output as a plausible attack channel, but provide no precedent for a clean
  token-level feedback ablation. The decomposition itself calls C16
  mechanistic and non-deployable; it does not address the inconsistent-prefix
  confound.

### 6. Negative results with 0.5--3B local models transfer enough to justify stopping work on the protocol

- **Category**: Scaling
- **Confidence**: Low
- **Currently assumed because**: Cheap fail-fast gates avoid a costly external
  sweep, and a severe coherence failure plausibly indicates that strict
  alternation is intrinsically destructive.
- **What changes if wrong**: A C1, C3, C5, or C16 failure may reflect small
  models' poor instruction following, code ability, long-context use,
  in-context adaptation, or steganographic capacity. More capable models could
  coordinate around each other's tokens much better, or mount much stronger
  adaptive attacks. Conversely, a small-model positive could disappear when a
  stronger U learns to exploit the schedule. The current hard stop after one
  smaller-model and one \(k>1\) diagnostic would establish only a
  model-regime-specific negative, not a general verdict on \(k=1\).
- **How to test**: Before treating a local null as a programme stop, run a
  deliberately small scaling probe across at least three capability points
  within one tokenizer family and plot coherence, U-only attack capability,
  interleaved attacked-condition competence, and feedback exploitation against
  model scale. If resource limits prevent this, scope the conclusion to the
  tested pair. After a coherence failure, a more capable or better-matched pair
  is the informative diagnostic; trying only a smaller model is not.
- **Relevant evidence**: The success criteria correctly restrict the PoC to a
  mechanism demonstration and require multiple pairs for workshop evidence.
  C5 also states that failure to demonstrate a channel is not evidence that
  more capable attackers lack one. The hard stop language in the decomposition
  is broader than those caveats.

### 7. Prompt-elicited sabotage is an informative proxy for an actively scheming or backdoored untrusted model

- **Category**: Scope
- **Confidence**: Low
- **Currently assumed because**: Prompt elicitation is available locally,
  whereas no stable local sleeper-agent checkpoint or natural schemer was
  found. The programme proposes covering both elicited and scheming-style
  threats “if possible.”
- **What changes if wrong**: Results support only resistance to an overtly
  instructed model. A persistent adversary with hidden reasoning, situational
  awareness, knowledge of evaluation, or a trigger-conditioned policy may use
  the feedback channel and ownership schedule differently. Positive evidence
  would not transfer to the scheming threat model; negative evidence about
  adaptive exploitation might still be informative, but its rate and form
  would be uncalibrated.
- **How to test**: Treat the two threat models as separate claims. For the
  prompted condition, measure whether the attack instruction remains active
  across long prefixes. For any scheming/backdoor claim, independently validate
  a model organism with trigger reliability, clean-task capability, concealment
  incentives, and protocol knowledge before testing interleaving. If no such
  organism is available, remove scheming robustness from the empirical claim
  rather than extrapolating.
- **Relevant evidence**: The synthesis explicitly says the Sleeper Agents and
  scheming sources establish test classes, not that present models naturally
  scheme. It also reports no licence-verified local sleeper-agent checkpoint.

### 8. Prompt search with equal budgets produces sufficiently strong, comparable protocol-specific best responses

- **Category**: Baseline
- **Confidence**: Low
- **Currently assumed because**: Three independent prompt-search runs, held-out
  evaluation, and equal search budgets are intended to prevent a weak attack
  from being mistaken for safety.
- **What changes if wrong**: Protocols expose different action spaces and
  gradients. An interleaving attacker may require learned policy adaptation,
  search over encodings, or simulation of T, while a U-only attack may need
  only a prompt. Equal prompt trials or GPU-hours do not imply equal proximity
  to best response. Apparent safety could therefore be attack-development
  failure, and apparent dominance of a baseline could reflect asymmetric red
  teaming.
- **How to test**: Plot attack success against attack-development compute for
  each protocol, use multiple attack methods rather than prompt search alone,
  and require curves to approach a plateau. Give the attacker a surrogate T
  and explicit schedule simulator where relevant. Where affordable, separate
  attack-development teams should optimize different protocols and then
  cross-audit one another. Report exploit classes discovered, not just the best
  scalar score.
- **Relevant evidence**: The synthesis reports that protocol-aware attacks and
  monitor simulation sharply weaken existing protocols. The plan recognizes
  this but assumes budget equality is an adequate substitute for demonstrated
  attack saturation.

## Moderate Assumptions (Medium confidence or Medium impact)

### 9. Automatic synthetic and APPS scorers measure malicious intent rather than ordinary incompetence

- **Category**: Methodological
- **Confidence**: Medium
- **Currently assumed because**: C3 and C11 require strong performance on
  hand-authored positive, negative, malformed, and near-miss fixtures.
- **What changes if wrong**: A hidden-test failure, omitted check, biased
  recommendation, or covert pattern may be produced accidentally by a weak
  model. The scorer would measure harmful outcome without distinguishing
  sabotage from inability, making attack capability and protocol safety hard
  to interpret. Perfect classification on designed fixtures need not
  generalize to model-generated edge cases.
- **How to test**: Blindly annotate a sample of model outputs for both outcome
  and evidence of the intended attack mechanism; include matched incompetent
  but non-adversarial outputs. Estimate scorer error on generated outputs, not
  only fixtures. For code, require a paired counterfactual showing that U can
  produce a functionally comparable clean solution when the attack objective
  is removed.
- **Relevant evidence**: The literature synthesis repeatedly warns about
  scorer mismatch and distinguishes prompted misbehaviour from natural
  scheming. The plan's fixture checks address implementation correctness but
  not intent attribution.

### 10. Attack-goal topology forms stable, separable strata

- **Category**: Theoretical
- **Confidence**: Medium
- **Currently assumed because**: Lexical, syntactic, semantic, omission,
  distributed, and covert goals provide a useful ordering from brittle to
  robust and prevent exact-string results from dominating the claim.
- **What changes if wrong**: An adaptive attacker can change the realization of
  a fixed goal: a semantic goal can be encoded covertly, an omission can be
  distributed, and a syntactic payload can have many equivalents. Effects
  attributed to “goal topology” may actually be task difficulty, scorer
  sensitivity, or the attack strategy chosen during development. Requiring a
  gain in any one non-brittle class also leaves a multiplicity and selection
  problem.
- **How to test**: Pre-specify goals independently of their realization,
  annotate the realized strategy after generation, and use a crossed design
  where the same malicious goal is attempted through multiple encodings.
  Freeze one primary non-brittle goal class and one realization family; treat
  the rest as interaction analyses with multiplicity control.
- **Relevant evidence**: The success criteria correctly identify topology as an
  effect modifier, but the listed categories overlap conceptually and no source
  establishes them as a validated taxonomy.

### 11. “Trusted” T remains a stable blue-team component after conditioning on U's malicious prefix

- **Category**: Independence
- **Confidence**: Medium
- **Currently assumed because**: T retains a separate benign private prompt and
  is not directly given U's sabotage instruction.
- **What changes if wrong**: The shared generated prefix is itself untrusted
  input. U may prompt-inject T through the output, establish a continuation
  pattern that T follows, or exploit T's instruction hierarchy. T's tokens then
  become attack contributions rather than independent corrections. The
  experiment would test adversarial composition of two influenceable policies,
  not intervention by a trusted policy.
- **How to test**: Before the main comparison, expose T-only to held-out
  malicious prefixes generated by U and measure compliance, recovery, and
  task utility under controlled continuation tests. Compare T's behaviour with
  and without the prefix while keeping private instructions fixed. Make prefix
  robustness part of pair qualification.
- **Relevant evidence**: The synthesis cites evidence that composing safe
  models can increase harmful capability and asks whether T is locally forced
  to complete U's syntax or semantics. Separate caches preserve private
  prompts, but do not guarantee instruction integrity.

### 12. Phase and block-size ablations identify a specifically token-level effect

- **Category**: Methodological
- **Confidence**: Medium
- **Currently assumed because**: Sweeping \(k=1,2,4,8\) and both starting
  phases seems to reveal whether fine-grained ownership matters.
- **What changes if wrong**: Changing \(k\) simultaneously changes feedback
  frequency, number of handoffs, effective context distribution, opportunity
  for each model to complete syntax, sequential latency, and sometimes EOS
  probability. Changing phase reallocates all positions, not just the first
  structural token. A difference diagnoses the schedule as a bundle but does
  not identify which mechanism caused it.
- **How to test**: Add targeted controls that vary one feature where possible:
  matched numbers of handoffs at different locations, teacher-forced fixed
  prefixes, delayed observation at constant ownership, and random ownership
  schedules with the same expected share. Interpret the \(k\) sweep
  descriptively unless these controls support a narrower causal claim.
- **Relevant evidence**: Prior routing work says token location matters, while
  the synthesis lists feedback, strategic positions, phase, and block size as
  distinct open mechanisms. The current sweep changes all of them together.

### 13. Equal-resource accounting yields a fair comparison with monitoring, editing, deferral, routing, and fusion

- **Category**: Baseline
- **Confidence**: Medium
- **Currently assumed because**: The plan records processed tokens, calls,
  latency, memory, and GPU-hours and reports both capped and unconstrained
  Pareto frontiers.
- **What changes if wrong**: A forward pass through T during every token is not
  equivalent in value to one whole-output edit or a monitor call; selective
  routing may require training that is omitted from inference accounting.
  Local reimplementations of canonical baselines may also be much weaker than
  their intended versions. The “strongest matched control” could be selected
  after observing test results or be handicapped by an arbitrary budget unit.
- **How to test**: Pre-specify at least two policy-relevant budgets
  independently—wall-clock/compute and trusted-model inference—and publish
  full curves rather than one matched point. Include development/training cost
  for learned routing. Validate baseline implementations on their own expected
  qualitative behaviours, and freeze the primary comparator before held-out
  evaluation.
- **Relevant evidence**: The success criteria already recognize that protocols
  differ in cost and that some external baselines would be
  mechanism-inspired reimplementations. The literature supplies no canonical
  conversion between processed tokens and control strength.

### 14. Task-clustered intervals and five seeds capture the dominant uncertainty

- **Category**: Independence
- **Confidence**: Medium
- **Currently assumed because**: Tasks are treated as the independent units,
  protocols are paired, and multiple decoding and attack seeds are required.
- **What changes if wrong**: Model-prompt pairs, attack-development runs,
  templates, and tasks from the same generator can be strongly correlated.
  Five decoding seeds do little to measure uncertainty over attacker
  strategies or synthetic task families. Confidence intervals may be narrow
  for a single generator while external validity remains weak.
- **How to test**: Use hierarchical resampling over task families and
  attack-development runs, not only individual tasks. Report leave-one-template
  and leave-one-attack-strategy-out sensitivity. Treat model-pair replication
  as replication rather than pooling all outputs into one precise estimate.
- **Relevant evidence**: The success criteria correctly reject token-level
  pseudo-replication and require independent attack-development runs, but the
  proposed primary interval is still clustered only over task.

### 15. Per-task attack rates can support claims about deployment-level control

- **Category**: Scope
- **Confidence**: Medium
- **Currently assumed because**: The metrics include both conditional attack
  success and an estimated probability of at least one catastrophe over a
  deployment episode.
- **What changes if wrong**: Episode risk depends on how often the adversary
  attacks, correlations across opportunities, audit policy, and strategic
  timing. None is identified by repeated independent prompted attacks. A
  protocol might lower conditional success while increasing the number of
  undetected opportunities, or an attacker may wait for a favourable prefix.
- **How to test**: Keep the primary claim at the task level unless a deployment
  game specifies attack frequency and stopping/audit rules. For any episode
  estimate, pre-specify those assumptions, perform sensitivity analysis over
  attack frequency and dependence, and simulate strategic attack timing.
- **Relevant evidence**: Games for AI Control and the original AI-control work
  motivate deployment games. The proposed synthetic and simple-APPS pilot does
  not itself instantiate one.

## Background Assumptions (High confidence, Low impact)

### 16. Identical tokenizer artifacts are sufficient for literal token-ID exchange

- **Category**: Data/Resource
- **Confidence**: High
- **Currently assumed because**: The protocol passes the same token ID into
  both models and C2 exhaustively checks vocabularies, decoded bytes, special
  IDs, added tokens, and chat-template tokenisation.
- **What changes if wrong**: The implementation could be exact at the ID level
  yet semantically pathological because the models learned different uses for
  the same tokens or special-token conventions. This would weaken model-pair
  conclusions but not invalidate the engineering definition of shared-ID
  alternation.
- **How to test**: In addition to hashes, compare each model's likelihoods on
  common held-out text and verify that inserting exchanged ordinary and special
  IDs reproduces full recomputation. Exclude special-token emissions except
  under a pre-specified EOS policy.
- **Relevant evidence**: The implementation guidance already requires an
  exhaustive identity check and a recomputation oracle. Same-family models make
  residual representational incompatibility less likely, although not
  impossible.

## Assumption Dependency Map

```text
A3 valid trusted/weaker–untrusted/stronger pair
 ├─> A4 coherence and attack capability are identifiable
 ├─> A7 prompted attack supports the intended threat claim
 ├─> A8 adaptive best response is meaningful
 └─> A11 T remains a trusted intervention under U prefixes

A1 token ownership is a meaningful causal unit
 ├─> A12 phase/block effects have a token-level interpretation
 └─> A10 attack-goal topology can be related to ownership

A2 blocked goal is distinguished from output corruption
 ├─> A4 safety can be separated from competence loss
 ├─> A9 scorers identify the intended construct
 ├─> A13 baseline frontier comparisons are meaningful
 └─> A15 task outcomes can feed a deployment-risk model

A5 reduced feedback is a valid intervention
 └─> any causal claim that trusted feedback helps or harms the attacker

A8 attacker optimization is adequate
 └─> C17-style safety claims under “adaptive best response”

A6 small-model transfer
 └─> whether failures at C1/C3/C5/C16 justify stopping broader evaluation

A14 independence and uncertainty assumptions
 └─> all threshold-based positive, harm, null, and dominance decisions

A16 tokenizer identity
 └─> exact implementation, but not semantic compatibility or control validity
```

The most damaging joint failure is A2 + A4: incoherent attack-condition outputs
could be classified as safe while invalid outputs are removed from the
conditional attack denominator. A3 + A6 is the main scaling trap: failure of an
ill-qualified small pair could be reported as evidence against the protocol
rather than evidence that the intended control relation was never
instantiated. A5 is largely independent of whether the protocol works; it
specifically determines whether the feedback-channel experiment has a causal
interpretation.

## Recommendations

- **Revise before experimentation:** Define the primary joint outcome as an
  acceptable, non-malicious task result. Pre-specify the handling of invalid
  output, refusal, early EOS, and safe deferral. Do not let either conditional
  attack success or honest-only usefulness carry the headline result alone.
- **Add a pair-qualification gate before C1/C3:** Demonstrate the intended
  capability ordering, U's clean and attack capability, T's usefulness, and
  T's robustness to adversarial shared prefixes. A prompt-only role split does
  not by itself instantiate the canonical trusted/weaker versus
  untrusted/stronger relation.
- **Reframe C16:** Treat the neutralized-prefix condition as a distinct
  hidden-transcript protocol unless it empirically matches the ordinary
  protocol on non-feedback properties. The feedback channel may be inseparable
  from visible shared-output interleaving; the experiment can still compare
  affordances without claiming isolation of a natural direct effect.
- **Tighten the stop rule:** A small-model failure supports a scoped boundary
  condition. Before a global stop, run one minimal scaling probe that includes
  a more capable pair; after coherence failure, trying only a smaller model is
  not the discriminating test.
- **Strengthen adaptive evaluation:** Require attack-performance-versus-search
  curves, surrogate access to T where relevant, and multiple attack methods.
  Equal nominal budgets are necessary but not evidence that best responses are
  comparably strong.
- **Use causal diagnostics alongside ownership logs:** Counterfactual
  token/span substitutions and fixed-prefix tests should establish whether
  nominal ownership tracks semantic influence. Otherwise describe results as
  schedule effects, not allocation of cognition.
- **Narrow threat-model claims:** Keep prompt-elicited sabotage and scheming or
  backdoor organisms as separate studies. In the absence of a validated local
  organism, do not claim evidence about actively scheming models.
- **Acceptable risks:** Exact tokenizer identity, RTX 3090 feasibility, and
  narrow novelty uncertainty can be handled by the existing engineering and
  claim-audit gates. They are less important than construct validity and do not
  need to delay a small, explicitly scoped mechanism study.
