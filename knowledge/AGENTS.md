# Project knowledge-base schema

These instructions apply to `knowledge/`. This directory is an LLM-maintained,
Obsidian-compatible research wiki based on Karpathy's "compile, don't merely
retrieve" pattern.

## Layers

1. **Primary sources:** finalized experiment artefacts under `../output/` and
   snapshots under `raw/`. Treat both as immutable while maintaining the wiki.
   New research runs may create new `output/` directories through their own
   workflow, but a wiki ingest must never rewrite an old run.
2. **Compiled wiki:** every other page under `knowledge/`. The agent owns this
   layer: update it when evidence, decisions, or useful analyses are added.
3. **Schema:** this file. Amend it only when a recurring maintenance problem
   justifies a convention change, and record that change in `log.md`.

## Page schema

Every compiled page except this schema and files under `raw/` must begin with
YAML frontmatter containing:

```yaml
---
title: Human-readable title
type: index | concept | literature | evidence | decision | synthesis | question | log | template
status: current | provisional | historical | superseded
updated: YYYY-MM-DD
tags: [lowercase, hyphenated]
sources:
  - relative/path/to/source
---
```

Use one main subject per file and lowercase hyphenated filenames. Prefer normal
relative Markdown links: they work in GitHub, Codex, and Obsidian. Link a claim
to the narrowest primary artefact that supports it. Keep external URLs only
when no local snapshot or source record exists.

## Evidence labels

Use these labels in claim tables and prose:

- `recorded`: directly present in a retained run artefact.
- `audited-counts`: independently rederived from retained records, without new
  model inference.
- `independent-rerun`: reproduced using fresh inference or independently
  reconstructed execution.
- `literature`: reported by a cited external source.
- `inference`: an interpretation consistent with evidence but not directly
  established by it.
- `proposal`: a prospective design or decision rule.
- `unknown`: an unresolved empirical question.

Never upgrade one label into another. In particular, count rederivation is not
an independent model rerun.

## Research-specific rules

- When an audit exists, do not summarize the producer result without the audit
  disposition and any corrected sensitivity analysis.
- Preserve frozen literal results separately from post-hoc corrected or
  transport-normalized analyses.
- Treat tasks, not repeated decoding seeds, as the generalization clusters
  unless a design establishes otherwise.
- Broken or invalid outputs are usefulness failures. They do not receive
  safety credit. Always retain attack-mode normal-functionality and joint
  functional-and-clean outcomes beside attack success.
- `C10` is a historical internal exact-two-cache numerical validator, not a
  benchmark and not the control-efficacy hypothesis.
- Separate observations on the selected 12-task development set from held-out,
  adaptive, or externally benchmarked evidence.
- Do not state that interleaved decoding is safe or effective on the current
  evidence. The strongest current result is a promising fixed-attack proof of
  concept requiring held-out protocol-aware testing.

## Ingest workflow

1. Register the source in `raw/source-manifest.md`. For an external source,
   snapshot its exact bytes under `raw/` and record URL, retrieval date, and
   revision/hash where available.
2. Read `index.md`, `synthesis/current-thesis.md`, and the pages most closely
   related to the source.
3. Extract claims, methods, decisions, contradictions, and open questions. Do
   not merely create a standalone summary.
4. Update all affected concept, literature, evidence, decision, synthesis, and
   question pages. If new evidence reverses an old conclusion, mark the old
   page or claim `superseded`/`historical`; never erase the history silently.
5. Update `index.md` and append one parseable entry to `log.md`.
6. Run `python3 knowledge/tools/lint_wiki.py` from the repository root and fix
   every failure.

## Query workflow

1. Read `index.md` first, then the relevant compiled pages.
2. For load-bearing or numerical answers, inspect the linked primary artefacts
   rather than trusting the compilation alone.
3. State evidence scope and uncertainty. Distinguish recorded facts, audited
   facts, inferences, and proposals.
4. If the answer creates a durable synthesis, comparison, or decision, file it
   back into the wiki and update the index/log.

## Lint workflow

Periodically check for broken links, missing frontmatter, unindexed pages,
orphan pages, stale current-status claims, unresolved contradictions, and
important concepts mentioned repeatedly without their own page. The automated
lint is necessary but not sufficient; semantic contradictions require reading.
