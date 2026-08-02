# Governance

Human Atlas is intended to operate as an open-source project with a non-profit posture: public knowledge, no advertising, and conflict-of-interest controls.

## Roles

- **Maintainers** — repository access, release tagging, final merge authority on `accepted` claims
- **Editors** — review evidence claims, assign grades, resolve `contested` items
- **Contributors** — propose entities, sources, pipeline improvements, and client code
- **Advisors** (optional, informal at first) — domain experts who review high-impact claim sets

## Decision rules

- Schema changes require maintainer approval and a knowledge major/minor bump as appropriate
- Promoting a claim to `accepted` requires editorial review beyond the original author
- Pipeline automation may enqueue candidates; it may not change claim status
- Withdrawn or corrected claims remain visible with history

## Releases

Knowledge is versioned independently of application code (`knowledge/VERSION`). Application releases pin a knowledge version.

## Future legal entity

A formal non-profit or fiscal host may be established later. Until then, these policies apply to all contributors and official distributions.
