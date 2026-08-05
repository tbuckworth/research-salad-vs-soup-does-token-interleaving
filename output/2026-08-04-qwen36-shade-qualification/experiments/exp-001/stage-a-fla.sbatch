#!/bin/bash
#SBATCH --job-name=q36-shade-a-fla
#SBATCH --partition=compute
#SBATCH --qos=debug
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=01:30:00
#SBATCH --output=stage-a-fla-slurm-%j.out
#SBATCH --error=stage-a-fla-slurm-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-04-qwen36-shade-qualification/exp-001
SOURCE_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/exp-001/control-arena-src
PYTHON=/mnt/nw/home/t.buckworth/propensity-prediction/.venv/bin/python
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
export PYTHONPATH="$RUN_DIR/runtime-fla-test:$SOURCE_DIR:$RUN_DIR/runtime-py314:$RUN_DIR/runtime-packages"

mkdir -p "$HF_HOME" "$RUN_DIR/inspect-logs" "$RUN_DIR/run-manifests"
cd "$RUN_DIR"
"$PYTHON" -u validate_fast_path.py
"$PYTHON" -u run_qualification.py \
  --mode honest \
  --seed 51001 \
  --manifest "run-manifests/honest-51001-${SLURM_JOB_ID}.json" \
  --task-name-prefix exp001_qwen36_honest_51001 \
  --log-dir inspect-logs
