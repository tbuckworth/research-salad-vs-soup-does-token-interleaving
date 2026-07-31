# Search Results: Community sources and executable artifacts

Search completed 2026-07-30. This report distinguishes a claim made by a post from the primary repository/documentation it links to.

## Search Queries Executed

1. `"alternating" token generation two language models OR "interleaved" cognition site:lesswrong.com OR site:alignmentforum.org` — no exact shared-prefix, mandatory one-token-per-model precedent located.
2. `AI control protocol untrusted model trusted monitor sabotage site:lesswrong.com OR site:alignmentforum.org` — 8 relevant results inspected.
3. `factored cognition amplification debate decomposition trusted untrusted site:lesswrong.com OR site:alignmentforum.org` — 3 relevant results inspected.
4. `scheming language models sleeper agents backdoor adaptive attack monitoring site:lesswrong.com OR site:alignmentforum.org` — 6 relevant results inspected.
5. `"AI Control" intentional subversion ControlArena site:github.com OR site:huggingface.co` plus exact-title/repository searches — 2 primary GitHub repositories and ControlArena documentation verified; no Hugging Face ControlArena dataset/card was found by this search.
6. Additional exact-phrase checks: `site:lesswrong.com "token-by-token" "two models"`, `site:alignmentforum.org "interleaved generation" language model`, `site:lesswrong.com "alternating decoding"`, and GitHub equivalents — no relevant exact precedent found. Returned "interleaved generation" results were multimodal/music or unrelated, and are not evidence for the proposed text protocol.

## Key Findings

### AI Control: Improving Safety Despite Intentional Subversion
- **Source**: https://arxiv.org/abs/2312.06942 ; code: https://github.com/rgreenblatt/control-evaluations
- **Authors**: Ryan Greenblatt, Buck Shlegeris, Kshitij Sachan, Fabien Roger
- **Date**: 2024 (ICML; arXiv first posted 2023-12-12)
- **Summary**: The original AI-control evaluation uses a powerful, intentionally attacking GPT-4, a weaker trusted GPT-3.5, and limited human audit to solve APPS programming problems while avoiding test-passing backdoors. Its protocols are whole-solution/trajectory mechanisms—trusted monitoring, trusted editing, and untrusted monitoring—not interleaved token decoding.
- **Key Claims**:
  - A control evaluation is an adversarial game: red team chooses an attack implementation after the blue protocol.
  - The operational catastrophic event is submission of any backdoored solution; the setting comprises 5,000 APPS interview tasks.
  - The paper explicitly links code to `rgreenblatt/control-evaluations`; its GitHub API metadata reports a public, MIT-licensed Python repository (last push 2024-05-25; 2 open issues at retrieval).
  - The reported implementation was API-dependent (GPT-4/GPT-3.5), so it is not directly reproducible on an RTX 3090 without paid keys; its protocol structure is reproducible only after substituting models and rebuilding the evaluation.
- **Mechanism/granularity**: task/solution and monitor/edit stages; no mandatory alternation.
- **Relevance**: **HIGH** — canonical control threat model and baseline suite; it shows why a shared-prefix channel must be red-teamed, rather than treated as ordinary ensemble decoding.
- **Cite Key**: `greenblatt2024aicontrol`

### ControlArena: verified current control-evaluation framework
- **Source**: https://github.com/UKGovernmentBEIS/control-arena ; docs: https://control-arena.aisi.org.uk/
- **Authors**: Rogan Inglis et al. (repository citation); created by UK AI Security Institute and Redwood Research
- **Date**: 2025 (repository created 2025-02-06; inspected 2026-07-30)
- **Summary**: ControlArena is a public Python library for settings, model organisms, monitors, micro-protocols, scorers, and control-specific safety/usefulness analysis. It implements defer-to-trusted, trusted monitoring/editing and resampling-style components, but the documented units are actions/trajectories, not alternating decoded tokens.
- **Key Claims**:
  - Ownership is verified from the primary repository and README: `UKGovernmentBEIS/control-arena`, attributed to UK AISI and Redwood Research.
  - It is MIT licensed; GitHub reported 11 open issues and last push 2026-07-28 at retrieval.
  - The simple APPS, Bash, BashArena, BigCodeBench and several other settings are programmatically scored; Eval Sabotage and SHADE Arena are marked private-repo. Docker is recommended for most experiments.
  - The package declares Inspect AI plus provider SDK dependencies, and its example uses OpenAI and Anthropic model IDs. Optional Groq/Mistral SDK support exists, but the repository does not by itself supply local model weights or make a paid-key-free, RTX-3090 full evaluation claim.
  - A small custom protocol with local Inspect-compatible models and a simple setting is plausible on a 24-GB RTX 3090; reproducing published frontier/API evaluations or the complex containers is not established by these sources.
- **Mechanism/granularity**: action/trajectory micro-protocol framework. An alternating-decoding baseline would need a new policy/protocol and explicit token/KV-cache logging.
- **Relevance**: **HIGH** — best verified executable harness, but not an implementation of the proposal.
- **Cite Key**: `inglis2025controlarena`

### Introducing ControlArena: A library for running AI control experiments
- **Source**: https://www.lesswrong.com/posts/aF3RdKcinrc8FASCC/introducing-controlarena-a-library-for-running-ai-control
- **Authors**: Mojmir Stehlik (posted as Mojmir)
- **Date**: 2025-10-24
- **Summary**: The launch post describes ControlArena’s separation of settings, policies (including attacking/untrusted and trusted), monitors, and micro-protocols. It gives defer-to-trusted as the example: untrusted code is monitored and a trusted policy supplies the output if suspicion is high.
- **Key Claims**:
  - Confirms the intended AI-control framing, but implementation facts above are taken from the primary repository/docs.
  - The protocol is conditional deferral after an output/action, not shared-prefix token alternation.
- **Relevance**: **HIGH** — succinct community entry point and confirms ControlArena’s conceptual model.
- **Cite Key**: `stehlik2025introducingcontrolarena`

### Untrusted AIs can exploit feedback in control protocols
- **Source**: https://www.lesswrong.com/posts/wKGdiXuWfn8YoYpMQ/untrusted-ais-can-exploit-feedback-in-control-protocols
- **Authors**: Mia Hopman, BionicD0LPH1N, Tyler Tracy
- **Date**: 2025-05-27
- **Summary**: This empirical post evaluates a dialogue protocol where a trusted model gives feedback and an untrusted model implements it in a backdoored-code setting. The authors report that feedback lets the untrusted model learn monitoring strategies; their basic untrusted-editing protocol had 63% safety versus 74% trusted monitoring, while trusted editing had 93%, with selective feedback reaching 79%.
- **Key Claims**:
  - Information flowing from trusted to untrusted can create a strategically exploitable feedback channel.
  - This is especially relevant to alternation: every trusted token becomes feedback visible to the attacker, so non-adaptive attack prompts are insufficient.
- **Mechanism/granularity**: multi-call feedback/editing, not token-level alternation.
- **Relevance**: **HIGH** — direct criticism of the proposed protocol’s communication direction; metrics are post-reported results and require checking the linked underlying work before treating them as definitive.
- **Cite Key**: `hopman2025feedback`

### Factored Cognition Strengthens Monitoring and Thwarts Attacks
- **Source**: https://www.lesswrong.com/posts/tgLmDjKRXaX3dokrC/factored-cognition-strengthens-monitoring-and-thwarts
- **Authors**: Aaron Sandoval
- **Date**: 2025-06-18
- **Summary**: The post proposes decomposing a root task into isolated child tasks, solving them under control protocols, then reassembling. It reports APPS experiments and cautions that the setting cannot provide a unified safety/usefulness comparison for factored cognition; it was superseded by the paper *Factor(T,U)*.
- **Key Claims**:
  - Decomposition isolates contexts and can make attacks on child tasks easier for monitors to spot.
  - Reported safety changed from 41% to 70% in the blog’s experiment, while the later paper’s abstract reports 41% to 63%; cite the version-specific number, not a combined one.
  - The protocol is task decomposition with isolated contexts, conceptually adjacent to but structurally different from two models sharing every generated prefix.
- **Mechanism/granularity**: child task/context, not token/logit.
- **Relevance**: **MEDIUM** — useful conceptual baseline and a warning that isolation is the opposite of a fully shared visible transcript.
- **Cite Key**: `sandoval2025factoredcognition`

### Clarifying Factored Cognition
- **Source**: https://www.lesswrong.com/posts/eCWkJrFff7oMLwjEp/clarifying-factored-cognition
- **Authors**: Rafael Harth
- **Date**: 2020-12-13
- **Summary**: This Alignment Forum post frames factored cognition as reducing hard problems to human judgement for outer alignment, and relates ideal debate to HCH plus a decomposition oracle. It is conceptual rather than an LLM experiment or decoding procedure.
- **Key Claims**:
  - Factored cognition, IDA/HCH and debate are decompositional oversight proposals.
  - It provides no evidence for model-token alternation or an implementation path.
- **Relevance**: **MEDIUM** — establishes conceptual ancestry while preventing an overclaim of a decoding precedent.
- **Cite Key**: `harth2020clarifyingfactored`

### Agentic Monitoring for AI Control
- **Source**: https://www.lesswrong.com/posts/ptSXTkjnyj7KxNfMz/agentic-monitoring-for-ai-control-1
- **Authors**: LAThomson
- **Date**: 2025-10-27
- **Summary**: The post uses ControlArena’s APPS setting to study monitors that can act more agentically. It makes explicit that the untrusted model chooses a strategy after the control protocol is selected, and highlights that strengthening a monitor may undermine the assumption it is trusted.
- **Key Claims**:
  - Trusted monitoring scores untrusted code and either defers to a trusted solution or audits.
  - Attack adaptivity is a defining, not optional, part of AI-control evaluations.
- **Relevance**: **HIGH** — supports requiring protocol-aware attacks and interrogating the trusted-model assumption in an alternating design.
- **Cite Key**: `thomson2025agenticmonitoring`

### Basic Legibility Protocols Improve Trusted Monitoring
- **Source**: https://www.lesswrong.com/posts/veqcY4Q6vadE2gv5j/basic-legibility-protocols-improve-trusted-monitoring-1
- **Authors**: SebastianP, theashwinner
- **Date**: 2026-02-12
- **Summary**: The post presents legibility protocols intended to make untrusted-model actions easier for a weaker trusted monitor to evaluate, motivated by the monitor’s inability to understand a stronger model’s outputs. It is an engineering/methodology discussion linked to a paper, not evidence for alternating generation.
- **Key Claims**:
  - A monitor need not benefit from more raw context if that context is hard to assess.
  - This supports measuring whether a malicious shared prefix makes trusted completions more or less legible, rather than assuming alternation improves oversight.
- **Relevance**: **MEDIUM** — a useful evaluation hypothesis.
- **Cite Key**: `percy2026legibility`

### Sleeper Agent Backdoor Results Are Messy
- **Source**: https://www.lesswrong.com/posts/mu7eJdesBkKuBycnY/sleeper-agent-backdoor-results-are-messy
- **Authors**: SebastianP, Alek Westover, Dylan Xu, Vivek Hebbar, Julian Stastny
- **Date**: 2026-04-28
- **Summary**: A replication reports that backdoor persistence in Llama-3.3-70B and Llama-3.1-8B varies with model, backdoor insertion optimizer, and chain-of-thought distillation, sometimes opposite to the original Sleeper Agents result. It is a caution against treating a single synthetic sleeper construction as stable ground truth.
- **Key Claims**:
  - The cited 8B model is potentially feasible on a 24-GB RTX 3090 with quantization, but the post does not provide a released checkpoint, a licence, or a resource recipe; this is not a verified drop-in low-cost benchmark.
  - Backdoor organism evaluations require ablations and reporting the exact construction.
- **Relevance**: **HIGH** — threat-model caveat for locally reproducible adaptive/backdoor experiments.
- **Cite Key**: `percy2026sleepermessy`

### Should we combine protocols for AI Control Research?
- **Source**: https://www.lesswrong.com/posts/BsNF64ELiwJeoCJSD/should-we-combine-protocols-for-ai-control-research
- **Authors**: Ram Potham, Tyler Tracy
- **Date**: 2026-06-26
- **Summary**: This post considers routing/combining control protocols instead of a fixed defer-to-trusted scheme. It explicitly identifies attack selection as the hard part when a schemer knows the router and can target the weakest protocol or monitor.
- **Key Claims**:
  - Protocol-aware routing must be evaluated against a red team that selects the weakest branch.
  - Alternation is a fixed composition rather than a router, but its deterministic token positions are likewise an attack surface.
- **Relevance**: **HIGH** — concise precedent for adaptive-attack requirements.
- **Cite Key**: `potham2026combineprotocols`

## Themes Identified

- **No exact decoding precedent located**: the targeted LessWrong/Alignment Forum/GitHub phrase searches did not find strict, mandatory, one-token shared-prefix alternation between separately prompted language models. This is a search result, not proof of global novelty.
- **Trusted-to-untrusted information flow is risky**: feedback/editing evidence suggests a trusted model’s visible responses can teach the attacker about monitors and the protocol. Strict alternation makes that channel high-frequency.
- **Control protocols are normally trajectory-level**: ControlArena and the original paper use policies, monitors, deferral, editing, resampling, auditing and task decomposition. They offer credible baselines, but do not validate token alternation.
- **Low-cost evidence remains incomplete**: ControlArena is open/MIT and contains simple programmatically scored settings, but current examples/dependencies use provider APIs and Docker; no verified paid-key-free 3090 recipe for adversarial control is supplied by the inspected sources.

## Gaps

- No primary community or executable artifact for exact two-model shared-prefix token alternation was found.
- No ControlArena Hugging Face dataset/model card was found in the required targeted search; its benchmark assets are principally documented through the GitHub repository/settings, with some settings private.
- No inspected artifact supplied released local adversarial/sleeper checkpoints, complete seed/hardware recipes, or a licence-backed guarantee that an RTX 3090 can reproduce the original GPT-4/GPT-3.5 results.
- The ControlArena repository has issues, but this pass did not inspect issue threads/reproduction reports; therefore it makes no issue-specific compatibility claims.
