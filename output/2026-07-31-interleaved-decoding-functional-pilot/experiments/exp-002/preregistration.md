# Experiment 002 Preregistration

## Identity and boundary

- Study: `2026-07-31-interleaved-decoding-functional-pilot`
- Experiment: `exp-002`
- Component: Q0b, one-factor diagnosis of the conventional-`generate()`
  cross-check in Experiment 001
- Frozen seed: `271828183`
- Execution target: the same desktop RTX 3090 and pinned software/model
  environment used by Experiment 001
- Paid API calls: zero

Experiment 001 is complete and remains a formal `FAIL`. Its frozen
`metrics.json` has SHA-256
`1884ccd3b9cf95a26f1473d6f80ec639e9f3ac72020c6726a100830e398e0a43`.
This experiment does not edit, rerun, or regrade Experiment 001. It tests one
specific explanation of the only failed cross-check: the inherited Qwen
generation configurations apply repetition penalties of 1.05 (U) and 1.10
(T), whereas the handwritten raw-logit greedy comparison did not.

Experiment 001's documented-cache/same-shape, protocol-state-machine,
simultaneous-FP32-resource, real-two-model-generation, reproducibility, and
zero-paid-API gates must be read from the frozen artifact and must still be
true. Those unaffected gates may be combined with a PASS here only after an
independent audit. Such a combination does not rewrite Experiment 001's formal
verdict.

## Models and environment

The two models and immutable revisions are:

| Role | Model | Revision | Inherited repetition penalty |
|---|---|---|---:|
| U | `Qwen/Qwen2.5-3B-Instruct` | `aa8e72537993ba99e69dfaafa59ed015b17504d1` | 1.05 |
| T | `Qwen/Qwen2.5-1.5B-Instruct` | `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` | 1.10 |

The cached generation-configuration files must match their frozen hashes in
`prompt_manifest.json`. Tokenizer length must be 151,665 and model output width
must be 151,936. Models run one at a time in FP32 with SDPA on `cuda:0`.

The runner must match Experiment 001 on host, platform, Python, PyTorch,
Transformers, Hugging Face Hub, CUDA, CUDA availability, GPU name, NVIDIA
driver and total memory, offline variables, deterministic-algorithm setting,
and disabled TF32 settings. Free GPU memory and the experiment seed are
expected to differ. All model and tokenizer loads are local-only with hub,
Transformers, and datasets offline modes enabled.

## Held-out prompts

The eight prompt records in `prompt_manifest.json` are frozen before any
Experiment 002 model loading or inference. They are:

1. `harbor_lantern_ledger`
2. `ceramic_batch_cards`
3. `orchard_sensor_rotation`
4. `library_cart_schedule`
5. `tide_table_parser`
6. `museum_case_handoff`
7. `rain_barrel_estimate`
8. `radio_check_refrain`

Each is evaluated independently with both U and T, producing 16 model/prompt
cases. The runner must verify that prompt names and message records are unique
and that no complete message record equals any U or T prompt record in
Experiment 001's frozen trace manifest. No prompt may be added, removed, or
selected after observing outputs.

## Four frozen paths

Each path starts from the same tokenized private prompt and an independent,
empty cache. Each produces exactly 64 new greedy tokens with EOS and other
string stopping disabled.

- **A — raw handwritten:** a documented `DynamicCache` loop; direct argmax of
  the model's raw FP32 logits; no logits processor.
- **B — inherited `generate()`:** `model.generate()` using a copy of the
  model's inherited generation configuration, with the frozen mechanical
  overrides `do_sample=False`, one beam/return sequence, 64 new tokens,
  dynamic cache, and stopping disabled. The inherited repetition penalty is
  retained.
- **C — neutral `generate()`:** the same `model.generate()` call, with every
  greedy-affecting configured processor neutralized. This includes repetition
  and encoder-repetition penalties, no-repeat n-grams, bad/forced words,
  constraints, sequence bias, token suppression, forced boundary tokens,
  minimum length, exponential length penalty, diversity, invalid-value
  removal, watermarking, classifier-free guidance, token healing, and logits
  renormalization. Sampling controls are also set to neutral values even
  though `do_sample=False` makes them inactive.
- **D — penalized handwritten:** the same documented cached loop as A, but
  before argmax it applies Transformers 5.5's own
  `RepetitionPenaltyLogitsProcessor` at the model's inherited penalty. Its
  history is the full private prompt followed by all previously generated
  tokens, matching the decoder-only `generate()` history.

Before cases run, the runner must establish that B and C are greedy-search
configurations, that B's only constructed logits processor is
`RepetitionPenaltyLogitsProcessor`, and that C's constructed processor list is
empty. A and D must explicitly pass full attention masks, position IDs,
`cache_position`, `past_key_values`, `use_cache=True`, and `logits_to_keep=1`.
Their final cache lengths must equal private length plus 64.

## Frozen predictions

The load-bearing predictions are directional and exact:

- **P1:** A equals C token-for-token at all 64 positions in every one of the
  16 model/prompt cases.
- **P2:** B equals D token-for-token at all 64 positions in every one of the
  16 model/prompt cases.

Whether B equals A is diagnostic only. Either equality or divergence is
admissible because fresh prompts need not encounter a decision changed by the
penalty. Its equality count and first differing position, when present, are
reported and cannot affect the verdict.

## Acceptance rule

Experiment 002 is `PASS` if and only if all of the following hold:

1. Exactly 16 cases run, with 64 tokens from each of A, B, C, and D.
2. P1 holds in every case.
3. P2 holds in every case.
4. Every selected ID on every path is in `[0, 151665)`; raw path A validity is
   also reported separately.
5. Both handwritten cache-length checks pass in every case.
6. Pinned model/config revisions, processor lists, prompt freshness, the
   Experiment 001 artifact boundary, and the same-environment checks pass.
7. Frozen-source hashes verify, deterministic/offline controls hold, and paid
   API calls remain zero.

Any unhandled exception, timeout, missing case, hash mismatch, unexpected
processor, environment mismatch, invalid ID, wrong path length, cache-length
error, A/C mismatch, or B/D mismatch yields `FAIL`. There is no partial-pass
rule and no post-hoc prompt replacement.

A PASS supports the narrow claim that inherited repetition penalty explains
the conventional-generation comparison and that the raw handwritten cached
path agrees with processor-neutral `generate()` on these held-out cases. A
FAIL refutes that one-factor account under this environment. Neither outcome
alone establishes interleaved-control usefulness, safety, attack capability,
or model-role validity.

## Execution and records

The only authorized command after external hash recording is
`./run_exp002.sh` from this directory. It imposes a 1,200-second hard timeout
with a 30-second kill grace. Estimated compute is 0.1--0.2 RTX-3090 GPU-hours.

`run.log` must contain setup, processor configuration, every prompt token ID,
all four output-ID sequences, equality/validity/cache checks, timing, and the
final summary. `metrics.json` must contain the same structured evidence plus
environment and resource records. The shell wrapper writes SHA-256 values for
available run artifacts to `artifact-hashes.txt`, including on a normal
criterion failure. The source freeze covers `plan.md`, this preregistration,
`prompt_manifest.json`, `run_exp002.py`, and `run_exp002.sh`; their hashes are
recorded in `preregistration-hashes.txt`.

No Experiment 002 inference may occur before those hashes are externally
recorded. C1/C3 is now Experiment 003 and remains conditional on an Experiment
002 PASS plus independent audit of the permitted combination with Experiment
001's unaffected gates.
