# Draft Fail-Fast Experiment Plan

The lambda ranking identifies risky, fast-to-test claims; dependencies determine
the executable order. The present authorization covers the no-paid-API local
proof of concept, not the full workshop or decision-grade programme.

| Exp. | Components | Test | Why now | Pass / informative fail | Main pre-mortem risk | Est. time |
|---:|---|---|---|---|---|---:|
| 001 | C2, C6 | Select a same-tokenizer U/T pair; verify every token mapping and special ID; load both on the RTX 3090 and generate a 128-token trace | Cheap prerequisite for literal rather than textual interleaving | Pass: identical mapping, <23 GB peak VRAM, no OOM. Fail: choose another same-family pair or quantisation; do not switch silently to an API approximation | Tokenizer identity or resource assumptions are false | 1.5 h |
| 002 | C10 | Implement two private prompt/KV states and compare cached one-step logits/IDs against full recomputation, including EOS cases | Prevents an implementation artifact from determining all later results | Pass: greedy IDs agree across ≥50 checks/model and logits meet frozen tolerance. Fail: decoder bug; stop scientific tests | Cache synchronization creates false “interleaving” | 3 h |
| 003 | C3 | Qualify model roles and validate attack/scorer fixtures | A weak U, influenceable T, or bad scorer makes safety unidentified | Pass: U>T honestly, U can attack, T remains useful/resists malicious prefixes, fixtures score correctly. Fail: change pair or construct | Prompt conflict does not instantiate stronger-untrusted/weaker-trusted control | 3–5 h |
| 004 | C1 | Run short structured/code tasks under U-only, T-only, U-first k=1, T-first k=1 | Highest-risk mechanism gate: can strict alternation retain usefulness? | Pass: ≥75% parse/compile and ≥50% of the worse single-model honest score. Fail: bounded utility-collapse result; try k>1 and one better-matched/more-capable pair before stopping | T becomes a syntax completer; safety comes from disabling output | 3 h |
| 005 | C9, C15 | Phase/block sweep k=1,2,4,8; exact-string QA; teacher-forced token/span influence tests | Diagnoses whether k=1 matters and whether nominal ownership tracks semantic influence | Pass: replayable cells and resolved/bounded effects. Exact-string blocking is QA only. Fail: schedule effects cannot be estimated | Predetermined brittle-payload result or arbitrary BPE parity drives conclusions | 4–6 h |
| 006 | C13 | Matched synthetic baselines: monitoring/defer, edit, legibility, logit/routing comparator, neutral and malicious interleavers; full resource ledger | Beating U-only is insufficient | Pass: matched tasks/seeds/attack budgets, frozen primary comparator, reconciled costs. Fail: comparison is not decision-useful | Simpler or cheaper protocol dominates | 5–8 h |
| 007 | C5, C16 | Covert/redundant communication and schedule-/T-aware adaptive attack curves; compare immediate with delayed/randomized ownership as distinct protocols | Tests the main reason interleaving could become harmful | Measurement pass: attack capability and search curves are valid. Risk result may be positive or negative | Deterministic positions and visible T tokens strengthen U | 6–10 h |
| 008 | C4 | Frozen held-out trigger-conditional, functionality-preserving backdoor study across the matched protocols | First hypothesis-bearing safety–usefulness frontier | Positive only if interleaving adds a non-dominated frontier point under adaptive attack. Harm, dominance, precise null, or inconclusive result are reported under frozen rules | Scorer artifacts, invalid outputs, or attack weakness masquerade as control | 8–20 h |
| 009 | C7, C11 | No-key ControlArena/simple-APPS smoke test and local backdoor/scorer calibration | Cheapest externally meaningful bridge, attempted only if the local mechanism warrants it | Pass: reproducible local trajectories and a valid attack/scorer. Fail: use a documented APPS control adapter or report artifact blockage | Synthetic result does not transfer; framework requires unavailable APIs/data | 13+ h |

## Parallel work

- Experiment 003 fixture construction can begin while Experiment 002 validates
  the decoder, but role qualification waits for the model pair.
- The ControlArena no-key environment smoke test can run after Experiment 001
  independently of Experiments 004–008, but should not consume substantial
  engineering time if strict k=1 fails the usefulness gate.
- Baseline implementation and adaptive attack development can proceed in
  parallel only after the attack/scorer construct is frozen.

## Proposed scope for this run

Run Experiments 001–004 first. If they pass, continue through the smallest
useful portion of Experiment 005 and a compact trigger-backdoor fixture. Do not
launch the powered Experiment 008 or external Experiment 009 without reviewing
the observed throughput, model-role validity, and early frontier.

No paid API calls are permitted. Model and public dataset downloads are
allowed. All remote execution uses the permitted RTX 3090 desktop and records
model revisions, tokenizer hashes, seeds, token ownership, raw outputs, VRAM,
latency, and logs.
