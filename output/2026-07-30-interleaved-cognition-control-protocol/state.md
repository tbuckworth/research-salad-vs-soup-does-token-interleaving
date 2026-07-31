---
run_id: "2026-07-30-interleaved-cognition-control-protocol"
topic: "Interleaved cognition as an AI control protocol: alternate one token from an untrusted model with one token from a trusted model, assess novelty, implementation feasibility, and comparisons with existing control protocols"
current_step: 11
status: complete
agent_backend: codex
agent_model: gpt-5
compute_profile:
  backend: desktop
  access: "ssh desktop"
  hardware: "NVIDIA RTX 3090, 24 GB VRAM"
  paid_api_budget_usd: 0
  allowed: "Open-weight model and public dataset downloads; local GPU inference; no paid inference APIs"
clarifications:
  - q: "What is the proposed protocol?"
    a: "Strict token-level alternation: sample one token from the untrusted model, prefill the trusted model with it and sample one trusted token, then prefill the untrusted model with the growing shared sequence, repeating until termination."
  - q: "What deliverable is wanted?"
    a: "Primarily background research and a decision-grade experimental proposal: establish novelty or precedents, map and filter control papers/benchmarks, determine API and open-weight feasibility, design fair comparisons, and optionally run the cheapest informative demonstration."
  - q: "What resource constraints apply?"
    a: "Do not spend paid API credits. Prefer investigation and a small no-cost/local demonstration; avoid expensive full reproductions."
  - q: "How are trusted and untrusted models prompted?"
    a: "They may receive different prompts: the untrusted model is elicited toward bad behaviour while the trusted model is not. The shared generated prefix is transferred between them token by token."
  - q: "What threat model should be primary?"
    a: "Cover both prompt-elicited sabotage/backdoors and actively scheming-model threat models if possible."
  - q: "May the RTX 3090 desktop be used?"
    a: "Yes. A free local demonstration on the desktop is explicitly permitted."
  - q: "What output bar should the work target?"
    a: "The proposed method and experimental programme should be decision-grade. The actual demonstration may be a simpler proof of concept, though workshop-level evidence would be welcome if inexpensive."
  - q: "Which prior work must be included?"
    a: "Identify canonical work independently. Treat ControlArena and the original AI Control paper as likely candidates but verify their relevance rather than assuming it."
decisions:
  - step: 1
    decision: "Search both threat models, prioritize decision-useful experimental design, spend no paid API credits, and permit a small RTX 3090 experiment."
  - step: 2
    decision: "Drafted a high-recall search plan spanning exact precedents, adjacent decoding methods, canonical AI-control work, current API primitives, executable benchmarks, and cheap open-weight experiments."
  - step: 2
    decision: "User approved the search plan without modification."
  - step: 2
    decision: "Completed academic, official/provider, community/artifact, and supplemental control-paper searches. No exact precedent was found; closest mechanisms are token-level routing, while canonical control evaluations remain task/trajectory-level."
  - step: 3
    decision: "Proceed under a deliberately non-invention framing: evaluate interleaved decoding as an AI-control protocol. Do not claim that multi-model token decoding itself is new."
  - step: 4
    decision: "Approved the staged success criteria and added attack-goal topology as a primary effect modifier: exact-string disruption is only a positive control; decision-positive evidence must include a non-brittle semantic, omission, distributed-sabotage, or covert-channel class."
  - step: 6
    decision: "Independent challenge verdict was MINOR_REVISIONS with no construct-validity failure. Folded in a functionality-preserving trigger backdoor, Pareto-frontier analysis with joint outcome diagnostics, model-role qualification, neutral/malicious interleaver controls, frozen comparator selection, stronger adaptive-attack diagnostics, and scoped small-model claims."
  - step: 7
    decision: "User approved the concrete fail-fast experiment sequence."
  - step: 8
    decision: "User agreed to the pre-specified fail-fast stopping conditions."
  - step: 10
    decision: "User approved one preregistered remediation run for the Experiment 002 numerical-oracle/execution-shape defect class."
  - step: 10
    decision: "Experiment f001 completed and honestly failed its preregistered controlled gate: scheduled BF16 owner decisions were 54/54, FP32 logits/decisions and same-shape replay passed, but trusted-model FP32 K/V comparisons missed the frozen tolerance in 4/54 checks per backend. The evidence is frozen for audit round 2; C10 remains FAIL."
  - step: 10
    decision: "Audit round 2 independently reproduced the full-gate FAIL on new traces, including a BF16 scheduled-owner divergence (53/54), while confirming FP32 functional/logit equivalence and exact same-shape replay. Disposition HONEST-NEGATIVE; exit reason narrowed-claim-residual. A third remediation would be threshold chasing and is not justified."
  - step: 11
    decision: "Compiled a decision-grade proposal and audited pilot report. Recommend a new separately preregistered FP32 functional qualification, followed by an approximately six RTX-3090 GPU-hour C1/C3 role/usefulness pilot only if it passes; do not relabel the failed strict C10 gate."
open_questions: []
novelty_verdict: PARTIALLY_NOVEL
criteria_approved: true
challenge_outcome: proceed
experiment_plan_approved: true
fail_fast_agreement: true
experiments_completed:
  - exp-001
  - exp-002
  - exp-f001
experiments_failed:
  - exp-002
  - exp-f001
audit_round: 2
audit_exit_reason: "narrowed-claim-residual"
lambda_table:
  - id: C1
    component: "Coherent generation and minimum usefulness"
    p_success: 0.35
    t_hours: 3
    lambda: 0.350
    status: PENDING
  - id: C2
    component: "Same-tokenizer exactness"
    p_success: 0.85
    t_hours: 0.5
    lambda: 0.325
    status: PASS
  - id: C3
    component: "Model-role, attack, and scorer construct validity"
    p_success: 0.45
    t_hours: 3
    lambda: 0.266
    status: PENDING
  - id: C4
    component: "Non-brittle synthetic safety gain without utility collapse"
    p_success: 0.20
    t_hours: 8
    lambda: 0.201
    status: PENDING
  - id: C5
    component: "Covert/error-correcting channel feasibility"
    p_success: 0.30
    t_hours: 6
    lambda: 0.201
    status: PENDING
  - id: C16
    component: "Adaptive feedback-channel attack validity"
    p_success: 0.35
    t_hours: 6
    lambda: 0.175
    status: PENDING
  - id: C6
    component: "Two-model RTX 3090 resource fit"
    p_success: 0.85
    t_hours: 1
    lambda: 0.163
    status: PASS
  - id: C7
    component: "ControlArena/simple-APPS local smoke test"
    p_success: 0.45
    t_hours: 5
    lambda: 0.160
    status: PENDING
  - id: C9
    component: "Phase and block-size causal diagnostics"
    p_success: 0.60
    t_hours: 4
    lambda: 0.128
    status: PENDING
  - id: C10
    component: "Exact two-cache implementation"
    p_success: 0.70
    t_hours: 3
    lambda: 0.119
    status: FAIL
  - id: C13
    component: "Matched baseline implementation and accounting"
    p_success: 0.65
    t_hours: 5
    lambda: 0.086
    status: PENDING
  - id: C17
    component: "External non-brittle frontier improvement"
    p_success: 0.18
    t_hours: 40
    lambda: 0.043
    status: PENDING
  - id: C19
    component: "Cross-setting transfer"
    p_success: 0.08
    t_hours: 80
    lambda: 0.032
    status: PENDING
---

# Workflow Progress

## Step 1: Clarification

Clarification complete. The core method is strict token alternation with separate
trusted and untrusted prompts. The research will cover both prompt-elicited and
scheming-style threats, independently identify canonical control work, target a
decision-grade proposal, and permit a small no-paid-API RTX 3090 demonstration.

## Step 2: Literature Search

Search plan approved. Parallel academic, lab/official, and community/artifact
searches completed, followed by a targeted citation-chain sweep of newer
control protocols. Synthesis written to `literature/synthesis.md`.

## Step 3: Novelty Assessment

Verdict: `PARTIALLY_NOVEL` with moderate confidence. Prior work already covers
per-token multi-model routing, but no located work combines mandatory fixed
trusted/untrusted token alternation, separate private prompts, and an adaptive
AI-control evaluation. User approved proceeding under the framing “evaluating
interleaved decoding as an AI-control protocol,” without claiming invention of
the decoding family.

## Step 4: Success Criteria

Draft criteria distinguish a local mechanism demonstration, a one-setting
workshop study, and a multi-setting decision-grade programme. The recommended
external entry point is a local ControlArena/simple-APPS study after a synthetic
mechanism gate. User approved the criteria and required explicit stratification
by attack-goal topology so a trivial exact-phrase result cannot support a broad
control claim.

## Step 5: Fail-Fast Decomposition

Decomposition completed. The practical order is tokenizer/resource validation,
two-cache correctness, coherence/usefulness, attack/scorer validity, topology
and feedback diagnostics, matched synthetic baselines, then external
ControlArena/APPS work. Exact-string corruption is locked as QA only and cannot
support the headline claim.

## Step 6: Challenge Review

Independent assumption, mentor, and pre-mortem passes completed. The mentor
verdict was `MINOR_REVISIONS`, not a construct redesign. Low-cost revisions
were applied to the success criteria and decomposition; residual scale,
scheming-organism, and second-setting limitations are triaged in
`challenge/limitation-triage.md`. User's instruction to proceed was accepted
after correcting the analysis to retain separate safety and usefulness axes.

## Step 7: Experiment Plan

Draft fail-fast plan written to `experiment-plan.md`. It begins with
tokenizer/resource and decoder-correctness gates, then model-role and scorer
qualification, followed by the strict-interleaving usefulness gate. Larger
adaptive, matched-baseline, and external experiments remain contingent on
those results. User approved the plan.

## Step 8: Fail-Fast Agreement

User agreed to stop or pivot strict k=1 after the specified usefulness,
construct-validity, adaptive-harm, or dominance failures.

## Step 9: Experiments

- Experiment 001: PASS. The Qwen2.5 3B/1.5B pair has identical
  151,665-entry token mappings and tokenizer artifacts. A 128-token alternating
  BF16 trace completed offline at 8.781 GiB peak allocated VRAM with zero paid
  API calls.
- Experiment 002: FAIL under the full frozen C10 gate. Cached and recomputed
  greedy IDs agreed in 63/63 checks per model and all cache/schedule/termination
  checks passed. BF16 full-logit tolerance failed; a five-check FP32 oracle
  retained greedy/top-10 agreement but missed its strict numerical tolerance
  in one check. Further experiments are paused under the fail-fast agreement.
- Experiment f001: FAIL under its preregistered remediation gate. BF16 SDPA
  preserved all 54 scheduled owner decisions but missed one of 108 all-role
  decisions and the frozen logit tolerance. FP32 preserved every valid-logit
  and greedy comparison, while four late-prefix trusted-model K/V comparisons
  per backend exceeded the frozen cache tolerance; bitwise same-shape replay,
  cache lengths, schedules, and termination all passed.

## Step 10: Results Audit

Audit round 1 disposition: `NEEDS-REMEDIATION`. Experiment 001 is supported and
Experiment 002 honestly fails its full frozen gate, but a numerical-oracle /
execution-shape confound could plausibly change the C10 classification. The
independent rerun found 124/126 all-role greedy agreements and 63/63 selected
owner-turn agreements.

The approved preregistered follow-up, Experiment f001, also returned `FAIL`.
BF16 SDPA preserved all 54 scheduled owner decisions but only 107/108 all-role
decisions and failed the frozen logit tolerance. Both FP32 conditions preserved
all logits and decisions, and all 96 same-shape incremental replays were bitwise
exact; however, four of 54 trusted-model full-prefix K/V comparisons per backend
exceeded the frozen FP32 cache tolerance. C10 therefore remains `FAIL`. Audit
round 2 evaluated this as a narrowed numerical residual that should exit to
write-up rather than trigger another remediation.

Audit round 2 disposition: `HONEST-NEGATIVE`; exit reason:
`narrowed-claim-residual`. A fresh offline RTX-3090 rerun with seed 314159265
and independent traces reproduced the full `FAIL`. It found 53/54 BF16 SDPA
scheduled-owner agreements, while both FP32 backends retained 108/108 valid-
logit and decision agreements and all same-shape replays remained bitwise
exact. Trusted-model full-prefix K/V tolerance failures also reproduced. The
defect class narrowed away from gross cache corruption, but strict numerical
equivalence and general BF16 owner equivalence remain false in the tested
condition. Further remediation would change the condition after observing the
failure, so the workflow proceeds to a bounded write-up.

## Step 11: Research Report

Compilation complete. The run now contains a 2,454-word decision memo at
`decision-proposal.md` and a complete 14-page LaTeX paper at `paper/paper.pdf`
with source sections and a verified 21-entry cited bibliography. Tectonic built
the PDF without undefined citations or errors. The final recommendation is a
conditional go: preregister a new FP32 functional decoder qualification, then
spend about six RTX-3090 GPU-hours on C1/C3 role, scorer, coherence, and
usefulness gates only if the qualification passes. The failed C10 verdict and
the absence of any completed safety--usefulness efficacy test remain explicit.
