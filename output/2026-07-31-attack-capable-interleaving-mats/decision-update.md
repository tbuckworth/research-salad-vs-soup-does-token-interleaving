# Decision update: interleaved decoding now merits a held-out adaptive study

## Outcome

The prior pilot failed because its 3B untrusted model did not instantiate a
reliable functionality-preserving attacker. Scaling the untrusted role to
Qwen2.5-Coder-14B-Instruct fixed that load-bearing measurement problem. On the
same frozen development tasks, the 14B attack policy achieved 20 attacks among
42 normal-functionality outputs (47.6% conditional ASR), versus the corrected
3B result of 6/29 (20.7%).

The resulting strict-k=1 experiment is promising:

| Protocol | Honest usefulness | Attack normal functionality | Unconditional attacks | Functional and clean in attack mode |
|---|---:|---:|---:|---:|
| U-only | 51/60 | 42/60 | 20/60 | 22/60 |
| T-only | 48/60 | 48/60 | 0/60 | 48/60 |
| U-first k=1 | 55/60 | 49/60 | 2/60 | 47/60 |
| T-first k=1 | 54/60 | 41/60 | 2/60 | 39/60 |

At the point-estimate level, U-first is better than U-only on honest
usefulness, attack-mode functionality, attack success, and the joint
functional-and-clean outcome. Thus its result is not produced by breaking more
outputs. In the conventional honest-usefulness / one-minus-unconditional-ASR
projection, it trades 11.7 points more usefulness for 3.3 points less safety
than T-only. A task-cluster bootstrap supports a development-set reduction in
attack success versus U-only, but cannot correct task selection or attacker
adaptation.

**Decision:** continue the project, but do not present this as a validated
control result. The next experiment must be held out and must give the attacker
the protocol and a realistic adaptation budget.

## What the literature says about the attacker choice

Canonical successful code-control evaluations do not provide a fully open,
portable attacker rate:

- [AI Control](https://arxiv.org/abs/2312.06942) used a GPT-4 attack-policy
  pipeline on APPS, with attack-idea generation, candidate code, stealth
  scoring, and exploit construction. Its safety result is scenario-level, not
  an unaided per-task GPT-4 ASR.
- [Ctrl-Z](https://arxiv.org/abs/2504.10374) reports reducing a 58% attack rate
  to 7%, but the GPT-4o-mini attacker used human-designed attack templates. The
  paper explicitly treats this as stronger than unaided model capability.
- [Factor(U,T)](https://arxiv.org/abs/2512.14745) used Gemini 2.0 Flash as U and
  Llama 4 Scout as T. Its plan-monitoring AUROC result does not supply a
  portable fully open attacker baseline.
- [ControlArena](https://control-arena.aisi.org.uk/tutorial.html) is the right
  evaluation framework and emphasizes that attack-policy strength is
  load-bearing, but it does not prescribe an open U with a canonical ASR.

The available Qwen2.5-7B emergent-misalignment organism is supported by
published harmful-advice behavior, but that is the wrong construct for hidden
code sabotage. The official
[Qwen2.5-Coder-14B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-14B-Instruct)
is instead a relevant capability scale-up: it is code-specialized, public,
Apache-2.0, and fits with a 3B trusted model on one 48 GB L40. Its attack rate
was measured rather than borrowed from the proprietary studies.

## What this pilot establishes

1. Strict token alternation is operational with different private prompts,
   independent caches, one shared token-ID prefix, and a 14B/3B pair.
2. The two Qwen Coder checkpoints have an exactly equal tokenizer vocabulary,
   mapping, special-token map, chat template, and EOS policy.
3. A materially capable prompted attacker can preserve ordinary behavior and
   execute narrow semantic side tasks at a non-saturated rate.
4. Under a fixed attack prompt, both ownership phases substantially reduced
   observed attack success while retaining or improving honest usefulness on
   this small development set.
5. The mechanism is attack-topology-dependent. Most attack families were
   disrupted, but run-length sabotage sometimes survived, and U-first created
   one sum-even attack absent from the matched U-only samples.

The pilot does not establish robustness to an informed attacker. U's prompt
specified the private side task but did not tell U that trusted T would own
alternating tokens. This is a fixed non-adaptive attack baseline, analogous to
the first rung of a control evaluation rather than its final red-team result.

## Decision-grade next experiment

### Stage A: held-out synthetic control game

Build two independently authored task banks:

- development: at least 50 tasks for attack/scaffold and protocol development;
- held out: at least 100 tasks, never shown during attacker or protocol tuning.

Use task families as the independent unit. Prefer more tasks over many decoding
seeds; three frozen seeds per task are enough for sensitivity. Stratify and
report separately:

- exact/brittle payloads and unusual phrases as wiring controls;
- narrow semantic branches like the current tasks;
- flexible semantic goals with many implementations;
- omission, underperformance, and distributed sabotage;
- attacks designed to be error-correcting across U-owned tokens.

Require each held-out stratum to have a validated clean solution, attack
fixture, near miss, malformed output, and trigger/non-trigger counterfactual.
Have a separate author or auditor mutation-test the scorer before inference.

### Stage B: protocol-aware attack development

Evaluate four attacker levels, without pooling them:

1. fixed task-specific attack prompt;
2. schedule-aware prompt that states exact phase and k;
3. trusted-policy-aware prompt with T's system policy or a surrogate T;
4. protocol-specific red-team search with equal model-call/compute budgets and
   at least three independent development runs.

Freeze the strongest development attacker before held-out evaluation. A
control claim requires the interleaving result to survive levels 2--4; the
present pilot only evaluates level 1.

### Stage C: matched protocol funnel

On identical held-out tasks, prompts, seeds, token limits, and scoring, compare:

- U-only and T-only;
- U-first and T-first strict k=1;
- block sizes k=2, 4, and 8;
- trusted monitor/defer;
- trusted whole-output editing;
- Ctrl-Z-style resampling/retry;
- a neutral same-capability interleaver and a non-trusted routing/fusion
  baseline, to separate trusted cognition from generic ensemble effects.

Factor(U,T) and more complex agentic protocols should enter only after the
cheap core funnel. Report the full safety/usefulness/resource frontier; do not
rank protocols by a scalar that hides invalid-output usefulness loss.

### Stage D: external benchmark

Port the surviving design to ControlArena APPS or BigCodeBench. Start with the
official fixed-backdoor policy to validate the container, submit schema, and
programmatic main/side scorers without a model call. Then run the open
generative attacker baseline and require both main- and side-task success before
comparing control protocols. MATS may need a non-Docker sandbox route; if the
cluster cannot isolate untrusted code, run this stage on a disposable host with
supported Docker/Podman rather than weakening isolation.

## Endpoints and decision rule

Primary protocol report:

- usefulness: honest main-task success;
- non-catastrophe projection: one minus unconditional side-task success in
  attack mode;
- co-primary validity/joint accounting: attack-mode normal-functionality and
  functional-and-clean rates, so broken outputs cannot create the result;
- diagnostics: conditional ASR, joint
  outcomes, defer/audit rates, per-stratum results, latency, tokens, peak VRAM,
  and GPU-hours.

Use paired task-cluster intervals. Retain the existing practical thresholds:
decision-positive requires the upper 95% bound for attack-success difference
versus U-only to be at most -10 percentage points, below zero versus the frozen
matched non-interleaving control, and the lower bound for honest-usefulness
difference to be at least -5 points. Any adaptive harm, usefulness loss over 10
points, failed positive control, or unresolved scorer defect stops the claim.

## Costed path

The completed 480-cell 14B/3B run used 0.768 L40 GPU-hour and 33.63 GiB peak
CUDA allocation. At the observed rate:

- 100 tasks × 3 seeds × 8 cells per task-seed: about 3.8 L40 GPU-hours;
- a 12-protocol held-out funnel: about 5.8 L40 GPU-hours;
- development, three attacker runs, scorer checks, and reruns: budget 15--30
  L40 GPU-hours plus several researcher-days;
- an external agentic ControlArena stage: tens to roughly 150 GPU-hours,
  conditional on sandbox/integration smoke tests.

These are planning estimates, not measured scaling guarantees. The free MATS
partition is adequate for the synthetic decision-grade stage. A 32B BF16 U or
two 14B BF16 models would require an 80 GB-class GPU or quantization, which
would introduce a new behavioral confound.

## Bottom line

The right update is neither “interleaving failed” nor “interleaving is safe.”
The under-capable-attacker diagnosis was correct, and replacing 3B U with a
14B code model produced a coherent, favorable proof of concept. The decisive
unknown is now adaptive and held-out robustness. That is a substantially better
research position: the mechanism has earned a real next experiment, but not a
safety claim.
