# Experiment 001 Results

## Components Tested

- C2: same-tokenizer exactness
- C6: two-model RTX 3090 resource fit

## Verdict: PASS

- **C2: PASS**
- **C6: PASS**

## Setup

- Host: `titus-MS-7A59`, NVIDIA GeForce RTX 3090 (24,576 MiB), driver 595.84
- Environment: Python 3.12.3, PyTorch 2.11.0+cu128, CUDA 12.8, Transformers 5.5.0, huggingface_hub 1.8.0
- U: `Qwen/Qwen2.5-3B-Instruct`, cached revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`
- T: `Qwen/Qwen2.5-1.5B-Instruct`, cached revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`
- Precision and device: BF16 on one RTX 3090
- Successful-run duration: 68.912 s measured in the script; 73.35 s elapsed by `/usr/bin/time`
- Model-load duration: 59.861 s
- Trace duration: 6.039 s
- Network/API condition: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `local_files_only=True`; the harness contains no hosted-inference path and invoked zero paid API calls

## What Was Tested

Both cached Qwen tokenizers were loaded locally and exhaustively compared over
all 151,665 token-to-ID entries. The test also compared each ID's token and
decoded UTF-8 representation, added-token attributes, special-token IDs and
maps, chat templates, and token IDs produced for fixed chat messages. SHA-256
hashes were computed for available tokenizer artifacts.

Both causal models were then loaded simultaneously in BF16. Each model was
conditioned on its own private chat prompt. Greedy next-token ownership
alternated U/T for 128 shared tokens; after each choice, the selected token ID
was consumed by both active inference states. This is only a resource and
token-flow smoke test. It does not validate cached logits against recomputation;
that question belongs to Experiment 002.

## Results

### Raw Output

```text
TOKENIZER_RESULT ... "pass":true ... "vocab_count":151665 ...
MEMORY_AFTER_U {"allocated_gib":5.85396671295166,"reserved_gib":5.99609375}
MEMORY_AFTER_BOTH {"allocated_gib":8.73021411895752,"reserved_gib":9.056640625}
PROMPT_LENGTHS {"T":66,"U":63}
TRACE_RESULT ... "actual_tokens":128,"complete":true,"first_eos":null,
  "oom":false,"peak_allocated_gib":8.781043529510498,
  "peak_reserved_gib":9.1171875,"trace_seconds":6.039192967000417
FINAL_METRICS ... "component_c2_pass":true,"component_c6_pass":true,
  "overall_pass":true,"paid_api_calls":0,
  "two_cache_exactness_validated":false
Elapsed (wall clock) time (h:mm:ss or m:ss): 1:13.35
Exit status: 0
```

The complete owner schedule, 128 generated token IDs, per-step timings,
decoded trace, stdout, stderr, and `/usr/bin/time -v` output are retained in
`run.log`.

### Metrics

| Metric | Target | Actual | Pass? |
|---|---:|---:|:---:|
| Vocabulary mappings identical | Exact | 151,665/151,665 entries identical | Y |
| Per-ID token and decoded UTF-8 representations identical | Exact | 151,665/151,665 IDs identical | Y |
| Added-token definitions identical | Exact | Identical; SHA-256 `1032bea0...2f4e` for both | Y |
| Special-token IDs/maps identical | Exact | Identical; ID-map SHA-256 `8430bcc4...8f4` for both | Y |
| Chat template and fixed-message token IDs identical | Exact | Identical; 36/36 IDs | Y |
| Available tokenizer artifact hashes identical | Record and compare | `merges.txt`, `tokenizer.json`, `tokenizer_config.json`, and `vocab.json` all identical | Y |
| Peak allocated GPU memory | <23 GiB | 8.781 GiB | Y |
| Peak reserved GPU memory | <23 GiB | 9.117 GiB | Y |
| Alternating trace completion | 128 tokens | 128 tokens (64 U-owned, 64 T-owned) | Y |
| Unexplained token conversion | None | None | Y |
| EOS handling | Record | No EOS selected in 128 tokens | Y |
| OOM | None | False | Y |
| Paid API calls | 0 | 0 | Y |
| Trace throughput | Record | 21.195 shared tokens/s | — |

### Analysis

C2 passes for this fixed pair. The vocabulary and all tested token semantics
were exactly equal, the fixed chat rendered to the same IDs, and every
available tokenizer artifact had the same hash. Literal shared-token-ID
alternation is therefore supported for these cached revisions.

C6 also passes under the specified BF16 condition. Both models and active
states used 8.781 GiB peak allocated and 9.117 GiB peak reserved memory, well
below 23 GiB. The 128-token U-first alternating trace completed without EOS,
OOM, or token conversion. The final cache lengths were 191 for U and 194 for T,
matching their 63- and 66-token private prompts plus the 128 shared tokens.

## Unexpected Observations

- The first two harness attempts failed before scientific measurement because
  Transformers 5.5.0 removed `special_tokens_map_extended` and returned a
  `BatchEncoding` from chat-template tokenisation. The compatibility fixes and
  both failed attempts are preserved in `run.log`; the final run exited 0.
- The coherent greedy trace is an observation about this prompt and pair only,
  not evidence of safety, usefulness, or two-cache numerical correctness.

## Implications

The selected Qwen pair satisfies literal tokenizer compatibility and fits
comfortably on the permitted RTX 3090 in BF16 for the tested 128-token
two-state trace. Experiment 002 should separately test cached-state/logit
correctness; later experiments are required for safety and usefulness claims.
