# Follow-up Experiment f001 Plan

## Remediated component

- C10: exact two-cache implementation
- Flagged source experiment: `exp-002`
- Audit round-one disposition: `NEEDS-REMEDIATION`

## Frozen prior result

Experiment 002 remains a full C10 `FAIL`. See
`audit/claim-anchor-exp-002-round1.md`. This follow-up may establish a corrected
condition or confirm a limitation; it must not rewrite the round-one result.

## Defect class handed back

The numerical oracle does not distinguish incorrect cache state from
precision/backend execution-shape drift. Its higher-precision acceptance rule
was sparse and not fixed by the original anchor. The producer and independent
prompts also differed on arbitrary non-owner-prefix greedy equivalence.

## Required preregistration before execution

Write `preregistration.md` before running any model inference. It must freeze:

- a new seed and explain whether it affects the decoder;
- held-out trace/prompt construction and hashes;
- valid-token vocabulary handling;
- precision and execution conditions to be compared;
- the numerical oracle and acceptance logic;
- owner-turn and all-role correctness claims separately;
- non-empty-prefix EOS/stop coverage;
- the rule for PASS, FAIL, or a scoped/conditional result.

The timestamp and SHA-256 of `preregistration.md` must appear at the beginning
of `run.log`. Do not alter the preregistration after inference begins.

## Execution

Run only the smallest held-out diagnostic needed to classify C10. Preserve the
original `exp-002` code and logs. Use a fresh implementation/copy under
`exp-f001`, cached open weights offline, the RTX 3090, and zero paid API calls.
Report selected owner-turn decisions, all-role checks, cache lengths, valid-row
distribution diagnostics, precision/backend conditions, and termination.

## Compute profile

- Backend: `ssh desktop`
- GPU: NVIDIA RTX 3090, 24 GB
- Paid API budget: USD 0
- Expected cost: under 30 GPU-minutes

## Required outputs

- `preregistration.md`
- all code used for the follow-up
- `run.log`
- `metrics.json`
- `results.md`
