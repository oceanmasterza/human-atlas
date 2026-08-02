# Human Atlas clients

Apps are **clients of the knowledge engine**. They must not hard-code health claims.

## Status

| Client | Status |
|--------|--------|
| [`../api`](../api) | Read API available (Phase 3) |
| `web/` | Placeholder — education-first reference UI (Phase 4) |
| `mobile/` | Deferred — share the same API |
| Meal builder | Deferred — consumes graph relations |
| Regional purchasing | Deferred — locale packs; never alters evidence grades |

## Phase 4 web client (planned)

1. Search/browse processes, interventions, claims, citations
2. Goal / problem explorers (educational maps, not diagnoses)
3. Clear evidence grades and disclaimer on every surface
4. Pin a `knowledge_version` from the API

Do not start UI polish until the seed graph and editorial pipeline are reviewed in use.
