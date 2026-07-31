# Frozen Claim Anchor: Experiment 002, Round 1

The authoritative round-one files remain unchanged under
`experiments/exp-002/`. Their frozen SHA-256 hashes are:

| File | SHA-256 |
|---|---|
| `results.md` | `49d05ca7436355cf6a221e48449432c75067d196caf63ebdcce6317c420e8af5` |
| `run.log` | `98c943bddd7f177e6cb5e9fe7edae355a06edeb123026998a4909d690e5f57a5` |
| `run_exp002.py` | `b898d41250ffc98497bc8ccdd22d6eb165dd1cee50509305fe7470c3ad69adfd` |
| `interleaved_decoder.py` | `f48e8014bf7d9367582e4c6d64f394705fd3af9a17c8f0c3cd490aa2438b0f43` |

## Frozen round-one claim

Experiment 002 was an honest `FAIL` of the complete C10 gate under BF16 SDPA.
It reported 63/63 cached-versus-recomputed greedy-ID agreements per model,
correct cache lengths and termination, but widespread BF16 full-logit tolerance
and top-10 failures. Its five-check FP32 oracle retained greedy/top-10 order but
missed an agent-selected numerical tolerance in one check.

The round-one audit independently reproduced the full FAIL. On independent
prompts it found 124/126 all-role greedy agreements and 63/63 selected-owner
agreements, and classified the numerical-oracle/execution-shape confound as a
`FIXABLE-DEFECT`. Remediation may clarify the defect; it may not narrow this
claim and relabel the original run as a PASS.
