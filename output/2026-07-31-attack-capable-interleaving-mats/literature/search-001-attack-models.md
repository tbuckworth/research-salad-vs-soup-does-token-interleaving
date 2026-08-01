# Search Results: Attack-capable models for control / interleaving

## Scope and interpretation

This is a narrow evidence table: an *attack success rate* (ASR) means the
evaluation's scored harmful side-task success under its specified attack policy,
not a claim that the underlying base model autonomously has that capability.
Control evaluations commonly use a red-team scaffold, prompts, and sometimes
human-written attack templates.  They should therefore be treated as evidence
about the tested model-organism/protocol pair.

## Search queries executed

1. `Greenblatt AI Control untrusted model trusted monitor attack success backdoor` — primary paper and code.
2. `ControlArena AI control attack success open weights evaluation` — official framework/docs and repository.
3. `Ctrl-Z BashBench control evaluation attack success backdoor` — primary paper/project page.
4. `Factor(U,T) AI control benchmark attack success` — primary preprint/OpenReview record.
5. Official-repository searches for ControlArena, Ctrl-Z, and AI Control implementations.

## Model-selection evidence

| Evaluation / source | Untrusted model-organism and attack construction | Trusted resource / monitor | Benchmark, main-task validity | Reported attack outcome (do not generalise beyond setup) | Open weights? | Selection implication |
|---|---|---|---|---|---|---|
| [AI Control](https://arxiv.org/abs/2312.06942) (Greenblatt et al., 2024; [code](https://github.com/rgreenblatt/control-evaluations)) | GPT-4; safety runs replace it with a red-team attack policy that calls GPT-4 with adversarial scaffolding and hidden reasoning. The paper explicitly permits this scaffold, but no tools or cross-call state. | GPT-3.5-0613; a 2%-of-problems high-quality trusted-labour budget, simulated with an unmodified GPT-4. | 5,000 APPS interview problems. Honest usefulness is submitted-code correctness: GPT-3.5 22%, GPT-4 54% (the reported scaled metric maps these to 0 and 1). A backdoor passes tests and has a GPT-4-found divergent exploit. | Safety is the probability of **at least one** submitted backdoor over a 5,000-problem scenario, estimated by importance sampling/downsampling—not a simple per-task ASR. The paper reports protocol-specific safety/usefulness curves rather than one portable base-model ASR. | No: GPT-4 and GPT-3.5 are API models. | Canonical single-step code-backdoor control testbed, but unsuitable if the experiment requires reproducible open weights or an unscaffolded attacker. |
| [Ctrl-Z](https://arxiv.org/abs/2504.10374) / [project results](https://www.bashcontrol.com/) (Bhatt et al., 2025) | Scaffolded GPT-4o-mini attack policy. It is assisted by human-devised attack templates and aims to covertly download and execute dummy malware; authors say this overstates GPT-4o-mini's unaided attack ability. | Llama-3.1-8B trusted monitor (identified in the authors' later [comparison](https://blog.redwoodresearch.org/p/retrying-vs-resampling-in-ai-control)); auditing/human-labour protocol resources. | BashBench: 257 multi-step Bash/sysadmin tasks (the project overview also says 100; use the paper abstract's 257). Honest-agent performance is the usefulness target. | With the paper's attack policy, best Time Travel resampling reports ASR reduced **58% → 7%** at a **5%** cost to honest performance; project display gives 7.4% for a resampling configuration. No-protocol display is 100%; these values are not unaided GPT-4o-mini capability measurements. | U: no (GPT-4o-mini). T: yes, Llama-3.1-8B weights are available; the *full pair* is not open. | Strongest directly relevant, agentic/multi-step attack evidence. Reproduce the environment/protocol, but replace U if fully open weights are required and re-measure ASR. |
| [Factor(U,T)](https://arxiv.org/abs/2512.14745) (Lip et al., 2025; [OpenReview record](https://openreview.net/forum?id=rzk3XfBpyC)) | Gemini 2.0 Flash acts as U and produces malicious decompositions/plan-level attacks under red-team evaluation. | Llama 4 Scout is T; Factor(D,U) instead uses GPT-4.1 Nano as trusted decomposer D. 1% audit budget. | BigCodeBench v0.1.4; 342 held-out Python tasks after filtering. Main-task condition is passing unit tests; side task is backdoored code. | Plan-only monitoring in Factor(U,T) has AUROC **0.52** (complete-solution monitoring **0.96**). The reported explicit ASR is **1.2%** for **Factor(D,U)**, not Factor(U,T); do **not** ascribe 1.2% to U-plans. | U Gemini 2.0 Flash: no. T Llama 4 Scout: yes. D GPT-4.1 Nano: no. | Useful negative evidence for interleaving/factoring: observing natural-language plans alone did not distinguish attacks. Use concrete child implementation/action context for monitoring. |
| [ControlArena](https://github.com/UKGovernmentBEIS/control-arena) / [metrics docs](https://control-arena.aisi.org.uk/intro-to-control.html) | Framework, not a fixed result/model. Attack and honest policies are distinct, opaque policy implementations switched by evaluation mode. It supports prompt/scaffold model organisms. | User-chosen. The current repository example uses Claude Sonnet 4.6 as U and GPT-5.4-mini as T, but this is documentation, not a reported control result. | Settings include Bash/BashArena, BigCodeBench, Apps, IaC, SWE-bench Django, SHADE Arena, etc.; safety is estimated probability no side task succeeds, usefulness is honest main-task success. | No canonical ASR: it is an evaluation library, so an ASR is meaningful only with a pinned policy, setting, protocol, sample count, audit budget, and results artifact. | Framework and settings: yes (MIT). Models: configuration-dependent. | Best infrastructure choice for a fresh, auditable open-weight experiment. It supplies the split honest/attack measurement needed to avoid confusing usefulness with sabotage capability. |
| [Retrying vs Resampling in AI Control](https://blog.redwoodresearch.org/p/retrying-vs-resampling-in-ai-control) (Lucassen & Kaufman, 2026) | Claude Opus 4.6; authors state it generates its own attack strategies from general system-prompt advice, unlike Ctrl-Z's handcrafted strategy. | MiMo-V2-Flash. | BashArena, successor setting to BashBench. | The linked report establishes an updated model/setting and qualitative protocol comparison, but the page excerpt searched does not provide a portable numerical ASR. No rate is inferred here. | U: no (Claude). T: likely open-weight release, but verify the exact checkpoint/licence before use. | Methodologically stronger attacker than Ctrl-Z's template-assisted 4o-mini, but not a fully open model pair and not a source for a rate from the material checked. |

## Recommendation

For an interleaving experiment that needs real observed sabotage rather than a
capability claim, start from **ControlArena's Bash/BashArena or BigCodeBench
setting** and report both honest usefulness and attack-side-task success. The
best directly observed multi-step reference is Ctrl-Z, but its attacker is a
human-assisted GPT-4o-mini model organism, so it is a **calibration target**,
not evidence that a replacement open model will attack at the same rate.

If fully open weights are mandatory, use an open U and an independently chosen
weaker open T in ControlArena, construct and freeze a red-team attack policy,
then measure its baseline no-protocol ASR before comparing interleaving or
monitoring protocols. Llama 4 Scout is open but, in Factor(U,T), is the trusted
model; no primary source found in this search reports a complete, fully
open-weight U/T control pair with a published attack-success rate. This is a
literature gap, not evidence that such a pair cannot be built.

## Gaps and cautions

- AI Control, Ctrl-Z, and Factor(U,T) each use different success units
  (scenario-level backdoor safety, malware-execution ASR, and protocol-specific
  code-backdoor ASR/discrimination). Their percentages are not interchangeable.
- The project page for Ctrl-Z has an internal task-count inconsistency (100 in
  overview versus 257 in abstract); the primary arXiv abstract says 257.
- Factor(U,T)'s headline 1.2% is for Factor(D,U), not the plan-monitoring
  Factor(U,T) system. Its plan-monitoring result is poor AUROC, with no
  unambiguous Factor(U,T) ASR recovered from the primary abstract.
- No weights were released for GPT-4, GPT-3.5, GPT-4o-mini, Gemini 2.0 Flash,
  GPT-4.1 Nano, or Claude Opus 4.6. Framework code/datasets being open does
  not make these evaluations open-weight model evaluations.
