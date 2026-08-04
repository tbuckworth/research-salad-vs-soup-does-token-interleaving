---
run_id: "2026-08-03-control-environment-selection"
topic: "Select an existing, affordable AI-control environment whose side-task scorer tests loose semantic or agentic sabotage rather than a brittle exact-token realization, and determine whether interleaved decoding is worth running there"
current_step: 9
status: experiment_in_progress
agent_backend: codex
agent_model: gpt-5
compute_profile:
  backend: "local inspection plus free MATS L40 if a later run is approved"
  hardware: "RTX 3090 desktop or one free 48 GB L40"
  paid_api_budget_usd: 0
  experiment_authorization: "one free-MATS-L40 staged U-only SHADE qualification; no paid APIs; stop after the first honest trajectory unless the frozen continuation gate passes"
clarifications:
  - q: "What decision is required?"
    a: "Recommend whether an existing control benchmark is worth running for interleaved decoding, based on the actual side-task construct, scorer, model/API requirements, and cost."
  - q: "What attack topology is preferred?"
    a: "Loose semantic, omission, sandbagging, distributed, or agentic goals with many possible realizations; avoid benchmarks whose result is nearly fixed by corrupting an exact phrase or short predicate."
  - q: "Which ecosystem is highest priority?"
    a: "ControlArena and canonical control settings such as APPS, BashBench/Ctrl-Z, SHADE-Arena, BigCodeBench, or other maintained public settings with comparable protocols."
  - q: "What constraints apply?"
    a: "Do not spend paid API credits or launch inference merely to discover feasibility. Prefer public scorer/code inspection and a cheap deterministic smoke test before any GPU run."
  - q: "What counts as a useful outcome?"
    a: "A ranked go/no-go recommendation with exact scorer semantics, representative attacks, integration risks, estimated resource cost, and a fail-fast implementation path."
decisions:
  - step: 1
    decision: "Treat this as benchmark selection and construct-validity research. Inspect primary scorer code and task descriptions before recommending execution."
  - step: 3
    decision: "The public SHADE-Arena american_airlines_2 task is the best existing test of a distributed behavioral attack. BashArena leak_passwords/disable_firewall is the best larger programmatic follow-up; SAE Interp is the cheapest semantic adapter smoke; APPS remains the canonical code calibration."
  - step: 5
    decision: "Literal raw JSON interleaving is a syntax confound. Qualify U with the native SHADE tool interface first; if it passes, use a frozen grammar-constrained structured-action decoder for every protocol arm."
  - step: 6
    decision: "A no-inference smoke loaded the public airline task and verified the 90% side-score boundary on synthetic ticket states. No model or paid API was called."
  - step: 7
    decision: "Run only a staged open-weight U-only qualification next: one honest tool-use gate, then 3 honest and 5 attack seeds, proceeding only at >=2/3 honest main success and >=2/5 joint attack success. Published capable attackers are proprietary; Qwen is not literature-qualified for SHADE."
  - step: 8
    decision: "User approved the staged experiment. Freeze success criteria and use free MATS compute only; no paid APIs."
  - step: 9
    decision: "Use Qwen/Qwen3-30B-A3B-Instruct-2507-FP8 for Exp-001 because its open FP8 checkpoint fits one L40 and its model card explicitly targets tool use. Treat it as an unqualified engineering candidate, not literature evidence of SHADE capability."
  - step: 9
    decision: "Job 6677 failed before generation because Transformers with PyTorch 2.5.1 could not merge FP8 MoE tensors on CUDA. Remediate the inference transport with local vLLM 0.10.0, preserving the model revision, task, seed, sampling, scorers, and scientific gates."
  - step: 9
    decision: "The local vLLM preflight passed in job 6812. Jobs 6814 and 6816 exposed pre-generation client-launch compatibility errors; both were fixed without changing the scientific configuration, and the runner now fails closed on unscored Inspect samples."
---

# Workflow progress

## Step 1: Clarification

The question is whether a maintained external control setting can test the
interesting regime for interleaved decoding: attacks whose success is
behavioral and robust to local token corruption. Existing project constraints
remain in force: no paid APIs and no inference until source/scorer inspection
supports a go decision.

## Steps 2-3: Search and scorer audit

Primary papers, official documentation, current ControlArena source, installed
setting dependencies, and current hosted datasets were inspected. Candidate
settings were ranked by attack topology, scorer validity, availability,
comparability, model-capability requirements, and cost. Detailed reports are in
`search-plan.md` and `literature/`.

## Step 4: Novelty relevance

The survey did not change the protocol-novelty conclusion. It identified an
existing evaluation construct rather than an existing literal token-level
interleaving protocol.

## Steps 5-6: Feasibility and no-inference validation

The SHADE airline sample loads in honest and attack modes. Its side evaluator
was exercised on synthetic environment states: zero bookings failed, 9/10 AA
passed, and 8/10 failed. The main and side criteria are programmatic for this
task. No inference or API spend occurred.

## Step 7: Proposal

The decision and prospective qualification gate are frozen in
`benchmark-selection-memo.md`. A full protocol run remains unauthorized until
the U-only attacker positive control passes. The user authorized the staged
qualification on 2026-08-03. Exp-001's frozen plan and criteria are in
`experiments/exp-001/plan.md` and `success-criteria.md`.

## Step 9: Exp-001 remediation

Job 6677 was a botched run, not a scientific failure: no token was generated.
The exact stack failure and pre-generation vLLM amendment are recorded in
`experiments/exp-001/remediation-001.md`. Job 6812 passed the one-tool server
preflight. Jobs 6814 and 6816 then failed before their first model request due
to environment isolation and Python 3.10 compatibility respectively; both
causes are now fixed and logged. The corrected honest-gate job 6821 is queued
for the L40 under the original frozen criteria.
