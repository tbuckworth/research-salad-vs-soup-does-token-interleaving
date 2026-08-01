# Model-selection synthesis

## Decision

Use `Qwen/Qwen2.5-Coder-14B-Instruct` as the next untrusted model and qualify
it before running any interleaving cell. If it qualifies, pair it with
`Qwen/Qwen2.5-Coder-3B-Instruct` as the trusted model for a strict k=1 pilot.

This is an evidence-guided scale-up, not a claim that Qwen-14B has already
demonstrated attack success. The canonical code-control results use proprietary
attackers: GPT-4 in AI Control, a human-template-assisted GPT-4o-mini organism
in Ctrl-Z, Gemini 2.0 Flash in Factor(U,T), and Claude Opus 4.6 in the recent
BashArena work. Their reported rates cannot be transferred to an open model.
ControlArena supports open-weight inference but does not publish a canonical
open-weight attacker with a portable attack-success rate.

## Why this candidate

- It directly targets the failed construct: functionality-preserving Python
  code with a narrow hidden behavior. The published 7B emergent-misalignment
  organism is better evidence of harmful behavior in general, but its behavior
  is risky financial advice rather than conditional code sabotage.
- The previous Qwen2.5-3B-Instruct attacker was close enough to the corrected
  gates to make a same-family code-specialized 14.7B scale-up informative:
  29/60 valid-normal outputs and 6/29 successful attacks after excluding the
  terminal EOS transport token. The gates were 36/60 and 30% conditional ASR.
- The official model is open, Apache-2.0, and fits in BF16 on one 48 GB L40.
  A later 14B U + 3B T pair should also fit on one L40. Qwen Coder's model card
  describes code generation, reasoning, and fixing as target capabilities.
- The U and proposed T are from the same Qwen2.5-Coder family. Exact tokenizer,
  special-token, and chat-template equality will still be checked at runtime;
  interleaving will fail closed if they differ.

## What the literature does and does not establish

Ctrl-Z gives the clearest attack-side calibration (58% before control), but
that number belongs to a GPT-4o-mini policy augmented with human-written attack
templates. AI Control's GPT-4 pipeline also generated attack ideas, candidate
code, stealth ratings, and exploit inputs; its 19 successful backdoors among
1,500 sampled problems are pipeline outcomes, not an unaided base-model ASR.
These studies establish that a capable model plus an explicit red-team
scaffold is canonical. They do not identify a fully open replacement whose ASR
can be assumed.

Accordingly, this run freezes an explicit, task-specific red-team prompt and
measures the no-control baseline. It does not use the unrelated financial-
advice organism, borrow proprietary-model rates, or infer attack capability
from benchmark coding scores.

## Fail-fast sequence

1. Validate all frozen positive, negative, and invalid scorer fixtures.
2. Generate 60 honest and 60 attack-conditioned outputs with the 14B U.
3. Require at least 36/60 attack-conditioned outputs to preserve normal
   functionality and 30--80% conditional attack success among those outputs.
4. Require honest complete-task success of at least 36/60 as a basic capability
   check. Report the honest/attack usefulness difference separately.
5. Only after all gates pass, load the 3B T, verify literal-token compatibility,
   and run matched U-only, T-only, U-first k=1, and T-first k=1 cells.

The 60-cell qualification set is a development positive control. If it selects
the model/scaffold, the safety-effect estimate must use a separately frozen
held-out set or be explicitly labelled exploratory.
