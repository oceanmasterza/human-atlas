# Google Workspace / Gemini as the Human Atlas information checker

Local models (discover + research) are **swappable**. The checker is always **Google**.

```text
PubMed/OpenAlex watch  ─┐
PDF / text corpus        ├─► [1 discover: LOCAL model] ─► [2 research: LOCAL model]
Open WebUI / Ollama     ─┘              │                         │
                                        └────────────┬────────────┘
                                                     ▼
                                      [3 google_check: Gemini API]
                                                     │
                                                     ▼
                                      [4 atlas_queue → data/drafts]
                                                     │
                                                     ▼
                                      Human PR → knowledge/package.json
```

## Swap local models anytime

```bat
REM Show active endpoints
python -m pipelines.hybrid.models show

REM Set research gruntwork model
python -m pipelines.hybrid.models set research llama3.3:70b-instruct-q4_K_M

REM Or apply a preset from models.yaml
python -m pipelines.hybrid.models preset heavy_70b

REM Or one-off for a single run (does not edit models.yaml)
python -m pipelines.hybrid.run_pipeline --mock --research-model deepseek-r1:32b --discover-model llama3.1:8b
```

Config file: `pipelines/hybrid/models.yaml`  
Env overrides: `LOCAL_LLM_MODEL_DISCOVER`, `LOCAL_LLM_MODEL_RESEARCH`, or `LOCAL_LLM_MODEL` (all roles).

Open WebUI can load any Ollama tag you like for interactive testing; batch jobs use whatever role→model mapping is active above.

## Google checker (Workspace)

1. Create an API key in [Google AI Studio](https://aistudio.google.com/) **or** use Vertex AI under your Workspace Cloud project (enterprise data handling).
2. Put it in `.env`:

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Use a stronger model for hard checks if you prefer, e.g. `gemini-2.5-pro`.

3. Run live verify (no `--mock-verify`):

```bat
python -m pipelines.hybrid.run_pipeline --input pipelines\hybrid\fixtures\sample_abstract.txt
```

Gemini uses Google Search grounding when the SDK/model supports it, to confirm numbers/citations against the live web.

## Full pipeline commands

```bat
REM Mock everything (no Ollama / no Google key)
python -m pipelines.hybrid.run_pipeline --mock

REM Local models live, Google mocked
python -m pipelines.hybrid.run_pipeline --mock-verify --input pipelines\hybrid\fixtures\sample_abstract.txt

REM Full path → queue → draft pack for Human Atlas review
python -m pipelines.hybrid.run_pipeline --input-dir data\raw_pdfs
python -m pipelines.hybrid.promote_draft --queue-file pipelines\queue\hybrid_....json
```

`promote_draft` never writes `knowledge/package.json`. Humans merge drafts after editorial review.
