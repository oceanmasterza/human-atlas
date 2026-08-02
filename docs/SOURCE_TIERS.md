# Trusted Source Tiers

Ingest and grading priority for Human Atlas.

## Tiers (highest first)

| Tier | Type | Typical max claim status |
|------|------|--------------------------|
| 1 | Systematic reviews / meta-analyses (e.g. Cochrane, major journals) | `accepted` |
| 2 | Clinical practice guidelines (WHO, AHA/ACC, NICE, specialty societies) | `accepted` |
| 3 | Large human RCTs | `accepted` or `emerging` |
| 4 | Smaller human trials | `emerging` |
| 5 | High-quality observational cohorts | `emerging` (label as observational) |
| 6 | Mechanistic / animal / in vitro | supporting context only — never sole basis for `accepted` |

## Identifier stack

- PubMed / MEDLINE (PMID), Europe PMC
- Crossref DOI
- OpenAlex (discovery graph)
- Semantic Scholar (optional discovery)
- ClinicalTrials.gov (ongoing trial awareness)
- USDA FoodData Central (composition facts only — not efficacy)

## Evidence grades (stored on claims)

| Grade | Meaning |
|-------|---------|
| `systematic_review` | Systematic review or meta-analysis of human studies |
| `guideline` | Recognized clinical practice guideline |
| `rct_large` | Large randomized controlled trial(s) |
| `rct_small` | Smaller or limited RCTs |
| `observational` | Cohort / case-control / cross-sectional human data |
| `mechanistic` | Animal, cell, or pathway rationale |
| `insufficient` | Hype or theory without adequate human evidence |

## Separating fact types

- **Composition / exposure facts** — nutrient content, typical dietary patterns (not graded as efficacy)
- **Efficacy claims** — intervention associated with outcome/process change (must have grade + citations)
