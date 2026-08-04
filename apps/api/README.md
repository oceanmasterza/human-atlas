# Human Atlas Knowledge API

SQLite-backed API + web GUI.

```bat
cd C:\Dev\HumanAtlas
python scripts\seed_database.py --force
cd apps\api
uvicorn main:app --host 127.0.0.1 --port 8000
```

- GUI: http://127.0.0.1:8000/
- API docs: http://127.0.0.1:8000/docs

## Key endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Search GUI |
| GET | `/v1/search?q=` | Search entities, meals, claims |
| GET/POST | `/v1/entities` | List / create foods, goals, etc. |
| GET/POST | `/v1/meals` | List / create meals |
| GET | `/v1/literature/recent` | Auto-fetched papers |
| POST | `/v1/admin/auto-update` | PubMed + OpenAlex recent search |
| POST | `/v1/admin/seed` | Reload package into DB |
| GET | `/v1/graph/{id}` | One-hop claim graph |
