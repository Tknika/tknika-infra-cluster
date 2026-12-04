#!/bin/bash
# LLM inference benchmark for proxmox-gpu (2x RTX PRO 6000 Blackwell), run inside LXC gpu-bench.
#
#   ./run-bench.sh                 all scenarios
#   ./run-bench.sh gptoss-tp1 ...  only the named scenarios
#   DRY_RUN=1 ./run-bench.sh       print what would run
#   WL=chat CONC="1 8" ./run-bench.sh gptoss-tp1   only some workloads / concurrencies
#   RESULTS=/opt/bench/results/<run> ...           append to an existing run (default: new dir)
#
# For each scenario: start `vllm serve`, wait until healthy, warm up, run `vllm bench serve`
# over every workload x concurrency, stop the server. Results: $RESULTS/<scenario>/*.json
set -euo pipefail

VENV=/opt/vllm
export HF_HOME=/models/hf
export HF_HUB_OFFLINE=1                     # models are pre-downloaded; never fetch during a run
RESULTS=${RESULTS:-/opt/bench/results/$(date +%Y%m%d-%H%M)}
PORT=8000
HEALTH_TIMEOUT=1800                         # s to wait for a server to load the model

# Workloads: name input_tokens output_tokens
WORKLOADS=(
  "chat 1024 1024"
  "longctx 8192 1024"
)
CONCURRENCY=(1 8 32 128 256)
# Optional filters
if [ -n "${WL:-}" ]; then
  sel=(); for w in "${WORKLOADS[@]}"; do [[ " $WL " == *" ${w%% *} "* ]] && sel+=("$w"); done; WORKLOADS=("${sel[@]}")
fi
[ -n "${CONC:-}" ] && read -r -a CONCURRENCY <<< "$CONC"
num_prompts() { local c=$1; local n=$((c * 4)); [ "$n" -lt 16 ] && n=16; echo "$n"; }

# Scenarios: name | CUDA_VISIBLE_DEVICES | model | extra env | vllm serve args
COMMON="--max-model-len 16384 --max-num-seqs 256 --gpu-memory-utilization 0.92"
NEMO_ENV="VLLM_FLOAT32_MATMUL_PRECISION=high"
NEMO_ARGS="--kv-cache-dtype fp8 --mamba-ssm-cache-dtype float32 --trust-remote-code"
SCENARIOS=(
  "gptoss-tp1   | 0   | openai/gpt-oss-120b                            |           | $COMMON --tensor-parallel-size 1"
  "gptoss-tp2   | 0,1 | openai/gpt-oss-120b                            |           | $COMMON --tensor-parallel-size 2"
  "gptoss-dp2   | 0,1 | openai/gpt-oss-120b                            |           | $COMMON --data-parallel-size 2"
  "nemotron-tp1 | 0   | nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-NVFP4 | $NEMO_ENV | $COMMON $NEMO_ARGS --tensor-parallel-size 1"
  "nemotron-tp2 | 0,1 | nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-NVFP4 | $NEMO_ENV | $COMMON $NEMO_ARGS --tensor-parallel-size 2"
)

trim() { local s="$*"; s="${s#"${s%%[![:space:]]*}"}"; echo "${s%"${s##*[![:space:]]}"}"; }
log() { echo "[$(date +%T)] $*" | tee -a "$RESULTS/run.log"; }

wait_gpus_free() {  # until no process holds GPU memory (previous server fully gone)
  for _ in $(seq 1 120); do
    [ -z "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)" ] && return 0
    sleep 2
  done
  log "WARNING: GPUs still busy after 240 s"
}

stop_server() {
  [ -n "${SERVER_PID:-}" ] || return 0
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
  SERVER_PID=
  wait_gpus_free
}
trap stop_server EXIT

run_scenario() {
  local name=$1 gpus=$2 model=$3 env=$4 args=$5
  local dir="$RESULTS/$name"; mkdir -p "$dir"
  log "=== $name: $model on GPU(s) $gpus :: $args"
  if [ -n "${DRY_RUN:-}" ]; then
    echo "  env CUDA_VISIBLE_DEVICES=$gpus $env vllm serve $model --port $PORT $args"
    for w in "${WORKLOADS[@]}"; do read -r wn il ol <<< "$w"; for c in "${CONCURRENCY[@]}"; do
      echo "  vllm bench serve $wn in=$il out=$ol concurrency=$c prompts=$(num_prompts "$c")"; done; done
    return
  fi

  # shellcheck disable=SC2086
  env CUDA_VISIBLE_DEVICES="$gpus" $env "$VENV/bin/vllm" serve "$model" --port "$PORT" $args \
    > "$dir/server.log" 2>&1 &
  SERVER_PID=$!
  local t0=$SECONDS
  until curl -sf "http://127.0.0.1:$PORT/health" >/dev/null; do
    if ! kill -0 "$SERVER_PID" 2>/dev/null; then log "FAILED: server died (see $dir/server.log)"; tail -20 "$dir/server.log" | tee -a "$RESULTS/run.log"; SERVER_PID=; return 1; fi
    if [ $((SECONDS - t0)) -gt $HEALTH_TIMEOUT ]; then log "FAILED: not healthy after ${HEALTH_TIMEOUT}s"; stop_server; return 1; fi
    sleep 5
  done
  log "server ready in $((SECONDS - t0)) s"
  nvidia-smi --query-gpu=index,memory.used,memory.total,power.draw --format=csv > "$dir/gpu-after-load.csv"

  # Warm-up (not saved): compiles graphs, fills caches
  "$VENV/bin/vllm" bench serve --backend vllm --model "$model" --port "$PORT" \
    --dataset-name random --random-input-len 1024 --random-output-len 128 \
    --num-prompts 32 --max-concurrency 32 --ignore-eos > "$dir/warmup.log" 2>&1 || true

  for w in "${WORKLOADS[@]}"; do
    read -r wn il ol <<< "$w"
    for c in "${CONCURRENCY[@]}"; do
      local np; np=$(num_prompts "$c")
      log "  $name $wn in=$il out=$ol c=$c n=$np"
      "$VENV/bin/vllm" bench serve --backend vllm --model "$model" --port "$PORT" \
        --dataset-name random --random-input-len "$il" --random-output-len "$ol" \
        --num-prompts "$np" --max-concurrency "$c" --ignore-eos \
        --percentile-metrics ttft,tpot,itl,e2el --metric-percentiles 50,99 \
        --save-result --result-dir "$dir" --result-filename "${wn}-c${c}.json" \
        --metadata scenario="$name" gpus="$gpus" workload="$wn" \
        > "$dir/${wn}-c${c}.log" 2>&1 || log "  FAILED: $wn c=$c (see $dir/${wn}-c${c}.log)"
    done
  done
  stop_server
}

mkdir -p "$RESULTS"
{
  echo "date: $(date -Is)"
  echo "host: $(hostname)"
  "$VENV/bin/python" -c 'import vllm, torch; print("vllm:", vllm.__version__); print("torch:", torch.__version__, "cuda", torch.version.cuda)' || true
  nvidia-smi --query-gpu=index,name,driver_version,memory.total,power.limit,pcie.link.gen.max,pcie.link.width.max --format=csv || true
} > "$RESULTS/env.txt" 2>&1
log "results in $RESULTS"

wait_gpus_free
for s in "${SCENARIOS[@]}"; do
  IFS='|' read -r name gpus model env args <<< "$s"
  name=$(trim "$name"); gpus=$(trim "$gpus"); model=$(trim "$model"); env=$(trim "$env"); args=$(trim "$args")
  if [ $# -gt 0 ] && [[ ! " $* " == *" $name "* ]]; then continue; fi
  run_scenario "$name" "$gpus" "$model" "$env" "$args" || log "scenario $name skipped after failure"
done
log "done"
