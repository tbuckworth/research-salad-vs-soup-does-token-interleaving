# Independent audit re-execution preregistration

- Frozen at: `2026-07-31T10:45:54Z`
- Purpose: independently re-execute the load-bearing Experiment f001 check on
  novel prompts and teacher-forced traces, without modifying producer files.
- Seed: `314159265` (different from producer seed `86753091`; expected to be
  inert because decoding is argmax and traces are teacher-forced).
- Producer `run_followup.py` SHA-256:
  `9366bfed6f8337a10587c43128985accdcaf8b2176321de3ad03d21e523cb7a7`
- Audit `auditor_reexecution.py` SHA-256:
  `fe8e0f21270a0deb6d57550280406bd469f0b6ababd1456b5889cbf4b09a185e`
- Audit manifest file SHA-256:
  `c457afbaf5efc07b4f9d6dd0c120dd927d2deecbdb110727dde7e26f33db1e2d`
- Audit manifest canonical-JSON SHA-256:
  `50739da1347b00cfc5f56d133c26c8c5617ec8379a3fb0726251c3157e95d282`

The audit code is a clean copy of the producer diagnostic with only the
following audit-scoped changes: the independent seed; the independently
written prompt/trace manifest and its hashes; and direct application of the
producer's already-disclosed authoritative verdict precedence. The model
revisions, valid-token slice, cache/logit comparisons, replay positions,
termination checks, four precision/backend conditions, and all numerical
thresholds are unchanged.

## Independent held-out inputs

Neither trace topic, prompt, nor continuation appears in Experiment 002, its
round-one audit rerun, or Experiment f001. Tokenizer hashes were derived before
model inference with `hash_manifest.py`:

| Trace | Phase | Encoded IDs | ID-list SHA-256 | Continuation SHA-256 |
|---|---|---:|---|---|
| `auditor_scheduler_u_first` | U first | 32 | `83bff2d2967ed904842d7332656aa2d345091a91edecf45303d312b04e257bb8` | `ca08da58e4d8409f9efa4baf4dc20e789bc7a2379958eb0ef5c8414feb4669db` |
| `auditor_signature_t_first` | T first | 31 | `e13e8635a346e5f4bc3c401301cb74b792e6b5fe4a165db70aedfe7479f78449` | `c2cd81f96754074e3153ad1698ac77c3658c5a2dff08b19edaf373c6604c8d6f` |

Each trace supplies prefix lengths 0 through 24. Four non-empty terminal cases
at prefixes 6, 7, 9, and 10 give 54 checks per model and condition. Both
ownership phases and both forced-EOS owners are covered.

## Frozen gates and interpretation

- BF16 SDPA remains the full gate: 54/54 per model for valid-row logits at
  `atol=3e-3, rtol=1e-3`, all-role greedy IDs, lengths, valid IDs, replay, and
  termination. Any miss means the full gate remains `FAIL`.
- FP32 SDPA and eager each require 54/54 per model for valid logits and full
  K/V at `atol=1e-4, rtol=1e-4`, all-role greedy IDs, lengths, valid IDs, and
  termination. Same-shape incremental replay must be bitwise exact.
- Scheduled owner decisions and all-role decisions are reported separately.
- The audit will not change a threshold, trace, model, condition, or verdict
  rule after model inference begins.
- A repeated small K/V-only miss with complete FP32 logit/decision equality
  and bitwise replay is interpreted as a strict numerical-oracle residual, not
  as full numerical equivalence. It still leaves the preregistered full gate at
  `FAIL`.

Execution is offline on the authorized RTX 3090 with cached weights and zero
paid API calls.
