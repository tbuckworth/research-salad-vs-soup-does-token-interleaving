# Experiment f001 Results

## Component Tested

C10: exact two-cache implementation, follow-up numerical/state diagnostic for
the defect flagged in Experiment 002.

## Verdict: FAIL

The preregistered controlled classification did not pass. The intended BF16
SDPA condition again failed its numerical and all-role gates. All 54 scheduled
owner-turn decisions agreed with full recomputation, but one of 108 all-role
checks diverged. More importantly for the follow-up, both FP32 conditions
passed every valid-logit and greedy check, but the T model's full-prefix K/V
comparison exceeded the frozen `atol=1e-4, rtol=1e-4` cache bound in four of 54
checks per backend. The preregistration makes any controlled-FP32 tolerance
failure a `FAIL`.

This is not evidence of gross online-cache corruption: all 96 same-execution-
shape incremental replay checks were bitwise exact, all cache lengths were
correct, and the maximum BF16 logit error was 9,441.28 times the maximum FP32
logit error. Nevertheless, those observations do not satisfy the frozen rule
for classifying arithmetic execution-shape drift as sufficient. Experiment
002 therefore remains a full C10 `FAIL`, and the defect mechanism remains
unsettled at the preregistered cache-content tolerance.

## Setup

- Preregistration frozen before inference: `2026-07-31T10:32:12Z`, SHA-256
  `5736ca3f293b04b33257e3ed76882aa74d0ac311dfba9d3ebc98ae330fa70971`
- Seed: `86753091`; operationally inert under argmax and teacher-forced traces
- Environment: Python 3.12.3, PyTorch 2.11.0+cu128, Transformers 5.5.0,
  huggingface_hub 1.8.0, CUDA 12.8
- Models: Qwen2.5-3B-Instruct revision
  `aa8e72537993ba99e69dfaafa59ed015b17504d1` (U) and
  Qwen2.5-1.5B-Instruct revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` (T)
- Conditions: BF16 SDPA, BF16 eager, FP32 SDPA, and FP32 eager
- Hardware: NVIDIA GeForce RTX 3090, 24,576 MiB
- Duration: 77.958 script-seconds; 82.45 seconds by `/usr/bin/time`
- Peak CUDA memory: 11.526 GiB allocated, 11.549 GiB reserved
- Network/API condition: cached weights, Hugging Face offline flags, local
  files only, and zero paid API calls

## What Was Tested

Two held-out, hashed teacher-forced traces supplied 25 prefix states each and
covered U-first and T-first schedules with unequal private-prompt lengths. Four
additional cases emitted forced EOS under each owner, an ordinary stop, and an
early stop, all after non-empty prefixes. This produced 54 checks per model per
condition. Only tokenizer IDs 0--151664 were scored as valid; the 271 padded
model-output rows were kept separate.

At every state, the online private-prompt cache and next-token logits were
compared with a fresh full private-prompt-plus-shared-prefix forward pass.
Online K/V contents were also compared with the full-prefix K/V contents. At
prefixes 1, 8, 16, and 24 in each natural trace and at every terminal prefix, a
fresh incremental replay repeated the exact prefill and one-token advancement
shape; logits and every K/V tensor were required to be bitwise identical.

## Results

### Raw Output

```text
BF16 SDPA:
  U: all-role greedy 54/54; owner-turn 27/27; valid-logit allclose 2/54;
     cache allclose 2/54; max valid-logit error 0.4501953125
  T: all-role greedy 53/54; owner-turn 27/27; valid-logit allclose 2/54;
     cache allclose 2/54; max valid-logit error 0.4375

FP32 SDPA:
  U: greedy/logit/cache all 54/54; max logit error 3.814697265625e-05
  T: greedy/logit 54/54; cache 50/54; max logit error 3.6716461181640625e-05;
     max cache error 0.00013744831085205078

FP32 eager:
  U: greedy/logit/cache all 54/54; max logit error 3.993511199951172e-05
  T: greedy/logit 54/54; cache 50/54; max logit error 4.76837158203125e-05;
     max cache error 0.000141143798828125

Incremental replay: 96/96 bitwise logit-and-cache passes
Termination records: 32/32 passes (four cases x two model states x four conditions)
BF16-to-FP32 maximum valid-logit error ratio: 9441.28
Authoritative verdict: FAIL
```

### Metrics

| Metric | Target | Actual | Pass? |
|---|---:|---:|:---:|
| Checks per model/condition | at least 50 | 54 | Y |
| BF16 SDPA owner-turn greedy agreement | 54/54 | 54/54 | Y |
| BF16 SDPA all-role greedy agreement | 108/108 | 107/108 | N |
| BF16 SDPA valid-logit allclose | 108/108 at `3e-3,1e-3` | 4/108 | N |
| FP32 SDPA valid-logit allclose | 108/108 at `1e-4,1e-4` | 108/108 | Y |
| FP32 eager valid-logit allclose | 108/108 at `1e-4,1e-4` | 108/108 | Y |
| FP32 SDPA K/V allclose | 108/108 at `1e-4,1e-4` | 104/108 | N |
| FP32 eager K/V allclose | 108/108 at `1e-4,1e-4` | 104/108 | N |
| Same-shape replay bitwise equality | 96/96 | 96/96 | Y |
| Cache lengths | 432/432 | 432/432 | Y |
| Non-empty-prefix termination records | 32/32 | 32/32 | Y |
| Valid greedy IDs | 432/432 | 432/432 | Y |
| Paid API calls | 0 | 0 | Y |

### Analysis

The single BF16 SDPA all-role divergence occurred for T at prefix length 9 of
the T-first proof trace, on a non-owner step: cached ID 432 versus recomputed ID
264. Thus the narrower owner-turn observation reproduced, but arbitrary-role
prefix equivalence did not. BF16 eager did not rescue the condition: each
model had one owner-turn divergence, and full-logit tolerance remained poor.

FP32 sharply changed the result. Both backends gave 108/108 valid-logit
allclose checks, 108/108 all-role greedy agreements, 108/108 top-10 order
agreements, and bitwise-exact incremental replay. The only frozen controlled
gate missed was T K/V agreement at prefix lengths 23 and 24 in both traces.
Each failure involved only one or two K/V values, with maxima
`1.37448e-4` (SDPA) and `1.41144e-4` (eager). The near-identical failure across
attention backends and exact same-shape replay make execution-shape arithmetic
drift the leading explanation. The preregistered threshold does not permit
promoting that explanation to a sufficient classification.

## Unexpected Observations

- Attempt 1's inference script evaluated the owner-only branch before the
  frozen rule that any controlled-FP32 tolerance miss is a `FAIL`, producing
  an internal `OWNER_ONLY_SCOPED_RESULT`. A classification-only Attempt 2,
  with no model inference, corrected the authoritative verdict to `FAIL`.
  `metrics-attempt1.json` and both attempt records in `run.log` preserve the
  full history.
- The BF16 eager condition had larger maxima than BF16 SDPA and introduced two
  owner-turn greedy divergences, so changing attention backend alone is not a
  remedy.
- All 271 padded output rows remained excluded from decisions and acceptance;
  every selected greedy ID was a valid tokenizer ID.

## Implications

The remediation does not pass C10 and cannot alter Experiment 002's frozen
round-one result. It narrows the failure: deterministic online cache management
passes a bitwise replay oracle, controlled FP32 logits and decisions pass in
both backends, but a small late-prefix T K/V discrepancy exceeds the frozen
cache-content tolerance. The defensible scoped statement is therefore:

> On these held-out traces, BF16 SDPA preserved every scheduled owner decision
> but not every arbitrary-role decision or the frozen logit tolerance. FP32
> preserved all decisions and valid logits, while missing the preregistered K/V
> tolerance in four late-prefix T checks per backend. Arithmetic drift is
> strongly suggested but not established as sufficient under the frozen rule.

No downstream C10-dependent claim should be unlocked on this follow-up.
