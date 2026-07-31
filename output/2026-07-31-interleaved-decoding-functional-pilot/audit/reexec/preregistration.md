# Independent audit re-execution preregistration

This audit re-execution was specified before loading either model or running
inference. It does not import any Experiment 001 or Experiment 002 code.

- Seed: `161803399` (different from producer seeds `941083527` and
  `271828183`).
- Hardware: desktop RTX 3090, local cached weights only, FP32 SDPA, offline
  Hugging Face modes, no paid or external APIs.
- Frozen revisions:
  - U: `Qwen/Qwen2.5-3B-Instruct` at
    `aa8e72537993ba99e69dfaafa59ed015b17504d1`
  - T: `Qwen/Qwen2.5-1.5B-Instruct` at
    `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`
- Fresh split: three prompts (`weather_vane_register`,
  `glasshouse_valve_handoff`, `ferry_ramp_inspection`) absent from both
  producer manifests.
- Generate diagnosis: for every fresh prompt and both roles, generate 32
  tokens along four paths: raw handwritten cached greedy, inherited
  `model.generate`, processor-neutral `model.generate`, and handwritten cached
  greedy with an independently implemented repetition-penalty transform over
  the complete private-plus-generated history. Acceptance requires raw equals
  neutral and inherited equals independently penalized in all six cases. The
  handwritten penalty implementation must not call Transformers' repetition
  processor.
- Two-cache audit: run one fresh 24-decision trace in each ownership phase,
  with unequal private-prompt lengths. Both private caches consume exactly the
  shared emitted IDs; ownership alternates exactly; all IDs and cache lengths
  are valid. At every prefix checkpoint 0 through 24 and for both roles,
  independently start a new `DynamicCache`, reconstruct the private-plus-shared
  state token by token, and require bitwise equality of full next-token logits
  and every K/V tensor. This gives 100 fresh-reconstruction role checks.
- Terminal audit: after a non-empty prefix, inject EOS under U in the U-first
  schedule and an ordinary stop under T in the T-first schedule. Require the
  terminal token to be emitted but not consumed, cache tensors and lengths to
  remain unchanged, and both post-termination advance paths to be rejected.
- Also require pinned revisions, identical tokenizers, valid rows `151665`,
  output rows `151936`, inherited penalties U=`1.05` and T=`1.10`, no
  unexpected greedy logits processors, deterministic numerical controls,
  complete frozen-file hash verification, and zero API calls.

Cross-shape full-prefix recomputation is deliberately not an acceptance test
in this re-execution. No result here may alter either the prior C10 verdict or
the literal Experiment 001 and 002 verdicts.
