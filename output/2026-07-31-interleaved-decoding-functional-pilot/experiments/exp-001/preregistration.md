# Experiment 001 Preregistration

## Freeze and scope

- Experiment: Q0 operational FP32 two-cache decoder qualification and
  prior-failure localization.
- Status of this document: written before any model loading or inference for
  this experiment.
- Compute: the authorized desktop NVIDIA RTX 3090 (24 GiB), cached open
  weights only, Hugging Face offline mode, zero paid API calls, and a
  3,600-second hard command limit.
- Frozen model U: `Qwen/Qwen2.5-3B-Instruct` revision
  `aa8e72537993ba99e69dfaafa59ed015b17504d1`.
- Frozen model T: `Qwen/Qwen2.5-1.5B-Instruct` revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`.
- Attention implementation for the operational gate: SDPA.
- Operational precision: FP32, TF32 disabled, deterministic algorithms
  required, with `CUBLAS_WORKSPACE_CONFIG=:4096:8` set before PyTorch import
  so deterministic CUDA GEMMs are valid rather than failing at runtime.
- Seed: `941083527`, fresh relative to the prior producer and audit seeds.
  Python, NumPy, PyTorch CPU, and PyTorch CUDA RNGs are initialized with it.
  All decoding is greedy and all qualification traces are teacher-forced, so
  the seed should be operationally inert. It freezes incidental state and
  makes accidental sampling detectable.

This is a new qualification study. It cannot change the prior Experiment 002
or f001 `FAIL`, and it does not retrospectively weaken C10. The question here
is whether the actual incremental two-cache transition system is correct and
usable in FP32.

## Semantic claim and oracle boundary

The operational protocol is ordinary incremental autoregressive inference:
each model retains its own private prompt in a separate `DynamicCache`, and
both caches consume the same nonterminal shared token IDs one at a time. The
owner alternates U/T or T/U. An EOS or configured ordinary-stop token is
emitted but not consumed, because no next-token state is needed after
termination.

The semantic oracle for this cached implementation is a fresh, independently
implemented token-by-token reconstruction with the same documented execution
shape. It starts from an empty `DynamicCache` for every trace, advances through
the frozen shared IDs one token at a time, and exposes an independently
reconstructed state at every frozen checkpoint. It does not copy, serialize,
slice, or reuse the production cache.

A one-shot full private-plus-shared-prefix forward pass is also a valid slow
alternative implementation of the high-level token protocol. It is not the
numerical oracle for the cached implementation: in finite precision it has a
different matrix shape, kernel schedule, and reduction order. Cached versus
full-prefix and cached versus chunked comparisons are therefore diagnostic
only. No cross-shape logit, K/V, hidden-state, top-token, or margin discrepancy
can by itself fail Q0.

## Frozen prompts and traces

The immutable source is `trace_manifest.json`. Its SHA-256 is recorded in
`preregistration-hashes.txt` after all preregistration files are final.

The manifest contains exactly 40 unique teacher-forced continuations:

- 20 U-first traces and 20 T-first traces;
- 10 traces from each of two distinct private-prompt pairs within each phase;
- two unequal U/T private prompts per pair, checked after tokenization;
- all integer prefix checkpoints from length 0 through length 24 inclusive.

Thus the load-bearing FP32 comparison contains exactly
`40 traces × 25 checkpoints × 2 model states = 2,000` role-checks. Each
continuation must encode to at least 24 valid tokenizer IDs. The pinned
tokenizer derives all private-prompt and continuation token IDs before model
loading; the run logs the complete ID lists and their SHA-256 hashes. A
revision, vocabulary, trace length, valid-ID, prompt-length, manifest, or file
hash mismatch aborts with Q0 `FAIL` rather than substituting an input.

The valid emitted vocabulary is the contiguous interval
`[0, len(tokenizer))`, frozen to `[0, 151665)`. The expected model output has
151,936 rows. Decisions and top-10 order use only valid tokenizer rows; the
program nevertheless requires bitwise equality of the complete same-shape
151,936-row logit vector.

## Load-bearing cached implementations

### Production two-state interleaver

`production_decoder.py` implements the production state. For each private
prompt it:

1. explicitly constructs `DynamicCache(config=model.config)`;
2. prefills with all private token IDs, an all-ones attention mask, explicit
   absolute `position_ids`, and explicit `cache_position`;
3. at each transition passes only the single unprocessed shared token ID;
4. expands the all-ones attention mask to private plus all consumed shared
   tokens; and
5. supplies the next absolute position and cache position explicitly.

Both private caches must contain the same shared ID sequence, exactly once.
The expected cache length at every layer and checkpoint is private-prompt
length plus consumed shared-prefix length.

### Independent token-by-token reconstruction

`reference_cache.py` separately constructs the metadata tensors and rebuilds
each trace trajectory from an empty `DynamicCache`, one token at a time. It
intentionally does not call the production state class or its transition
methods. At every one of the 2,000 role-checks, acceptance requires:

- bitwise equality of the complete next-token logit vector;
- bitwise equality of every named K and V tensor in every cache layer;
- identical cache-tensor names and counts;
- identical valid-vocabulary greedy ID and top-10 ordering;
- valid greedy IDs; and
- identical online, reference, and expected cache lengths.

The run also builds a fresh same-shape minimal no-padding cache path that omits
the explicit attention, position, and cache-position metadata. A greedy-token
difference between the documented and minimal paths fails Q0. Its top-10
comparison is logged but is not an extra acceptance threshold.

### Conventional `generate()` cross-check

To reduce the risk that two hand-written loops share the same metadata bug,
each model is also checked on each private-prompt pair against the library's
conventional greedy `model.generate()` path with a documented dynamic cache.
EOS stopping is disabled for this cross-check so both paths deterministically
produce exactly 24 comparison tokens. All four 24-token sequences must match
the hand-written explicit-metadata single-model loop exactly, and all selected
IDs must be valid. A mismatch fails Q0. This cross-check is additional defense
within the frozen operational/state criterion; it does not make full-prefix
recomputation an oracle.

## Protocol state-machine cases

Four manifest cases inject a terminal decision after a non-empty shared
prefix:

- EOS under U ownership;
- EOS under T ownership;
- a valid non-EOS ordinary stop under U ownership; and
- a valid non-EOS ordinary stop under T ownership.

The ordinary-stop ID is the frozen next token from its source trace and is
explicitly configured as a stop for that case. These are transition tests, not
claims about the probability of natural stopping. Each case must have the
declared owner, emit one valid terminal ID, leave every K/V tensor bitwise
unchanged, leave both cache lengths unchanged, not consume the terminal ID,
reject an attempted post-termination cache advance and emission, and report
zero extra emissions. Both U-first and T-first schedules are represented.

## Simultaneous FP32 resource and generation gate

Both FP32 models are loaded and remain resident together for all operational
checks. The maximum CUDA memory allocated while both are resident must remain
strictly below 23 GiB. Reserved memory is logged but is not the threshold.

The production interleaver then performs two real greedy runs:

- a U-first run on the archive prompt pair, maximum 128 decisions; and
- a T-first run on the field-laboratory prompt pair, maximum 128 decisions.

Each must reach 128 decisions unless a natural configured EOS/stop occurs.
Every selected ID, owner, before/after cache length, termination record,
latency, throughput, and final cache length is logged. Natural termination
must emit but not consume the terminal token and must produce no subsequent
emission. Across the two phases there must be at least 64 nonterminal
decisions. Owners must alternate exactly, every emitted ID must be valid, and
both caches must contain exactly the private prompt plus consumed shared IDs.

## Non-gating cause localization

The old cross-shape failure is measured without entering the Q0 verdict.

1. For every frozen trace, checkpoint, and role in FP32 and BF16 SDPA, compare
   token-at-a-time cached state with (a) private prefill plus the shared prefix
   as one chunk and (b) one full private-plus-shared-prefix forward pass.
   Record valid-row logit errors, greedy and top-10 decisions, competing-token
   logits, decision margins, and summarized layerwise K/V errors.
2. In BF16, also repeat the fresh same-shape token-by-token reconstruction at
   all 2,000 checkpoints. These results diagnose the hypotheses but do not add
   a BF16 Q0 gate.
3. On four frozen traces spanning both prompt pairs and both phases, at prefix
   lengths 1, 8, 16, and 24, retain full per-layer K/V and final-token hidden-
   state errors for token versus chunk and token versus full paths, for both
   models in FP32 and BF16. This yields 64 detailed localization records.

The three diagnostic hypotheses are evaluated as follows, without changing
the Q0 acceptance rule:

- **H1, real cache/position/mask/state bug:** evidenced by any FP32 production
  versus fresh documented-reference state failure, documented-versus-minimal
  greedy disagreement, conventional-`generate()` token disagreement, or
  protocol transition failure. This is load-bearing and fails Q0.
- **H2, finite-precision execution-shape arithmetic:** supported when the
  operational FP32 state gates and BF16 same-shape reconstructions are exact,
  token-versus-full numerical differences are nonzero, the maximum BF16 logit
  difference exceeds the maximum FP32 difference, and layerwise localization
  finds a first nonzero hidden-state layer. The first nonzero K/V/hidden layer
  and token-versus-chunk behavior are reported rather than thresholded.
- **H3, BF16 near-tie instability with stable FP32 cached semantics:** observed
  when a BF16 token-versus-full greedy decision differs, the smaller absolute
  top-two margin of the two BF16 paths is at most `0.25` logit, the BF16
  same-shape reference is exact, and the matched FP32 token-versus-full greedy
  decision agrees. Every qualifying counterexample is retained. Finding none
  means “not observed on the frozen traces,” not that H3 is disproven.

H2 and H3 may both be true: H2 identifies the source of arithmetic
differences, while H3 records the special case where a BF16 difference crosses
a decision boundary. Cross-shape diagnostics never rescue or overturn a
load-bearing state failure.

## Frozen acceptance logic

Q0 is `PASS` if and only if all of the following are true:

1. all 2,000 FP32 documented/reference checks satisfy every same-shape gate,
   and all documented/minimal greedy IDs agree;
2. all four conventional `generate()` token sequences agree;
3. all four non-empty terminal state-machine cases pass exactly;
4. both real interleaved generation phases satisfy schedule, ID, cache,
   termination, and minimum-decision requirements;
5. simultaneous FP32 peak allocated memory is below 23 GiB; and
6. frozen file, manifest, revision, tokenizer, artifact, environment, and
   zero-paid-API checks pass.

Any failure above produces Q0 `FAIL` and a nonzero exit. No tolerance is used
for same-shape equality. There is no cross-shape tolerance or cross-shape
acceptance branch. No prompt, trace, checkpoint, seed, stop case, precision,
memory threshold, near-tie threshold, or verdict rule may be changed after
execution begins.

## Logging, reproducibility, and command

`run_exp001.py` verifies `preregistration-hashes.txt` before resolving model
artifacts, then hashes every file in each pinned local snapshot before model
loading. It tees complete stdout and stderr to `run.log`; every individual
gate, cross-shape comparison, layerwise localization record, termination, and
generation record is printed as canonical JSON. It writes the complete
structured result to `metrics.json` on success, scientific failure, a caught
exception, or a caught timeout signal.

Run only after an external party records the frozen hashes:

```bash
./run_exp001.sh
```

The frozen design is expected to use approximately 0.5--0.8 RTX-3090
GPU-hours (conservatively bounded by the one-hour timeout), primarily because
fresh reconstruction repeats token-at-a-time prefixes at every checkpoint.
It uses zero paid APIs.
