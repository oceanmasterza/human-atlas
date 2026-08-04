# Windows: Ollama + Open WebUI (3× RTX 3090)

This is the **default local profile** for Human Atlas on this PC.

- **Ollama** = inference engine (uses the 3090s)
- **Open WebUI** = optional chat UI for prompt testing
- **`pipelines.hybrid.extract_local`** = production PDF/text → JSON (calls Ollama `/v1`)

Open WebUI does not replace the hybrid pipeline; both should point at the same Ollama server.

## 1. Install Ollama (Windows)

1. Download: https://ollama.com/download/windows  
2. Install and confirm the tray app is running.  
3. In PowerShell:

```bat
ollama --version
curl http://127.0.0.1:11434/api/tags
```

### Multi-GPU

Ollama will use available NVIDIA GPUs automatically. For large models, close other GPU-heavy apps (Chrome hardware decode is fine; games are not).

Optional (advanced): set num GPU layers / keep-alive via a Modelfile after you know which tag you pull.

## 2. Pull a model

### Recommended models for this 3×3090 PC

| Role | Model | Why |
|------|-------|-----|
| Discover | `llama3.1:8b` | Fast triage |
| **Research (default)** | **`deepseek-r1:32b`** | DeepSeek-R1 Distill-Qwen-32B, **chain-of-thought**, Q4_K_M (~20GB) — fits one 3090, much faster than 70B on this box |
| Research (optional) | `deepseek-r1:32b-qwen-distill-q8_0` | Same 32B, Q8 (~35GB) — less quant loss, uses ~2 GPUs |
| Research (slow) | `deepseek-r1:70b` | 70B Q4 (~43GB) — fits 3×24GB on paper but is too slow for batch work here |

```bat
ollama pull deepseek-r1:32b
python -m pipelines.hybrid.models preset deepseek_research
```

**Why not further-quantize 70B?** It is already Q4_K_M. Q3/Q2 hurts CoT more than switching to 32B. Prefer smaller + CoT over aggressive 70B quant.

Start small to validate the pipeline (fits one 3090):

```bat
ollama pull llama3.1:8b
```

Production research model:

```bat
ollama pull deepseek-r1:32b
```

List local tags:

```bat
ollama list
```

## 3. Point Human Atlas at Ollama

```bat
cd C:\Dev\HumanAtlas
copy .env.example .env
```

Edit `.env` so:

```env
LOCAL_LLM_PROVIDER=ollama
LOCAL_LLM_BASE_URL=http://127.0.0.1:11434/v1
LOCAL_LLM_MODEL=llama3.1:8b-instruct-q4_K_M
LOCAL_LLM_API_KEY=ollama
```

Default research role is `deepseek-r1:32b` via `models.yaml` (override with `.env` / CLI if needed).

## 4. Install Open WebUI (optional UI)

**Native pip / venv (this repo):**

```bat
pipelines\hybrid\serve\start_open_webui.bat
```

That starts Open WebUI on **http://127.0.0.1:8081** (8080 is reserved for other apps on this PC) with `OLLAMA_BASE_URL=http://127.0.0.1:11434`.

Manual:

```bat
cd C:\Dev\HumanAtlas
.venvs\open-webui\Scripts\activate
set PORT=8081
set OLLAMA_BASE_URL=http://127.0.0.1:11434
open-webui serve --host 127.0.0.1 --port 8081
```

UI: http://127.0.0.1:8081

Docker (recommended if Docker Desktop + GPU is available):

```bat
docker run -d -p 8081:8080 --add-host=host.docker.internal:host-gateway -v open-webui:/app/backend/data --name open-webui --restart always -e OLLAMA_BASE_URL=http://host.docker.internal:11434 ghcr.io/open-webui/open-webui:main
```

Then in Open WebUI settings → connections, set the Ollama base URL to `http://127.0.0.1:11434` (native) or `http://host.docker.internal:11434` (Docker).

## 5. Checklist script

```bat
cd C:\Dev\HumanAtlas
pip install -r pipelines\hybrid\requirements.txt
python -m pipelines.hybrid.check_stack
python -m pipelines.hybrid.check_stack --live-extract
```

## 6. Live extract (Ollama up)

```bat
python -m pipelines.hybrid.extract_local --input pipelines\hybrid\fixtures\sample_abstract.txt
python -m pipelines.hybrid.run_batch --input pipelines\hybrid\fixtures\sample_abstract.txt --mock-verify
```

`--mock-verify` runs real local extract but skips Gemini until `GEMINI_API_KEY` is set. Full live:

```bat
python -m pipelines.hybrid.run_batch --input pipelines\hybrid\fixtures\sample_abstract.txt
```

## vs WSL + vLLM

| | Ollama + Open WebUI | WSL + vLLM |
|--|---------------------|------------|
| Setup | Fast on Windows | More ops work |
| Prompt testing | Excellent (UI) | API only |
| Overnight PDF throughput | Good | Usually better |
| Tensor-parallel control | Limited | Strong (`--tensor-parallel-size 3`) |

Use Ollama day-to-day; consider vLLM later if queue depth demands it. See [README.md](README.md) (vLLM) and [../../docs/AI_PIPELINE.md](../../docs/AI_PIPELINE.md).
