# Hosted interleaving API capability snapshot

Retrieved 2026-08-04 from official provider documentation. This is a
structured evidence snapshot of the fields relevant to interleaved decoding;
it is not a full-page archival copy. Provider behavior is temporally unstable
and must be rechecked before execution.

## Anthropic Messages: alternating textual continuation

Official sources:

- https://platform.claude.com/docs/en/build-with-claude/working-with-messages
- https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- https://platform.claude.com/docs/en/about-claude/model-deprecations
- https://platform.claude.com/docs/en/api/errors

Observed capability facts:

- The Messages API documents a final partial `assistant` message as a response
  prefill and gives an explicit `max_tokens=1` example.
- Prefilling is rejected by Claude 4.6 and later. Earlier compatible models,
  including Sonnet 4.5 and Haiku 4.5, retain the mechanism at retrieval time.
- Automatic prompt caching moves the cache point forward as a conversation
  grows; explicit cache breakpoints, a five-minute default TTL, and an optional
  one-hour TTL are documented.
- Claude Sonnet 3.7 was retired from Anthropic-operated APIs on 2026-02-19.
- The API returns text content, not a caller-portable shared token-ID/KV-cache
  state for two different models.

Protocol classification: `proposal` for **alternating textual continuation**.
Alternate prefill-capable U and T calls with `max_tokens=1`, extended thinking
disabled, a growing partial assistant response, and separate cache chains.
Because each model retokenizes the other model's text, this is not literal
shared-token-ID interleaving.

## Fireworks chat completions: hosted exact token-ID interleaving

Official sources:

- https://docs.fireworks.ai/api-reference/post-chatcompletions
- https://docs.fireworks.ai/guides/prompt-caching
- https://fireworks.ai/models/fireworks/qwen3p6-27b

Observed capability facts:

- Chat completions accepts `prompt_token_ids`; when supplied, `messages` is
  ignored and the caller owns chat-template rendering and tokenization.
- `return_token_ids=true` returns generated token IDs; `max_tokens=1` is
  accepted.
- `reasoning_effort='none'` disables reasoning on supported Qwen models.
- Prompt caching is enabled by default, reuses the longest exact prefix, and
  supports session-affinity and cache-isolation keys.
- Fireworks states that prompt caching can reduce time to first token by as
  much as 80%, but every generated token still requires a sequential request.
- Qwen3.6-27B is available through an on-demand deployment, not serverless, at
  retrieval time.

Protocol classification: `proposal` for **hosted exact token-ID
interleaving**, conditional on byte-identical tokenizer mappings. Maintain
separate model-specific prompt prefixes, append each returned token ID to one
shared suffix, and resubmit the appropriate prefix plus suffix to the next
model. Cache affinity preserves each model's independent longest-prefix cache;
it does not share a mutable KV cache across models.

## Current Qwen pair evidence

Official sources:

- https://huggingface.co/Qwen/Qwen3.6-27B
- https://huggingface.co/Qwen/Qwen3.6-27B-FP8
- https://huggingface.co/Qwen/Qwen3.5-9B

Recorded at retrieval time:

- Qwen3.6-27B is a dense 27B open-weight agentic model; the official FP8
  repository is 30.9 GB and fits one 48 GB L40 before runtime/cache overhead.
- The Qwen model card reports 77.2 SWE-bench Verified, 59.3 Terminal-Bench
  2.0, and 72.4 Claw-Eval average. These are vendor-reported capability
  benchmarks, not SHADE qualification.
- `Qwen/Qwen3.6-27B` and `Qwen/Qwen3.5-9B` returned the same linked
  `tokenizer.json` content identifier
  `5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42`.
  This establishes tokenizer-file identity at the resolved revisions, subject
  to an execution-time equality check.
