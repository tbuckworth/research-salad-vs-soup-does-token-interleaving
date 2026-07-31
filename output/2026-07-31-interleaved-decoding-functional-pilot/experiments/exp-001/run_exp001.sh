#!/usr/bin/env bash
set -euo pipefail

experiment_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$experiment_dir"

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export TOKENIZERS_PARALLELISM=false
export CUBLAS_WORKSPACE_CONFIG=:4096:8

# SIGTERM is caught by run_exp001.py so a timed-out run still writes the
# partial metrics.json and closes run.log cleanly.
exec timeout --signal=TERM --kill-after=30s 3600s python3 run_exp001.py
