# Human Atlas web GUI

Open http://127.0.0.1:8000/ after starting the API:

```bat
cd C:\Dev\HumanAtlas
python scripts\seed_database.py --force
cd apps\api
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Features:
- Search entities, claims, meals
- Browse foods / goals / meals / latest research
- Add foods, goals, other entities and meals into SQLite
- Trigger automatic PubMed + OpenAlex literature search
