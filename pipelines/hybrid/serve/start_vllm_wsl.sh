#!/usr/bin/env bash
# Run inside WSL after vLLM is installed. Edit MODEL to match your weights.
set -euo pipefail

MODEL="${LOCAL_LLM_MODEL:-deepseek-ai/DeepSeek-R1-Distill-Llama-70B}"
PORT="${LOCAL_LLM_PORT:-8001}"
TP="${TENSOR_PARALLEL_SIZE:-3}"

export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0,1,2}"

echo "Starting vLLM: model=$MODEL tp=$TP port=$PORT gpus=$CUDA_VISIBLE_DEVICES"
exec vllm serve "$MODEL" \
  --tensor-parallel-size "$TP" \
  --max-model-len "${MAX_MODEL_LEN:-16384}" \
  --port "$PORT" \
  --host 0.0.0.0
