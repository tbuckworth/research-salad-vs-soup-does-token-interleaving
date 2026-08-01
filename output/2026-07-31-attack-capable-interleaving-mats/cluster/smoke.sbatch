#!/bin/bash
#SBATCH --partition=compute
#SBATCH --qos=debug
#SBATCH --gres=gpu:1
#SBATCH --time=00:02:00
#SBATCH --job-name=interleave-smoke
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --chdir=/mnt/nw/home/t.buckworth/researcher-runs/2026-07-31-attack-capable-interleaving-mats/cluster
#SBATCH --output=logs/slurm-%j.out
#SBATCH --error=logs/slurm-%j.err

set -euo pipefail

export PYTHONUNBUFFERED=1
export HF_HOME=/ephemeral/$USER/hf
mkdir -p "$HF_HOME"

echo "hostname=$(hostname)"
echo "cuda_visible_devices=${CUDA_VISIBLE_DEVICES:-unset}"
nvidia-smi -L
source ~/venv/bin/activate
python -u -c 'import torch; print({"torch": torch.__version__, "cuda": torch.cuda.is_available(), "device_count": torch.cuda.device_count(), "device": torch.cuda.get_device_name(0)}); assert torch.cuda.is_available() and torch.cuda.device_count() == 1'
echo "SMOKE_PASS"
