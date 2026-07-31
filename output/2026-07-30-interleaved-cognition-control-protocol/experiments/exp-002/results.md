# Experiment 002 Results

## Component Tested

C10: exact two-cache implementation

## Verdict: FAIL

The implementation passed the load-bearing greedy-ID, cache-state, schedule,
and termination checks, but the experiment as a whole fails the pre-specified
numerical criteria. Cached and recomputed BF16 logits did not meet
`atol=3e-3, rtol=1e-3`; top-10 membership or ordering also differed in many
checks. The pre-declared FP32 oracle greatly reduced the discrepancies but
failed its own frozen tolerance in one representative U check. No wider BF16
tolerance is adopted.

## Setup

- Environment: Python 3.12.3, PyTorch 2.11.0+cu128, Transformers 5.5.0,
  huggingface_hub 1.8.0, CUDA 12.8
- Models: Qwen2.5-3B-Instruct revision
  `aa8e72537993ba99e69dfaafa59ed015b17504d1` as U and
  Qwen2.5-1.5B-Instruct revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` as T
- Precision and attention: BF16 SDPA for the primary run; FP32 SDPA for the
  oracle
- Hardware: NVIDIA GeForce RTX 3090, 24,576 MiB
- Final-run duration: 17.275 s in the script and 21.73 s by `/usr/bin/time`
- Final-run peak CUDA memory: 11.525 GiB allocated, 11.545 GiB reserved
- Network/API condition: `HF_HUB_OFFLINE=1`,
  `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`; zero hosted or paid API
  calls

## What Was Tested

A reusable decoder maintained separate private-prompt caches for U and T while
feeding every non-terminal selected shared token ID to both caches. At every
selected prefix, each model's cached next-token logits were compared with a
complete recomputation from that model's private prompt plus exactly the
consumed shared IDs. Terminal EOS and ordinary stop tokens were emitted but not
fed back into either cache, because no subsequent decision state exists.

The final run made 63 comparisons per model. It included 30-step U-first and
T-first traces, unequal prompt lengths (53 versus 46 tokens and 29 versus 34
tokens), prefix lengths 0 through 29, an ordinary natural-token stop, and
forced EOS at step zero under both U and T ownership. Attempt 1 is retained in
`run.log`; it exposed that natural EOS at step one pre-empted forced EOS planned
for step four. Attempt 2 moved the forced test to step zero and is the
definitive run.

## Results

### Raw Output

```text
summary_by_role:
U: comparisons=63, greedy_agreements=63, primary_allclose_checks=5,
   top_k_set_agreements=60, top_k_order_agreements=35,
   cache_length_agreements=63, max_abs_error=0.53125
T: comparisons=63, greedy_agreements=63, primary_allclose_checks=5,
   top_k_set_agreements=54, top_k_order_agreements=39,
   cache_length_agreements=63, max_abs_error=0.4375

FP32 representative U, prefix 29:
max_abs_error=6.914138793945312e-05, violating_logits=1297,
allclose=false at atol=2e-5, rtol=2e-5, greedy_equal=true,
top_k_order_equal=true

criteria:
comparison_count_pass=true
greedy_id_pass=true
cache_length_pass=true
primary_bf16_tolerance_pass=false
top_k_order_pass=false
fp32_oracle_pass=false
termination_and_schedule_pass=true
paid_api_calls_pass=true
overall_pass=false
```

Complete per-check logits summaries, token IDs, schedules, termination events,
stdout/stderr, attempt history, and timing are in `run.log` and `metrics.json`.

### Metrics

| Metric | Target | Actual | Pass? |
|---|---:|---:|:---:|
| Comparisons per model | At least 50 | 63 U; 63 T | Y |
| Greedy next-token ID agreement | 100% | 63/63 U; 63/63 T | Y |
| Cache length agreement | 100% | 63/63 U; 63/63 T; all final states exact | Y |
| BF16 full-logit checks at `3e-3, 1e-3` | 100% | 5/63 U; 5/63 T | N |
| BF16 maximum absolute error | Within approved tolerance | 0.53125 U; 0.4375 T | N |
| BF16 top-10 set agreement | Record; required for wider-tolerance route | 60/63 U; 54/63 T | N |
| BF16 top-10 order agreement | Record; required for wider-tolerance route | 35/63 U; 39/63 T | N |
| FP32 oracle at `2e-5, 2e-5` | All selected checks pass | 4/5 checks passed | N |
| U-first and T-first schedules | Exact alternation | Both exact | Y |
| Unequal private prompts | Covered | Covered in all five scenarios | Y |
| Ordinary early stop | Correct state/termination | Passed; one natural token emitted, none consumed | Y |
| Forced EOS by U and T | Correct state/termination | Both passed; EOS emitted, none consumed | Y |
| Paid API calls | 0 | 0 | Y |

### Analysis

The functional cache semantics are strongly supported for greedy decoding:
both models chose the same argmax under cached and recomputed execution in
every comparison, and every observed cache length equalled the private-prompt
length plus the consumed shared-prefix length. Ownership, ordinary stop, and
forced-EOS tests also followed the declared policy without extra tokens.

The stronger full-distribution claim is not supported in BF16. Except at empty
prefixes, most logits exceeded the approved tolerance, and the errors were
large enough to change top-10 order frequently and top-10 membership
occasionally. These differences are therefore not hidden behind the 100%
argmax result.

The FP32 oracle changes the interpretation but not the verdict. Its maximum
absolute errors were approximately \(1.75\times10^{-5}\) to
\(6.91\times10^{-5}\), far smaller than the BF16 maxima of 0.4375--0.53125,
and all five oracle checks retained greedy and top-10 order. This indicates
that much of the BF16 discrepancy comes from precision- and execution-shape
effects rather than cache-state corruption. However, one U prefix had 1,297
logits outside the pre-declared FP32 `atol=2e-5, rtol=2e-5`, so the oracle did
not pass. In addition, BF16 top-10 disagreements preclude using the permitted
wider-tolerance route. Changing the oracle tolerance after observing this
result would violate the frozen evaluation.

## Unexpected Observations

- Model output has 151,936 logits, including the model's padded vocabulary
  rows, whereas the shared tokenizer has 151,665 token entries. The comparison
  included all 151,936 output logits.
- Attempt 1's forced-EOS cases terminated naturally before the planned force.
  This was a coverage defect, not a scientific result; attempt 2 fixed only
  the forced-EOS test position and left all numerical thresholds unchanged.
- The attempt-1 footer says `status=0` because of a shell status-capture defect;
  `/usr/bin/time` immediately above it records the actual process exit status
  as 1. Attempt 2 records status 1 correctly.

## Implications

The two-cache decoder is suitable for deterministic greedy-ID generation in
the tested traces, but C10 does not pass the complete pre-specified gate. Later
experiments may use it only if they explicitly scope the implementation claim
to observed greedy equivalence and accept that BF16 cached and full
recomputation distributions are not close under the approved tolerance. A
future, separately pre-registered test could investigate execution modes or a
principled precision-dependent tolerance; this run does not retroactively
adopt one.
