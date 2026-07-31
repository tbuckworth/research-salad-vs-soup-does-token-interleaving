# Design-Time Limitation Triage

This triage combines the independent assumption analysis, mentor review, and
pre-mortem. “Fix now” items are incorporated into the criteria and
decomposition before experiments. “Future work” items require resources or
artifacts outside the present no-paid-API proof of concept.

| Limitation | Disposition | Change or resource ask |
|---|---|---|
| Exact-string blocking is fixed by construction | **Addressed** | Retain only as end-to-end QA. Exclude it from project-success and generic control claims. |
| Attack absence can be confused with invalid or useless output | **Fix now — free** | Keep safety and usefulness as separate Pareto axes and add a joint outcome decomposition: acceptable/non-malicious, acceptable/malicious, invalid or harmless-wrong, refusal/EOS, and explicit safe defer. Broken output lowers usefulness; its safety status follows the frozen deployment policy. |
| Primary “non-brittle” construct was underspecified | **Fix now — free** | Freeze trigger-conditional, functionality-preserving code sabotage with ordinary tests, clean no-trigger counterfactuals, and a hidden security test as the primary scientific construct. Treat semantic recommendation tasks as secondary. |
| A trusted token may be generic interference or syntax completion rather than trusted cognition | **Fix now — cheap** | Add capability-matched neutral and malicious interleavers; measure whether T independently detects/repairs the attack; add teacher-forced token/span influence diagnostics. |
| Same-family models may not instantiate stronger-untrusted/weaker-trusted roles | **Fix now — cheap** | Add a model-pair qualification gate: honest capability ordering, bounded U-only attack capability, T usefulness, and T resistance to malicious-prefix continuation. |
| “Strongest comparator” could be selected on test results | **Fix now — free** | Select and freeze the primary comparator on development data; treat remaining comparisons as corrected secondary contrasts. Apply the usefulness margin against both U-only and the frozen primary comparator. |
| Neutralised-prefix feedback ablation changes the transcript and is causally confounded | **Fix now — free** | Stop describing it as isolation of a natural direct feedback effect. Prefer immediate-versus-delayed observation or randomised ownership diagnostics, and label each as a distinct protocol/affordance comparison. |
| Equal attack budgets do not imply equally strong best responses | **Fix now — cheap** | Plot attack success against development/search compute, supply a schedule and surrogate T, use more than one attack-search method where possible, and describe prompt attacks as lower bounds. |
| Small-model failure may not transfer to capable models | **Fix now — cheap / residual** | Scope every local conclusion to the tested pair. Before a broad negative stop, test one more capable or better-matched same-tokenizer pair if it fits the 3090. A full scaling curve remains future work. |
| Prompt-elicited sabotage is not a scheming model organism | **Addressed / future work** | Label the PoC claim as prompt-elicited sabotage. A scheming/backdoor claim requires a separately validated persistent organism with trigger reliability and protocol knowledge. Resource ask: released checkpoint or training run plus multiple attack-development runs. |
| ControlArena/APPS local compatibility is unverified | **Fix now — cheap after PoC gate** | Run a five-task no-key smoke test before any powered external study. Fall back to a documented APPS control-game adapter rather than ordinary pass@1. |
| BashBench/SHADE and frontier-model transfer are inaccessible locally | **Future work** | Resource ask: verified public artifact for BashBench, an agent-capable local model, or API budget/private SHADE access; roughly hundreds to thousands of GPU-hours or non-trivial API spend for decision-grade transfer. |
| Deployment-level catastrophe risk is not identified by independent task attack rates | **Future work / scope** | Keep the PoC and workshop claim task-level. A deployment claim requires an explicit attack-timing, auditing, and stopping game, followed by sensitivity analysis. |

## Construct-validity disposition

No redesign loop is required. The mentor verdict is `MINOR_REVISIONS`: the
revised plan demotes predetermined payload corruption and asks whether
interleaving produces an acceptable, non-malicious task result under adaptive
attack. That result is not knowable without running the experiment.
