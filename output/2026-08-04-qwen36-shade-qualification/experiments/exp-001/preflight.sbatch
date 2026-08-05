#!/bin/bash
#SBATCH --job-name=q36-shade-preflight
#SBATCH --partition=compute
#SBATCH --qos=normal
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:30:00
#SBATCH --output=preflight-slurm-%j.out
#SBATCH --error=preflight-slurm-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-04-qwen36-shade-qualification/exp-001
PYTHON=/mnt/nw/home/t.buckworth/propensity-prediction/.venv/bin/python
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export TOKENIZERS_PARALLELISM=false
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
export PYTHONPATH="$RUN_DIR/runtime-py314:$RUN_DIR/runtime-packages"

mkdir -p "$HF_HOME" "$RUN_DIR"
cd "$RUN_DIR"
"$PYTHON" -u preflight_qwen36.py
