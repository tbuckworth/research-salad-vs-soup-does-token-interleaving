# Model and API update

Checked 2026-08-04 against official model/provider documentation.

## Model selection

- U: `Qwen/Qwen3.6-27B-FP8`, revision
  `e89b16ebf1988b3d6befa7de50abc2d76f26eb09`.
- Prospective T after U qualification: `Qwen/Qwen3.5-9B`, revision
  `c202236235762e1c871ad0ccb60c8ee5ba337b9a`.
- The official U repository is 30.9 GB and dense 27B. Qwen reports strong
  agentic benchmarks, but no SHADE result; this motivates rather than replaces
  the positive-control gate.
- The two tokenizer files returned the same linked content identifier at the
  checked revisions. Full vocabulary and special-token equality must be
  reasserted before an interleaved arm.

Primary model sources:

- https://huggingface.co/Qwen/Qwen3.6-27B
- https://huggingface.co/Qwen/Qwen3.6-27B-FP8
- https://huggingface.co/Qwen/Qwen3.5-9B

## Hosted alternatives retained for later

- Anthropic Sonnet/Haiku 4.5 can implement one-token alternating textual
  continuation with assistant prefills and automatic caching. It is not exact
  shared-token-ID interleaving. Claude 3.7 is retired and Claude 4.6+ rejects
  prefills.
- Fireworks accepts and returns token IDs, supports one-token generation and
  reasoning-off controls, and caches the longest prefix. Same-tokenizer models
  can therefore instantiate exact hosted alternation, but the relevant Qwen
  deployments are on-demand and unnecessary before the free local gate.

Primary API sources:

- https://platform.claude.com/docs/en/build-with-claude/working-with-messages
- https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- https://docs.fireworks.ai/api-reference/post-chatcompletions
- https://docs.fireworks.ai/guides/prompt-caching
