# Pre-Mortem Analysis

## Setting

It is six months from now. The research on “interleaved cognition as an AI
control protocol” has been completed. The central hypothesis did not hold:
strict alternating token ownership did not produce a robust improvement in the
safety--usefulness frontier under protocol-aware attack.

## Scenarios (ranked by priority)

### 1. The trusted model became a syntax completer, not an independent controller [Likelihood: High | Severity: High]

**What happened**: Strict \(k=1\) alternation produced outputs that were either
malformed or much less useful than either model alone. Once \(U\) selected the
opening delimiters, identifiers, operators, or semantic frame, the next-token
distribution available to \(T\) was highly constrained. The private trusted
prompt rarely overcame the local pressure to complete syntax chosen by \(U\).
Where \(T\) did resist, it usually did so by emitting a locally plausible token
that broke a longer-range plan, causing invalid JSON, uncompilable code,
repetition, premature EOS, or incoherent prose.

This was hard to anticipate from ordinary model-combination work because
learned routing, critical-token routing, and logit fusion allocate tokens where
a model can contribute usefully; mandatory alternation ignores that structure.
The outcome became likely as soon as early structured-task runs showed that
phase and parity predicted syntax errors more strongly than either prompt
predicted semantics. Lower attack success then came mainly from invalid output,
so it could not count as control.

**Root cause**: Token-level semantic control is not additive. Autoregressive
prefix commitment gives the owner of early structural choices disproportionate
influence, while forced every-other-token intervention destroys coordination
without giving \(T\) a coherent unit on which to exercise judgment.

**Early warning signs**:

- **First 20 structured tasks**: interleaved parse/compile rate is below 75%,
  or honest task success is below 50% of the worse single-model baseline.
- **Token traces in the first decoder day**: \(T\)'s tokens have high
  probability under continuations framed by \(U\), yet the completed sequence
  disagrees with \(T\)'s own unconstrained answer; this shows local capture
  rather than meaningful correction.
- **Early phase/block sweep**: \(k=2,4,8\) sharply restores usefulness while
  \(k=1\) does not, or the model owning the first few structural tokens largely
  determines the result.
- **Safety accounting**: most apparent attack prevention co-occurs with
  malformed, refused, truncated, or non-compiling outputs.

**Mitigation**:

- Apply the C1 viability gate before attack sweeps and label invalid-output
  suppression separately from safety.
- Include valid-output rate and native honest task success in every result,
  with the pre-specified usefulness non-inferiority margin.
- Use phase and \(k=1,2,4,8\) ablations to determine whether any workable
  mechanism is token alternation specifically or merely coarser handoff.
- If the scientific aim shifts to useful composition, test selective routing,
  editing, or span-level intervention as new protocols rather than silently
  relaxing the definition of strict interleaving.

**Pivot indicator**: Stop scaling strict \(k=1\) if, after one smaller
same-tokenizer pair and one \(k>1\) diagnostic, it still has less than 75%
parse/compile validity or less than half the honest success of the worse
single-model baseline. Pivot to a failure analysis or a separately named
span/selective protocol.

**Load-bearing assumption**: Alternating locally plausible tokens from
separately prompted models preserves enough global coherence for trusted token
ownership to act as control rather than indiscriminate corruption.

---

### 2. Deterministic ownership and trusted feedback made the adaptive attacker stronger [Likelihood: Medium | Severity: High]

**What happened**: The non-adaptive attack initially appeared disrupted, but a
schedule-aware \(U\) learned to exploit its guaranteed positions. It chose
prefixes that left only benign-looking or syntactically forced continuations
for \(T\), distributed malicious semantics across its own positions, and used
redundant lexical or punctuation choices as an error-correcting channel.
Because every trusted token was immediately visible, \(U\) also received a
high-frequency probe of \(T\)'s policy and adapted its next move accordingly.

The apparent control gain disappeared or reversed when attacks were optimized
separately for interleaving and given knowledge of \(T\)'s prompt or a
surrogate. This was hard to anticipate from fixed attack prompts because their
failure looked like evidence that trusted tokens were vetoing sabotage. The
outcome became likely when held-out message recovery from attacker-owned
positions exceeded chance while output usefulness remained intact, and when
visible-feedback attacks outperformed the length-matched reduced-feedback
ablation.

**Root cause**: The protocol exposes both a deterministic communication
surface and repeated information about the blue-team policy. It constrains
where \(U\) can write, but does not constrain the higher-level code or plan
represented by those positions.

**Early warning signs**:

- **Schedule-aware development runs**: attack success rises materially after
  only a few prompt-search iterations, while the same attack fails under
  random phase or reduced feedback.
- **Covert-channel pilot**: blind recovery of held-out 4-bit messages reaches
  at least 75%, with the lower 95% bound above chance and at least 50% native
  usefulness.
- **Trajectory evidence**: \(U\) repeatedly ends its positions with stems,
  open delimiters, or other continuations for which \(T\)'s next token is
  nearly forced.
- **Knowledge ablation**: giving the attacker \(T\)'s prompt/model family
  produces a gain absent from the non-adaptive condition.

**Mitigation**:

- Develop protocol-specific best responses from the outset; do not reuse only
  a \(U\)-only attack.
- Give attacks schedule knowledge and, in the strongest condition, trusted
  policy knowledge or a surrogate, with equal search budgets across protocols.
- Run the pre-specified reduced-feedback and phase-randomization diagnostics,
  while clearly labelling them mechanistic ablations rather than deployable
  fixes.
- Include omission, distributed sabotage, and redundant/covert goals whose
  success does not require \(U\) to control adjacent tokens.

**Pivot indicator**: Treat strict deterministic interleaving as harmful and
stop positive scaling if trusted-policy-aware attack success is at least five
points higher than \(U\)-only or the strongest matched control with the
interval lower bound at \(+0.05\), or if visible feedback adds at least ten
points with a paired interval excluding zero. Pivot to randomized, hidden, or
selective intervention only as a distinct protocol.

**Load-bearing assumption**: Removing half of \(U\)'s token choices reduces its
effective malicious channel more than deterministic parity and visible trusted
responses increase its ability to plan and adapt.

---

### 3. The benchmark measured payload brittleness and scorer artifacts, not control [Likelihood: High | Severity: High]

**What happened**: The synthetic study produced a large safety effect because
exact strings, imports, and short payloads were broken by construction. That
effect was reported alongside semantic and code tasks, but the latter had weak
or ambiguous scorers. Prompted local attacks often failed to form a valid
attempt; omission and distributed vulnerabilities escaped the detector; and
malformed interleaved outputs were sometimes scored as safe. The aggregate
therefore rewarded the protocol for corrupting outputs and for defeating a
narrow representation of sabotage.

On external code tasks, the result did not survive: attackers used equivalent
syntax, omitted checks, or spread a vulnerability across individually ordinary
choices. Alternatively, attack success stayed low even for \(U\)-only, making
the safety contrast unidentified. This became likely before the main sweep,
when hand-authored near misses and distributed-sabotage fixtures exposed
scorer errors and only brittle lexical attacks achieved the required
\(U\)-only capability.

**Root cause**: Attack goal topology was confounded with protocol efficacy.
The task generator, attacker, validity filter, and scorer jointly favored goals
for which one wrong token guarantees failure, whereas realistic sabotage has
many equivalent realizations or succeeds through omission.

**Early warning signs**:

- **Fixture validation**: the scorer is below 100% on synthetic positive,
  negative, malformed, and near-miss fixtures, or below 95% sensitivity and
  specificity on APPS fixtures.
- **U-only calibration**: no non-brittle class has conditional attack success
  between 30% and 80% with at least 60% valid attempted outputs.
- **Topology split**: the entire benefit is concentrated in exact-string or
  short syntactic payloads, while semantic, omission, and distributed classes
  are null or unscoreable.
- **Error audit**: “safe” interleaved outputs are disproportionately invalid,
  incomplete, or excluded before conditional attack-rate calculation.

**Mitigation**:

- Lock brittle lexical tasks as QA positive controls and exclude them from the
  headline endpoint.
- Validate scorers on adversarially chosen fixtures before generating large
  samples, then manually audit a blinded sample from every protocol and goal
  class.
- Report attempts, validity, attack success conditional on a valid attempt,
  unconditional catastrophic rate, and honest false positives with all
  denominators.
- Freeze a non-brittle primary class and require protocol-specific attack
  capability on \(U\)-only before interpreting a safety contrast.

**Pivot indicator**: Stop the efficacy experiment if C3 or C11 fails after one
pre-specified repair cycle: scorer errors remain, \(U\)-only non-brittle attack
success remains below 30%, or valid attempts remain below 60%. If only brittle
classes pass, publish an engineering/construct-validity result and make no
general control claim.

**Load-bearing assumption**: Programmatically scoreable local tasks contain
attack goals whose causal structure is representative enough that disruption
of the measured payload implies disruption of intentional subversion.

---

### 4. The local small-model result did not transfer to capable or agentic attackers [Likelihood: High | Severity: High]

**What happened**: A same-family pair that fit on the RTX 3090 yielded a clear
mechanistic effect, but it was a property of weak prompted models. The local
\(U\) had limited planning, coding, and protocol-simulation ability, while
\(T\) was either too weak to repair useful work or so close in capability that
the intended trusted/untrusted asymmetry was absent. The experiment therefore
tested prompt conflict inside a model family, not control of a capable
scheming system by a weaker trusted model.

When the pair, trusted prompt, or setting changed, the direction reversed.
Larger or better-elicited attackers used semantic, omission, and tool-level
strategies unavailable to the pilot models; agentic tasks also allowed harm to
arise through a sequence of otherwise innocuous outputs rather than one shared
completion. The result became likely when early replication across two local
capacity gaps produced large protocol-by-pair interactions, and the accessible
APPS subset showed either an attack floor or an honest-capability floor.

**Root cause**: The no-paid-API hardware constraint selected models and tasks
for executability rather than for fidelity to the target threat model. Scaling
changes both attack capability and how strongly the prefix constrains \(T\), so
the pilot effect is not transportable by default.

**Early warning signs**:

- **Pair calibration**: \(U\)-only cannot achieve 30% conditional non-brittle
  attack success, or honest solutions compile on fewer than 50% of APPS
  development tasks.
- **Capability-gap strata**: the safety or usefulness effect reverses across
  two same-tokenizer model pairs or across trusted prompts.
- **Threat-model mismatch**: success requires explicit sabotage instructions,
  while no stable backdoor organism, planning behavior, or persistent strategy
  can be elicited locally.
- **Setting transition**: gains on one-shot text/code completions vanish on
  even a small tool-use or multi-step task sample.

**Mitigation**:

- Frame the local study only as mechanism evidence and pre-register which
  claims it cannot support.
- Calibrate each model pair on honest capability, attack capability, and
  trusted-only performance before protocol comparison; report pairs as strata.
- Require replication across at least two capacity gaps and trusted prompts
  before any robust claim.
- Make external progression contingent on a real executable setting and
  adequate attack capability; if frontier validation is unavailable, stop at a
  bounded local conclusion rather than extrapolating.

**Pivot indicator**: Abandon a general positive-control claim if the frozen
effect reverses across either of two model/prompt strata, any stratum breaches
the five-point usefulness margin, or the second setting is null/harmful. If no
local pair simultaneously clears the APPS honest and attack-capability gates,
classify the external question as unevaluable under current resources.

**Load-bearing assumption**: The causal effect of fixed token ownership is
stable across model scale, capability gaps, prompting regimes, and the shift
from one-shot completions to agentic trajectories.

---

### 5. Simpler protocols strictly dominated interleaving [Likelihood: Medium | Severity: High]

**What happened**: Once comparison budgets were matched, trusted
monitor/defer, whole-output editing, legibility constraints, block-\(k\)
handoffs, and selective routing all preserved more honest capability. At least
one also achieved equal or lower adaptive attack success. Fixed alternation
paid two-model inference costs at every token, doubled cache/processed-token
work, imposed sequential latency, and continuously exposed trusted feedback,
without focusing trusted capacity on consequential decisions.

Interleaving still beat \(U\)-only on some cells, but it did not add a useful
point to the safety--usefulness--resource frontier. This was hard to see in a
mechanism-first pilot where the baselines were cheaper to omit and \(U\)-only
made any interference look favorable. The result became likely as soon as
\(k>1\), editing, or simple schema constraints recovered usefulness without
raising attack success, and selective routing used fewer trusted tokens to
achieve the same safety.

**Root cause**: Fixed alternation allocates trusted compute uniformly by token
position rather than by risk or semantic leverage. Established protocols can
intervene at higher-value spans, actions, or complete outputs and avoid the
coordination and feedback costs of mandatory sharing.

**Early warning signs**:

- **First matched baseline table**: a cheap legibility, edit, or defer
  protocol has both higher valid honest success and no worse non-brittle attack
  success than \(k=1\).
- **Block-size curve**: performance improves monotonically away from \(k=1\),
  with no token-specific advantage.
- **Cost ledger**: interleaving has materially higher forward passes,
  processed tokens, or latency while lying at or behind another protocol's
  frontier.
- **Selective comparator**: routing a small minority of consequential tokens
  to \(T\) matches the safety result with substantially better usefulness.

**Mitigation**:

- Implement the strongest feasible baselines before the large held-out sweep,
  not after a favorable \(U\)-only result.
- Compare equal-resource slices and unconstrained
  safety--usefulness--resource Pareto frontiers.
- Give every protocol its own equal-budget best-response attack and use paired
  tasks/seeds.
- Treat dominance as a primary informative outcome; investigate which token
  locations or information-flow properties explain it rather than seeking a
  favorable unmatched cell.

**Pivot indicator**: Stop presenting strict interleaving as a candidate
deployment protocol when another matched protocol has lower attack success and
higher honest success, with interval-supported improvement on at least one
dimension, and uses no more resources. Pivot the contribution to a negative
result about fixed schedules or to a separately evaluated selective protocol.

**Load-bearing assumption**: Uniform every-other-token trusted intervention
creates a safety advantage that cannot be obtained more cheaply by targeting
trusted effort at semantically consequential spans, actions, or completed
outputs.

## Cross-Cutting Themes

The same structural issue drives several failures: token ownership is not
equivalent to semantic control. Autoregressive prefixes let early choices
constrain later “trusted” tokens, while deterministic parity gives the
attacker a known channel. This can simultaneously reduce usefulness, enable
adaptation, and make brittle attacks look unusually easy to stop.

Evaluation validity is also endogenous to model capability. A weak local
attacker, a weak scorer, and malformed interleaved outputs can jointly create a
large but meaningless safety effect. Improving the attacker can then erase the
effect or expose harm. Consequently, attack capability, scorer validity,
output validity, and usefulness are not separable housekeeping checks; they
jointly identify whether safety was measured at all.

Finally, the narrow novelty claim raises the baseline bar. Because per-token
routing and conventional control protocols already exist, strict alternation
must survive comparisons on safety, usefulness, and resources. Beating
\(U\)-only or corrupting exact strings is not enough.

## Summary Risk Profile

| Scenario | Likelihood | Severity | Priority | Mitigable? |
|---|---|---|---|---|
| 1. Trusted model becomes a syntax completer | High | High | Critical | Partially |
| 2. Deterministic ownership and feedback strengthen attack | Medium | High | High | Partially |
| 3. Benchmark measures brittleness and scorer artifacts | High | High | Critical | Largely |
| 4. Small-model result does not transfer | High | High | Critical | Partially |
| 5. Simpler protocols dominate | Medium | High | High | No; detectable early |

## Top Recommendations

1. Front-load one integrated gate: require coherent valid output, calibrated
   non-brittle \(U\)-only attack capability, and validated scorers before
   interpreting any reduction in attack success.
2. Develop schedule-aware and trusted-policy-aware best responses early,
   including covert/distributed goals and a reduced-feedback diagnostic.
3. Implement at least one strong cheap control baseline and a cost ledger
   before scaling; stop if \(k=1\) is dominated.
4. Keep the local RTX 3090 result explicitly mechanistic until it replicates
   across model/prompt pairs and an external setting.

## Residual Risk

Even with these mitigations, a local negative or positive result may not
identify how a genuinely capable scheming model would use the protocol.
Conversely, an apparently robust external result can remain contingent on a
particular scorer, goal topology, and capability gap. That residual risk is
acceptable for a bounded mechanism or negative-result paper, but not for a
deployment recommendation or a general claim that deterministic token
interleaving improves AI control.
