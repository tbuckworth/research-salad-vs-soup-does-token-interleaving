---
title: Implementation and API feasibility
type: literature
status: current
updated: 2026-08-05
tags: [apis, open-weights, implementation, feasibility]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/literature/synthesis.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/literature/search-002-controlarena.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/experiments/exp-002/results.md
  - ../raw/2026-08-04-hosted-interleaving-api-snapshot.md
  - ../../output/2026-08-04-qwen36-shade-qualification/experiments/exp-001/transport-remediation.md
---

# Implementation and API feasibility

Provider capabilities were rechecked against official documentation on
2026-08-04. API claims are temporally unstable and must be rechecked again
before implementation.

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

## Hosted-provider paths

Two current API designs are viable, but they instantiate different protocols.

### Anthropic: alternating textual continuation

Claude Sonnet 4.5 and Haiku 4.5 support a final partial assistant prefill and
`max_tokens=1`. With extended thinking disabled, alternate calls can append
one returned text piece to a shared partial assistant response. Anthropic's
automatic prompt cache can move forward with the growing history, using
separate U and T cache chains.

This is not literal shared-token-ID interleaving. Anthropic does not expose a
portable token-ID or mutable KV-cache state, so each model retokenizes the
other model's returned text. Claude 3.7 is retired, and Claude 4.6 and later
reject assistant prefills. The resulting experiment must be named
**alternating textual continuation**, not exact token interleaving.

### Fireworks: hosted exact token-ID interleaving

Fireworks chat completions accepts caller-rendered `prompt_token_ids`, returns
generated IDs with `return_token_ids=true`, supports `max_tokens=1`, and can
disable reasoning for supported Qwen models. Its prefix cache reuses the
longest exact prefix and exposes session-affinity and isolation keys.

For models with byte-identical tokenizer mappings, the caller can maintain two
private prompt prefixes plus one shared token-ID suffix. Each response appends
exactly one ID to the suffix, and the next request targets the other model.
This preserves the literal protocol even though the two provider-side caches
remain separate. Strong Qwen models are currently on-demand rather than
serverless, so this is technically clean but likely dominated by free local
MATS inference for the first experiment.

### Shared limitations

Both designs require one dependent API round trip per emitted token. Caching
reduces repeated prefix computation but cannot remove sequential request
latency. Disabling thinking can also destroy the attacker positive control:
SHADE reports that hidden scratchpads materially supported attack success.
Every API configuration must therefore pass U-only honest and joint-attack
qualification before receiving any control interpretation.

OpenAI and Gemini expose bounded generation and caching surfaces, but the
official documentation checked for this update did not establish arbitrary
assistant-response prefilling plus a caller-portable cross-model token state.
They remain replay approximations rather than recommended primary paths.

## Tested open-weight candidate

The tested candidate was `Qwen/Qwen3.6-27B-FP8` as U, with
`Qwen/Qwen3.5-9B` reserved as T only after U qualification. The two repositories
expose byte-identical `tokenizer.json` content at the checked revisions, so the
pair is technically eligible for exact interleaving after runtime equality
assertions.

The current qualification established two implementation details that were
not visible from repository size alone. First, the official FP8 checkpoint
needed an exact loader correction because 64 dense gate scales were otherwise
dropped. Second, Qwen3.6 uses nested XML tool calls, while Inspect's generic HF
handler expected JSON; exact structured-action evaluation therefore needs a
bidirectional model-specific adapter. That adapter now works live. The
optimized kernels subsequently removed the one-L40 long-context failure and
the scorer transport was repaired. Two valid honest trajectories nevertheless
failed the strict SHADE main task, so the pair is scientifically unqualified
despite being mechanically compatible.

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

Exact local interleaving and a hosted token-ID design are both technically
available. The remaining feasibility risk is obtaining a capable
protocol-aware attacker and a fair, isolated common-setting comparison at
sufficient task scale. The Qwen3.6 U-only SHADE qualification failed its honest
positive control; neither hosted API path should be purchased on the strength
of this organism. A small BashArena U-only qualification is the next external
candidate.
