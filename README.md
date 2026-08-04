# Human Atlas

**The complete map of human health.**

Human Atlas is an open-source knowledge engine: a versioned, citable graph of biology, interventions, and evidence. Web apps, mobile apps, and AI assistants are **clients** of this engine—not the source of truth.

> Educational only. Not medical advice. See [MEDICAL_DISCLAIMER.md](MEDICAL_DISCLAIMER.md).

## Principles

- **Scientific & transparent** — every efficacy claim carries an evidence grade and citations
- **Open source** — Apache 2.0
- **Non-commercial posture** — no ads, no sponsored recommendations ([CONFLICT_OF_INTEREST.md](CONFLICT_OF_INTEREST.md))
- **Biology-first** — foods and supplements hang off processes and goals, not alphabetical marketing pages
- **Human-gated truth** — literature pipelines discover candidates; people accept claims

## Repository layout

| Path | Purpose |
|------|---------|
| `knowledge/` | Curated entities, claims, sources, meals |
| `data/human_atlas.db` | SQLite runtime database (generated) |
| `schema/` | JSON Schema for knowledge files |
| `pipelines/` | PubMed/OpenAlex auto-update + hybrid AI |
| `apps/api` | API + DB + auto-update triggers |
| `apps/web` | Searchable GUI |
| `docs/` | Mission, governance, AI pipeline |
| `scripts/` | Validate + seed DB |

## Run GUI + API + database

```bat
cd C:\Dev\HumanAtlas
pip install -r requirements.txt
python scripts\seed_database.py --force
cd apps\api
uvicorn main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000/**

- Search foods, goals, claims, meals
- Browse latest medical literature (PubMed + OpenAlex)
- Add foods / goals / meals into the database
- Button: **Search recent medical literature**

API docs: http://127.0.0.1:8000/docs

### Auto literature search (CLI)

```bat
python pipelines\src\auto_update.py --days 45 --limit 2
```

### Validate curated package

```bat
python scripts\validate_knowledge.py
```

## Hybrid AI (GPU machine)

Swappable local discover + research models, Google Gemini checker — see [docs/AI_PIPELINE.md](docs/AI_PIPELINE.md) and [docs/MODEL_SWAP_AND_GOOGLE_CHECK.md](docs/MODEL_SWAP_AND_GOOGLE_CHECK.md).

```bat
python -m pipelines.hybrid.models show
python -m pipelines.hybrid.run_pipeline --mock
```

## Knowledge version

See `knowledge/VERSION` and `knowledge/CHANGELOG.md`.
