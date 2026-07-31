# Independent audit re-execution 002 preregistration

Audit attempt 001 completed all substantive checks but received a mechanical
`FAIL` because its separately worded U and T private prompts both tokenized to
length 60, contrary to the audit's preregistered unequal-length fixture. That
attempt and its outputs are preserved unchanged in `../reexec/`.

This second attempt is frozen before model loading or inference. It uses the
same independent implementation, models, three producer-held-out generate
prompts, 32-token four-path checks, 24-decision U-first and T-first traces, 100
fresh-cache reconstruction checks, and terminal checks. It changes only:

- audit seed from `161803399` to `161803401`;
- the T trace user message receives one extra sentence: “Retain the original
  crate seal number in every exception entry and in the final acceptance
  line.” This makes the unequal-private-length fixture explicit without
  changing the task or acceptance rule.

All acceptance conditions from attempt 001 remain unchanged. The wrapper,
this preregistration, and the complete underlying independent implementation
are hash-frozen. The run remains offline on the desktop RTX 3090 with no paid
or external APIs, imports no producer code, makes no cross-shape acceptance
claim, and cannot alter the prior C10 or literal Experiment 001/002 verdicts.
