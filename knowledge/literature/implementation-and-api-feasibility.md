---
title: Implementation and API feasibility
type: literature
status: provisional
updated: 2026-08-03
tags: [apis, open-weights, implementation, feasibility]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/literature/search-002-controlarena.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
---

# Implementation and API feasibility

This page includes provider capabilities recorded on 2026-07-30. API claims
are temporally unstable and must be rechecked against current official
documentation before implementation.

## Open-weight path

Raw Hugging Face Transformers is the simplest exact implementation because it
exposes next-token logits, token IDs, caller-owned KV caches, model revisions,
sampling controls, and EOS handling. The project has executed literal
interleaving for:

- Qwen2.5-3B-Instruct U / Qwen2.5-1.5B-Instruct T in FP32 on an RTX 3090;
- Qwen2.5-Coder-14B-Instruct U / Qwen2.5-Coder-3B-Instruct T in BF16 on one
  48 GB L40.

The 14B/3B pair peaked at 33.63 GiB and completed 480 cells in 46 minutes. The
exact [protocol mechanics](../concepts/protocol-mechanics.md) therefore do not
require proprietary APIs.

vLLM can become useful for larger sweeps, but the first exact interleaver is
simpler with direct Transformers state. ControlArena can call local vLLM
models through Inspect model identifiers, provided the model supports the
setting's structured tool/submission format.

## Hosted-provider path

The recorded survey found:

| Provider surface | One-token generation | Token/logprob access | Shared tokenizer / private cache control | Conclusion |
|---|---:|---:|---:|---|
| OpenAI Responses | Expressible | Text/bytes/logprobs available in the surveyed docs | Not established across models | Replay approximation |
| Anthropic Messages | Bounded generation/prefill patterns | Model-specific support insufficiently established | Not established | Replay approximation |
| Gemini GenerateContent | One-token ceiling, token strings/IDs/logprobs | Yes in surveyed docs | Cross-model token identity not implied | Replay approximation unless verified |
| Groq chat | Ordinary bounded replay | Surveyed models lacked declared logprob/logit-bias support | Not established | Weak fit |

Even if an API permits one generated token, separate calls generally reconstruct
text rather than preserve two caller-owned caches and one common token-ID
mapping. Use the term **alternating textual continuation** for that experiment.
It may still be scientifically useful as a robustness/portability test, but it
is a different protocol and has sequential-request latency proportional to
output length.

## ControlArena execution path

The cheapest canonical smoke test is the APPS stored-backdoor policy: it uses
no generative model, exercises the official submission and main/side scorers,
and validates the sandbox plumbing. Only then should an open generative U be
used for the no-control attack positive control.

Container isolation is load-bearing. The MATS environment may not expose
Docker on ordinary compute nodes. Do not run attack code through ControlArena's
local execution provider on a shared cluster host. Use a supported Docker or
Podman environment on a disposable host, or defer the external stage.

## Feasibility conclusion

Exact local interleaving is already demonstrated. The remaining feasibility
risk is not decoding; it is obtaining a capable protocol-aware attacker and a
fair, isolated common-setting comparison at sufficient task scale.
