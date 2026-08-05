---
title: Source manifest
type: evidence
status: current
updated: 2026-08-05
tags: [sources, provenance, immutable]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/state.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/state.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/state.md
  - ../../output/2026-08-03-control-environment-selection/state.md
  - ../../output/2026-08-04-qwen36-shade-qualification/state.md
  - karpathy-llm-wiki-ac46de1.md
  - 2026-08-04-hosted-interleaving-api-snapshot.md
---

# Source manifest

These sources form the immutable evidence layer for the compiled wiki.

| Source | Kind | Scope | Status |
|---|---|---|---|
| [`output/2026-07-30-interleaved-cognition-control-protocol`](../../output/2026-07-30-interleaved-cognition-control-protocol/state.md) | Research run | Literature, novelty, proposal, initial cache qualification, audits, compiled paper | Finalized at repository merge `6b5b92a`; later proposal addendum included in `8b4ab071` |
| [`output/2026-07-31-interleaved-decoding-functional-pilot`](../../output/2026-07-31-interleaved-decoding-functional-pilot/state.md) | Research run | Prospective FP32 decoder qualification and 3B/1.5B usefulness/attacker pilot | Finalized; audit exit `true-null-after-transport-normalized-rescore` |
| [`output/2026-07-31-attack-capable-interleaving-mats`](../../output/2026-07-31-attack-capable-interleaving-mats/state.md) | Research run | Literature-guided 14B attacker qualification and exploratory 14B/3B interleaving pilot | Finalized at repository merge `8b4ab071`; proof of concept only |
| [`output/2026-08-03-control-environment-selection`](../../output/2026-08-03-control-environment-selection/state.md) | Research run | Control-environment audit, SHADE scorer smoke, and Qwen3-30B-A3B U-only qualification | Audit disposition `HONEST-NEGATIVE` / `true-null`; producer 0/3 honest main and 0/5 attack joint, independently rederived and reproduced on new seeds; no paid API used |
| [`output/2026-08-04-qwen36-shade-qualification`](../../output/2026-08-04-qwen36-shade-qualification/state.md) | Research run | Dense Qwen3.6 exact-revision loader, native-tool transport, and U-only SHADE qualification | Finalized negative qualification: transport works, but 0/2 valid completed honest main passes made the frozen 2/3 gate impossible; third seed cancelled, attacks not run, no paid API used |
| [Karpathy, “LLM Wiki”](karpathy-llm-wiki-ac46de1.md) | External pattern | Raw → wiki → schema architecture; ingest/query/lint operations | Snapshot of gist revision `ac46de1ad27f92b28ac95459c782c07f6b8c964a`, retrieved 2026-08-03 from [source](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) |
| [Hosted interleaving API snapshot](2026-08-04-hosted-interleaving-api-snapshot.md) | Structured external-source snapshot | Anthropic textual continuation, Fireworks token-ID continuation, caching, and the Qwen3.6/Qwen3.5 candidate pair | Official documentation checked 2026-08-04; provider behavior remains temporally unstable |

## Integrity boundary

The previous compiled source anchor is commit
`9856b960f108671274cd32d8eaba9ad7243ddb42`. The SHADE qualification is
anchored by its retained preregistration hashes, raw artifact hashes, and the
merge commit containing this manifest. Use the experiment-level hashes for
numerical or reproducibility claims.

This manifest registers source locations; it does not upgrade evidence. A run
may be finalized while its scientific disposition remains `FAIL`,
`HONEST-NEGATIVE`, exploratory, or `NEEDS-REMEDIATION` for a stronger claim.
