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
| `knowledge/` | Curated entities, claims, sources (semver'd) |
| `schema/` | JSON Schema for all knowledge files |
| `pipelines/` | PubMed / OpenAlex watch → review queue |
| `apps/api` | Read API over the knowledge graph |
| `apps/web` | Future reference client (placeholder) |
| `docs/` | Mission, governance, editorial workflow |
| `scripts/` | Validation and release helpers |

## Quick start

```bash
# Validate knowledge against schema
pip install -r requirements.txt
python scripts/validate_knowledge.py

# Run literature watch (writes candidates to pipelines/queue)
python -m pipelines.src.watch_pubmed --limit 5

# Run the read API
cd apps/api && pip install -r requirements.txt && uvicorn main:app --reload
```

## Knowledge version

See `knowledge/VERSION` and `knowledge/CHANGELOG.md`. Clients should pin a knowledge release.

## Status

Foundation phase: schema, seed graph, validation CI, literature watch stub, and read API. User-facing product UI and regional purchasing come later.
