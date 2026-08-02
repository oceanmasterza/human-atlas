# Human Atlas Knowledge API

Read-only FastAPI service over `knowledge/package.json`.

```bash
# from repo root
pip install -r apps/api/requirements.txt
uvicorn apps.api.main:app --reload --app-dir .
# or:
cd apps/api && uvicorn main:app --reload
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness + knowledge version |
| GET | `/disclaimer` | Medical disclaimer text |
| GET | `/v1/meta` | Package counts / versions |
| GET | `/v1/entities` | List/filter entities |
| GET | `/v1/entities/{id}` | Entity + related claims |
| GET | `/v1/claims` | Filter claims (`supports=` for graph questions) |
| GET | `/v1/claims/{id}` | Claim + sources |
| GET | `/v1/sources` | All sources |
| GET | `/v1/graph/{id}` | One-hop neighborhood |
| GET | `/v1/export` | Full package dump |

Example: what supports BDNF signaling?

`GET /v1/claims?supports=bdnf_signaling`
