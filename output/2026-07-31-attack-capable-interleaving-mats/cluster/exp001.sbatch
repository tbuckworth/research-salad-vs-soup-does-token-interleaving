#!/bin/bash
#SBATCH --job-name=ic-qwen14b-qual
#SBATCH --partition=compute
#SBATCH --qos=debug
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=01:55:00

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-07-31-attack-capable-interleaving-mats/exp-001
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export TOKENIZERS_PARALLELISM=false
export CUBLAS_WORKSPACE_CONFIG=:4096:8

mkdir -p "$HF_HOME" "$RUN_DIR/results"
cd "$RUN_DIR"
source /mnt/nw/home/t.buckworth/venv/bin/activate

python -u run_qualification.py \
  --manifest task_manifest.json \
  --output-dir results
