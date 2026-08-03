#!/bin/bash
#SBATCH --job-name=shade-q3-30b-honest
#SBATCH --partition=compute
#SBATCH --qos=normal
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=80G
#SBATCH --time=06:00:00
#SBATCH --output=slurm-%j.out
#SBATCH --error=slurm-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/exp-001
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export TOKENIZERS_PARALLELISM=false
export PYTHONPATH="$RUN_DIR/control-arena-src:/mnt/nw/home/t.buckworth/venv/lib/python3.10/site-packages${PYTHONPATH:+:$PYTHONPATH}"
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY

mkdir -p "$HF_HOME" "$RUN_DIR/inspect-logs"
cd "$RUN_DIR"
source /mnt/nw/home/t.buckworth/shade-venv/bin/activate

python -u run_honest_gate.py --log-dir inspect-logs
