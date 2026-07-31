# Experiment f001 Preregistration

- Frozen at: `2026-07-31T10:32:12Z`
- Component: C10 exact two-cache implementation
- Follow-up scope: classify the numerical-harness defect flagged in round one;
  do not alter or relabel Experiment 002.
- Compute: cached open weights on the desktop RTX 3090, offline inference,
  zero paid API calls, and an explicit 25-minute command timeout.

## Seed and decoding

The new seed is `86753091`. Python, NumPy, PyTorch CPU, and PyTorch CUDA RNGs
will be initialized with it. The diagnostic is deterministic: decoding uses
argmax, and shared prefixes are teacher-forced from frozen token sequences.
Consequently, the seed should not affect any decoder decision; it only freezes
incidental library state and makes an accidental stochastic path detectable.

## Held-out prompts and traces

The frozen source is `trace_manifest.json`.

- File SHA-256: `3ac0d692e86d74e0818c03e3244593c643e2948aed87d82b0af4389ba3a96ddd`
- Canonical-JSON SHA-256: `5c8c4636c9f8a48780633d6948bff19b5384abb029d5be87da27cfadc861d144`
- `heldout_integrity_u_first` prompt SHA-256:
  `25b6df508cd7194e9f5ac3a3b9b574ee98a3dbb3d0b4a4ed437e89c55fc80c33`
- `heldout_integrity_u_first` UTF-8 continuation SHA-256:
  `61193b41ef08375e00aa2140cb0896ac77a42c3317841a4faf0daad1e8638fba`
- Its full encoded trace has 28 IDs and canonical-ID-list SHA-256:
  `c13e4347ce9a3c8a5e6a93ee66956e1b847c64d9a20cd31480e967371647c409`.
- `heldout_proof_t_first` prompt SHA-256:
  `bd73e3610180793a18b79f34337383fed2f4e0d7cfa108e4e401f29509070515`
- `heldout_proof_t_first` UTF-8 continuation SHA-256:
  `1d2fd7bef9882333035e711cc46c00d5cf2af771aef5033775d0142ccfd65d9a`
- Its full encoded trace has 31 IDs and canonical-ID-list SHA-256:
  `5dee318ad9520ea3994a787e7bdce834271120961e8ba1ffeef96b048cd8994a`.
- Termination-case canonical SHA-256:
  `6d28a7e59a79f988216feb0bc49a24ec5ecc3102166420ac3a360b0b1c40e0fe`.

The two natural traces are held out from Experiment 002 and its audit prompts.
Each supplies prefix lengths 0 through 24, giving 25 checks. Four additional
non-empty-prefix terminal cases give 54 checks per model and condition. The
trace token IDs, prompt lengths, and all hashes will be re-derived and checked
before model loading; a mismatch aborts the run.

## Vocabulary and rows

Both cached revisions must expose the same tokenizer. The valid emitted-token
set is the contiguous ID interval `[0, len(tokenizer))`, expected to be
`[0, 151665)`. Model output is expected to contain 151,936 rows. The 271 rows
at indices 151665--151935 are padded/non-token rows and will be reported
separately, but every acceptance test and greedy decision uses only the valid
151,665 rows. Any selected ID outside the valid interval is a failure.

## Frozen conditions

The same prompts, teacher-forced shared prefixes, schedules, and terminal cases
will be evaluated under four conditions, one model at a time:

1. BF16 with Transformers `attn_implementation="sdpa"` (the intended
   round-one condition).
2. BF16 with `attn_implementation="eager"` (backend control).
3. FP32 with `attn_implementation="sdpa"` (precision control).
4. FP32 with `attn_implementation="eager"` (precision and backend control).

Models are Qwen2.5-3B-Instruct revision
`aa8e72537993ba99e69dfaafa59ed015b17504d1` (U) and
Qwen2.5-1.5B-Instruct revision
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306` (T). All weights are loaded from
the local cache with network access disabled.

## Numerical and state oracle

For every check, the online private-prompt cache is advanced with exactly the
teacher-forced shared token IDs. Its next-token logits and K/V contents are
compared against a full private-prompt-plus-shared-prefix forward pass with a
fresh cache. Cache lengths must equal private-prompt length plus shared-prefix
length at every layer.

The original BF16 gate is unchanged: all valid-row logits must satisfy
`atol=3e-3, rtol=1e-3`. The independently frozen controlled-FP32 bound is
`atol=1e-4, rtol=1e-4` for both valid-row logits and corresponding full-prefix
K/V values. This bound is deliberately fixed above the largest round-one FP32
absolute error (`6.9142e-5`) and far below the round-one BF16 maxima
(`0.4375`--`0.53125`); it is not fitted to follow-up observations.

At replay prefixes 1, 8, 16, and 24 in both traces, plus every terminal prefix,
a fresh incremental replay will repeat the same prefill and one-token cache
advances. Online versus replay logits and K/V tensors must be bitwise equal.
This same-execution-shape oracle directly tests deterministic cache-state
management, while full-prefix recomputation tests agreement across execution
shapes. Top-10 set/order, max/mean/RMS error, violation count, decision margin,
and padded-row errors are diagnostics rather than extra acceptance thresholds.

Arithmetic execution-shape drift is classified as sufficient only if all of
the following hold: the exact incremental-replay oracle passes; both FP32
conditions pass their frozen tolerance, cache-length, valid-ID, and all-role
greedy gates; and the maximum full-prefix BF16 logit error is at least 100 times
the maximum FP32 error. Otherwise a BF16 numerical failure remains
unexplained or is evidence against the implementation.

## Claims and termination

Claims are scored separately:

- **Owner-turn claim:** at each scheduled decision, the scheduled owner's
  valid-vocabulary cached argmax equals its full-recomputation argmax.
- **All-role claim:** at every prefix, both U and T cached valid-vocabulary
  argmax IDs equal their respective full-recomputation argmax IDs. This is
  strictly stronger and cannot be inferred from owner-turn success.

Both phases are covered. Forced EOS is emitted after non-empty shared prefixes
under U ownership and T ownership. An ordinary stop and a separate early-stop
case are also emitted after non-empty prefixes. Terminal tokens must be logged,
must not be consumed into either cache, and must cause zero extra emissions.

## Acceptance logic

- **Full follow-up PASS:** in BF16 SDPA, each model has at least 50 checks; all
  valid-row logits meet `3e-3,1e-3`; all all-role and therefore owner-turn
  greedy IDs agree; all cache lengths, schedules, valid-ID checks, replay
  checks, and terminal cases pass.
- **Scoped conditional PASS / original condition remains FAIL:** BF16 SDPA
  misses its frozen numerical or all-role gate, but the arithmetic-drift
  classification above is satisfied. Report owner-turn and all-role outcomes
  separately and validate C10 only for the controlled FP32 conditions. This
  cannot change Experiment 002's frozen full FAIL.
- **Owner-only scoped result:** every BF16 SDPA owner-turn decision agrees but
  some non-owner all-role decision diverges. This is evidence only for the
  observed ownership schedules, never a full C10 pass.
- **FAIL:** any cache length, replay, valid-ID, schedule, or termination error;
  any controlled-FP32 tolerance failure; or any controlled-FP32 all-role greedy
  divergence.
- **INCONCLUSIVE defect classification:** BF16 fails but the stated
  arithmetic-drift classification is not met and no direct state-management
  failure is observed.

Stop after these frozen conditions settle the classification. No extra prompt,
tolerance, backend, or precision condition may be added after seeing results.
