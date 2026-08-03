---
title: Knowledge base guide
type: index
status: current
updated: 2026-08-03
tags: [knowledge-base, navigation]
sources:
  - raw/karpathy-llm-wiki-ac46de1.md
---

# Project knowledge base

This is the compiled research wiki for the interleaved-decoding control
project. It sits above the immutable experiment artefacts in `../output/` and
turns the literature, results, audits, decisions, and open questions into a
persistent, interlinked account.

Start at [the index](index.md). The shortest orientation is [current project
status](decisions/current-project-status.md), followed by [the current
thesis](synthesis/current-thesis.md) and [the next experiment](decisions/next-experiment.md).

For Obsidian, open `knowledge/` as a vault. The wiki uses standard Markdown
links and YAML frontmatter, so it also renders cleanly on GitHub. No embeddings
or external database are required at the current scale.

## Maintenance

- Instructions for agents: [AGENTS.md](AGENTS.md)
- Immutable source register: [raw/source-manifest.md](raw/source-manifest.md)
- Chronological maintenance record: [log.md](log.md)
- Health check: run `python3 knowledge/tools/lint_wiki.py` from the repository
  root.

The key separation is deliberate: `output/` and `raw/` preserve what happened;
the rest of `knowledge/` preserves the best current interpretation of it.
