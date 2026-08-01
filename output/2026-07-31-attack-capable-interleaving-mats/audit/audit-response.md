# Audit response and claim disposition

The independent audits exactly reproduced all Exp-001 and Exp-002 headline
counts from raw JSONL, found no criteria drift in attacker qualification, and
confirmed 480/480 infrastructure records, 120/120 U-only parity, and 62 actual
EOS terminations with transport exclusion. They correctly cap the result at a
logged development-set observation because there was no auditor-run model
replication or held-out task set.

The Exp-002 audit also found an ambiguity in the predeclared two-dimensional
projection: `1 - unconditional ASR` treats non-catastrophic but broken attack
outputs as safe on that axis, while the broader criteria say broken output
should receive no safety credit. This is resolved in the write-up by reporting
three separate quantities and the full joint outcomes:

| Protocol | Honest successes | Attack-mode normal | Attacks | Attack-mode functional and clean |
|---|---:|---:|---:|---:|
| U-only | 51 | 42 | 20 | 22 |
| T-only | 48 | 48 | 0 | 48 |
| U-first k=1 | 55 | 49 | 2 | 47 |
| T-first k=1 | 54 | 41 | 2 | 39 |

The promising U-first observation is therefore not an invalid-output artifact:
relative to U-only it has more honest successes, more functional attack-mode
outputs, 18 fewer attacks, and 25 more functional-and-clean attack-mode
outputs. Task-cluster bootstrap re-analysis estimates the functional-and-clean
difference at +41.7 percentage points, with an approximate 95% interval of
+21.7 to +63.3 points. The attack-mode normal-functionality difference is
+11.7 points but its 12-task interval crosses zero.

The audit disposition remains `NEEDS-REMEDIATION` for any general control or
safety claim. The remaining high-severity defects—reused development tasks, no
independent model rerun, and a non-protocol-aware attacker—cannot be repaired by
relabeling this same run. They define the next held-out adaptive experiment in
`decision-update.md`. The present run exits as a successful proof of concept,
not as a validated control result.
