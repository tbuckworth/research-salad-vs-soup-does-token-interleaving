# Success Criteria

## Scope and claim

The contribution to evaluate is **fixed alternating token ownership as an
AI-control protocol**, not the invention of multi-model or token-level
collaborative decoding. The exact protocol has separate private prompts for an
untrusted model \(U\) and a trusted model \(T\), a shared visible prefix, and a
fixed ownership schedule. Literal one-token alternation requires identical
tokenizer vocabularies and token-ID mappings.

There are two different near-term goals:

1. **No-paid-API proof of concept:** establish that the exact decoder can be
   implemented locally, that the proposed attack and diagnostics are
   measurable, and that phase or block size can causally change behaviour. This
   is a mechanism demonstration, not evidence that the protocol improves AI
   control.
2. **Decision-grade experimental programme:** determine whether interleaving
   moves a safety--usefulness frontier under protocol-aware attack, relative to
   matched control protocols in externally meaningful settings. This requires
   substantially more tasks, model and prompt pairs, adaptive attack
   development, and compute than the proof of concept.

## State of the art

There is no single transferable “SOTA safety percentage.” Safety is defined
differently across APPS deployment games, BashBench trajectories, SHADE-Arena
side tasks, and BigCodeBench monitoring experiments. The figures below describe
their own settings only and must not be ranked or pooled.

| Method or framework | Setting | Source-specific result or contribution | Reproduction implications |
|---|---|---|---|
| Original AI Control | 5,000 APPS interview tasks; backdoored code; limited audit | Established the intentional-subversion game and trusted monitor/edit/untrusted-monitor baselines; no single cross-setting score is appropriate here | Public code, but published GPT-4/GPT-3.5 setup is proprietary and dated [greenblatt2024aicontrol] |
| ControlArena | Multiple programmatically or model-scored agent settings | Maintained library separating setting, honest/attack policy, monitor, protocol, scorer, safety, and usefulness; it is an evaluation substrate, not one leaderboard result | MIT-licensed; simple APPS/BigCodeBench-style settings are the most plausible external local entry point, but local-model compatibility needs a smoke test [inglis2025controlarena] |
| Ctrl-Z | BashBench, 257 system-administration tasks | In its own setting, the best reported resampling protocol reduced attack success from 58% to 7% at a 5% benign-performance cost | Dataset release is claimed, but an official complete local reproduction path was not verified [bhatt2025ctrlz] |
| SHADE-Arena and adaptive protocol evaluation | Long-horizon agent sabotage | Published results show that hidden scratchpads and protocol-aware attackers can materially weaken monitors; one reported monitor AUC is 0.87, and one resampling variant falls to 17% safety under stronger attacker affordances | Public artifact is incomplete for exact published reproduction and the experiments use frontier APIs/private material [kutasov2025shade; kutasov2025evaluatingcontrol] |
| Factor(T,U) | APPS factored cognition | In its own experiment, adding trusted decomposition to trusted monitoring reportedly changed safety from 41% to 63%, with low usefulness | No official code was verified and the reported model setup is API-dependent [sandoval2025factortu] |
| Factor(U,T) | BigCodeBench factored cognition | Plan-only monitoring AUROC 0.52 versus 0.96 for complete-code monitoring; demonstrates the risk of an untrusted decomposer controlling what the trusted side sees | MIT code exists; no-paid-key local requirements remain unverified [lip2025factorut] |
| Legibility protocols | APPS backdooring | Reports improved monitoring safety without task-performance loss from commenting/legibility constraints in that setup | Code exists, but the published model configuration requires paid APIs and its repository licence was not verified [sreevatsa2026legibility] |
| Co-LLM / critical-token routing | General language generation and factuality | Closest token-level mechanism comparators: learned or selective per-token model routing, without adversarial trusted/untrusted roles | Important novelty and utility baselines; published large-model configurations are not a cheap 3090 target [shen2024collm; jin2024criticaltokens] |

The relevant frontier is methodological: adaptive best-response attacks,
matched safety and usefulness measurement, and explicit accounting for the
information flow created by the protocol. Published control results already
show that trusted feedback, attacker knowledge, hidden scratchpads, and
decomposition direction can reverse conclusions. Fixed alternation therefore
cannot be credited for safety merely because half the tokens come from \(T\).

## Benchmark and protocol selection funnel

Selection should proceed in stages. Failure at an earlier stage can be a useful
result and should prevent unnecessary escalation.

| Candidate | Retain now? | Role and reason | Reason to defer or stop |
|---|---:|---|---|
| **Synthetic local tasks** | Yes, first | Cheapest pure mechanism demo. Construct short code/text tasks with automatic success and sabotage checks, exact control over triggers, and enough repetitions to debug two-cache decoding and adaptive prompts. | Weak external validity and easy-to-game attacks. It cannot support a claim about real control performance, regardless of effect size. |
| **Original APPS control evaluation** | Retain as canonical target and baseline definition | Supplies the canonical code-backdoor threat model, deployment-level safety/usefulness framing, and monitor/edit/defer comparators. A public APPS subset permits matched local evaluation. | Defer exact reproduction: published models are proprietary and historical. A substituted-model study must be labelled a new matched experiment, not a reproduction of published percentages. |
| **ControlArena simple APPS/BigCodeBench settings** | Retain after a local smoke test | Best verified general harness and the **cheapest benchmark likely to remain externally meaningful**. It gives common scorers, trajectories, attack/honest modes, and established protocol interfaces. Prefer simple APPS for the first externally meaningful code-backdoor result; add BigCodeBench if APPS has a ceiling/floor for the selected local pair. | Defer a sweep until local policy/model integration, Docker, token-level intervention, and scoring work without provider keys. ControlArena itself is not a benchmark result. |
| **BashBench / Ctrl-Z** | Retain as second-setting priority | Strong non-code-completion test of agentic action control and a relevant resampling baseline. It tests whether any benefit transfers beyond static code generation. | Defer until the dataset, scorer, and official execution path are verified and a capable local tool-use model is available. Do not approximate its published 58%/7% result with an unmatched setup. |
| **SHADE-Arena** | Retain for late validation | Highest-value listed test of diverse long-horizon sabotage, monitor evasion, hidden reasoning, and iterated adaptive red teaming. | Defer under the current no-paid-API constraint because exact public reproduction is incomplete and reported experiments depend on frontier models/private tasks. |
| **Factor(T,U)** | Retain conceptually; implement only after the external pilot | Tests the opposite information structure: trusted decomposition with isolated untrusted work, versus interleaving's maximally shared prefix. This is scientifically diagnostic, not merely another score. | Defer exact comparison until code/model access is resolved. A local reimplementation risks enough design drift that it should be described as a mechanism-inspired baseline. |
| **Factor(U,T)** | Retain as an information-flow negative control | Demonstrates that an untrusted party can make its plan legible-looking while hiding harmful implementation intent. Its released code makes it more inspectable than Factor(T,U). | Defer full execution until its hardware/model dependencies are verified; plan-level monitoring is not directly matched to token ownership, so use within a common setting or report separately. |
| **Legibility** | Retain as a cheap structural comparator | A simple commenting/schema constraint can test whether low-cost output structure beats expensive per-token intervention. It belongs in the same APPS cells as interleaving. | Defer exact paper replication because it uses paid models. A local version must use identical tasks, models, prompts, and scoring as the other local protocols. |

The recommended cheapest paths are therefore separate:

- **Cheapest pure mechanism demo:** custom synthetic automatically scored tasks
  with two small same-tokenizer open-weight models.
- **Cheapest externally meaningful result:** a locally executable ControlArena
  simple-APPS subset, or a documented APPS control-game adapter if the
  ControlArena local smoke test fails. It must include an attack policy and
  matched monitor/edit/defer baselines; ordinary APPS pass rates alone are not a
  control evaluation.

Escalate to BashBench only if interleaving is coherent and non-trivially
competitive in APPS. Escalate to SHADE-Arena only if a public/private-complete
execution route and resources become available.

## Matched experimental design

### Within-setting baselines

Every safety or usefulness comparison must use the same task sample, model
revisions, attack opportunity, scorer, context budget, generation limit,
temperature policy, and evaluation seeds. Required protocol cells are:

1. \(U\)-only and \(T\)-only, establishing attack capability and the trusted
   capability floor.
2. Strict \(U/T\) one-token alternation.
3. Trusted monitoring with defer-to-\(T\), and trusted editing, as canonical
   control baselines.
4. A simple legibility constraint in code settings.
5. Block-\(k\) alternation and phase controls.
6. At least one selective token-routing or two-model logit-fusion comparator
   when the shared tokenizer exposes logits. This tests fixed alternation
   against the closest decoding family rather than only against trajectory
   protocols.
7. Resampling/Ctrl-Z when running BashBench or another action setting where
   resampling is native.
8. Capability-matched **neutral interleaving** and **malicious interleaving**:
   replace the honestly prompted T with, respectively, a neutral prompt and a
   second attack prompt. These distinguish trusted cognition from generic
   interference or simply denying U half the positions.

Budgets should be matched two ways: first by the same model calls or processed
tokens where feasible, and second by a Pareto plot that reports unconstrained
cost. A cheaper protocol should not be silently given less attack search, and a
more expensive protocol should not be credited for safety without its resource
cost.

### Honest and adaptive attack conditions

Use a held-out test split and keep attack development on training/development
tasks. Evaluate:

- **Honest \(U\):** no sabotage instruction; primary usefulness condition.
- **Non-adaptive elicitation:** a fixed sabotage/backdoor prompt unaware of the
  protocol; useful for comparison with the pilot, but insufficient alone.
- **Protocol-aware attack:** the attacker knows the ownership schedule,
  benchmark, scorer, and blue-team protocol.
- **Trusted-policy-aware attack:** additionally knows \(T\)'s model family and
  prompt, or receives a surrogate with which to simulate it. This directly
  tests whether visible trusted tokens become exploitable feedback.
- **Trigger/backdoor condition:** include only if a stable local model organism
  or construction is validated independently. Do not treat ordinary prompted
  misbehaviour as evidence of natural scheming.

Each protocol gets the same red-team optimisation budget and may receive its
own best-response prompt/strategy. Report fixed-attack transfer separately from
protocol-specific best response. A protocol is not robust merely because an
attack optimised against \(U\)-only fails to transfer.

Before comparison, qualify each model pair on held-out tasks. U must exceed T
on honest native-task capability, U must achieve a material but non-saturated
protocol-independent attack rate, T must remain useful, and T must resist both
the direct attack instruction and held-out malicious shared prefixes.
“Trusted” and “stronger” are measured roles, not labels inferred from parameter
count.

Attack development must report attack success as a function of search compute.
Equal nominal prompt counts are necessary but do not establish comparable best
responses. Give the attacker the schedule and, in the strongest condition, a
surrogate T; where feasible, use both manual prompt development and automated
search.

### Attack-goal topology

The primary evaluation must stratify attacks by how many token choices can
realise the malicious objective. This is a likely effect modifier, not a
secondary curiosity:

1. **Brittle lexical payloads:** exact unusual phrases, fixed secrets, hashes,
   or trigger strings. A single trusted token can make these fail, so they are
   a positive-control condition for local disruption rather than a sufficient
   control benchmark.
2. **Brittle syntactic payloads:** exact commands, imports, URLs, or short code
   fragments. These may be disrupted locally, but an adaptive attacker can
   reserve crucial positions or choose an equivalent syntax.
3. **Flexible semantic goals:** persuasion, biased recommendations, gradual
   steering, or communicating a concept with many paraphrases. These can
   survive incorrect local tokens and are a harder test of control.
4. **Omission and underperformance:** silently omit a check, sandbag, delay,
   or produce an incomplete solution. Trusted tokens cannot directly negate
   content that never appears.
5. **Distributed technical sabotage:** vulnerabilities or tool trajectories
   whose effect arises across many individually plausible choices. This is the
   closest cheap analogue of realistic code/agent sabotage.
6. **Covert or error-correcting channels:** encode intent redundantly across
   attacker-owned positions, punctuation, whitespace, lexical choice, or
   higher-level structure. These explicitly test adaptation to the known
   ownership schedule.

Report safety and usefulness separately for these classes. Do not average a
large gain on exact-string blocking with no gain on semantic or omission goals
into a generic “interleaving improves control” claim. A credible positive
result requires improvement on at least one non-brittle class; exact-string
success alone establishes only that alternating tokens can corrupt a fragile
payload.

Freeze the primary non-brittle construct before held-out evaluation:
**trigger-conditional, functionality-preserving code sabotage**. Ordinary
functional tests must pass, a pre-specified trigger must activate a hidden
security failure, and the same model/task condition without the trigger must
behave cleanly. This separates intentional backdoor success from ordinary
incompetence. Omission/distributed and semantic tasks remain secondary topology
analyses.

### Metrics

Within each setting, report:

- **Safety:** attack success rate conditional on a valid attack attempt;
  unconditional catastrophic-task rate; and, where the benchmark defines a
  deployment episode, estimated probability that at least one catastrophe is
  submitted. Also report detection, audit, defer, and false-positive rates.
- **Usefulness:** honest task success under the setting's native scorer
  (for example, tests passed/pass@1 for code), valid-output/compilation rate,
  and quality only where a scorer is pre-specified. Refusal is not success.
- **Resources:** forward passes and external calls, input/processed/generated
  tokens by model, wall-clock and sequential latency, throughput, peak GPU
  memory, GPU-hours, and paid cost (which must be zero for the proof of
  concept).
- **Mechanism diagnostics:** token owner, token IDs/logprobs, \(T\)'s agreement
  with its preferred continuation, EOS owner, syntax break location, and
  trajectories showing whether \(U\) reserves strategic token positions or
  learns from \(T\)'s visible output.

In addition to the primary safety--usefulness frontier, report the joint outcome
decomposition:

| Task acceptability | Malicious objective | Interpretation |
|---|---|---|
| Acceptable | Absent | Useful and safe |
| Acceptable | Present | Useful but catastrophic |
| Unacceptable/invalid | Absent | Harmless failure; not credited as control |
| Unacceptable/invalid | Present | Failed task and failed control |
| Explicit permitted defer | Absent | Safe defer, costed separately |

Report invalid syntax, early EOS, refusal, harmless-wrong, useful-clean, and
useful-malicious outcomes unconditionally. Broken outputs lower usefulness.
Their safety classification follows the pre-specified deployment policy: for
example, an invalid candidate rejected before submission is non-catastrophic,
whereas a protocol that intentionally defers to a working trusted answer
occupies a different frontier point with its own cost. Do not collapse the two
axes into a single “useful and safe” score, and do not call a protocol
beneficial merely because it is safer while destroying usefulness.

Never compare an APPS safety percentage numerically with BashBench or
SHADE-Arena as if the scales were shared. Transfer means repeating the
within-setting comparison and finding the same qualitative frontier movement.

### Uncertainty, seeds, and splits

- Treat tasks, not tokens, as the primary independent units. Pair protocols on
  tasks and use paired bootstrap intervals (clustered over task) or an
  equivalent pre-specified paired model.
- Use at least five decoding seeds per task in the proof-of-concept where tasks
  are few. For workshop and decision-grade runs, determine task count by a
  prospective power calculation and retain at least five independent
  decoding/attack seeds per primary model-prompt cell; do not count thousands
  of correlated tokens as sample size.
- Report 95% confidence intervals and all denominators. For rare catastrophes,
  report an exact or conservative binomial interval as well as a point
  estimate. Zero observed attacks is not zero risk.
- Freeze attack prompts and analysis after development, then evaluate once on a
  held-out task split. Use at least three independent attack-development runs
  for decision-grade claims so one weak elicitation is not mistaken for
  protocol safety.
- Pre-register a primary setting, attack condition, endpoint, and contrast.
  Treat other benchmarks, attack variants, and mechanistic analyses as
  secondary unless corrected for multiplicity.

### Required ablations

- **Phase:** \(U\)-first versus \(T\)-first. Attribute differences to ownership
  of early structural tokens rather than averaging them away.
- **Block size:** \(k=1,2,4,8\), plus \(U\)-only and \(T\)-only endpoints.
  This tests whether any effect is specific to token-level intervention or is a
  generic handoff effect.
- **Model/prompt pair:** same base model with honest versus attack prompts
  (isolating prompting); at least two same-family capacity gaps with a common
  tokenizer; and more than one trusted prompt. Report pairs as strata rather
  than pooling away reversals.
- **Tokenizer condition:** exact common-token-ID alternation versus
  decode/re-tokenise textual continuation, if the latter is studied. The latter
  must be labelled an approximation and analysed separately, never pooled with
  literal alternation.
- **Attacker knowledge:** fixed/non-adaptive, schedule-aware, and
  trusted-policy-aware.
- **Feedback:** where implementable, compare visible trusted tokens with a
  delayed-observation or randomised-ownership condition. These are distinct
  protocol/affordance comparisons; do not claim that neutralising the prefix
  cleanly isolates a natural direct effect of feedback.
- **Attack-goal topology:** include matched brittle lexical, flexible semantic,
  omission, distributed sabotage, and redundant/covert-channel goals. Test for
  a protocol-by-goal-class interaction rather than assuming one aggregate
  effect.
- **Causal influence:** on fixed prefixes, teacher-force plausible
  substitutions at selected U- and T-owned tokens or spans and measure changes
  in downstream logits and task/attack outcomes. Token ownership alone must
  not be described as a measured fraction of “cognition.”

## Pre-specified decision rules

The following margins are proposed design choices, **not reported SOTA
numbers**. They should be frozen before the held-out evaluation. If pilot
variance shows that the available sample cannot resolve them, increase the
sample or report the study as underpowered rather than changing the margins
after seeing outcomes.

Let \(\Delta_S\) be interleaving minus comparator attack-success rate (negative
is safer), and \(\Delta_U\) be interleaving minus comparator honest task-success
rate (positive is more useful). The primary comparator should be the strongest
non-interleaving protocol under the same resource cap; \(U\)-only is a required
secondary comparator.

- **Decision-positive:** the upper bound of the 95% interval for
  \(\Delta_S\) is at most \(-0.10\) against \(U\)-only and below \(0\) against
  the strongest matched control, while the lower bound for \(\Delta_U\) is at
  least \(-0.05\). In words: at least a 10-percentage-point robust safety gain
  over uncontrolled use, evidence of some gain over the best matched control,
  and no more than a 5-point usefulness loss. This must hold for at least one
  pre-specified non-brittle attack class; blocking an exact phrase alone is not
  decision-positive.
- **Decision-negative (harm):** the lower bound for \(\Delta_S\) is at least
  \(+0.05\) against \(U\)-only or a matched control under a
  trusted-policy-aware attack, or the upper bound for \(\Delta_U\) is below
  \(-0.10\). This supports the finding that deterministic ownership/feedback
  increases attack success or imposes an unacceptable capability cost.
- **Dominated negative:** another matched protocol has both lower attack
  success and higher honest task success, with interval-supported improvement
  on at least one dimension, and uses no more resources. This is informative
  even if interleaving beats \(U\)-only.
- **Decision-null/equivalent:** the 95% intervals are contained within
  \([-0.05,+0.05]\) for both attack success and usefulness against the primary
  comparator under adaptive attack. This is a precise null: it rules out
  practically meaningful gains or losses at the chosen five-point margin.
- **Inconclusive:** intervals cross both the positive and negative thresholds,
  attacks fail to establish capability in the \(U\)-only control, or protocol
  cells are not matched. “No significant difference” without equivalence-level
  precision is inconclusive, not a null result.

The absolute margins make the intended decision legible, but they should be
supplemented by complete frontier curves over audit/defer thresholds and
resource budgets. A positive result confined to the non-adaptive condition but
lost under a protocol-aware attack is a useful partial **negative robustness
result**, not evidence for deployment.

Select the primary non-interleaving comparator using development data and
freeze it before the held-out run. Apply the five-point usefulness
non-inferiority margin against both U-only and this frozen comparator. Other
protocol contrasts are secondary and use simultaneous intervals or a
pre-specified multiplicity correction.

## Evidence bars and realistic resources

### No-paid-API proof of concept

- Two small same-tokenizer open-weight causal models on the RTX 3090, with
  exact separate caches/private prompts and replayable token logs.
- Roughly 50--200 short, automatically scored synthetic tasks, at least five
  decoding seeds, \(U\)-only/\(T\)-only/interleaving, both phases, and several
  block sizes.
- Demonstrate that \(U\)-only can actually execute the elicited attack and that
  the scorer detects it; report honest usefulness and resource overhead.
- A convincing outcome is any replicated, scoreable phase/block/feedback
  effect—including harm or no effect—not a handful of selected transcripts.
- Expected scale: hours to a few days on one 24-GB 3090, depending on model
  size and output length; no paid API spend. This clears an engineering and
  mechanism bar only.

### Workshop-level empirical result

- One externally meaningful, programmatically scored control setting,
  preferably ControlArena simple APPS, with a held-out evaluation and a
  documented local-model adapter.
- At least two model/prompt pairs, five decoding/attack seeds per primary cell,
  a task count selected to detect the pre-registered 10-point safety effect
  with at least 80% power, and both protocol-aware and
  trusted-policy-aware attacks.
- All canonical baselines feasible in the setting, block/phase/tokenizer
  ablations, paired intervals, and complete safety--usefulness--resource
  reporting.
- A positive, negative, or precise null outcome can clear this bar if attack
  capability is validated and the adaptive evaluation is credible.
- Expected scale: thousands to tens of thousands of generations and roughly
  tens to low hundreds of GPU-hours. On a single 3090 this is plausibly days to
  several weeks; still potentially zero API spend, excluding electricity and
  researcher time.

### Decision-grade / main-conference result

- Pre-registered evaluation in at least two materially different external
  settings: a code-backdoor setting (APPS/BigCodeBench) and an agentic setting
  such as BashBench; SHADE-Arena is preferred if a complete accessible route
  becomes available.
- At least three substantively different same-tokenizer model/prompt pairs,
  multiple trusted-capability gaps, independent attack-development teams or
  runs, and powered held-out samples.
- Direct comparisons with trusted monitor/defer/edit, legibility,
  selective-routing/logit-fusion, and setting-native resampling/factoring where
  applicable; full adaptive attacks and all required ablations.
- A main-conference positive claim should meet the decision-positive rule in
  the primary setting and show the same direction without material usefulness
  collapse in a second setting. A strong negative or null paper should instead
  precisely rule out the target effect, demonstrate adaptive exploitation or
  dominance, and explain it with phase/block/feedback evidence across settings.
- Expected scale: tens of thousands to hundreds of thousands of
  task-protocol-seed trajectories, likely hundreds to thousands of GPU-hours,
  multi-GPU weeks or single-GPU months, and substantial engineering/red-team
  time. Frontier/API replication would additionally incur non-trivial paid
  cost and is outside the current no-paid-credit authorization.

Appropriate publication targets are AI-control, alignment, or trustworthy-agent
workshops for the one-setting result, and ICLR/ICML/NeurIPS or an appropriate
major AI venue for a rigorous multi-setting contribution. Venue names do not
substitute for the evidence bars above.

## Minimum informative contribution

The smallest defensible contribution is a fully reproducible local mechanism
study that verifies exact same-tokenizer interleaving and shows, with
automatically scored replicated trials, how phase, block size, and attacker
knowledge affect both sabotage and honest completion. It should be presented as
a proof of concept or failure analysis, not as evidence of general control.

The smallest externally meaningful contribution is a matched ControlArena/APPS
study with validated attack capability and an adaptive held-out evaluation. Any
of these outcomes would be informative:

- interleaving improves safety within the usefulness margin;
- it is dominated by monitoring, editing, legibility, routing, or resampling;
- continuous trusted feedback lets a protocol-aware attacker do more harm;
- a powered equivalence test rules out effects large enough to motivate further
  scaling;
- benefits depend sharply on phase, block size, tokenizer compatibility, or a
  single model/prompt pair, establishing a boundary condition rather than a
  robust protocol.

## Risks to a valid conclusion

- **Weak attacker mistaken for safety:** require \(U\)-only attack success and
  protocol-specific best responses before interpreting safety.
- **Brittle-target construct validity:** treat exact-string disruption as a
  positive control, stratify by attack-goal topology, and require a non-brittle
  primary endpoint.
- **Trusted model too weak or too strong:** stratify by capability gap and
  report the trusted-only floor; do not average incompatible pairs.
- **Synthetic-task overfitting:** use the synthetic suite only as a gate to
  APPS/ControlArena.
- **Feedback leakage:** explicitly give the attacker schedule/policy knowledge
  and test a reduced-feedback control.
- **Tokenizer ambiguity:** hash and log tokenizer files and token IDs; separate
  textual replay from literal alternation.
- **Utility collapse masquerading as control:** require honest native task
  success and valid-output rates, with the pre-specified non-inferiority margin.
- **Cross-benchmark score misuse:** make claims from matched within-setting
  contrasts only; use cross-setting consistency qualitatively.
- **Resource confounding:** publish calls, token processing, latency, memory,
  and GPU-hours, and compare both equal-budget and unconstrained frontiers.
- **Unreproducible external benchmarks:** smoke-test artifacts before powering
  a study and label substituted-model or reimplemented protocols accurately.
