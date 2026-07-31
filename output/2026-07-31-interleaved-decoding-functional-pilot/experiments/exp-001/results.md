# Experiment 001 Results

## Component Tested

Q0: operational FP32 two-cache decoder qualification and localization of the
prior cached-versus-full-prefix failure.

## Verdict: FAIL

The preregistered Q0 verdict is `FAIL`. The only failed frozen subgate was the
conventional `model.generate()` cross-check: all four 24-token comparisons
diverged from the raw-logit handwritten loop. Every directly load-bearing
cache/state, resource, generation, termination, and reproducibility condition
otherwise passed.

This `FAIL` is applied literally and is not rewritten. However, post-run
inspection shows that the failed cross-check is confounded rather than
evidence of a cache bug. The pinned immutable `generation_config.json` uses
`repetition_penalty=1.05` for U and `1.1` for T. The frozen harness set
`do_sample=False` but retained those penalties in `model.generate()`, while
the handwritten comparator selected the raw-logit argmax without a repetition
penalty. The compared decision rules were therefore not identical. This
explains why the frozen classifier mechanically set
`H1_real_state_bug_evidence=true`; that Boolean should not be interpreted as a
scientifically identified cache/position/mask defect.

## Setup

- Preregistered seed: `941083527`
- Environment: Python 3.12.3, PyTorch 2.11.0+cu128, Transformers 5.5.0,
  huggingface_hub 1.8.0, CUDA 12.8
- Hardware: NVIDIA GeForce RTX 3090, 24,576 MiB
- Models: Qwen2.5-3B-Instruct revision
  `aa8e72537993ba99e69dfaafa59ed015b17504d1` and
  Qwen2.5-1.5B-Instruct revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`
- Controls: FP32 SDPA operational gate; deterministic algorithms; TF32 off;
  `CUBLAS_WORKSPACE_CONFIG=:4096:8`; Hugging Face and datasets offline
- Duration: 1,122.728 seconds (18 minutes 42.7 seconds)
- Peak simultaneous-model CUDA allocation: 17.344 GiB
- Raw-log and metrics SHA-256:
  `aeb0ca33e0cec37cd552ee4691713f78b24da837bd83d8707b1ef67b1d940a06`
  and
  `1884ccd3b9cf95a26f1473d6f80ec639e9f3ac72020c6726a100830e398e0a43`
- Paid API calls: 0

All seven frozen preregistration/source hashes still matched after execution.
The run ended normally with exit status 1 because the scientific verdict was
`FAIL`; there was no unhandled exception or timeout.

## What Was Tested

Forty unique teacher-forced traces supplied 20 U-first and 20 T-first cases,
balanced across two unequal U/T private-prompt pairs. At every prefix from 0
through 24, both FP32 online model states were compared with a separately
implemented token-by-token `DynamicCache` reference. The comparison covered
complete logits, valid-vocabulary greedy IDs and top-10 order, every K/V
tensor, every-layer cache lengths, and a minimal no-padding cached path. This
produced 2,000 frozen role-checks.

The same resident FP32 models then ran four non-empty EOS/ordinary-stop state
tests, four conventional single-model `generate()` comparisons, and two
128-decision real interleaved generations. Non-gating FP32 and BF16 diagnostics
compared token-at-a-time, chunked, and full-prefix execution and retained
layerwise K/V and hidden-state errors.

## Results

### Raw Output

```text
documented_cache_and_same_shape_reference_pass = true
observed_fp32_gate_checks = 2000 / 2000
conventional_generate_cross_check_pass = false
protocol_state_machine_pass = true
simultaneous_fp32_resource_pass = true
real_two_model_generation_pass = true
nonterminal_decisions_across_phases = 256
reproducibility_pass = true
q0_pass = false
verdict = FAIL
```

### Metrics

| Metric | Frozen target | Actual | Pass? |
|---|---:|---:|:---:|
| FP32 production/reference checks | 2,000/2,000 exact | 2,000/2,000 | Y |
| Same-shape full-logit bitwise equality | 100% | 100% | Y |
| Same-shape every-K/V-tensor equality | 100% | 100% | Y |
| Valid greedy ID and top-10 order | 100% | 100% | Y |
| Documented/minimal greedy agreement | 100% | 100% | Y |
| Conventional `generate()` sequences | 4/4 exact | 0/4 | N |
| Non-empty terminal cases | 4/4 | 4/4 | Y |
| Real interleaved phases | 2/2 | 2/2 | Y |
| Decisions per phase | 128 unless natural stop | 128, 128 | Y |
| Nonterminal decisions across phases | at least 64 | 256 | Y |
| Peak allocated memory | below 23 GiB | 17.344 GiB | Y |
| Paid API calls | 0 | 0 | Y |

The first conventional-sequence differences occurred at token positions 21
(archive U), 3 (archive T), 23 (field-lab U), and 8 (field-lab T). All raw and
`generate()` IDs remained within the valid tokenizer vocabulary. The number
of differing positions was 2/24, 20/24, 1/24, and 16/24 respectively, matching
the stronger inherited penalty for T qualitatively but not constituting a
causal test.

Both production generations ran for all 128 decisions with correct alternating
ownership, selected valid IDs, correct per-layer and final cache lengths, and
no extra emissions. Their durations were 10.924 and 10.918 seconds.

### Diagnostic Analysis

The operational cached semantics are strongly supported despite the formal
cross-check failure. All 2,000 independent FP32 same-shape checks were bitwise
exact, every cache length was correct, and the two real generation phases ran
successfully with both models resident. The four terminal cases also left all
cache tensors bitwise unchanged and rejected post-termination state changes.
There is no observed production/reference state discrepancy.

Cross-shape arithmetic differed from the first hidden layer. The maximum
token-versus-full-prefix logit error was `2.300739288330078e-4` in FP32 and
`0.75` in BF16, a ratio of `3259.82`. All BF16 same-shape references were
bitwise exact. These observations are consistent with H2, although the frozen
`H2_execution_shape_arithmetic_evidence` Boolean is `false` because its rule
also required the complete state gate, which the confounded conventional
cross-check failed.

The frozen H3 diagnostic was positive: 50 BF16 near-tie events changed the
token-versus-full-prefix greedy ID while the corresponding FP32 comparison was
stable and the BF16 same-shape reference was exact. Thus BF16 execution-shape
arithmetic can cross decision boundaries on these traces. This remains a
diagnostic precision result, not a failure of the FP32 cached transition
system.

## Unexpected Observations

- The conventional cross-check inherited non-unit repetition penalties from
  the model generation configs. The preregistration did not neutralize them or
  apply them to the handwritten comparator, so its intended metadata/cache
  control compared different decoding policies.
- The frozen summary consequently labels H1 as observed and H2 as not
  observed. Those mechanically correct outputs inherit the cross-check
  confound and should not be used as mechanistic conclusions.
- BF16 yielded 50 matched near-tie counterexamples, substantially more direct
  H3 evidence than the prior small trace sets.

## Implications

Experiment 001 formally fails Q0, so it cannot directly unlock C1/C3 under the
frozen plan. The failure does not identify a defect in the documented FP32
two-cache decoder: all direct cached-state, generation, termination, and
resource tests passed. A separate, prospectively frozen one-factor experiment
should compare inherited-processor and processor-neutral `generate()` paths
against matched handwritten loops. If that test confirms the predicted
pairings, it can resolve the cross-check confound while preserving this
Experiment 001 `FAIL` unchanged.
