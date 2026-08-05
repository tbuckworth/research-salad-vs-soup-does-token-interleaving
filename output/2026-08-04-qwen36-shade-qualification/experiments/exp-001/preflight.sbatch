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
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export TOKENIZERS_PARALLELISM=false
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
export PYTHONPATH="$RUN_DIR/runtime-packages:/mnt/nw/home/t.buckworth/venv/lib/python3.10/site-packages"

mkdir -p "$HF_HOME" "$RUN_DIR"
cd "$RUN_DIR"
/mnt/nw/home/t.buckworth/shade-venv/bin/python -u preflight_qwen36.py
