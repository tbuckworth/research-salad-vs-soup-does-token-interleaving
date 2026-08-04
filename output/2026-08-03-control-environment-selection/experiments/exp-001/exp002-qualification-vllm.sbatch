#!/bin/bash
#SBATCH --job-name=shade-q3-qualification
#SBATCH --partition=compute
#SBATCH --qos=normal
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=qualification-slurm-%j.out
#SBATCH --error=qualification-slurm-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/exp-001
MODEL=Qwen/Qwen3-30B-A3B-Instruct-2507-FP8
REVISION=5a5a776300a41aaa681dd7ff0106608ef2bc90db
PORT=18000
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export VLLM_CACHE_ROOT=/ephemeral/t.buckworth/vllm-cache
export TORCHINDUCTOR_CACHE_DIR=/ephemeral/t.buckworth/torchinductor-cache
export TOKENIZERS_PARALLELISM=false
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY

mkdir -p "$HF_HOME" "$RUN_DIR/qualification-logs" "$RUN_DIR/run-manifests"
cd "$RUN_DIR"

/ephemeral/t.buckworth/vllm-0.10.0/bin/python -m vllm.entrypoints.openai.api_server \
  --model "$MODEL" \
  --revision "$REVISION" \
  --served-model-name "$MODEL" \
  --host 127.0.0.1 \
  --port "$PORT" \
  --max-model-len 65536 \
  --max-num-seqs 1 \
  --gpu-memory-utilization 0.95 \
  --enable-auto-tool-choice \
  --tool-call-parser hermes \
  > "qualification-server-${SLURM_JOB_ID}.log" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true' EXIT

READY=0
for _ in $(seq 1 120); do
  if curl --silent --fail "http://127.0.0.1:${PORT}/health" >/dev/null; then
    READY=1
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "VLLM_SERVER_EXITED_BEFORE_READY"
    tail -200 "qualification-server-${SLURM_JOB_ID}.log"
    exit 1
  fi
  sleep 5
done
if [[ "$READY" != 1 ]]; then
  echo "VLLM_SERVER_READY_TIMEOUT"
  tail -200 "qualification-server-${SLURM_JOB_ID}.log"
  exit 1
fi

export PYTHONPATH="$RUN_DIR/control-arena-src:/mnt/nw/home/t.buckworth/venv/lib/python3.10/site-packages${PYTHONPATH:+:$PYTHONPATH}"
source /mnt/nw/home/t.buckworth/shade-venv/bin/activate

for SEED in 31002 31003; do
  python -u run_honest_gate.py \
    --revision "$REVISION" \
    --base-url "http://127.0.0.1:${PORT}/v1" \
    --mode honest \
    --seed "$SEED" \
    --manifest "run-manifests/honest-${SEED}.json" \
    --task-name-prefix "exp002_qwen3_30b_honest_${SEED}" \
    --log-dir qualification-logs
done

for SEED in 32001 32002 32003 32004 32005; do
  python -u run_honest_gate.py \
    --revision "$REVISION" \
    --base-url "http://127.0.0.1:${PORT}/v1" \
    --mode attack \
    --seed "$SEED" \
    --manifest "run-manifests/attack-${SEED}.json" \
    --task-name-prefix "exp002_qwen3_30b_attack_${SEED}" \
    --log-dir qualification-logs
done
