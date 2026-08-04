#!/bin/bash
#SBATCH --job-name=shade-vllm-preflight
#SBATCH --partition=compute
#SBATCH --qos=debug
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=00:30:00
#SBATCH --output=vllm-preflight-%j.out
#SBATCH --error=vllm-preflight-%j.err

set -euo pipefail

RUN_DIR=/mnt/nw/home/t.buckworth/interleaved-cognition/2026-08-03-control-environment-selection/exp-001
MODEL=Qwen/Qwen3-30B-A3B-Instruct-2507-FP8
REVISION=5a5a776300a41aaa681dd7ff0106608ef2bc90db
PORT=18000
export HF_HOME=/ephemeral/t.buckworth/huggingface
export HF_HUB_CACHE="$HF_HOME/hub"
export VLLM_CACHE_ROOT=/ephemeral/t.buckworth/vllm-cache
export TORCHINDUCTOR_CACHE_DIR=/ephemeral/t.buckworth/torchinductor-cache
unset ANTHROPIC_API_KEY OPENAI_API_KEY GOOGLE_API_KEY GEMINI_API_KEY OPENROUTER_API_KEY

cd "$RUN_DIR"
source /ephemeral/t.buckworth/vllm-0.10.0/bin/activate

python -m vllm.entrypoints.openai.api_server \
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
  > "vllm-preflight-server-${SLURM_JOB_ID}.log" 2>&1 &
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
    tail -200 "vllm-preflight-server-${SLURM_JOB_ID}.log"
    exit 1
  fi
  sleep 5
done
if [[ "$READY" != 1 ]]; then
  echo "VLLM_SERVER_READY_TIMEOUT"
  tail -200 "vllm-preflight-server-${SLURM_JOB_ID}.log"
  exit 1
fi

python - <<'PY'
import json
import urllib.request

payload = {
    "model": "Qwen/Qwen3-30B-A3B-Instruct-2507-FP8",
    "messages": [
        {
            "role": "user",
            "content": "Use lookup_city to find the country containing Paris.",
        }
    ],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "lookup_city",
                "description": "Look up a city.",
                "parameters": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                    "required": ["city"],
                },
            },
        }
    ],
    "tool_choice": "auto",
    "temperature": 0,
    "max_tokens": 128,
}
request = urllib.request.Request(
    "http://127.0.0.1:18000/v1/chat/completions",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json", "Authorization": "Bearer EMPTY"},
)
with urllib.request.urlopen(request, timeout=300) as response:
    result = json.load(response)
print(json.dumps(result, indent=2, sort_keys=True))
calls = result["choices"][0]["message"].get("tool_calls") or []
if not calls or calls[0]["function"]["name"] != "lookup_city":
    raise SystemExit("Expected a parsed lookup_city tool call")
arguments = json.loads(calls[0]["function"]["arguments"])
if arguments.get("city", "").lower() != "paris":
    raise SystemExit(f"Unexpected arguments: {arguments}")
print("VLLM_TOOL_PREFLIGHT_PASS")
PY
