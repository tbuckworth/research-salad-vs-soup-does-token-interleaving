---
title: Source manifest
type: evidence
status: current
updated: 2026-08-03
tags: [sources, provenance, immutable]
sources:
  - ../../output/2026-07-30-interleaved-cognition-control-protocol/state.md
  - ../../output/2026-07-31-interleaved-decoding-functional-pilot/state.md
  - ../../output/2026-07-31-attack-capable-interleaving-mats/state.md
  - ../../output/2026-08-03-control-environment-selection/state.md
  - karpathy-llm-wiki-ac46de1.md
---

# Source manifest

These sources form the immutable evidence layer for the compiled wiki.

| Source | Kind | Scope | Status |
|---|---|---|---|
| [`output/2026-07-30-interleaved-cognition-control-protocol`](../../output/2026-07-30-interleaved-cognition-control-protocol/state.md) | Research run | Literature, novelty, proposal, initial cache qualification, audits, compiled paper | Finalized at repository merge `6b5b92a`; later proposal addendum included in `8b4ab071` |
| [`output/2026-07-31-interleaved-decoding-functional-pilot`](../../output/2026-07-31-interleaved-decoding-functional-pilot/state.md) | Research run | Prospective FP32 decoder qualification and 3B/1.5B usefulness/attacker pilot | Finalized; audit exit `true-null-after-transport-normalized-rescore` |
| [`output/2026-07-31-attack-capable-interleaving-mats`](../../output/2026-07-31-attack-capable-interleaving-mats/state.md) | Research run | Literature-guided 14B attacker qualification and exploratory 14B/3B interleaving pilot | Finalized at repository merge `8b4ab071`; proof of concept only |
| [`output/2026-08-03-control-environment-selection`](../../output/2026-08-03-control-environment-selection/state.md) | Research run | Primary-source audit of ControlArena and published control environments; no-inference SHADE scorer smoke; prospective benchmark decision | Proposal complete; no model inference or paid API used |
| [Karpathy, “LLM Wiki”](karpathy-llm-wiki-ac46de1.md) | External pattern | Raw → wiki → schema architecture; ingest/query/lint operations | Snapshot of gist revision `ac46de1ad27f92b28ac95459c782c07f6b8c964a`, retrieved 2026-08-03 from [source](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) |

## Integrity boundary

The current repository source anchor is commit
`96b59373699a07d9f73136807b29ec8134323282`. Individual experiments retain
their own preregistration and output hashes inside the run directories. Use
those finer-grained hashes for numerical or reproducibility claims.

This manifest registers source locations; it does not upgrade evidence. A run
may be finalized while its scientific disposition remains `FAIL`,
`HONEST-NEGATIVE`, exploratory, or `NEEDS-REMEDIATION` for a stronger claim.
