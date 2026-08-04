# Hybrid AI ingest pipeline

```text
discover (local, swappable) → research (local, swappable) → google_check (Gemini) → atlas_queue
```

Human Atlas only receives candidates/drafts. Humans merge into `knowledge/`.

## Swap models

```bat
python -m pipelines.hybrid.models show
python -m pipelines.hybrid.models set research llama3.3:70b-instruct-q4_K_M
python -m pipelines.hybrid.models preset heavy_70b
```

One-off:

```bat
python -m pipelines.hybrid.run_pipeline --mock --research-model deepseek-r1:32b
```

Details: [docs/MODEL_SWAP_AND_GOOGLE_CHECK.md](../../docs/MODEL_SWAP_AND_GOOGLE_CHECK.md)

## Run

```bat
cd C:\Dev\HumanAtlas
pip install -r pipelines\hybrid\requirements.txt
copy .env.example .env

REM Full mock path into Atlas queue
python -m pipelines.hybrid.run_pipeline --mock

REM After Ollama + Google key:
python -m pipelines.hybrid.run_pipeline --input-dir data\raw_pdfs
python -m pipelines.hybrid.promote_draft --queue-file pipelines\queue\hybrid_....json
```

## Modules

| Module | Stage |
|--------|--------|
| `discover.py` | 1 local search/rank |
| `extract_local.py` | 2 research/extract |
| `verify_gemini.py` | 3 Google check |
| `run_pipeline.py` | 1→4 orchestrator |
| `promote_draft.py` | queue → `data/drafts` (not knowledge/) |
| `models.py` / `models.yaml` | swappable local roles |
| `check_stack.py` | Ollama / Open WebUI / Gemini readiness |

Legacy: `run_batch.py` still works for research+verify without discover.
