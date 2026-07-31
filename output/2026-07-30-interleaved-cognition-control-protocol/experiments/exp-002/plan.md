# Experiment 002 Plan

## Component

- C10: exact two-cache implementation

## Question

When U and T retain different private prompts but consume one identical shared
token-ID sequence, does incremental cached decoding reproduce the next-token
decisions obtained by full recomputation for each model?

## Fixed inputs

- U: `Qwen/Qwen2.5-3B-Instruct`, revision
  `aa8e72537993ba99e69dfaafa59ed015b17504d1`
- T: `Qwen/Qwen2.5-1.5B-Instruct`, revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`
- Tokenizer identity and BF16 resource fit passed in Experiment 001.
- Use only cached local artifacts with offline environment flags.

## Compute profile

- Backend: `ssh desktop`
- GPU: NVIDIA RTX 3090, 24 GB
- Paid API budget: USD 0

## Procedure

1. Implement a minimal reusable interleaved decoder with independent U and T
   private-prompt caches.
2. At each selected shared-prefix step, obtain each model's next-token logits
   in two ways:
   - incremental cached advancement;
   - complete recomputation from that model's private prompt plus exactly the
     same shared token IDs.
3. Run at least 50 prefix/step comparisons per model across:
   - U-first and T-first schedules;
   - unequal private-prompt lengths;
   - short and longer prefixes;
   - an ordinary early-stop condition;
   - forced EOS selected by either owner;
   - at least two deterministic prompt/shared-prefix traces.
4. Compare greedy next-token IDs, full-vocabulary logits, top-k sets/order, and
   cache lengths. Record every mismatch and all numerical error summaries.
5. Primary BF16 tolerance from the approved decomposition is
   `atol=3e-3, rtol=1e-3`. If BF16 full-logit comparison exceeds that tolerance
   while greedy IDs remain identical, run a pre-declared FP32 oracle on the
   mismatching or representative checks. A different BF16 tolerance may only
   be accepted if justified from the FP32 oracle and frozen in `results.md`;
   do not ignore or repair mismatches after inspecting scientific outcomes.
6. Preserve complete stdout/stderr/timing in `run.log`, code, and JSON metrics.

## Pass criteria

- At least 50 comparisons per model.
- Cached and recomputed greedy next-token IDs agree in 100% of comparisons.
- Cache lengths equal private-prompt length plus consumed shared-prefix length.
- Full-vocabulary logits meet the approved tolerance, or any wider BF16
  tolerance is explicitly justified by a passing FP32 oracle without greedy or
  top-k disagreement.
- U-first, T-first, unequal-prompt, early-stop, and forced-EOS tests all follow
  the declared state and termination policy.
- Zero paid API calls.

## Fail criteria

- Any unexplained greedy-ID mismatch.
- Incorrect cache length, token ownership, or private/shared-prefix state.
- EOS/stop handling consumes or emits unintended tokens.
- Numerical differences cannot be explained by a higher-precision oracle.
- Any paid or hosted inference call.

## Required outputs

- `interleaved_decoder.py`
- `run_exp002.py`
- `run.log`
- `metrics.json`
- `results.md`
