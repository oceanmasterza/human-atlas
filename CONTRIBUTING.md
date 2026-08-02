# Contributing to Human Atlas

Thank you for helping build an open, evidence-based health knowledge engine.

Please read [MEDICAL_DISCLAIMER.md](MEDICAL_DISCLAIMER.md) and [CONFLICT_OF_INTEREST.md](CONFLICT_OF_INTEREST.md) before contributing.

## What to contribute

1. **Knowledge** — entities (processes, foods, supplements, lifestyle interventions, goals) and `EvidenceClaim` records with citations.
2. **Sources** — peer-reviewed papers, systematic reviews, and clinical guidelines with stable identifiers (PMID, DOI).
3. **Pipelines** — literature watch, classification, and review-queue tooling.
4. **Engine / clients** — read API and future apps that **consume** knowledge; they must not hard-code health claims.

## Evidence rules

- Prefer human evidence. Mechanistic or animal data may support context but must not alone justify an `accepted` claim.
- Every efficacy claim needs: statement, subject/object links, evidence grade, citations, review metadata, and status.
- Separate **composition facts** (e.g. DHA content of salmon) from **efficacy claims** (e.g. EPA/DHA and triglycerides).
- Do not auto-publish pipeline candidates. Humans accept or reject truth.
- When evidence conflicts, mark claims `contested` and document both sides.
- Withdrawn claims stay in the graph with history; do not silently delete them.

## Workflow

1. Open an issue describing the entity or claim you want to add or change.
2. Add or update YAML under `knowledge/` and matching entries under `knowledge/sources/`.
3. Run local validation: `python scripts/validate_knowledge.py`
4. Open a pull request. CI must pass schema validation.
5. For status changes to `accepted`, expect editorial review (see [docs/EDITORIAL_WORKFLOW.md](docs/EDITORIAL_WORKFLOW.md)).

## Coding standards

- Keep health content in `knowledge/`, never buried only in UI copy.
- Prefer boring, durable tooling (Python, JSON Schema, Postgres later).
- No ads, tracking for ad targeting, or sponsored ranking logic.

## License

Contributions are licensed under the Apache License 2.0.
