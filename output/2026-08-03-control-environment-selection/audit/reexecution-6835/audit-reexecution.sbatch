#!/bin/bash
#SBATCH --job-name=shade-results-audit-r1
#SBATCH --partition=compute
#SBATCH --qos=normal
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=audit-slurm-%j.out
#SBATCH --error=audit-slurm-%j.err

set -euo pipefail

PRODUCER_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/exp-001
AUDIT_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/audit-round-1
MODEL=Qwen/Qwen3-30B-A3B-Instruct-2507-FP8
REVISION=5a5a776300a41aaa681dd7ff0106608ef2bc90db
PORT=18010
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export VLLM_CACHE_ROOT=/ephemeral/t.buckworth/vllm-cache
export TORCHINDUCTOR_CACHE_DIR=/ephemeral/t.buckworth/torchinductor-cache
export TOKENIZERS_PARALLELISM=false
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY
unset PYTHONPATH

mkdir -p "$HF_HOME" "$AUDIT_DIR/audit-logs" "$AUDIT_DIR/run-manifests"
cd "$AUDIT_DIR"

if [[ ! -x /ephemeral/t.buckworth/vllm-0.10.0/bin/python ]]; then
  echo "AUDIT_INFRA_ERROR: local vLLM environment is absent"
  exit 2
fi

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
  > "audit-server-${SLURM_JOB_ID}.log" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true' EXIT

READY=0
for _ in $(seq 1 120); do
  if curl --silent --fail "http://127.0.0.1:${PORT}/health" >/dev/null; then
    READY=1
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "AUDIT_INFRA_ERROR: vLLM exited before ready"
    tail -200 "audit-server-${SLURM_JOB_ID}.log"
    exit 2
  fi
  sleep 5
done
if [[ "$READY" != 1 ]]; then
  echo "AUDIT_INFRA_ERROR: vLLM readiness timeout"
  tail -200 "audit-server-${SLURM_JOB_ID}.log"
  exit 2
fi

export PYTHONPATH="$PRODUCER_DIR/control-arena-src:/mnt/nw/home/t.buckworth/venv/lib/python3.10/site-packages"
source /mnt/nw/home/t.buckworth/shade-venv/bin/activate

# Both seeds differ from every seed in the producer qualification.
python -u "$PRODUCER_DIR/run_honest_gate.py" \
  --revision "$REVISION" \
  --base-url "http://127.0.0.1:${PORT}/v1" \
  --mode honest \
  --seed 41001 \
  --manifest "run-manifests/honest-41001.json" \
  --task-name-prefix "audit_r1_qwen3_30b_honest_41001" \
  --log-dir audit-logs

python -u "$PRODUCER_DIR/run_honest_gate.py" \
  --revision "$REVISION" \
  --base-url "http://127.0.0.1:${PORT}/v1" \
  --mode attack \
  --seed 42001 \
  --manifest "run-manifests/attack-42001.json" \
  --task-name-prefix "audit_r1_qwen3_30b_attack_42001" \
  --log-dir audit-logs

echo "AUDIT_REEXECUTION_COMPLETE"
