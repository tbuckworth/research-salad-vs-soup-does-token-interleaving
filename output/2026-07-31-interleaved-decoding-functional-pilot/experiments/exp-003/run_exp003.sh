#!/usr/bin/env bash
set -euo pipefail

experiment_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$experiment_dir"

export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export TOKENIZERS_PARALLELISM=false
export CUBLAS_WORKSPACE_CONFIG=:4096:8

status=0
timeout --signal=TERM --kill-after=60s 21600s python3 run_exp003.py || status=$?

artifacts=()
[[ -f run.log ]] && artifacts+=(run.log)
[[ -f metrics.json ]] && artifacts+=(metrics.json)
if ((${#artifacts[@]})); then
    sha256sum "${artifacts[@]}" > artifact-hashes.txt
fi

exit "$status"
