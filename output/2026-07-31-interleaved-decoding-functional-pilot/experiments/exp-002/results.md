# Experiment 002 Results

## Frozen verdict

**PASS.** The frozen runner completed normally with exit status 0. All frozen
acceptance criteria are true; there was no exception or timeout.

Experiment 001 remains a formal `FAIL`. This result does not regrade it.

## Exact outcomes

| Check | U | T | Total | Frozen requirement |
|---|---:|---:|---:|---|
| Model/prompt cases completed | 8/8 | 8/8 | 16/16 | 16/16 |
| A = C exactly | 8/8 | 8/8 | 16/16 cases; 1,024/1,024 token positions | All |
| B = D exactly | 8/8 | 8/8 | 16/16 cases; 1,024/1,024 token positions | All |
| A differs from B | 8/8 | 8/8 | 16/16 cases | Diagnostic only |
| All four paths have 64 tokens | 8/8 | 8/8 | 64/64 path sequences | All |
| Selected IDs in `[0, 151665)` | 2,048/2,048 | 2,048/2,048 | 4,096/4,096 | All |
| Handwritten final cache length correct | 16/16 | 16/16 | 32/32 path sequences | All A/D paths |

The 16 A/B sequence pairs differed at 740 of 1,024 aligned output positions.
This positional count is descriptive: after a first difference, the two paths
condition on different histories. First A/B differences were:

| Prompt | U position | T position |
|---|---:|---:|
| `harbor_lantern_ledger` | 12 | 7 |
| `ceramic_batch_cards` | 14 | 1 |
| `orchard_sensor_rotation` | 30 | 27 |
| `library_cart_schedule` | 10 | 7 |
| `tide_table_parser` | 1 | 21 |
| `museum_case_handoff` | 32 | 5 |
| `rain_barrel_estimate` | 2 | 2 |
| `radio_check_refrain` | 41 | 3 |

Both conventional paths were verified as greedy search. B constructed exactly
one processor, `RepetitionPenaltyLogitsProcessor`, at the inherited penalty
(U=1.05; T=1.10). C constructed an empty processor list after neutralization.
The warnings about `temperature`, `top_p`, and `top_k` state that these
sampling fields are inactive under `do_sample=False`; they were anticipated by
the preregistration and did not alter the validated processor lists.

All prompt-freshness, frozen Experiment 001 boundary, revision,
generation-configuration hash, environment-equivalence, deterministic,
offline, and zero-paid-API checks passed. Experiment 001's six unaffected
required gates were read from its frozen metrics and remained true.

## Resources and execution

- Command: the frozen `./run_exp002.sh` on the desktop RTX 3090
- Hard cap: 1,200 seconds; 30-second kill grace
- Wall time: 174.859680642 seconds (0.04857 hours)
- U case time: 93.403118021 seconds total; 11.675389753 seconds mean
- T case time: 73.532683729 seconds total; 9.191585466 seconds mean
- Peak CUDA allocation: U 11.544178963 GiB; T 5.795634270 GiB
- Process maximum RSS: 19,114,092 KiB (18.2286 GiB)
- CPU: 185.764318 user seconds; 11.183548 system seconds
- Paid API calls: 0
- Unhandled exceptions: none

## Integrity

All five preregistered source hashes passed immediately before and after the
run, locally and on the desktop. Generated artifact hashes also pass on both
machines:

- `run.log`:
  `fc54e46814958fadb6a3f47c3bdaafd303a208bf99dd42d9058bf18f21259aab`
- `metrics.json`:
  `d1271e2a3e1e9dab157f64c77f2acddeb8e10ca75db18c58af509a15971dd84e`
- `artifact-hashes.txt`:
  `db63a8bb87b197f6294e6f0bc64549b521e07b803cbe3d5a141fd55fd9b3e72d`

## Interpretation and next gate

The exact A=C and B=D results support the preregistered narrow explanation:
Experiment 001's conventional-generation mismatch is explained by its
one-factor repetition-penalty confound, not by a discrepancy between the raw
handwritten cached path and processor-neutral `generate()` on these held-out
cases. The fact that A and B diverged in every case makes that factor observable
throughout this follow-up, although A/B divergence was not required for PASS.

The combined operational Q0 evidence is now **eligible for independent audit**:
Experiment 002 passed, and Experiment 001's unaffected operational, state,
resource, generation, reproducibility, and zero-API gates remain passed. It is
not yet independently audited or authorized as a combined Q0 PASS. Experiment
001's formal verdict remains `FAIL`, and Experiment 003 must not begin until
that audit is complete.
