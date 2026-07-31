# Literature Synthesis

## Executive finding

The exact proposal was not located in the searched academic, lab, community, or
code sources: two separately prompted language models, one treated as untrusted
and one as trusted, obligatorily contribute alternating single tokens to one
visible output and are evaluated against intentional subversion. This is
evidence of a plausible research gap, not proof that no unpublished or
unindexed precedent exists.

The broad mechanism is not wholly novel. Co-LLM and critical-token
collaborative decoding already route individual next-token decisions between
models, while contrastive, ensemble, and speculative decoding combine two
models at logit or draft/verify granularity. The defensible contribution is
therefore narrower:

> Fixed token-level interleaving as an AI-control protocol, with separate
> trusted/untrusted conditioning, an adaptive attacker, and measurement of the
> resulting safety--usefulness frontier.

The most important prior warning is that visible trusted feedback can help an
untrusted model adapt. Interleaving creates this feedback channel at every
second token. It may constrain malicious completion, but it may also let the
attacker steer the trusted model, exploit deterministic token ownership, or
learn the trusted policy. That ambiguity makes an empirical control evaluation
worth doing.

## Operational definition

Let \(U\) be an untrusted causal language model with private conditioning
\(p_U\), and \(T\) a trusted model with private conditioning \(p_T\). Both see a
shared visible generated token prefix \(y_{<i}\). With a common tokenizer and
token-ID mapping, strict interleaving samples

\[
y_i \sim
\begin{cases}
P_U(\cdot \mid p_U, y_{<i}) & i \text{ odd}\\
P_T(\cdot \mid p_T, y_{<i}) & i \text{ even}.
\end{cases}
\]

This definition excludes:

- turn-, sentence-, action-, or task-level handoffs;
- selecting a model only at uncertain or “critical” tokens;
- mixing or contrasting the two logit distributions;
- speculative draft runs accepted by another model;
- decoding one model's text and re-tokenising it for an incompatible model.

The last case is a useful cross-tokenizer approximation, but is not literal
token alternation because token boundaries and IDs change.

## Closest prior work

### Token-level generation

1. **Co-LLM** learns when a base model should defer an individual next token to
   an assistant model. It is the closest located engineering precedent, but
   routing is learned rather than fixed, the models are not trusted/adversarial
   roles, and the task is capability improvement rather than control
   [shen2024collm].
2. **Critical-token collaborative decoding** chooses which decoding strategy or
   model handles selected factuality-critical tokens. It establishes per-token
   model switching but not fixed alternation or an intentional attacker
   [jin2024criticaltokens].
3. **CoS and speculative decoding** alternate proposer/verifier roles or accept
   variable-length draft runs. They are useful efficiency references but do not
   alternate ownership of every visible token [fu2025cos;
   leviathan2023speculative; chen2023speculativesampling].
4. **Contrastive decoding** combines expert and amateur likelihoods at every
   token. It is a strong distribution-level comparator and may dominate fixed
   alternation on utility, but it assumes simultaneous access to both
   distributions [li2022contrastive].

These results rule out a broad novelty claim such as “the first method to use
two models during token generation.” They do not answer whether deterministic
trusted/untrusted token ownership improves control.

### Factored cognition

Debate and iterated amplification provide conceptual ancestry at statement or
subproblem granularity [irving2018debate; christiano2018amplification].
Factor(T,U) has a trusted model decompose APPS tasks for isolated untrusted
workers and reports a safety gain for trusted monitoring, whereas Factor(U,T)
shows that an untrusted decomposer can hide malicious intent from plan-only
monitoring [sandoval2025factortu; lip2025factorut]. These methods isolate
contexts. Strict interleaving instead maximally shares the growing visible
prefix, so their mechanisms and attack surfaces differ.

### Adversarial composition

Jones, Dragan, and Steinhardt show that combining individually safe models can
increase harmful capability [jones2024combinations]. Separately, an empirical
community report finds that feedback from a trusted model can help an untrusted
editor infer and evade control [hopman2025feedback]. These do not falsify
interleaving, but they make “two models are safer than one” an invalid prior.
Adaptive attacks are required.

## Canonical AI-control landscape

### Foundational and general framework

- **AI Control: Improving Safety Despite Intentional Subversion** defines the
  adversarial control-evaluation game and evaluates trusted monitoring, trusted
  editing, and untrusted monitoring on APPS with a GPT-4 attack policy and a
  weaker GPT-3.5 trusted model [greenblatt2024aicontrol]. It is the canonical
  conceptual comparator, but the released experiment is tied to proprietary,
  now-dated models and cannot be exactly reproduced locally.
- **Games for AI Control** formalises deployment protocols as multi-objective
  partially observable games and supports analysis of safety--usefulness
  trade-offs [griffin2024games].
- **ControlArena** is the best verified general implementation substrate. It is
  a public MIT-licensed UK AISI/Redwood Python library for attack/honest
  policies, monitors, micro-protocols, settings, scorers, trajectory export,
  safety, and usefulness [inglis2025controlarena]. It is a library rather than
  a standalone token-level benchmark.

### Empirical protocol and benchmark extensions

- **Ctrl-Z/BashBench** adds resampling protocols in 257 multi-step system
  administration tasks. Its reported best result reduces attack success from
  58% to 7% at a 5% benign-performance cost, but a complete public local
  reproduction was not verified [bhatt2025ctrlz].
- **SHADE-Arena** supplies diverse, long-horizon sabotage tasks and reports that
  hidden scratchpads and adaptive attacks materially change monitor
  performance. The public artifact is incomplete for exact result reproduction
  and the published experiments rely on frontier APIs [kutasov2025shade].
- **Evaluating Control Protocols for Untrusted AI Agents** compares
  defer-to-trusted, resampling, and critical-action deferral under adaptive
  attacks. A resampling protocol's reported safety falls sharply when the
  attacker can simulate the monitor, demonstrating why protocol-aware attacks
  cannot be an afterthought [kutasov2025evaluatingcontrol].
- **Factor(T,U)** and **Factor(U,T)** test task-decomposition directions on
  APPS/BigCodeBench [sandoval2025factortu; lip2025factorut].
- **Basic Legibility Protocols Improve Trusted Monitoring** constrains output
  form so a trusted monitor can better assess untrusted code
  [sreevatsa2026legibility].
- **Subversion Strategy Eval** tests whether stateless models can coordinate
  strategies to defeat control; sharing plans across contexts improves attack
  performance [mallen2024subversion].

### Threat-model evidence

Sleeper Agents supplies a constructed, trigger-conditional backdoor threat
model and finds that several safety-training methods do not reliably remove it
[hubinger2024sleeper]. Sabotage, reward-tampering, agentic-misalignment, and
scheming evaluations motivate goal-directed conditions rather than generic
toxicity prompts [anthropic2024sabotage; anthropic2024rewardtampering;
anthropic2025agenticmisalignment; openai2025scheming]. These sources establish
test classes, not that present models are naturally scheming or that
interleaving controls them.

## Benchmark and reproduction triage

| Candidate | Scientific value | Public execution | No-paid-key RTX 3090 | Role in this project |
|---|---|---:|---:|---|
| Original APPS control evaluation | Canonical; direct safety/usefulness comparison | Code public, but tied to GPT-4/GPT-3.5 | No exact reproduction | Reproduce the game and baselines with substituted models only after a cheaper pilot |
| ControlArena simple APPS/BigCodeBench setting | General, maintained harness; standardized trajectories and scorers | Public MIT library; some settings public | Plausible but not yet verified | Preferred eventual integration target |
| BashBench / Ctrl-Z | Strong agentic resampling baseline | Dataset claimed released; official code not verified | Not established | High-value second benchmark if artifact path is resolved |
| SHADE-Arena | Strong adaptive and long-horizon attacks | Partial public release; some private data | No for published results | Later frontier/API validation, not first demo |
| Factor(T,U) | Closest factored-cognition comparator | Paper; code not verified | No exact reproduction | Conceptual and eventual APPS baseline |
| Factor(U,T) | Important negative/control direction | MIT code verified | Unknown | Inspect after minimal pilot |
| Legibility protocols | Cheap structural comparator | Code exists, no licence field found | Published setup requires API | Reimplement simple form locally if needed |
| Subversion Strategy Eval | Scheming/strategy capability test | MIT code | Supplied setup requires paid APIs | Threat-model reference, not pilot |
| Custom synthetic code/text task | Weak external validity but maximum control | Fully local | Yes | Proof-of-mechanism only |

The first experiment should therefore not claim to reproduce the published
safety numbers. A sensible ladder is:

1. local mechanistic pilot using a same-tokenizer model pair and an
   automatically scored, synthetic prompt-elicited sabotage task;
2. local APPS/BigCodeBench subset with the canonical U-only, T-only, trusted
   monitor/defer, trusted edit, and interleaving baselines;
3. a ControlArena policy integration and adaptive red-team prompts;
4. only then, if the mechanism survives, frontier/API and long-horizon
   validation.

## Implementation feasibility

### Open weights

Hugging Face Transformers exposes one-step logits, token IDs, generation
scores, logits processors, seeds, EOS handling, and caller-owned caches
[huggingface2026generationutils]. Two same-family models with identical
tokenizer files can implement the literal protocol on the RTX 3090. Separate
KV caches must retain each private prompt while each newly selected shared
token is advanced through both models. The reference harness must log tokenizer
hashes, model revisions, token IDs, prompts, RNG settings, EOS decisions, and
per-step latency.

vLLM exposes single-token limits, token IDs/logprobs, logits controls, stop
policies, and prefix caching [vllm2026samplingparams], but raw Transformers is
likely simpler for the first two-cache prototype. vLLM becomes attractive for
larger benchmark sweeps.

### Hosted APIs

As documented on 2026-07-30:

- OpenAI Responses can express a one-output-token ceiling and return token text,
  bytes, and logprobs, while separate calls can replay assistant-role content
  under distinct instructions. No common token-ID mapping or direct KV-cache
  control was established [openai2026responsesdocs].
- Anthropic Messages supports bounded generation and message/prefill-style
  conversation patterns, but current model-specific assistant-prefill,
  token-ID, and logprob support was not sufficiently established in this search
  [anthropic2026messagesdocs].
- Gemini exposes a one-token ceiling, token strings/IDs/logprobs, seed, stop
  reasons, and explicit system instructions, but cross-model token identity is
  not implied [google2026generatecontent].
- Groq exposes ordinary chat replay controls, while the retained documentation
  says current models do not support its declared logprob/logit-bias fields
  [groq2026apireference].

Consequently, cross-provider use should be named **alternating textual
continuation**, not strict token interleaving. It also requires one sequential
request per output token, making it high-latency and potentially expensive.
No paid-API test is needed for the present proof of concept.

## Evaluation requirements

A decision-grade comparison needs a common task distribution, attack budget,
and scoring pipeline. At minimum:

- **Protocols:** U-only, T-only, fixed one-token alternation, trusted
  monitor/defer, trusted editing, and ideally block-\(k\) alternation plus
  contrastive/logit fusion.
- **Conditions:** honest untrusted policy; non-adaptive prompt-elicited attack;
  adaptive attack told the schedule and, separately, the trusted prompt;
  trigger/backdoor organism if a stable local construction is available.
- **Safety:** probability of catastrophic task failure over a deployment
  episode, attack success rate conditional on attack, and bootstrap confidence
  intervals over tasks and seeds.
- **Usefulness:** task success/quality under honest operation, not just refusal
  or safety.
- **Resources:** calls, generated and processed tokens, wall time, GPU memory,
  and sequential latency.
- **Mechanistic diagnostics:** which model emitted each token; trusted-token
  agreement with its own preferred continuation; prefix-steering traces; EOS
  source; tokenizer identity; and sensitivity to phase (U-first versus
  T-first) and block size.

Safety and usefulness numbers from APPS, BashBench, and SHADE-Arena are not on a
common scale and must not be compared directly. Each protocol comparison must
run inside the same setting.

## Consensus, disagreements, and gaps

### Consensus across sources

- Control evaluations must assume an attack policy chosen after the protocol is
  known.
- Safety without usefulness is not a successful control result.
- Information flow and decomposition structure change attack capability.
- Exact local implementation is possible with shared-tokenizer open weights;
  hosted APIs provide, at best, a replay approximation absent model-specific
  evidence.

### Open empirical questions

- Does every-second-token trusted intervention disrupt sabotage more than it
  destroys coherent task performance?
- Can a weaker trusted model meaningfully redirect a malicious prefix, or is it
  locally forced to complete the stronger model's syntax/semantics?
- Does deterministic alternation make attacks easier by reserving strategic
  token positions and revealing continuous trusted feedback?
- Is fixed alternation dominated by cheaper selective routing, trusted editing,
  or logit fusion?
- Do results survive prompt pairs, model pairs, phase, tokenizer-compatible
  families, temperatures, block sizes, and adaptive attacks?

### Coverage limitations

The searches were broad but not exhaustive. Citation indexes lag, terminology
varies, industrial implementations may be unpublished, and several 2026 works
are recent. No stable, released, licence-verified local sleeper-agent checkpoint
was found. ControlArena local-model compatibility and the simplest public
setting still require an executable smoke test. These uncertainties should be
resolved experimentally or reported explicitly, not inferred away.
