# Editorial Workflow

Automate discovery. Humans accept truth.

## Claim lifecycle

```text
candidate (pipeline) → draft → emerging | accepted | contested → withdrawn
```

1. **Candidate** — literature watch deposits a paper/abstract into `pipelines/queue/`. Not part of the published graph.
2. **Draft** — editor links the source to a proposed `EvidenceClaim` in a PR.
3. **Emerging** — human evidence exists but is limited (small trials, inconsistent results, narrow populations).
4. **Accepted** — high-confidence claim for educational purposes: typically systematic review/meta-analysis, strong guidelines, or large consistent RCTs. Requires a second reviewer.
5. **Contested** — high-quality sources disagree; both sides cited.
6. **Withdrawn** — superseded by better evidence, retraction, or error. Record remains with reason and timestamp.

## Review checklist

- [ ] Identifiers present (PMID and/or DOI)
- [ ] Study type classified correctly
- [ ] Evidence grade matches source tier rules ([SOURCE_TIERS.md](SOURCE_TIERS.md))
- [ ] Population and context noted
- [ ] Dose/timing/cofactors filled when the source supports them
- [ ] Contraindications/interactions noted or explicitly marked unknown
- [ ] Composition facts are not labeled as efficacy claims
- [ ] Medical disclaimer boundaries respected (no diagnose/treat language)
- [ ] COI disclosed by author and reviewers

## Conflict detection

When a new high-grade source appears to contradict an `accepted` claim, open a review issue, set the claim to `contested` if unresolved within one release cycle, and document the conflicting source IDs.

## AI assistance

AI may draft summaries and suggest grades. AI must not silently promote claim status. Final acceptance is human.

### Hybrid pipeline (swappable local + Google checker)

See [AI_PIPELINE.md](AI_PIPELINE.md) and [MODEL_SWAP_AND_GOOGLE_CHECK.md](MODEL_SWAP_AND_GOOGLE_CHECK.md).

1. **Discover** — local model ranks new literature (`pipelines.hybrid.discover`)
2. **Research** — local model (any Ollama/vLLM tag you choose) extracts claims
3. **Google check** — Gemini API (Workspace/AI Studio) confirms with search grounding
4. **Atlas queue / drafts** — `pipelines/queue` + `data/drafts`; humans promote to `knowledge/`

Swap gruntwork model anytime: `python -m pipelines.hybrid.models set research <tag>`

Mock mode (`--mock`) exercises this path without GPUs or API keys.
