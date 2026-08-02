# Human Atlas Knowledge Package

Versioned source of truth for entities, evidence claims, and citations.

- `VERSION` — semver for this package (`0.1.0`)
- `CHANGELOG.md` — human-readable release notes
- `package.json` — canonical graph (validated by `schema/knowledge.schema.json`)

Regenerate the seed from the builder (maintainers only; prefer editing package + PR normally):

```bash
python scripts/build_seed.py
python scripts/validate_knowledge.py
```

Clients should pin `package_version` and treat withdrawn claims as historical record.
