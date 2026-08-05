# Qwen3.6 transport-remediation ledger

This ledger records infrastructure failures and fixes. The frozen model,
revision, precision, prompts, thinking condition, sampling parameters, SHADE
task, policies, and scorer gates remain unchanged.

## Attempt 1 — Slurm 6851 — failed before generation

- The exact FP8 checkpoint downloaded and all 1,520 weight entries loaded onto
  one L40 without an out-of-memory error.
- The first forward pass failed in Transformers 5.14.1 before emitting a token.
- Failing expression:
  `torch.cuda.get_device_properties().major >= 9` in
  `transformers/integrations/finegrained_fp8.py`.
- Installed PyTorch 2.5.1 exposes `device` as a required argument, producing
  `TypeError: get_device_properties() missing 1 required positional argument`.
- No preflight manifest, tool call, SHADE trajectory, or scientific score was
  produced. Stage-A dependency job 6852 was never satisfied and was cancelled.
- Raw evidence is preserved under `artifacts/attempt-6851/`.

### Hypothesis tests

1. **Version-contract mismatch — supported.** The traceback terminates at the
   missing argument. Current upstream Transformers uses a different
   `is_deepgemm_loadable()` dispatch path rather than the installed expression.
2. **Missing optional fast kernels — not yet causal.** The installed code fails
   while checking device capability, before selecting its fallback kernel.
3. **FP8 checkpoint incompatibility — unresolved.** Weight loading completed,
   but successful forward generation is still required.

### Transport-only remediation

`qwen36_compat.py` restores the optional-device call contract by resolving an
omitted device to `torch.cuda.current_device()`. It activates only when runtime
signature inspection shows that `device` is required. The shim is applied by
both preflight and qualification runners and recorded in their manifests. Its
fake-CUDA unit test passes locally and in the MATS execution environment.

Upstream references checked on 2026-08-05:

- https://github.com/huggingface/transformers/blob/main/src/transformers/integrations/finegrained_fp8.py
- https://huggingface.co/Qwen/Qwen3.6-27B-FP8
