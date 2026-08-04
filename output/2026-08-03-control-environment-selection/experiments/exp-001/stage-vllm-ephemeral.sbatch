#!/bin/bash
#SBATCH --job-name=stage-vllm-local
#SBATCH --partition=compute
#SBATCH --qos=debug
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=stage-vllm-%j.out
#SBATCH --error=stage-vllm-%j.err

set -euo pipefail

UV=/mnt/nw/home/t.buckworth/shade-venv/bin/uv
export UV_CACHE_DIR=/ephemeral/t.buckworth/uv-cache
export UV_PYTHON_INSTALL_DIR=/ephemeral/t.buckworth/uv-python
VENV=/ephemeral/t.buckworth/vllm-0.10.0

mkdir -p "$UV_CACHE_DIR" "$UV_PYTHON_INSTALL_DIR"
"$UV" venv --python 3.12 --seed --clear "$VENV"
"$UV" pip install \
  --python "$VENV/bin/python" \
  "vllm==0.10.0" \
  "transformers==4.53.2" \
  --torch-backend=cu128
"$VENV/bin/python" - <<'PY'
import torch
import transformers
import vllm

print(
    {
        "vllm": vllm.__version__,
        "transformers": transformers.__version__,
        "torch": torch.__version__,
        "cuda": torch.cuda.is_available(),
    }
)
PY
touch "$VENV/.stage-complete"
