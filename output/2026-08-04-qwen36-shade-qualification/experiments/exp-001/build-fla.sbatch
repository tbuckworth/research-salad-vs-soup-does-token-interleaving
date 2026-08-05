#!/bin/bash
#SBATCH --job-name=q36-build-fla
#SBATCH --partition=compute
#SBATCH --qos=normal
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --output=fla-build-slurm-%j.out
#SBATCH --error=fla-build-slurm-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-04-qwen36-shade-qualification/exp-001
PYTHON=/mnt/nw/home/t.buckworth/propensity-prediction/.venv/bin/python
UV=/mnt/nw/home/t.buckworth/.local/bin/uv
FLA_DIR="$RUN_DIR/runtime-fla-test"
export CUDA_HOME=/usr/local/cuda-12.2
export MAX_JOBS=8
export CAUSAL_CONV1D_FORCE_BUILD=TRUE
export PYTHONPATH="$FLA_DIR:$RUN_DIR/runtime-py314:$RUN_DIR/runtime-packages"

cd "$RUN_DIR"
"$UV" pip install \
  --python "$PYTHON" \
  --target "$FLA_DIR" \
  --no-build-isolation \
  --no-deps \
  ninja==1.13.0 \
  causal-conv1d==1.6.2.post1

"$PYTHON" - <<'PY'
from importlib.metadata import version

import causal_conv1d
import fla

print(
    "FLA_BUILD_PASS",
    {
        name: version(name)
        for name in (
            "causal-conv1d",
            "einops",
            "fla-core",
            "flash-linear-attention",
            "ninja",
        )
    },
)
PY
