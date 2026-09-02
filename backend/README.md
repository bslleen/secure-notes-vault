# Secure Notes Vault — Backend

FastAPI + SQLite backend for the Secure Notes Vault learning project.
No authentication yet — this phase is just the project skeleton and a
health check.

## Project structure

```
backend/
  app/
    main.py          # FastAPI app, wires everything together
    config.py         # Settings loaded from environment / .env
    database.py        # SQLAlchemy engine, session, get_db() dependency
    models/            # SQLAlchemy models (empty for now — shared Base only)
    routes/
      health.py        # GET /health
  requirements.txt
  .env.example
```

## Run it locally

1. Create and activate a virtual environment (from inside `backend/`):

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Create your local env file and set a real secret key (the placeholder
   in `.env.example` is not safe to run with — it's public, in git):

   ```bash
   cp .env.example .env
   python3 -c "import secrets; print(secrets.token_hex(32))"
   # paste the output as SECRET_KEY= in .env
   ```

   If `SECRET_KEY` (or any other required variable) is missing from `.env`,
   the app will refuse to start and tell you exactly which variable is
   missing, instead of failing later in a confusing way.

4. Run the dev server:

   ```bash
   uvicorn app.main:app --reload
   ```

5. Check it's alive:

   ```bash
   curl http://127.0.0.1:8000/health
   # {"status":"ok"}
   ```

   Interactive API docs are also available at `http://127.0.0.1:8000/docs`.

A SQLite file (`vault.db`) will be created automatically in `backend/` on
first run — it's gitignored, so each developer gets their own local copy.
