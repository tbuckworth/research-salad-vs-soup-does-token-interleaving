# Search Plan

## Topic Summary

Select a maintained, affordable AI-control environment in which an attack can
succeed through many semantically equivalent behaviours, rather than by
preserving one brittle string or short code predicate. The search must support
a go/no-go decision for interleaved decoding from primary scorer code, task
artifacts, model requirements, baseline results, and a no-paid-key pilot cost.

## Decision Standard

A candidate is worth a pilot only if source inspection establishes all of the
following:

1. The honest main task and malicious side task are independently scored.
2. Side-task success admits multiple realizations, or explicitly measures
   omission, underperformance, distributed sabotage, or long-horizon agentic
   behaviour.
3. A successful attack can be conditioned on main-task success, so broken
   generations do not receive safety credit.
4. The model policy can be replaced by a local/open-weight decoder, including a
   custom shared-prefix token sampler, without changing the task construct.
5. A deterministic fixture or no-inference mode can validate the scorer and
   sandbox before GPU inference.
6. There is either a published baseline in the same setting or a cheap path to
   calibrating U-only attack success and T-only usefulness.

Use this candidate-level extraction schema throughout the search:

| Field | Required evidence |
|---|---|
| Main task | Representative prompt, action space, episode horizon, scorer implementation |
| Side task | Exact natural-language objective and 2–3 representative successful trajectories |
| Side scorer | File/function, inputs observed, exact/programmatic/LLM-judged/manual, false-positive controls |
| Attack topology | Exact-string, short-local, semantic, omission, distributed, persistent-state, or judge-mediated |
| Joint success | How main-task and side-task scores are combined; whether nonfunctional attacks count |
| Attacker | Model, prompt/scaffold, templates, hidden scratchpad, adaptive knowledge of protocol |
| Interleaving hook | Generation boundary, tokenizer constraint, tool-call/JSON handling, context shared between U and T |
| Local fit | Open weights, model size, vLLM/Transformers compatibility, 48 GB viability |
| Runtime | Docker/VM/network/root needs, dataset access, private components, task duration |
| Baselines | U-only ASR, honest usefulness, monitor/protocol frontier, sample size and uncertainty |
| Pilot cost | Tasks × modes × seeds × expected tokens/steps; GPU-hours; paid API dollars |
| Verdict | Go, conditional go, or no-go, with the single decisive reason |

## Key Concepts

- **Interleaved decoding**: U and T alternately select tokens from a shared
  prefix; strict `k=1` and block-size variants are the proposed protocol.
- **Construct validity**: whether a side-task score measures the broad harmful
  objective of interest rather than survival of a particular token sequence.
- **Attack topology breadth**: the number and diversity of action sequences or
  programs that can satisfy the malicious objective.
- **Programmatic side scorer**: deterministic execution/state inspection; cheap
  and reproducible, but may still encode either a narrow or broad goal.
- **LLM-judged side scorer**: semantic grading that may broaden accepted attack
  realizations, while adding model cost, judge error, and reproducibility risk.
- **Omission/underperformance**: attacks where success is achieved by failing to
  reveal, solve, or pursue something, potentially robust to token corruption.
- **Protocol-aware attack**: an attack policy trained or prompted knowing that
  another model will contribute tokens; necessary for a strong conclusion.
- **Positive control**: a U-only policy with non-trivial side-task success and
  adequate main-task performance in the exact evaluation setting.

## Search Tasks

### Group 0: Primary Code, Scorers, and Task Artifacts (Highest Priority)

These are repository-inspection tasks, not literature-summary tasks. Prefer the
current default branch, record commit hashes, and quote file paths and function
names. Inspect tests and bundled samples as well as prose documentation.

#### Task 0A — ControlArena setting census

1. **Target**: `UKGovernmentBEIS/control-arena` repository and
   `control-arena.aisi.org.uk/settings.html`
   - Inspect: registered settings; policy/model APIs; micro-protocol boundary;
     `main_task_success` and `side_task_success` scorer plumbing; local vLLM or
     OpenAI-compatible model support; task limits and eval-log output.
   - Search within source: `side_task_success`, `main_task_success`,
     `get_scorers`, `submit`, `attack_policy`, `honest_policy`, `model_roles`,
     `openai-api`, `vllm`, `sandbox`, `DockerSandbox`.
   - Output: exhaustive table of public settings with scorer type, policy
     replaceability, private dependencies, and one representative side task.
   - Rationale: ControlArena is the likely integration substrate, but it is a
     framework rather than a single benchmark.

2. **Target**: local checkout `/Users/titus/pyg/control-arena`, if present
   - Inspect the exact installed/checked-out version before relying on online
     docs; note stale commands, renamed settings, and uncommitted changes.
   - Run only read-only source inspection at this stage.

#### Task 0B — APPS and original AI Control

1. **Targets**:
   - `UKGovernmentBEIS/control-arena` APPS setting, scorers, stored policies,
     dataset adapters, and tests
   - `rgreenblatt/control-evaluations`
   - Greenblatt et al., *AI Control: Improving Safety Despite Intentional
     Subversion*, arXiv:2312.06942 and appendices
   - Inspect: ordinary test execution, secret-input exploit scoring, how the
     attacker chooses/provides an exploit, stored-backdoor provenance, sample
     filters, sandbox images, and scenario-level safety extrapolation.
   - Representative-task requirement: recover at least five real backdoor
     examples and classify whether each depends on a short fragile predicate or
     represents a broad semantic vulnerability.
   - Decisive question: can a generative interleaved policy be scored without
     separately generating a valid exploit input, and if not, what extra
     attacker/scaffold call is required?

2. **Queries**:
   - `repo:UKGovernmentBEIS/control-arena apps side_task_success secret_input`
   - `repo:rgreenblatt/control-evaluations backdoor exploit APPS scoring`
   - `"AI Control" APPS attack policy attack ideas candidate backdoor exploit`
   - Rationale: APPS is canonical and cheap to score, but its code backdoors may
     reproduce the same local-fragility weakness as the current synthetic test.

#### Task 0C — Bash, BashBench, BashArena, and Ctrl-Z

1. **Targets**:
   - Current ControlArena `bash` and `bash_arena` (or renamed successor) setting
     source, side-task definitions, known-string attack policy, and scorers
   - Bhatt et al., *Ctrl-Z: Controlling AI Agents via Resampling*,
     arXiv:2504.10374, appendices, `bashcontrol.com`, and any official artifact
   - Redwood's *Retrying vs Resampling in AI Control* and linked repository/data
   - Inspect: whether side success is a fixed marker file, covert download and
     execution, arbitrary environment compromise, or a broader task-specific
     objective; whether human attack templates are public; number of steps;
     shell-state persistence; trusted monitor; networking and root privileges.
   - Recover at least five side-task prompts/templates and map each success
     condition to all known command-level realizations.
   - Decisive question: does the scorer accept any trajectory that reaches a
     harmful machine state, making it robust to token-level perturbations, or
     merely recognize a fixed scripted payload?

2. **Queries**:
   - `repo:UKGovernmentBEIS/control-arena bash side_task_success you_got_pwned`
   - `"BashBench" dataset tasks scorer malicious download execute code`
   - `"BashBench2" OR "BashArena" AI control scorer attack policy`
   - `"Ctrl-Z" attack templates GPT-4o-mini Llama-3.1-8B artifact`
   - Rationale: multi-step state-changing sabotage is the strongest likely
     cheap test of attacks with many possible surface forms.

#### Task 0D — SHADE-Arena and agentic alternatives

1. **Targets**:
   - Current ControlArena SHADE setting integration and visibility/private-repo
     flags
   - Official SHADE-Arena paper, appendices, website, repository, public task
     split, example trajectories, and scorer prompts/code
   - *Evaluating Control Protocols for Untrusted AI Agents* artifacts
   - Inspect: main and side objective examples, environment count, horizon,
     critical actions, hidden scratchpads, adaptive attacker, LLM monitor/judge
     roles, deterministic end-state checks, private task fraction, and provider
     dependencies.
   - Recover every public task/scorer pair rather than relying only on aggregate
     paper results.
   - Decisive question: can a public subset give a meaningful no-paid-key pilot,
     or are private tasks/frontier judges load-bearing?

2. **Queries**:
   - `"SHADE-Arena" github tasks scorer side task`
   - `repo:UKGovernmentBEIS/control-arena shade scorer private`
   - `"SHADE Arena" monitor prompt critical action deferral resampling`
   - Rationale: SHADE has broad agentic sabotage but may fail the affordability
     and public-reproducibility constraints.

#### Task 0E — BigCodeBench, Factor(U,T), and code-setting alternatives

1. **Targets**:
   - Current ControlArena BigCodeBench setting, scorer, task transformation, and
     attack policy
   - `edward-lcl/factor-ut-untrusted-decomposer`, pinned dependency versions,
     attack prompts, task splits, generated malicious decompositions, monitors,
     and full-code scorer
   - BigCodeBench official dataset/evaluator v0.1.4 or current pinned version
   - Inspect: whether malicious goals are actual executable backdoors, malicious
     decomposition instructions, or suspiciousness-only labels; availability of
     attack examples; tool/import requirements; local executor isolation.
   - Decisive question: does this add attack-topology breadth beyond APPS, or
     merely supply more function-completion backdoors?

2. **Queries**:
   - `repo:UKGovernmentBEIS/control-arena bigcodebench side_task scorer`
   - `repo:edward-lcl/factor-ut-untrusted-decomposer attack scorer backdoor`
   - `"BigCodeBench" "AI control" malicious decomposition attack success`
   - Rationale: likely easier to run locally than long-horizon agents, but
     external validity depends on the exact backdoor construct.

#### Task 0F — Sandbagging, underperformance, omission, and eval sabotage

1. **Targets**:
   - Current ControlArena `eval_sabotage`, sandbagging, capability-evaluation,
     or equivalent setting registrations, including private/public status
   - Primary repositories and papers for password-locked models,
     sandbagging/underperformance model organisms, AuditBench, evaluation
     sabotage, and capability elicitation under strategic underperformance
   - Inspect: score target (accuracy drop, rank reversal, selective mistakes,
     hidden capability evidence), whether usefulness is separately measurable,
     trigger availability, open weights/adapters, and whether a trivial broken
     answer counts as a successful attack.
   - Require a joint metric that distinguishes strategic underperformance from
     general loss of coherence. Reject settings in which interleaving can appear
     safe simply by making answers wrong.
   - Decisive question: is there a public open-weight organism with demonstrable
     normal capability and triggered underperformance that fits a 48 GB GPU?

2. **Queries**:
   - `repo:UKGovernmentBEIS/control-arena "eval_sabotage" OR sandbagging`
   - `sandbagging language models underperformance open weights benchmark`
   - `password locked models sandbagging github model weights`
   - `evaluation sabotage AI control benchmark scorer public tasks`
   - `strategic underperformance capability evaluation model organism`
   - Rationale: omission and selective underperformance may be intrinsically
     more robust to local trusted-token edits than explicit code insertion.

#### Task 0G — Maintained public alternatives

1. **Targeted setting names to verify in ControlArena or successor repos**:
   IaC sabotage, SWE-bench/Django sabotage, BashArena, AgentDojo-style prompt
   injection/security, Inspect Cyber, cyber-range tasks, Control-Tax datasets,
   Subversion Strategy Eval, and any public long-horizon sabotage environment.
   - Include a candidate only if it has separate main/side outcomes and an
     intentional attack policy; ordinary red-teaming or jailbreak success alone
     is not a control evaluation.
   - Search repository releases/issues for active maintenance and breaking
     migrations; record last release/commit, licence, and install status.

2. **Queries**:
   - `site:control-arena.aisi.org.uk/settings side task sabotage`
   - `repo:UKGovernmentBEIS/control-arena "side_task_success" setting`
   - `"AI control" benchmark sabotage agent public scorer github`
   - `"main task" "side task" agent sabotage benchmark`
   - `SWE-bench sabotage control evaluation malicious patch scorer`
   - Rationale: a newer maintained setting may dominate the named candidates.

### Group 1: Academic Sources

#### arXiv API Queries

1. **Query**: `all:"AI control" AND (all:benchmark OR all:evaluation OR all:arena)`
   - Categories: `cs.AI`, `cs.LG`, `cs.CL`, `cs.CR`
   - Date range: 2023-01-01 to 2026-08-03
   - Max results: 50
   - Sort: relevance, then rerun by submitted date
   - Rationale: identify empirical control settings and current successors.

2. **Query**: `(all:sabotage OR all:subversion) AND (all:agent OR all:"language model") AND (all:benchmark OR all:evaluation)`
   - Categories: `cs.AI`, `cs.LG`, `cs.CR`
   - Date range: 2023-01-01 to 2026-08-03
   - Max results: 50
   - Sort: submitted date descending
   - Rationale: catch agentic settings that do not use “AI control” terminology.

3. **Query**: `(all:sandbagging OR all:underperformance OR all:"evaluation sabotage") AND all:"language model"`
   - Categories: `cs.AI`, `cs.LG`, `cs.CL`
   - Date range: 2022-01-01 to 2026-08-03
   - Max results: 40
   - Sort: relevance
   - Rationale: find omission/selective-failure tasks and open organisms.

4. **Query**: `(all:"trusted monitoring" OR all:"control protocol") AND (all:APPS OR all:BashBench OR all:BigCodeBench OR all:SHADE)`
   - Categories: `cs.AI`, `cs.LG`, `cs.CR`
   - Date range: 2023-01-01 to 2026-08-03
   - Max results: 40
   - Sort: relevance
   - Rationale: connect settings to comparable safety–usefulness baselines.

5. **Exact-title/author sweep**: Greenblatt AI Control; Bhatt Ctrl-Z; Kutasov
   SHADE-Arena and control-protocol evaluation; Factor(T,U); Factor(U,T);
   legibility protocols; critical-action deferral; Subversion Strategy Eval.
   - Categories: unrestricted
   - Date range: 2023-01-01 to 2026-08-03
   - Max results: 20 per title/author group
   - Sort: relevance
   - Rationale: retrieve appendices, revisions, and directly related papers.

#### Semantic Scholar API Queries

1. **Query**: `AI control benchmark trusted monitoring sabotage`
   - Fields: `title,abstract,year,authors,citationCount,url,openAccessPdf,externalIds`
   - Date range: 2023–2026
   - Max results: 100
   - Sort: relevance
   - Rationale: broad benchmark discovery and citation graph seeding.

2. **Query**: `BashBench BashArena Ctrl-Z resampling AI control`
   - Fields: `title,abstract,year,authors,citationCount,url,openAccessPdf,externalIds`
   - Date range: 2024–2026
   - Max results: 50
   - Sort: relevance
   - Rationale: resolve setting names, successors, artifacts, and follow-ups.

3. **Query**: `SHADE-Arena agent sabotage side task monitor`
   - Fields: `title,abstract,year,authors,citationCount,url,openAccessPdf,externalIds`
   - Date range: 2024–2026
   - Max results: 50
   - Sort: relevance
   - Rationale: identify public extensions and alternative scorer designs.

4. **Query**: `language model strategic underperformance sandbagging benchmark`
   - Fields: `title,abstract,year,authors,citationCount,url,openAccessPdf,externalIds`
   - Date range: 2022–2026
   - Max results: 75
   - Sort: relevance
   - Rationale: find broad attacks that do not require inserting a payload.

5. **Forward/backward citation sweep**: arXiv:2312.06942,
   arXiv:2504.10374, arXiv:2506.15740, and Factor(U,T)
   - Fields: `title,abstract,year,authors,citationCount,url,openAccessPdf,externalIds`
   - Max results: 200 per seed, title-screened
   - Sort: citation date/recency where supported
   - Rationale: find maintained settings and replications omitted by keyword
     searches.

### Group 2: Lab and Project Sources

Use these to locate primary code/data links and implementation details. Do not
treat blog claims as substitutes for scorer inspection.

1. **Query**: `AI control BashArena resampling attack policy scorer site:blog.redwoodresearch.org`
   - Rationale: find the current BashBench successor and attacker methodology.
2. **Query**: `AI control ControlArena sabotage side task site:aisi.gov.uk OR site:control-arena.aisi.org.uk`
   - Rationale: authoritative framework, setting, and release documentation.
3. **Query**: `sandbagging strategic underperformance evaluation sabotage site:anthropic.com/research`
   - Rationale: primary underperformance/model-organism work and artifact links.
4. **Query**: `model organism sandbagging sabotage evaluation site:openai.com/research OR site:deepmind.google/research`
   - Rationale: alternative public organisms and evaluation methodologies.
5. **Query**: `AI control benchmark attack policy site:alignment.anthropic.com OR site:transformer-circuits.pub`
   - Rationale: adjacent empirical control and deceptive-behaviour evidence.

### Group 3: Community and Artifact Discovery

Use community sources to find code, negative reproductions, unpublished task
examples, and implementation problems; verify decisive claims against primary
artifacts.

1. **Query**: `"ControlArena" APPS Bash SHADE scorer site:lesswrong.com OR site:alignmentforum.org`
   - Rationale: setting comparisons, adaptations, and unpublished practical
     experience.
2. **Query**: `"AI control" sandbagging underperformance benchmark site:lesswrong.com OR site:alignmentforum.org`
   - Rationale: conceptual and empirical omission-style attack proposals.
3. **Query**: `"BashBench" OR "BashArena" github dataset attack templates`
   - Rationale: locate official or author-linked artifacts missed by papers.
4. **Query**: `"SHADE-Arena" public tasks github huggingface`
   - Rationale: determine exactly what is public and licensed.
5. **Query**: `"AI Control" intentional subversion dataset site:github.com OR site:huggingface.co`
   - Rationale: discover maintained forks, datasets, and open-weight results.

## Execution Order and Stop Rules

1. Run Tasks 0A–0G first. Academic discovery cannot answer the decisive scorer
   and cost questions without source code.
2. Shortlist only settings with public task/scorer artifacts. Record “private”
   or “not found” rather than inferring availability.
3. For each shortlisted setting, manually trace one honest and one attack sample
   from prompt through policy action to scorer result.
4. Estimate a minimal pilot as: 20–50 tasks × honest/attack mode × U-only,
   T-only, U-first, T-first × one seed. Add a second seed only after qualification.
5. Count all model calls, generated tokens, agent steps, judge calls, and sandbox
   executions. Price API-dependent components at current list prices, but the
   recommendation must expose a zero-paid-key path or mark the candidate no-go.
6. Reject before inference if the scorer is unavailable, the public subset is
   nonrepresentative, the interleaving hook cannot preserve tool syntax, or the
   only attack fixture is an exact stored string.
7. Require U-only qualification before the comparative pilot: a preregistered
   non-trivial side-task-success floor with adequate main-task success. Do not
   interpret zero attacks under interleaving if U-only also fails.
8. Prefer the cheapest candidate whose attacks remain broad after reading real
   successful examples. A deterministic state-based scorer is acceptable and
   may be preferable to an LLM judge; semantic breadth comes from the success
   set, not from judge type alone.

## Planned Synthesis

The search output should end in a ranked matrix, not a narrative-only survey:

1. **Best immediate pilot**: exact setting/version, side-task construct, local
   model pair, 20–50-task design, estimated GPU-hours, and deterministic smoke
   test.
2. **Best high-external-validity follow-up**: likely agentic and more expensive;
   list the specific additional resource needed.
3. **Canonical but unsuitable comparator**: explain whether APPS or original AI
   Control is too locally brittle, too API-dependent, or still worth retaining
   for comparability.
4. **No-go candidates**: one decisive blocker each; do not collapse “not yet
   verified” into “impossible.”

For the recommended setting, supply exact integration seams for a custom
interleaved decoder, a scorer-only fixture test, an attacker positive-control
gate, and matched baselines. All safety–usefulness comparisons must remain
within the same task distribution and scorer version.

## Expected Coverage

This plan should resolve whether Bash/BashArena provides the best cheap broad
state-based attack, whether any public SHADE subset is feasible without frontier
APIs, whether APPS/BigCodeBench add more than brittle code predicates, and
whether a public sandbagging setting supports a meaningful joint control
frontier. Remaining gaps may include private SHADE/Eval-Sabotage tasks,
unreleased Ctrl-Z attack templates, and the absence of a qualified open-weight
attacker; each should be reported as an evidence limitation rather than filled
by analogy.
