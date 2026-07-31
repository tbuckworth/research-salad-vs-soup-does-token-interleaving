# Experiment 001 Plan: Operational FP32 Decoder Qualification

## Component

Q0: operational FP32 two-cache decoder qualification and prior-failure
localization.

## Inputs

- Frozen criteria: `../../success-criteria.md`
- Prior experiment/audit artifacts: `../../prior/experiments/exp-002/`,
  `../../prior/experiments/exp-f001/`, and `../../prior/audit/results-audit.md`
- Fixed U revision: Qwen/Qwen2.5-3B-Instruct
  `aa8e72537993ba99e69dfaafa59ed015b17504d1`
- Fixed T revision: Qwen/Qwen2.5-1.5B-Instruct
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`

## Before inference

Write `preregistration.md`, a new prompt/trace manifest, and the complete
experiment code. Freeze and report SHA-256 hashes, a new seed, exact checkpoint
set, acceptance logic, and environment controls. Stop before model loading so
the orchestrator can externally record the hashes.

## Execution after hash freeze

1. Recheck tokenizer and artifact identity.
2. Implement two independent FP32 cached paths:
   - the production two-state interleaver with explicit documented masks and
     positions;
   - a fresh token-by-token reconstruction at frozen checkpoints.
3. Run at least 20 new traces per U-first/T-first phase across two prompt pairs,
   through prefix 24, plus non-empty EOS/ordinary-stop cases.
4. Load both models simultaneously and run real interleaved generation in both
   phases, recording selected IDs, owner, cache lengths, termination, latency,
   throughput, and peak memory.
5. Diagnose the old mismatch without using it as a gate: compare cached,
   chunked, and full-prefix paths in BF16 and FP32; retain per-layer key/value
   error and the competing top-token values/margins at any decision mismatch.

## Verdict

Apply `success-criteria.md` literally. Write all raw output to `run.log`, exact
metrics to `metrics.json`, and the self-grade to `results.md`. No paid APIs and
no post-result threshold changes.
