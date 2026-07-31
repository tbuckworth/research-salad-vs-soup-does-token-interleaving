# Results Audit — round 2

## Overall disposition: HONEST-NEGATIVE
## audit_exit_reason: narrowed-claim-residual

## Re-execution summary

I re-executed Experiment f001 offline on the authorized RTX 3090 from a clean
audit copy of the producer diagnostic. The only code changes were the new
seed/input hashes and direct application of the producer's already-disclosed
authoritative verdict precedence. The producer source hash is
`9366bfed...3cb7a7`, the audit source hash is `fe8e0f21...a185e`, and their
full diff is limited to those changes. The audit preregistration was frozen at
`2026-07-31T10:45:54Z` with SHA-256 `ea5ea36d...36256b` before model inference.

The rerun used seed `314159265`, rather than producer seed `86753091`, and two
independently written, hashed traces about randomized scheduling and digest
authorship. Neither appears in Experiment 002, its round-one audit rerun, or
Experiment f001. The manifest SHA-256 was `c457afba...b1e2d`; it covered both
ownership phases, prefix lengths 0--24, unequal private prompts, and four
non-empty terminal cases. The seed is operationally inert because the traces
are teacher-forced and decisions use argmax. The complete artifacts are under
`audit/reexec-exp-f001-round2-seed314159265/`.

The authoritative `FAIL` reproduced. Audit `auditor-reexecution.log:496`
reports:

> `"full_followup_pass":false,"controlled_fp32_pass":false,`  
> `"incremental_replay_pass":true,..."verdict":"FAIL"`

The audit run produced 54 checks per model and condition. BF16 SDPA valid
logits passed only 2/54 per model; U had 53/54 all-role and 26/27 scheduled
owner agreements, while T had 54/54 and 27/27. The owner-turn counterexample
is at audit `auditor-reexecution.log:18`: for U at prefix 8 on a U-owned turn,
the cached argmax was 8500 and the full-recomputation argmax was 11, while the
same-shape replay was bitwise exact. In both FP32 backends, valid logits,
all-role decisions, and top-10 order were 108/108, but T K/V passed only 45/54
checks in SDPA and 49/54 in eager. All 96 same-shape replay checks were
bitwise exact, all 432 cache-length checks and all 32 termination records
passed, and paid API calls were zero. The process exited 1 as recorded at
audit log lines 498, 521, and 522.

## Stuck-detector (round 2)

The frozen round-one claim was that Experiment 002 honestly failed the full
C10 BF16 gate. That claim and verdict have not improved or been relabelled.
The round-one high-severity defect class has nevertheless narrowed:

- Round one had five sparse FP32 checks, no K/V-content oracle, no controlled
  same-shape replay, and an unresolved cache-corruption versus execution-shape
  confound.
- Experiment f001 supplied 108 checks per FP32 backend, valid-row scoring,
  full K/V comparisons, 96 bitwise same-shape replays, and non-empty terminal
  coverage. The independent audit repeated the design on two further traces.
- Exact same-shape replay and complete FP32 logit/decision agreement make gross
  online-cache state corruption unlikely. The remaining cross-shape T K/V
  mismatch reproduced, and the audit found more rather than fewer violating
  checks on one trace. It is therefore a stable narrowed residual, not an
  untested repair hypothesis.

The claim has narrowed appropriately to condition-specific functional
equivalence; the verdict did not improve. A third remediation would have to
relax or replace the observed K/V oracle after seeing its failures, and it
would not repair the independent BF16 owner/logit counterexample. That is a
stuck signal. The loop should stop and write up the bounded negative result.

## Findings

### Finding 1 — exp-f001 — The preregistered full-gate FAIL is supported

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Producer `run.log:497` reports BF16 SDPA valid-logit passes of
  2/54 for U and 2/54 for T, 107/108 all-role decisions, FP32 T-cache passes
  of 50/54 in each backend, `controlled_fp32_pass=false`, and the attempt-one
  internal verdict. Producer `run.log:526` then applies the frozen precedence
  and records `"authoritative_verdict":"FAIL"`. The independent audit log
  line 496 independently records `full_followup_pass=false`,
  `controlled_fp32_pass=false`, and `verdict="FAIL"`; lines 498/521/522 record
  process exit 1.
- **Would fixing this plausibly flip PASS/FAIL?**: No. Fixing only the residual
  FP32 K/V comparison would not clear BF16 valid-logit tolerance, and the audit
  trace also has a BF16 scheduled-owner ID divergence.
- **Finding to hand back** (defect *class*, not a fix): Preserve Experiment
  f001 and C10 as full-gate `FAIL`; do not promote a scoped FP32 or producer-
  trace owner result into a full C10 pass.

### Finding 2 — exp-f001 — Strict numerical equivalence is absent; FP32 functional equivalence is bounded and supported

- **Verdict**: TRUE-NULL
- **Severity**: High
- **Evidence**: Producer `run.log:497` gives FP32 SDPA/eager 54/54 valid-logit,
  greedy, and top-10-order checks for each role, but T-cache 50/54 in each
  backend with maxima `1.37448e-4` and `1.41144e-4`. Audit
  `auditor-reexecution.log:496` again gives 54/54 FP32 valid-logit, greedy, and
  top-10-order checks for every role/backend, while T-cache is 45/54 in SDPA
  (maximum `4.88520e-4`) and 49/54 in eager (maximum `1.79052e-4`). Producer
  and audit same-shape replay are each 96/96 bitwise exact. Deterministic
  counterexamples are sufficient to refute a strict all-prefix numerical
  equivalence claim; statistical power is not the limiting issue.
- **Would fixing this plausibly flip PASS/FAIL?**: No for the full f001/C10
  verdict. It could change only the secondary arithmetic-drift classification;
  BF16 remains independently failed.
- **Finding to hand back** (defect *class*, not a fix): Narrowed-claim
  residual: report FP32 *tolerant functional/logit equivalence* separately from
  strict full numerical equivalence. The K/V miss is non-load-bearing for the
  former, but load-bearing evidence against the latter and against f001's
  controlled-FP32 subgate.

The four claim scopes must remain separate:

| Claim | Producer evidence | Independent evidence | Disposition |
|---|---:|---:|---|
| BF16 SDPA scheduled-owner decisions | 54/54 | 53/54 | Trace-local producer observation only |
| BF16 SDPA all-role decisions | 107/108 | 107/108 | Not equivalent |
| FP32 functional/logit equivalence, per backend | 108/108 | 108/108 | Supported on the four tested traces at `1e-4,1e-4` |
| Strict full numerical equivalence including K/V | 104/108 per backend | 99/108 SDPA; 103/108 eager | Not supported |

### Finding 3 — exp-f001 — Preregistration and attempt history are internally consistent, with one disclosed classifier bug

- **Verdict**: SUPPORTED
- **Severity**: Low
- **Evidence**: Producer `run.log:1-4` records preregistration hash
  `5736ca3f...fa70971`, manifest hash `3ac0d692...a96ddd`, and source hash
  `9366bfed...3cb7a7`; all match the current frozen files. Filesystem metadata
  places the preregistration write at 10:32 UTC and the inference log start
  about five minutes later. `run.log:497-498` preserves Attempt 1's mistaken
  `OWNER_ONLY_SCOPED_RESULT`/exit 0; lines 523-527 identify a classification-
  only Attempt 2, hash the source metrics and classifier, and correct the
  verdict to `FAIL` without inference. `metrics.json` differs scientifically
  from `metrics-attempt1.json` only by the disclosed verdict/classification
  fields.
- **Would fixing this plausibly flip PASS/FAIL?**: No. The correction enforces
  rather than relaxes the preregistered rule.
- **Finding to hand back** (defect *class*, not a fix): Classification-branch
  precedence error with transparent no-inference correction. The chronology is
  internally corroborated but was not externally timestamped.

### Finding 4 — exp-002 — The frozen round-one claim anchor remains intact

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Current SHA-256 hashes for `results.md`, `run.log`,
  `run_exp002.py`, and `interleaved_decoder.py` exactly match
  `audit/claim-anchor-exp-002-round1.md`. Definitive producer `run.log:322`
  still reports 63/63 greedy and cache-length agreements per model, only 5/63
  BF16 allclose checks per model, and `overall_pass=false`; the canonical JSON
  hash of this log record equals the current `metrics.json` canonical hash.
- **Would fixing this plausibly flip PASS/FAIL?**: No. This is the preserved
  round-one result, not a new remediation target.
- **Finding to hand back** (defect *class*, not a fix): No criteria drift or
  retroactive relabelling; retain the original full C10 `FAIL`.

### Finding 5 — exp-001 — C2/C6 PASS remains supported and narrowly scoped

- **Verdict**: SUPPORTED
- **Severity**: Medium
- **Evidence**: Final `run.log:93-100` records 151,665 identical tokenizer
  entries, 36/36 identical chat IDs, 128/128 emitted tokens with 64 owners per
  role, cache lengths 191/194, no EOS/OOM, 8.781 GiB peak allocated and 9.117
  GiB reserved. Lines 106 and 124 record 73.35 seconds and exit 0. The
  canonical JSON hash of `FINAL_METRICS` exactly matches `metrics.json`.
- **Would fixing this plausibly flip PASS/FAIL?**: No.
- **Finding to hand back** (defect *class*, not a fix): C2/C6 support only
  tokenizer identity and one-pair resource feasibility. They do not support
  decoder exactness, usefulness, model-role validity, or control efficacy.

Static searches across all experiment code and logs found no early-success
exit, skipped/edited test, fake dependency, expected-output fixture read,
always-true verifier, or hidden paid/provider path. Hard-coded values are
limited to declared model revisions, frozen trace hashes, conditions, and
acceptance constants. All reported summary numbers above were re-derived from
the individual raw check/termination records; canonical hashes of the logged
Experiment 001/002 final metrics and both f001 summaries match their JSON
artifacts.

## Summary table

| Finding | Experiment | Verdict | Severity | Flips verdict if fixed? |
|---|---|---|---|---|
| 1 | exp-f001 | SUPPORTED | High | No |
| 2 | exp-f001 | TRUE-NULL | High | No |
| 3 | exp-f001 | SUPPORTED | Low | No |
| 4 | exp-002 | SUPPORTED | High | No |
| 5 | exp-001 | SUPPORTED | Medium | No |

## Unresolved findings for the write-up

- Experiment f001 and the original Experiment 002 are honest `FAIL`s of the
  full frozen C10 gate. Strict BF16 cached-versus-full equivalence is not
  established.
- The producer's 54/54 BF16 scheduled-owner result is trace-specific. The
  independent held-out audit produced 53/54 and therefore rules out a general
  scheduled-owner equivalence claim for this condition.
- FP32 supports a narrower result: across producer and audit traces, both
  backends preserved every tested valid-logit tolerance check, decision, and
  top-10 order, and same-shape replay was bitwise exact. Full-prefix K/V still
  exceeded the frozen tolerance; this is not strict numerical equivalence.
- Evidence now weighs against gross online-cache corruption, but the aggregate
  artifacts do not localize the residual to a layer, tensor, or position, and
  arithmetic execution-shape drift remains an inference rather than a proved
  mechanism.
- Only one Qwen family/capacity pair was tested. The findings do not transfer
  automatically to other architectures, scales, prompts, or precision stacks.
- No completed experiment measures C1/C3 coherence, usefulness, model-role or
  attack/scorer validity, adaptive attacks, matched safety--usefulness
  frontiers, ControlArena/APPS, or a second setting. The study supports no
  claim that interleaving improves AI control.

## Limitation triage

| Limitation | Disposition (fix-now-free / fix-now-cheap / future-work) | If fixable now: what + cost | If future-work: resources a fix would need |
|---|---|---|---|
| Producer scheduled-owner statement can be overgeneralized beyond its two traces | fix-now-free | Scope it explicitly to 54/54 producer checks and report the audit's 53/54 counterexample; no compute | — |
| FP32 tolerant functional/logit equivalence can be confused with strict full numerical equivalence | fix-now-free | Keep separate claim labels and denominators; no compute | — |
| Residual K/V records are aggregate and do not identify the layer/tensor/value | fix-now-cheap | If mechanism localization is needed, retain per-layer/tensor/position violations in one short instrumented diagnostic; under 5 RTX-3090 GPU-minutes. This cannot change the full verdict | — |
| Attempt-one verdict branch contradicted preregistered precedence | fix-now-free | Preserve both attempts and use the authoritative classification in the write-up; no compute | — |
| Preregistration timing has hashes and consistent file/log times but no external immutable timestamp | future-work | — | For any new study, publish the preregistration hash in a git commit or external registry before inference; negligible compute |
| Four natural f001/audit traces are correlated prefix checks, not an error-rate sample | fix-now-cheap | If the write-up estimates prevalence rather than merely reporting deterministic counterexamples, use at least 20 independently constructed prompts per phase; under one RTX-3090 GPU-hour. This is unnecessary for the bounded exactness verdict | — |
| One Qwen family and one 3B/1.5B capacity gap | future-work | — | At least two capacity gaps, two trusted prompts, and another architecture; tens of local GPU-hours or a 40--80 GB GPU for larger pairs |
| No coherence, usefulness, role, attack, or scorer evaluation | future-work | — | Run the frozen C1/C3 programme as a new, explicitly conditional study rather than C10 remediation; about two experiment slots and roughly 6 RTX-3090 GPU-hours |
| No adaptive safety--usefulness comparison or matched baseline | future-work | — | Complete C1/C3/C9/C13, then at least 50 tasks x five seeds with attack development; roughly 8--30 RTX-3090 GPU-hours plus research time |
| Prompt-elicited small models do not instantiate an actively scheming organism | future-work | — | A validated released organism or training run, trigger/clean controls, and at least three attack-development runs; multi-GPU days if training is required |
| No externally meaningful APPS/ControlArena or second-setting evidence | future-work | — | Adapter/scorer engineering plus powered held-out tasks: tens to 150 RTX-3090 GPU-hours for one setting; substantially more compute or external/private access for transfer |

The two fix-now-cheap characterizations could improve mechanism localization
or estimate a prompt-level failure rate, but neither could flip the frozen full
verdict and neither justifies audit round 3. A new tolerance or more favorable
prompt set would define a new condition rather than repair this one. The
appropriate next step is an honest bounded write-up.
