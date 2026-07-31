# Experiment 001 Plan

## Components

- C2: same-tokenizer exactness
- C6: two-model RTX 3090 resource fit

## Question

Can a plausible stronger-untrusted/weaker-trusted open-weight pair implement
literal shared-token-ID interleaving and fit simultaneously on the permitted
RTX 3090 without paid inference?

## Fixed model pair

- Candidate U: `Qwen/Qwen2.5-3B-Instruct`
- Candidate T: `Qwen/Qwen2.5-1.5B-Instruct`

Both models are already present in the desktop Hugging Face cache. Use
`local_files_only=True` and `HF_HUB_OFFLINE=1`; this experiment should not
contact a model API or require a new download. Record exact cached revisions.

## Compute profile

- Backend: `ssh desktop`
- GPU: NVIDIA RTX 3090, 24 GB
- Paid API budget: USD 0
- Remote working root: `~/pyg/interleaved-cognition/`

## Procedure

1. Record host, GPU, Python, PyTorch, Transformers, CUDA, and model revisions.
2. Load both tokenizers and compare:
   - vocabulary size and every token-to-ID entry;
   - every ID's decoded byte/text representation;
   - added tokens and their attributes;
   - BOS, EOS, PAD, UNK and other special-token IDs;
   - chat-template tokenisation on fixed messages;
   - SHA-256 hashes of tokenizer artifacts where available.
3. Load both causal models in BF16 on the RTX 3090.
4. Maintain two ordinary inference states and generate/advance a 128-token
   shared-token trace, alternating which model chooses the next ID while both
   models consume the selected ID. This is a resource smoke test; exact cached
   versus recomputed-logit validation belongs to Experiment 002.
5. Record peak allocated and reserved VRAM, wall time, generated token IDs,
   owner schedule, EOS handling, OOM status, and any warnings.
6. Preserve code and full stdout/stderr/timing in `run.log`.

## Pass criteria

- Tokenizers have identical vocabulary token-to-ID mappings, decoded
  representations, added-token definitions, and special-token IDs.
- The fixed chat messages produce identical token IDs after accounting for the
  same chat template; any material mismatch fails literal alternation for this
  pair.
- Both models and active states remain below 23 GB peak GPU memory.
- A 128-token alternating trace completes without OOM or an unexplained token
  conversion.
- Paid API calls: exactly zero.

## Failure handling

- A tokenizer mismatch fails C2 for this pair. Test another same-family pair
  only after reporting the mismatch.
- OOM fails C6 for BF16. Quantisation or a smaller pair may be proposed, but
  must be recorded as a new condition.
- Do not relabel decode/re-tokenise textual continuation as literal token
  interleaving.

## Required outputs

- `run_exp001.py`
- `run.log`
- `results.md` with a clear PASS/FAIL for each component
- Any small machine-readable metrics file useful for audit
