# Literature pipelines

Discovery only. **Nothing here auto-publishes claims.**

See [docs/EDITORIAL_WORKFLOW.md](../docs/EDITORIAL_WORKFLOW.md) and [docs/SOURCE_TIERS.md](../docs/SOURCE_TIERS.md).

## Commands

```bash
# From repo root
pip install -r requirements.txt

# PubMed E-utilities watch (writes pipelines/queue/*.json)
python -m pipelines.src.watch_pubmed --limit 5

# OpenAlex watch
python -m pipelines.src.watch_openalex --limit 5

# Single entity
python -m pipelines.src.watch_pubmed --entity epa_dha --limit 10
```

## Queue format

Each candidate file includes: entity_id, source API, identifiers (PMID/DOI/OpenAlex), title, year, study-type guess, abstract snippet, and `status: candidate`.

Editors promote candidates into `knowledge/` via PR — never by renaming queue files into the package.

## Hybrid AI ingest (GPU machine)

PDF/full-text extraction on local 3×3090 + Gemini grounded verify:

See [hybrid/README.md](hybrid/README.md) and [../docs/AI_PIPELINE.md](../docs/AI_PIPELINE.md).

```bash
pip install -r pipelines/hybrid/requirements.txt
python -m pipelines.hybrid.run_batch --mock
```
