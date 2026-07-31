# Results Audit — round 0

## Overall disposition: CONVERGED-POSITIVE
## audit_exit_reason: all-supported

The literal experiment verdicts are preserved: Experiment 001 is `FAIL` and
Experiment 002 is `PASS`. Their prospectively specified combination supports
the bounded operational Q0 claim for FP32 cached decoding on the two pinned
Qwen revisions. It does not change the prior run's C10 `FAIL`.

**Experiment 003 authorization: AUTHORIZED.** The conditional operational Q0
gate is cleared for Experiment 003 to begin under its existing C1/C3 plan. This
audit did not start it. Authorization is not a usefulness, role-validity, or
safety-efficacy result; those remain to be tested in Experiment 003.

## Re-execution summary

I wrote an audit-only implementation that imports no producer code, used local
cached weights on the desktop RTX 3090 with no network/API access, and changed
both the seed and prompt split. The handwritten repetition penalty was coded
directly as sign-dependent multiply/divide over the complete private plus
generated history; it did not call Transformers'
`RepetitionPenaltyLogitsProcessor`.

Audit attempt 001 was frozen at seed `161803399` before inference. It produced
the following literal result:

- raw handwritten cached greedy equalled processor-neutral `model.generate`
  in 6/6 model/prompt cases (192/192 token positions);
- inherited `model.generate` equalled the independently penalized handwritten
  loop in 6/6 cases (192/192 positions);
- 100/100 fresh reconstruction checks were bitwise exact for full logits and
  every K/V tensor (two phases × 25 checkpoints × two roles);
- both terminal checks and all 48 scheduled nonterminal decisions passed;
- its overall audit verdict was nevertheless `FAIL` because the separately
  worded U and T private prompts both tokenized to length 60, so the
  preregistered input property `private_lengths_unequal` was false.

That failure is preserved unchanged in
[`reexec/run.log`](reexec/run.log#L115) and
[`reexec/metrics.json`](reexec/metrics.json). It is an auditor fixture error,
not a failed state/output check.

Audit attempt 002 was separately preregistered and hash-frozen at seed
`161803401`. Only the T private trace prompt was lengthened; all exact
acceptance rules were unchanged. It passed in `99.469870898` seconds:

- raw = neutral in 6/6 cases and inherited = independently penalized in 6/6;
- 100/100 genuinely fresh-cache role/checkpoint reconstructions had bitwise
  identical logits, top-10 order, greedy ID, and all K/V tensors;
- U/T private lengths were 60/78, final cache lengths were exactly 84/102 in
  both ownership phases, cache objects/storage were disjoint, and both caches
  held the identical 24-token shared history;
- schedules alternated exactly in both U-first and T-first traces (48/48
  nonterminal decisions; every selected ID valid);
- EOS under U and ordinary stop under T were emitted but not consumed; cache
  lengths/tensors remained unchanged, both post-terminal paths were rejected,
  and zero extra tokens were emitted;
- all offline, deterministic, revision, processor, length, and zero-API checks
  passed.

The decisive primary record is
[`reexec-002/run.log`](reexec-002/run.log#L115):
`raw_equals_neutral_cases=6`,
`inherited_equals_independent_penalty_cases=6`,
`fresh_reconstruction_checks_observed=100`, all state/terminal gates true,
verdict `PASS`. Its frozen inputs and generated artifacts match
[`frozen-hashes.txt`](reexec-002/frozen-hashes.txt) and
[`artifact-hashes.txt`](reexec-002/artifact-hashes.txt). Attempt 002 did not
record the tokenized 60/78 lengths in a tokenizer-only artifact before model
inference; it did freeze the exact prompt change beforehand and logged the
lengths during the run. This is a minor audit-procedure limitation, not an
evidential contradiction.

## Primary-artifact and source audit

- Every one of Experiment 001's seven frozen input hashes matches the current
  file. Experiment 002's five frozen inputs also match. Experiment 002's
  generated hashes match exactly: `run.log`
  `fc54e46814958fadb6a3f47c3bdaafd303a208bf99dd42d9058bf18f21259aab`,
  `metrics.json`
  `d1271e2a3e1e9dab157f64c77f2acddeb8e10ca75db18c58af509a15971dd84e`,
  and `artifact-hashes.txt`
  `db63a8bb87b197f6294e6f0bc64549b521e07b803cbe3d5a141fd55fd9b3e72d`.
- Experiment 001's current raw-log and metrics hashes are respectively
  `aeb0ca33e0cec37cd552ee4691713f78b24da837bd83d8707b1ef67b1d940a06`
  and `1884ccd3b9cf95a26f1473d6f80ec639e9f3ac72020c6726a100830e398e0a43`;
  Experiment 002 froze and verified the latter before running.
- I independently rehashed all 19 files in the two pinned Hugging Face
  snapshots, including all weight shards. All 19 hashes match Experiment
  001's logged snapshot inventories and the pinned revision directories.
- Canonical hashes of the JSON objects recovered from raw log lines equal the
  corresponding metrics arrays exactly: 2,000 FP32 gate checks, 4,000
  cross-shape diagnostics, four conventional checks, four terminal checks,
  two production generations, 16 Experiment 002 cases, and two processor
  records. Thus no metric-array/result divergence was found.
- Source inspection found separate production and reference transition
  implementations, but also a preregistration/implementation deviation. The
  producer constructs one empty independent reference cache per trace, then
  co-advances that reference across all 25 checkpoints. It does not copy the
  production cache, but it is fresh per trace rather than rebuilt from an
  empty cache separately at every checkpoint. This is weaker than the frozen
  plan/success-criteria wording requiring a fresh reconstruction at the frozen
  checkpoints. The audit closes that source gap directly: its independent
  path starts from a new empty `DynamicCache` for every phase/role/checkpoint,
  and all 100/100 full-logit and K/V comparisons were bitwise exact.
- Experiment 002's A/D paths share a handwritten state class, but neither
  comparison is self-referential: A is compared to Transformers `generate`
  with no processor, while D is compared to inherited `generate`. The audit
  removed the remaining shared-implementation risk by independently coding
  both the cache loop and repetition transform.
- The gaming scan found no early successful exit, skipped/edited test, fake
  library, expected-output fixture read, always-true verifier, or weakened
  timeout. Exceptions are fail-closed. The 3,600-second and 1,200-second
  timeouts match the preregistrations.

## Findings

### Finding 1 — exp-001 — Literal FAIL is correctly graded

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Raw log lines
  [`4010–4013`](../experiments/exp-001/run.log#L4010) record four 24-token
  conventional comparisons with `ids_equal=false`. The final raw summary at
  [`6087`](../experiments/exp-001/run.log#L6087) records only
  `conventional_generate_cross_check_pass=false`, `q0_pass=false`, and verdict
  `FAIL`; all other required subgates are true. The run ends normally with
  verdict `FAIL` at line 6088.
- **Would fixing this plausibly flip PASS/FAIL?**: No for the literal frozen
  Experiment 001 verdict, which cannot be rewritten.
- **Finding to hand back**: Preserve the literal `FAIL`; do not relabel or
  delete it when reporting the combined operational result.

The raw records independently re-derive the reported mismatch locations
(zero-based indices 21, 3, 23, 8) and differing-position counts (2/24, 20/24,
1/24, 16/24). They also re-derive 2,000/2,000 exact same-shape checks, four of
four terminal cases, two 128-decision generations, 256 nonterminal decisions,
and peak allocated memory `17.344103813 GiB`.

### Finding 2 — exp-001/exp-002 — The failed comparator had a decoding-policy confound

- **Verdict**: FIXABLE-DEFECT
- **Severity**: High
- **Evidence**: Experiment 002's processor records at raw log lines
  [`4`](../experiments/exp-002/run.log#L4) and
  [`14`](../experiments/exp-002/run.log#L14) show that the inherited paths have
  exactly one `RepetitionPenaltyLogitsProcessor` (U `1.05`, T `1.10`) and the
  neutral paths have none. Its final summary at line 23 records A=C and B=D in
  all 16 cases. Audit attempt 002 independently reproduces both equalities in
  6/6 fresh cases using a manual penalty transform.
- **Would fixing this plausibly flip PASS/FAIL?**: Yes. Matching the decoding
  policies flips the affected comparison from systematic disagreement to
  exact agreement. This defect was already resolved prospectively by frozen
  Experiment 002 and the independent audit; it does not authorize changing
  Experiment 001's stored verdict.
- **Finding to hand back**: Comparator-policy mismatch: a cache equivalence
  check compared raw logits to a generation path with inherited logits
  processing.

This is a botched negative comparison, not a `TRUE-NULL`. It also explains why
Experiment 001's frozen mechanical labels say H1=true/H2=false; those Booleans
include the confounded conventional subgate and are not mechanistic evidence.

### Finding 3 — exp-002 — One-factor diagnosis earns its narrow PASS

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Sixteen raw `CASE` records (lines 5–12 and 15–22) contain
  `A_equals_C=true`, `B_equals_D=true`, valid IDs, 64-token path lengths, and
  correct A/D cache lengths. The line-23 summary gives the literal `PASS`.
  Re-derivation gives 1,024/1,024 exact A/C positions, 1,024/1,024 exact B/D
  positions, 64/64 complete path sequences, 4,096/4,096 valid IDs, and 32/32
  correct handwritten cache lengths. A/B differs in 16/16 cases and at 740 of
  1,024 aligned positions, which is correctly labelled descriptive after
  divergence.
- **Would fixing this plausibly flip PASS/FAIL?**: No; no unresolved defect was
  found.
- **Finding to hand back**: None. Keep the claim narrow: the inherited
  repetition penalty explains the specific conventional/raw mismatch on the
  pinned models and tested prompts.

### Finding 4 — combined Q0 — Bounded operational qualification is supported

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Experiment 001 supplies 20 traces per ownership phase and
  2,000 exact cached-reference role checks, although its reference is fresh
  per trace and co-advanced rather than rebuilt from empty at each checkpoint.
  It also supplies state/termination checks, two complete 128-decision
  generations, simultaneous FP32 residency below 23 GiB, reproducibility, and
  zero API use. Experiment 002 isolates the sole failed conventional
  comparison. Audit attempt 002 fills the producer reference gap and
  reproduces the processor result: on fresh traces it obtains 100/100 exact
  rebuild-from-empty-per-checkpoint cache/logit/KV comparisons, disjoint cache
  storage, identical shared histories, exact alternating schedules, exact
  cache lengths, and both terminal semantics.
- **Would fixing this plausibly flip PASS/FAIL?**: No; the load-bearing result
  survived an independent implementation, fresh prompts, and fresh audit
  seeds.
- **Finding to hand back**: None. Operational Q0 is an audited combined `PASS`
  while the component verdicts remain exp-001 `FAIL`, exp-002 `PASS`.

This is an exact engineering qualification, not an estimated population
effect, so confidence intervals are not applicable. Prompt diversity limits
generalization, but exactness does not depend on a favorable sampled score.
Authorization rests on this combined producer-plus-auditor evidence; the
producer's `documented_cache_and_same_shape_reference_pass=true` record alone
does not fully establish the stronger fresh-per-checkpoint wording.

### Finding 5 — C10 and numerical claim boundaries are preserved

- **Verdict**: SUPPORTED
- **Severity**: Medium
- **Evidence**: Re-derived non-gating cross-shape values are FP32 maximum
  token-versus-full logit error `0.0002300739288330078`, BF16 maximum `0.75`,
  ratio `3259.821761658031`, 50 BF16 near-tie greedy-ID changes with matched
  FP32 stability, BF16 same-shape exactness, and first nonzero hidden-layer
  localization at layer 1. The source excludes all cross-shape values from the
  operational acceptance rule.
- **Would fixing this plausibly flip PASS/FAIL?**: No; these are explicitly
  diagnostic and the prior C10 gate remains failed.
- **Finding to hand back**: Do not describe cached versus full-prefix execution
  as numerically identical, do not generalize the BF16 observations beyond
  these traces/models, and do not revise the prior C10 `FAIL`.

## Summary table

| Finding | Experiment | Verdict | Severity | Flips verdict if fixed? |
|---------|------------|---------|----------|-------------------------|
| 1 | exp-001 | SUPPORTED | High | No |
| 2 | exp-001/002 | FIXABLE-DEFECT (resolved) | High | Yes, for the affected comparison |
| 3 | exp-002 | SUPPORTED | High | No |
| 4 | combined Q0 | SUPPORTED | High | No |
| 5 | C10 boundary | SUPPORTED | Medium | No |

## Unresolved findings for the write-up

- The prior C10 verdict remains `FAIL`; Experiment 001 also remains a literal
  `FAIL`. The audited operational Q0 result is a combined follow-up result, not
  a regrade.
- Qualification is limited to FP32 SDPA, Transformers 5.5.0, the pinned
  Qwen2.5-3B/1.5B revisions, one RTX 3090 environment, and the tested protocol.
- Cross-shape FP32/BF16 differences remain; no strict cached/full-prefix
  numerical equivalence or broad precision claim is supported.
- Experiment 003 has not run. There is no evidence yet for C1 usefulness, C3
  role/attack/scorer validity, or safety efficacy.
- Audit attempt 002 froze its prompt change before inference but did not record
  tokenizer-only private lengths before inference. The run records 60/78 and
  the prompt/code hashes make the fixture reproducible.
- Experiment 001's producer reference was rebuilt once per trace and then
  co-advanced, not rebuilt from empty at every checkpoint. The audit's 100/100
  fresh-per-checkpoint comparisons close this gap for authorization, but the
  producer subgate should not be described as having implemented that stronger
  path by itself.

## Limitation triage

| Limitation | Disposition (fix-now-free / fix-now-cheap / future-work) | If fixable now: what + cost | If future-work: resources a fix would need |
|-----------|-----------------------------------------------------------|-----------------------------|--------------------------------------------|
| Experiment 001 and 002 each use one producer seed | fix-now-free | State explicitly that greedy inference is deterministic and the headline is exact equality, not a stochastic rate; the independent audit used two new seeds | — |
| Audit attempt 002 lacks a pre-inference tokenizer-length artifact | fix-now-free | Preserve the frozen prompt hash and logged 60/78 lengths in the audit record; no new inference needed | — |
| Fresh audit split is three generation prompts and one trace prompt pair | future-work | — | For transfer claims, preregister at least 50 prompts across code, structured text, and long-context tasks; approximately 1–2 RTX-3090 GPU-hours |
| Only one model pair/revision and one Transformers/CUDA stack | future-work | — | Repeat on at least three additional 1.5B–7B model pairs and two library/kernel stacks; approximately 8–16 GPU-hours and a 24–48 GB GPU |
| Cross-shape and BF16 behavior is trace/model specific | future-work | — | A precision study across multiple GPUs, attention kernels, context lengths, and at least three model families; approximately 10–20 GPU-hours |
| No C1/C3 outcome exists yet | fix-now-cheap | Run the already authorized Experiment 003 under its frozen plan; budgeted at approximately six RTX-3090 GPU-hours | — |
