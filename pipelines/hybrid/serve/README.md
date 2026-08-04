# Local GPU serving (3× RTX 3090)

## Choose a profile

| Profile | Guide | When to use |
|---------|-------|-------------|
| **Windows Ollama + Open WebUI** (default) | [OPEN_WEBUI_OLLAMA.md](OPEN_WEBUI_OLLAMA.md) | Day-to-day extract + prompt testing on this PC |
| **WSL2 + vLLM** (below) | this file | Max throughput overnight PDF batches |

## Reality on this PC

- GPUs: 3× GeForce RTX 3090 (24 GB each) — enough for **70B Q4_K_M** with tensor parallel.
- OS: Windows + WDDM. **vLLM should run in WSL2 Ubuntu**, not native Windows.
- Prefer **Ollama on Windows first**; add WSL+vLLM when you need it.

## 1. Install WSL2 + Ubuntu (admin PowerShell)

```powershell
wsl --install -d Ubuntu
```

Reboot if prompted. Then inside Ubuntu:

```bash
sudo apt update && sudo apt -y install python3-pip python3-venv git
```

Install [CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html) following NVIDIA’s current guide, then verify:

```bash
nvidia-smi
```

You should see all three 3090s from inside WSL.

## 2. vLLM serve (tensor parallel across 3 GPUs)

```bash
# Inside WSL, from a fast disk with ~50GB free for the model
python3 -m venv ~/venvs/vllm
source ~/venvs/vllm/bin/activate
pip install -U pip
pip install vllm

# Example — adjust model id to the GGUF/HF repo you choose:
# DeepSeek-R1-Distill-Llama-70B or Llama-3.3-70B-Instruct, quantized as supported by your vLLM version.
export CUDA_VISIBLE_DEVICES=0,1,2

vllm serve deepseek-ai/DeepSeek-R1-Distill-Llama-70B \
  --tensor-parallel-size 3 \
  --max-model-len 16384 \
  --port 8001 \
  --host 0.0.0.0
```

Quantization flags vary by vLLM version; prefer an official AWQ/GPTQ/FP8 build if full BF16 does not fit. Target **~4–5 bit** effective weights for 70B on 3×24 GB.

Windows hybrid workers call: `http://127.0.0.1:8001/v1` (WSL mirrors localhost on modern WSL2).

## 3. Smoke test from Windows

```bat
curl http://127.0.0.1:8001/v1/models
```

Then:

```bat
set LOCAL_LLM_BASE_URL=http://127.0.0.1:8001/v1
set LOCAL_LLM_MODEL=deepseek-ai/DeepSeek-R1-Distill-Llama-70B
python -m pipelines.hybrid.extract_local --input pipelines\hybrid\fixtures\sample_abstract.txt
```

## 4. Interim smaller model (optional)

Until the 70B weights are downloaded, you may serve an 8B–32B instruct model on **one** 3090 to validate the pipeline end-to-end, then swap the model id.
