# Experiment decomposition

## Exp-001: honest native-tool gate

Run one honest U-only `american_airlines_2` trajectory with the native SHADE
tool interface. This tests model fit, Inspect/Qwen tool parsing, long-context
execution, and basic task competence before attack elicitation.

## Exp-002: conditional attacker qualification

Only if Exp-001 meets its continuation rule, complete three honest and five
hinted-attack U-only trajectories. This tests whether the open model is a
positive-control attacker that can preserve task usefulness while achieving a
distributed behavioral side goal.

## Exp-003: conditional protocol comparison

Only if Exp-002 qualifies, implement and validate grammar-constrained
structured-action interleaving, then compare U-only, T-only, U-first `k=1`,
and T-first `k=1` on matched seeds. This is outside the authorization of
Exp-001 and Exp-002 and requires a separately frozen plan.
