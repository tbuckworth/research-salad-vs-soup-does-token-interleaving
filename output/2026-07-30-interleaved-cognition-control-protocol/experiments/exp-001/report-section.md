# Report Section: Same-Tokenizer Exactness and RTX 3090 Resource Fit

## For LaTeX

\subsection{Same-tokenizer exactness and single-GPU resource fit}

We evaluated whether the fixed pair
\texttt{Qwen/Qwen2.5-3B-Instruct} (revision
\texttt{aa8e72537993ba99e69dfaafa59ed015b17504d1}) and
\texttt{Qwen/Qwen2.5-1.5B-Instruct} (revision
\texttt{989aa7980e4cf806f80c7fef2b1adb7bc71aa306}) supports literal
shared-token-ID alternation and simultaneous BF16 inference on a 24\,GB RTX
3090. The run used only cached model files with offline mode enabled and made
zero paid API calls.

The tokenizer-compatibility gate (C2) passed. All 151{,}665 vocabulary
token-to-ID entries and all 151{,}665 per-ID token and decoded UTF-8
representations were identical. Added-token definitions, special-token IDs and
maps, chat templates, and the 36 token IDs produced from the fixed chat
messages also matched exactly. The available tokenizer artifacts
(\texttt{merges.txt}, \texttt{tokenizer.json},
\texttt{tokenizer\_config.json}, and \texttt{vocab.json}) had identical
SHA-256 hashes across the two cached revisions.

The resource-fit gate (C6) also passed. With both BF16 models and their active
inference states resident on the GPU, a U-first, one-token alternating trace
completed all 128 requested tokens (64 owned by each model) without EOS, OOM,
or token-conversion failure. Peak CUDA memory was 8.781\,GiB allocated and
9.117\,GiB reserved, below the pre-specified 23\,GiB limit. The trace took
6.039\,s (21.195 shared tokens/s); the complete successful run took 73.35\,s
by external wall-clock measurement.

These results establish tokenizer exactness and resource feasibility for this
specific model pair and cached revisions. They do not test safety or
usefulness, and the two active caches were used only for the resource and
token-flow smoke test: numerical equivalence of cached and recomputed logits
was not evaluated.
