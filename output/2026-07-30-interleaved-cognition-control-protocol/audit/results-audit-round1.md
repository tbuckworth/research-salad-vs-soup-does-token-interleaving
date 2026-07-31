# Results Audit — round 1

## Overall disposition: NEEDS-REMEDIATION
## audit_exit_reason: fixable-numerical-harness-confound

## Re-execution summary

I re-ran Experiment 002 on the authorized RTX 3090 from a clean copy whose
`run_exp002.py` and `interleaved_decoder.py` SHA-256 hashes match the producer
files. The audit wrapper used seed `20260731` and independently chosen
prime-proof/GREEN prompts; the seed is operationally inert because decoding is
greedy. The complete log is
`audit/reexec-exp002-seed20260731/auditor-reexecution.log`.

The re-run reproduced the overall FAIL, BF16 tolerance failure, correct cache
lengths, schedules, termination, and zero paid calls. It made 63 comparisons
per model. T agreed on 63/63 greedy IDs and U on 61/63; both U mismatches were
at non-owner steps. The actually selected owner agreed in 63/63 steps. Thus,
across the producer and audit traces, recomputation agreed with all 126
actually selected owner decisions, but the broader per-model/per-prefix claim
did not reproduce.

The audit also separated the 151,665 valid tokenizer entries from 271 padded
model-output rows. Only 10/126 valid-vocabulary checks met the frozen BF16
tolerance, the same count as the full-output comparison, and maximum valid-row
error was 0.5. Excluding padded rows therefore does not rescue C10.

## Findings

### Finding 1 — exp-002 — The submitted full C10 FAIL follows the frozen anchor

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Definitive `run.log:322` reports 63/63 greedy and cache-length
  agreements for each model, but only 5/63 BF16 allclose checks for each,
  maxima 0.53125 (U) and 0.4375 (T), and
  `"primary_bf16_tolerance_pass":false,"overall_pass":false`. The frozen C10
  anchor requires the BF16 tolerance or a documented, FP32-justified wider
  tolerance. No wider BF16 tolerance was adopted.
- **Would fixing this plausibly flip PASS/FAIL?**: No. This is an accurate
  verdict for the submitted BF16-SDPA condition.
- **Finding to hand back**: Preserve the full C10 FAIL. The producer-added
  FP32 cutoff of `2e-5,2e-5` is absent from the frozen anchor and cannot itself
  be treated as the reason C10 failed; the primary BF16 failure is sufficient.

### Finding 2 — exp-002 — Cache corruption is not distinguished from execution-shape drift

- **Verdict**: FIXABLE-DEFECT
- **Severity**: High
- **Evidence**: Producer `run.log:316-321` reduces BF16 maxima of
  0.171875–0.53125 to FP32 maxima of
  \(1.75\times10^{-5}\)–\(6.91\times10^{-5}\), with all five FP32 greedy and
  top-10 orders agreeing and all cache lengths exact. Audit
  `auditor-reexecution.log:147` reports 124/126 all-role greedy agreements,
  126/126 cache-length agreements, and 63/63 selected-owner agreements, but
  two U non-owner greedy divergences. Cached and recomputed paths are identical
  at empty prefixes and diverge after their SDPA execution shapes differ.
- **Would fixing this plausibly flip PASS/FAIL?**: Yes. A small, held-out,
  pre-registered execution-mode/precision diagnostic could show either that a
  controlled decoder clears C10 or that greedy divergence is an unavoidable
  limitation of the intended condition.
- **Finding to hand back**: Numerical-oracle design confounds incorrect cache
  state with expected precision/backend execution-shape effects and uses a
  sparse, post-anchor FP32 acceptance rule.

The evidence is more consistent with expected arithmetic drift than with
grossly wrong cache state, but it is not proof: cache lengths do not validate
cache contents, and the independent prompts exposed two near-tie greedy
divergences. The narrow observation “all selected owner decisions agreed in
these traces” is legitimate secondary evidence, not a retroactive C10 PASS.

### Finding 3 — exp-002 — Padded output rows are irrelevant to the decoder claim but not verdict-changing

- **Verdict**: SUPPORTED
- **Severity**: Low
- **Evidence**: The producer disclosed 151,936 output rows versus 151,665
  tokenizer entries. Audit `auditor-reexecution.log:147` separately scores the
  valid slice: 10/126 valid-row checks allclose, 124/126 valid-row greedy
  agreements, and maximum valid-row error 0.5. All greedy/top-10 IDs implicated
  in the reported decisions are valid tokenizer IDs.
- **Would fixing this plausibly flip PASS/FAIL?**: No.
- **Finding to hand back**: Full-distribution reporting should treat the 271
  non-token rows separately. They cannot be emitted as valid shared tokens and
  are not scientifically load-bearing, but valid rows independently fail.

### Finding 4 — exp-002 — Attempt history is recoverable despite one false shell footer

- **Verdict**: SUPPORTED
- **Severity**: Low
- **Evidence**: Attempt 1 `run.log:150` records
  `"termination_and_schedule_pass":false`; `/usr/bin/time` records exit 1 at
  line 175, while the wrapper incorrectly says `status=0` at line 176.
  Attempt 2 records scientific FAIL and exit 1 consistently at lines 322,
  347, and 348. Attempt 1's forced-EOS tests ended naturally at step 1 before
  the intended force; attempt 2 moved the force to step 0 without changing
  numerical thresholds. `results.md` discloses both facts accurately.
- **Would fixing this plausibly flip PASS/FAIL?**: No.
- **Finding to hand back**: Shell exit-status capture is defective in attempt
  1, but the authoritative time output and both `FINAL_METRICS` objects make
  the history unambiguous.

### Finding 5 — exp-001 — C2 and C6 PASS values re-derive from the final raw run

- **Verdict**: SUPPORTED
- **Severity**: High
- **Evidence**: Final `run.log:93-100` records exact equality over 151,665
  tokenizer entries, 36/36 chat IDs, equal tokenizer hashes, a complete
  128-token trace with 64 U and 64 T owners, no EOS/OOM, 8.7810435 GiB peak
  allocated and 9.1171875 GiB reserved, cache lengths 191/194, 6.0392 seconds
  and 21.1949 tokens/s. `run.log:106,124` gives 73.35 seconds and exit 0.
  These reproduce every result-table number after rounding.
- **Would fixing this plausibly flip PASS/FAIL?**: No.
- **Finding to hand back**: C2/C6 are supported for exactly the cached
  Qwen2.5 3B/1.5B revisions and this BF16 trace; they do not validate C10,
  usefulness, model roles, or control efficacy.

The two earlier Experiment 001 attempts (`run.log:1-89`) failed before
scientific measurement on documented Transformers compatibility issues. The
final run is clearly separated by a third `EXP001_START` and exit 0. Searches
of both experiment codebases found no early-success exit, skipped grader,
hard-coded expected output, fake library, modified test, or always-true
verifier.

## Summary table

| Finding | Experiment | Verdict | Severity | Flips verdict if fixed? |
|---|---|---|---|---|
| 1 | exp-002 | SUPPORTED | High | No |
| 2 | exp-002 | FIXABLE-DEFECT | High | Yes |
| 3 | exp-002 | SUPPORTED | Low | No |
| 4 | exp-002 | SUPPORTED | Low | No |
| 5 | exp-001 | SUPPORTED | High | No |

## Unresolved findings for the write-up

- Experiment 002 is an honest FAIL of the full frozen C10 gate under BF16
  SDPA. Do not convert the narrower selected-owner observation into C10 PASS.
- The producer traces gave 126/126 all-role greedy agreements; independent
  prompts reduced this to 124/126, although all 63 audit owner-selected
  decisions still agreed. Arbitrary-prefix deterministic equivalence is not
  established.
- The evidence suggests expected cache-versus-recomputation execution-shape
  drift, not gross cache corruption, but the current harness cannot identify
  which explanation is sufficient.
- Experiment 001 establishes tokenizer/resource feasibility for one fixed
  pair only. No completed experiment measures coherence, usefulness, attacks,
  safety, model-role validity, baselines, or external control performance.
- The study therefore supports no claim that interleaving improves AI control.

## Limitation triage

| Limitation | Disposition (fix-now-free / fix-now-cheap / future-work) | If fixable now: what + cost | If future-work: resources a fix would need |
|---|---|---|---|
| FP32 acceptance rule is not in the frozen anchor and covers only five checks | fix-now-cheap | One pre-registered follow-up slot with held-out prefixes and a principled backend/precision oracle; about 5–15 RTX-3090 minutes | — |
| BF16 cached and recomputed SDPA use different execution shapes, confounding cache state with arithmetic drift | fix-now-cheap | Fold controlled attention/precision conditions into the same follow-up; about 2–4 short runs, under 15 GPU-minutes | — |
| Producer prompt coverage is two deterministic traces; prefix checks are correlated | fix-now-cheap | Independently generate multiple prompt/prefix traces and both phases in the follow-up; roughly 10–30 traces, under 30 GPU-minutes | — |
| Comparison includes 271 non-token padded output rows | fix-now-free | Scope the write-up to valid rows and cite the audit slice; no new compute | — |
| Forced EOS in the definitive run occurs only at empty prefix | fix-now-cheap | Add non-empty-prefix terminal coverage in the same follow-up; seconds to one GPU-minute | — |
| Attempt-1 footer captured the pipeline status incorrectly | fix-now-free | Preserve the disclosed correction and use authoritative command status in future logs; no compute | — |
| C2/C6 use one model pair and one resource trace | fix-now-cheap | A second cached same-tokenizer pair/prompt trace, if robustness is claimed; one slot and roughly 5–15 GPU-minutes | — |
| No C1/C3 coherence, usefulness, role, attack, or scorer evidence | fix-now-cheap | Only after C10 remediation: the planned two gates, about two experiment slots and roughly 6 RTX-3090 GPU-hours | — |
| No synthetic adaptive safety–usefulness comparison or matched baseline | future-work | — | Complete C1/C3/C9/C13 first, then at least 50 tasks × five seeds; roughly 8–30 RTX-3090 GPU-hours plus attack-development time |
| One small Qwen family does not establish scale or prompt transfer | future-work | — | At least two capacity gaps and two trusted prompts; tens of GPU-hours locally, or a 40–80 GB GPU for materially larger models |
| Prompt-elicited roles are not an actively scheming/backdoored organism | future-work | — | A validated released organism or a training run, trigger/clean controls, and at least three independent attack-development runs; multi-GPU days if training is required |
| No externally meaningful APPS/ControlArena or second-setting evidence | future-work | — | Local adapter/scorer engineering plus powered held-out tasks: tens to 150 RTX-3090 GPU-hours for one setting; hundreds to thousands of GPU-hours or external/private access for decision-grade transfer |
