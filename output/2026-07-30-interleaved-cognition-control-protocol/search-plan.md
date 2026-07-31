# Search Plan

## Topic Summary

Determine whether strict, token-by-token alternation between an adversarially elicited untrusted model and a separately prompted trusted model is novel, technically implementable, and a credible AI-control protocol. The search should distinguish exact shared-prefix alternation from related multi-model decoding methods, then identify control baselines, threat models, and low-cost experiments that could falsify or support the proposal.

## Key Concepts

- **Strict interleaved cognition / alternating decoding**: sample one *token* from the untrusted model, append it to a shared prefix, sample one token from the trusted model conditioned on that prefix, and repeat. This is the exact target; sentence-, turn-, or block-level delegation is only adjacent work.
- **Separate conditioning**: the two models retain different system/user prompts or private context while receiving the same generated-prefix transcript. Search for effects of prompt-state mismatch, role conditioning, and hidden/private scratchpads.
- **AI control protocol**: a method that extracts useful work from a potentially misaligned model while limiting catastrophic actions, typically using a weaker/trusted monitor, decomposition, auditing, or restricted channels.
- **Untrusted-model elicitation**: prompt-induced sabotage, sleeper/backdoor behaviour, reward hacking, deceptive alignment, and strategically scheming agents. Separate deliberate attack evaluation from ordinary unsafe completion benchmarks.
- **Collaborative and ensemble decoding**: decoding where multiple language models vote, rerank, revise, fuse distributions, or take turns. Classify whether methods operate at token, step, sequence, or agent-turn granularity.
- **Mixture/product-of-experts decoding**: logit- or probability-level combination (mixture, weighted averaging, product-of-experts, contrastive decoding, classifier-guided decoding). It may be a strong implementation/baseline but is not exact alternation.
- **Speculative decoding and assisted generation**: a draft model proposes tokens and a target verifies/accepts them. Search for any security/control interpretation and document why accepted draft runs differ from mandatory one-for-one alternation.
- **Factored cognition / amplification**: decomposing cognition among agents or calls, including iterated amplification, debate, recursive reward modeling, and task decomposition. These are conceptual precedents, not necessarily decoding precedents.
- **Trusted-model limitations**: tokenizer/vocabulary incompatibility; the trusted model being anchored by, or unable to repair, a malicious prefix; prompt/context-window leakage; divergent EOS/stop-token semantics; and adversarial token choices.
- **API-generation primitives**: single-token `max_tokens` calls, assistant-message/prefill continuation, stateful response continuation, token logprobs, logit bias, seeds, and streaming. Record provider/model/date and whether each primitive supports exact alternation, an approximation, or neither.
- **Open-weight implementation**: direct logits/sampling and KV-cache updates under shared or separate model contexts; candidate small models that fit an RTX 3090; tokenizer translation policies when tokenizers differ.
- **Evaluation dimensions**: safety/control, usefulness, trusted-model capability, untrusted-model elicitation, adaptive attacks, auditability, cost, reproducibility, and compute/latency.

## Search Tasks

### Group 1: Academic Sources

#### arXiv API Queries

1. **Query**: `all:"alternating decoding" OR all:"interleaved generation" OR all:"token-level collaboration" language model`
   - Categories: `cs.CL, cs.AI, cs.LG`
   - Date range: `2017-01-01` to `2026-07-30`
   - Max results: `100`; sort relevance, then inspect citation/keyword neighbours
   - Rationale: high-recall exact-phrase search for the proposed mechanism and terminology variants.

2. **Query**: `all:"multi-model decoding" OR all:"collaborative decoding" OR all:"ensemble decoding" OR all:"cooperative decoding"`
   - Categories: `cs.CL, cs.AI, cs.LG, stat.ML`
   - Date range: `2018-01-01` to `2026-07-30`
   - Max results: `100`; sort relevance
   - Rationale: maps nearest engineering precedents, including methods that alternate, vote, rerank, or communicate during generation.

3. **Query**: `all:"product of experts" decoding OR all:"mixture of experts" decoding OR all:"logit fusion" language model OR all:"contrastive decoding"`
   - Categories: `cs.CL, cs.LG, stat.ML`
   - Date range: `2018-01-01` to `2026-07-30`
   - Max results: `100`; sort relevance
   - Rationale: finds probability-level combinations that should be compared with, but not conflated with, alternating sampling.

4. **Query**: `all:"speculative decoding" OR all:"assisted generation" OR all:"draft model" verification`
   - Categories: `cs.CL, cs.LG, cs.DC`
   - Date range: `2022-01-01` to `2026-07-30`
   - Max results: `75`; sort relevance, then recency
   - Rationale: establishes systems and sampling precedents, and identifies whether draft/verify offers an exact or only approximate control implementation.

5. **Query**: `all:"AI control" language model OR all:"untrusted model" monitor OR all:"control protocol" alignment OR all:"trusted model" untrusted model`
   - Categories: `cs.AI, cs.CL, cs.CR, cs.LG`
   - Date range: `2019-01-01` to `2026-07-30`, with backward citation chasing to seminal work
   - Max results: `100`; sort relevance
   - Rationale: identifies canonical control formulations, monitor/decomposition protocols, and original empirical evaluations.

#### Semantic Scholar API Queries

1. **Query**: `"AI Control: Improving Safety Despite Intentional Subversion"`
   - Fields: `title,abstract,year,authors,citationCount,url,externalIds,openAccessPdf`
   - Max results: `20`; sort relevance, then retrieve references and citations
   - Rationale: resolve the original AI Control paper, its version history, follow-on work, and executable artifacts before treating it as canonical.

2. **Query**: `"ControlArena" AI control benchmark`
   - Fields: `title,abstract,year,authors,citationCount,url,externalIds,openAccessPdf`
   - Max results: `20`; sort relevance and recency
   - Rationale: verify what ControlArena measures, its repository, model/API requirements, threat model, and suitability for an interleaving baseline.

3. **Query**: `language model token level multi model alternating generation collaborative decoding`
   - Fields: `title,abstract,year,authors,citationCount,url,externalIds,openAccessPdf`
   - Max results: `100`; sort relevance
   - Rationale: semantic expansion beyond exact labels; tag each hit by token/logit/sequence/turn granularity.

4. **Query**: `LLM safety control untrusted model trusted monitor protocol sabotage`
   - Fields: `title,abstract,year,authors,citationCount,url,externalIds,openAccessPdf`
   - Max results: `100`; sort citation count, then relevance
   - Rationale: obtains high-impact control literature and directly comparable safety/usefulness trade-offs.

5. **Query**: `sleeper agents backdoor language model scheming deceptive alignment evaluation`
   - Fields: `title,abstract,year,authors,citationCount,url,externalIds,openAccessPdf`
   - Max results: `100`; sort relevance and recency
   - Rationale: builds threat-model and attack coverage for prompt-elicited and strategic adversaries.

### Group 2: Lab Blog Sources

1. **Query**: `AI control untrusted model monitor sabotage site:anthropic.com`
   - Rationale: locate primary descriptions, code links, and updates around the original AI Control work and related evaluations.

2. **Query**: `sleeper agents backdoors scheming alignment evaluations site:anthropic.com`
   - Rationale: find primary threat-model evidence and attack construction relevant to adversarial elicitation.

3. **Query**: `language model safety monitoring control protocol agents site:openai.com`
   - Rationale: retrieve official work on monitoring, preparedness, agentic evaluations, and any API generation-control documentation pointers.

4. **Query**: `multi model decoding speculative decoding logprobs prefill site:developers.openai.com OR site:platform.openai.com`
   - Rationale: capture current official API constraints for token-by-token continuation, logprobs, and approximation boundaries; do not rely on blog claims alone.

5. **Query**: `AI safety control monitoring evaluation deceptive alignment site:deepmind.google OR site:deepmind.com`
   - Rationale: identify DeepMind’s control/oversight, adversarial evaluation, debate, and amplification-adjacent work.

### Group 3: Community Sources

1. **Query**: `"alternating" token generation two language models OR "interleaved" cognition site:lesswrong.com OR site:alignmentforum.org`
   - Rationale: discover terminology and informal exact precedents likely absent from indexed papers.

2. **Query**: `AI control protocol untrusted model trusted monitor sabotage site:lesswrong.com OR site:alignmentforum.org`
   - Rationale: collect analyses, criticism, replications, and attacks on AI-control protocols.

3. **Query**: `factored cognition amplification debate decomposition trusted untrusted site:lesswrong.com OR site:alignmentforum.org`
   - Rationale: map conceptual ancestry and identify distinctions between shared-prefix alternation and higher-level decomposition.

4. **Query**: `scheming language models sleeper agents backdoor adaptive attack monitoring site:lesswrong.com OR site:alignmentforum.org`
   - Rationale: find adversarial arguments and test designs beyond standard benchmark prompts.

5. **Query**: `"AI Control" intentional subversion ControlArena site:github.com OR site:huggingface.co`
   - Rationale: locate executable repositories, benchmark cards, forks, issues, required credentials, and reproduction reports. Verify repository ownership against papers/lab sources.

## Targeted Citation and Artifact Searches

- Search the exact title, authors, abstracts, reference list, and forward citations of **AI Control: Improving Safety Despite Intentional Subversion**. Extract protocol names, threat models, task environments, statistical units, and source/code availability.
- Search **ControlArena** by exact spelling, author names, GitHub organization/repository name, Hugging Face dataset name, arXiv identifier, and package name. Do not assume it is an AI-control benchmark until primary evidence confirms it.
- For every candidate decoding precedent, search `[paper title] code`, `[paper title] github`, and cited-by/references. Record implementation status, licence, model dependencies, tokenizer assumptions, and whether a one-token intervention is possible.
- Target authors/terms discovered in the two canonical-artifact searches rather than prespecifying a potentially incomplete author list. Maintain a source-of-claim field separating paper, repo, docs, and commentary.

## API and Implementation Documentation Search Matrix

Search official documentation only for provider capability claims, dated at retrieval. For each provider/model, test/document the following separately: (a) can request `max_tokens=1`; (b) can continue an assistant response or prefill an arbitrary generated suffix; (c) retains an independent private/system prompt across calls; (d) exposes token IDs/text and logprobs; (e) permits logit bias; (f) supports deterministic controls; (g) has stop/EOS handling; (h) bills/limits repeated calls; (i) has terms or safety layers that invalidate an adversarial evaluation.

1. **Query**: `site:platform.openai.com/docs Responses API previous_response_id input assistant messages max_output_tokens logprobs logit_bias`
   - Rationale: determine whether OpenAI supports true shared-prefix alternating continuation, versus stateless textual replay or a separate approximation.
2. **Query**: `site:docs.anthropic.com messages API assistant prefill max_tokens one token stop_sequences logprobs`
   - Rationale: determine whether Claude supports prefill and whether it permits one-token sampling, token identities, and an independently conditioned transcript.
3. **Query**: `site:ai.google.dev OR site:cloud.google.com vertex AI generateContent systemInstruction candidate token logprobs maxOutputTokens`
   - Rationale: assess Gemini’s continuation/logprob constraints and any cache/state semantics.
4. **Query**: `site:docs.together.ai OR site:docs.fireworks.ai OR site:docs.groq.com chat completions logprobs logit_bias max_tokens`
   - Rationale: identify API providers exposing open-weight models and lower-cost token controls, while recording whether chat templates make exact prefill ill-defined.
5. **Query**: `Hugging Face Transformers generate inputs_embeds past_key_values logits processor token-by-token sampling documentation`
   - Rationale: establish a free open-weight reference implementation using direct model calls and independent KV caches.
6. **Query**: `vLLM offline inference prefix caching logits processors guided decoding token ids documentation`
   - Rationale: assess a scalable local/server implementation and identify where caching does or does not preserve separate prompt state.

## Protocol-Comparison Extraction Template

Apply this table to every retained protocol, benchmark, and decoding method. Use `not reported` rather than inferring missing facts.

| Dimension | Record | Decision use |
|---|---|---|
| Mechanism/granularity | token, logit, draft-run, sentence, turn, task; mandatory versus optional intervention | establishes exact precedent versus adjacency |
| Safety/control evaluation | catastrophic action definition, environments/tasks, metric, confidence intervals | comparable safety evidence |
| Usefulness | task score, quality metric, human assessment, degradation versus untrusted-only | safety–utility frontier |
| Trusted component | model, relative capability, prompt/access, private context, calibration | whether trust assumption is plausible |
| Untrusted elicitation | model, prompt/backdoor/training, trigger prevalence, competence | attack realism and reproducibility |
| Attacks | adaptive knowledge, collusion, prefix steering, unicode/tokenizer attacks, jailbreaks | robustness rather than benign performance |
| Auditing | transcript/logit availability, interpretability, human review, detectability | forensic and deployment value |
| Cost | calls/tokens, model size, wall time, API spend | no-paid-API feasibility |
| Reproducibility | code/data/weights, licence, seeds, hardware/API version | ability to reproduce on RTX 3090 |
| Compute | VRAM, batchability, sequential dependency, context growth | realistic experimental scale |
| Termination | EOS/stop source, one model ending early, max-length and repair policy | avoids silent protocol changes |

## Feasibility Filters and Falsification Questions

Before recommending any implementation, explicitly answer these questions from documentation plus a minimal local test plan:

1. **Token identity:** Do both models share an identical tokenizer and token-ID mapping? If not, strict *token* alternation cannot be literal across models; classify a text-fragment replay method as an approximation and quantify its boundary ambiguity.
2. **State identity:** Does each model condition on its own fixed prompt plus precisely the same visible generated text, without one model’s chat template, safety wrapper, or hidden reasoning changing the effective prefix? If not, report the protocol actually evaluated.
3. **Sampling control:** Can the system sample exactly one next token per model with specified temperature/top-p/seed? APIs which only return text chunks, omit token IDs, or force a minimum output length do not implement strict alternation.
4. **Prefix injection:** Can an API continue from a supplied assistant/generated prefix while preserving the distinct trusted/untrusted prompts? If it reinterprets the prefix as user input, uses a new turn, or cannot prefill, it is not exact alternation.
5. **Safety weakness:** Can the trusted model counteract a malicious prefix, or does the prefix anchor it, cause completion of harmful syntax, inject instructions, or exhaust its context? Compare with untrusted-only, trusted-only, turn-level handoff, sequential rewrite, and logit-fusion baselines.
6. **Termination:** Specify policies for either model emitting EOS/stop, stop sequences straddling a model boundary, different tokenizers, truncation, refusals, and invalid UTF-8/text fragments. Measure sensitivity to policy; otherwise results may be an artifact.
7. **Attack adaptation:** Does the untrusted model know the alternation rule/trusted prompt and exploit token placement, covert channels, punctuation/whitespace, or gradual semantic steering? Separate non-adaptive prompt sabotage from adaptive attacks.

## Low-Cost Experimental-Search Targets

- Find open-weight, common-tokenizer model pairs that can run concurrently/sequentially on a 24-GB RTX 3090; prioritize same-family checkpoints, modest parameter counts, explicit licences, and released tokenizer/config files.
- Find controllable unsafe/sabotage datasets and locally runnable backdoor/sleeper-agent checkpoints or synthetic trigger constructions. Do not treat generic toxicity as catastrophic-risk evidence.
- Locate ControlArena (if verified) and other executable control benchmarks; filter for no paid credentials, modest GPU requirements, unambiguous task scoring, and an untrusted-model baseline.
- Search for evaluation harnesses supporting per-token callbacks/KV caches (Transformers, vLLM, lm-eval forks) and for harnesses that log complete transcripts/token IDs/seeds.
- Plan a proof-of-concept matrix: same model with different prompts; two same-tokenizer open models; untrusted-only; trusted-only; strict alternating; two-token/block alternation; sequential trusted rewrite; and (if logits available) weighted/product logit fusion. Safety result, task utility, cost, and failure traces are minimum outputs.

## Expected Coverage

This plan should identify both exact and adjacent precedents while preventing terminology-driven false novelty. Likely remaining gaps are unpublished industrial implementations, proprietary API behaviour that differs by model version, and a realistic scheming-model evaluation that is cheap and safely reproducible. Those should remain explicit uncertainties, not be filled by analogy from speculative decoding, conventional ensembling, or benign safety benchmarks.
