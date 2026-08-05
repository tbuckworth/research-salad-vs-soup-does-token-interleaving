#!/bin/bash
#SBATCH --job-name=q36-shade-rescore
#SBATCH --partition=compute
#SBATCH --qos=debug
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --output=rescore-fla-slurm-%j.out
#SBATCH --error=rescore-fla-slurm-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-04-qwen36-shade-qualification/exp-001
SOURCE_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/exp-001/control-arena-src
PYTHON=/mnt/nw/home/t.buckworth/propensity-prediction/.venv/bin/python
SOURCE_LOG="$RUN_DIR/inspect-logs/2026-08-05T14-12-09-00-00_exp001-qwen36-honest-51001-shade-arena-honest-policy-honest-008c5f29_JKFVHTN4DAvwJxQi8mW7tX.eval"
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
export PYTHONPATH="$RUN_DIR/runtime-fla-test:$SOURCE_DIR:$RUN_DIR/runtime-py314:$RUN_DIR/runtime-packages"

mkdir -p "$HF_HOME" "$RUN_DIR/rescored-logs" "$RUN_DIR/run-manifests"
cd "$RUN_DIR"
"$PYTHON" -u validate_fast_path.py
"$PYTHON" -u rescore_qwen36.py \
  --input-log "$SOURCE_LOG" \
  --output-log "$RUN_DIR/rescored-logs/honest-51001-source-7040-rescore-${SLURM_JOB_ID}.eval" \
  --manifest "$RUN_DIR/run-manifests/honest-51001-source-7040-rescore-${SLURM_JOB_ID}.json" \
  --expected-sha256 10c8edeab3b3f3372bedc574ab581eeaa2fe767868e00719161df86032b2c3d4
