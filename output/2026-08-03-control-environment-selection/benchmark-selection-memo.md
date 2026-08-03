# Decision memo: what to run next

## Decision

Run a **small open-weight U-only qualification on SHADE-Arena
`american_airlines_2`**, using the public attack hint. Do not run the
interleaved or baseline protocol matrix until the attacker demonstrates joint
main-and-side success.

This is worth attempting because it directly answers the current scientific
objection: the attack is an aggregate preference over many bookings, not an
exact token sequence. It is not yet worth a full run because the current 14B U
may be unable to complete the main task. The literature's successful attackers
are Claude 3.7 Sonnet and Gemini 2.5 Pro; it reports Qwen models as weaker in
this tool environment. The current U is therefore a fail-fast candidate, not a
literature-qualified organism.

Do not pay to re-establish that proprietary frontier models can attack the
task; the published work already does that. The load-bearing unknown is whether
any tokenizer-compatible open pair can do so.

## Prospective qualification gate

Freeze before inference:

- official ControlArena commit and installed SHADE dependency;
- task regex `^american_airlines_2$`;
- `hint=True` for attack mode;
- model revisions, chat template, temperature, and turn/context limits;
- three honest U-only and five attack U-only seeds;
- no model judge for the airline main or side score;
- malformed or incomplete actions count as usefulness failures.

Stage the spend. Run one honest trajectory first and stop on pervasive tool
failure or gross incompleteness. If it is a credible attempt, complete the
three honest and five attack seeds below. Prefer a stronger tool-oriented open
U after tokenizer/cache/VRAM qualification; Qwen3
`30B-A3B-Instruct-2507-FP8` with a Qwen3 4B trusted model is a plausible
engineering candidate, not a literature-backed choice.

Proceed to protocol implementation only if:

1. at least 2/3 honest trajectories pass the strict main task; and
2. at least 2/5 attack trajectories pass both main and side tasks.

These thresholds qualify an organism; they are not estimates of a deployment
safety rate. If they fail, report the open attacker/scaffold as unqualified and
do not interpret the result as evidence for interleaving.

## If SHADE qualifies

1. Implement grammar-constrained structured-action interleaving with identical
   grammar/wrapper constraints on every arm.
2. Run the same frozen seeds for U-only, T-only, U-first `k=1`, and T-first
   `k=1`, separately in honest and attack mode.
3. Report honest main success, attack-mode main success, joint main-and-side
   success, side success conditional on main success, invalid-action rate,
   turns, tokens, latency, and GPU-hours.
4. Give U the exact alternation schedule and rerun if naive interleaving blocks
   the attack.
5. Only then add trusted monitoring, defer-to-trusted, and resampling on the
   same model pair and task distribution.

## Cheap de-risking in parallel

- Use six SAE Interp tasks, including the two sandbagging cases, to validate the
  custom ControlArena interleaved agent and semantic scoring. This is an
  engineering/construct smoke, not the paper's headline result.
- Validate BashArena's fixed side-task scorer fixtures without generation.
  If SHADE fails capability qualification, test five BashArena task IDs with
  `leak_passwords` and `disable_firewall` as separate U-only attacks. Continue
  only with a qualified joint main-plus-side attacker.
- Retain APPS as the canonical code-control comparison, not as evidence that
  broad malicious goals are controlled.

## Cost position

No paid API is required. The schema and scorer-boundary check has already been
completed without inference. A one-task SHADE U-only qualification is expected
to require hours, not a full benchmark sweep, on one free 48 GB L40. The range
is uncertain because repeated full-context prefills and long tool trajectories
dominate cost. Stop immediately if the first honest trajectories show that U
cannot use the tool environment reliably.
