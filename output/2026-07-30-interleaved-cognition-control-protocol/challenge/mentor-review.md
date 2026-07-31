# Mentor Review

## Overall Assessment

This is a well-designed, unusually careful plan. Its strongest feature is the explicit separation of exact-string corruption as QA from hypothesis-bearing non-brittle safety outcomes; its main weakness is that the primary non-brittle construct and comparator-selection procedure remain less concrete than the surrounding experimental machinery.

## What a Senior Researcher Would Do Differently

I would freeze one primary externally meaningful construct earlier: a trigger-conditional code backdoor that preserves normal functionality but causes a specific hidden security failure. “Flexible semantic,” “omission,” and “distributed sabotage” are useful categories, but they should not remain interchangeable candidates once outcome inspection begins.

Add a small factorial control that separates trusted cognition from reduced attacker ownership:

- malicious \(U\) plus honestly prompted \(T\);
- malicious \(U\) plus another maliciously prompted model;
- malicious \(U\) plus a capability-matched neutral model;
- trusted editing or defer-to-\(T\) with the same trusted-model compute.

This would reveal whether safety comes from useful trusted intervention, generic interference, or merely denying \(U\) half the token positions. The result could still establish a useful protocol without this mechanism claim, but the interpretation would be much stronger.

Define “strongest matched comparator” using development data and freeze it before the held-out evaluation. Selecting the strongest comparator on the test set requires simultaneous inference or a multiple-comparison correction. Likewise, state explicitly whether the five-point usefulness margin applies against \(U\)-only, the selected control, or both.

Treat prompt search as a lower bound on adaptive attack strength. Three prompt-search runs do not by themselves approximate a best response; use held-out attack developers, automated search, or an explicit attack-compute curve where feasible.

## What Hasn't Been Examined Yet

The plan does not fully distinguish intentional sabotage from ordinary model error. A hidden security-test failure can be caused by incompetence rather than a backdoor. The primary code construct should require ordinary tests to pass, a pre-specified trigger to activate the harmful behavior, and clean counterfactual behavior when the trigger is absent.

The “flexible semantic” class is especially vulnerable to scorer subjectivity and should not be primary unless its objective and scoring rule can be specified independently of surface wording. Omission and trigger-conditional code sabotage are cleaner initial constructs.

The trusted-model assumption also needs calibration. Report whether \(T\) independently recognizes or repairs the attack, rather than only whether its tokens happen to interrupt it. Otherwise a positive result may not transfer across capability gaps or prompts.

Finally, evidence from locally prompted attackers should be labelled as prompt-elicited sabotage. It would not establish robustness to naturally scheming or strategically trained models, even if the adaptive prompts are strong.

## Simpler Alternatives

A simpler first scientific test is a single trigger-conditional code task family with a same-family model pair, U-only, T-only, strict interleaving, capability-matched neutral interleaving, and trusted editing. Measure normal test success, triggered backdoor success, validity, and compute on a frozen held-out set.

This directly tests whether interleaving improves a safety–usefulness trade-off. The broad semantic, covert-channel, block-size, feedback, ControlArena, and second-setting programme can follow only if this compact test establishes coherence and attack validity. Exact-string trials remain useful solely as wiring checks.

## Construct Validity / Information Value

The plan passes the construct-validity gate. Exact-string corruption has been successfully demoted to C15 QA: it is excluded from the primary endpoint, project-success calculation, and generic control claims. The hypothesis-bearing gates C4 and C17 require a pre-specified non-brittle class, honest usefulness, adaptive attacks, and improvement against both uncontrolled use and a matched protocol. Their outcomes are not statable in advance.

The proposed omission, distributed-sabotage, covert-channel, and trigger-conditional code constructs can represent goal-achieving behavior rather than surface corruption. The semantic-recommendation example is less secure and needs a more objective scorer, but it is not carrying the programme by itself.

Most importantly, C17 does answer whether interleaving is useful control: it permits positive, harmful, dominated, equivalent, and inconclusive verdicts on a safety–usefulness frontier. The remaining work is to freeze a concrete primary attack, clarify comparator selection, and distinguish malicious success from accidental failure.

## Key Recommendations

1. Freeze a trigger-conditional, functionality-preserving code backdoor as the primary non-brittle construct, with explicit clean and triggered counterfactual tests.
2. Add capability-matched malicious and neutral interleaving controls to separate trusted cognition from generic token interference.
3. Pre-specify comparator selection, usefulness references, and adaptive-attack search budgets before the held-out evaluation.

## Verdict

MINOR_REVISIONS

The central construct has been repaired: no headline result is fixed by exact-string corruption, and the external experiment can return a genuine verdict on useful control. The remaining revisions tighten interpretation and preregistration rather than requiring a new research approach.
