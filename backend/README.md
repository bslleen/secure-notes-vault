# Secure Notes Vault — Backend

FastAPI + SQLite backend for the Secure Notes Vault learning project.
Auth is handled by [fastapi-users](https://fastapi-users.github.io/fastapi-users/)
— see "Auth" below for what it does and how.

## Project structure

```
backend/
  app/
    main.py          # FastAPI app, wires everything together
    config.py         # Settings loaded from environment / .env
    database.py        # Async SQLAlchemy engine, session, get_db() dependency
    auth.py             # fastapi-users wiring: UserManager, cookie transport,
                         # DB-backed session strategy
    models/
      user.py           # User table (fastapi-users-owned columns)
      access_token.py    # Session table — one row per active login
    schemas/
      user.py           # Pydantic read/create/update shapes for User
    routes/
      health.py        # GET /health
      auth.py            # POST /auth/register, /auth/cookie/login, /auth/cookie/logout
      users.py           # GET /users/me (protected)
  requirements.txt
  .env.example
```

## Auth

Sign up, log in, log out, and a protected test route — all wired through
`fastapi-users` rather than hand-rolled:

```bash
# sign up
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"..."}'

# log in — sets an httpOnly session cookie in the jar
curl -c cookies.txt -X POST http://127.0.0.1:8000/auth/cookie/login \
  --data-urlencode "username=you@example.com" \
  --data-urlencode "password=..."

# call the protected route
curl -b cookies.txt http://127.0.0.1:8000/users/me

# log out — deletes the session server-side; the same cookie stops working
curl -b cookies.txt -X POST http://127.0.0.1:8000/auth/cookie/logout
```

What the library is doing, concretely (see `app/auth.py` for the source of
each claim):

- **Passwords**: hashed with Argon2 the moment `POST /auth/register` is
  handled (`fastapi_users.manager.BaseUserManager.create`), before the row
  is ever written. Only `hashed_password` reaches the `user` table or logs
  — the plaintext value is never assigned anywhere else. Login timing is
  constant-time-ish on purpose: even a nonexistent email still runs the
  hasher, so response time can't be used to enumerate registered emails.
- **Sessions**: `DatabaseStrategy` — login writes a random token
  (`secrets.token_urlsafe()`) plus your user id into the `access_token`
  table; the cookie holds only that token, not any user data. Every
  protected request looks the token up in that table. Logout deletes the
  row, so the same cookie is immediately rejected afterward.
- **Cookie flags** (`app/auth.py`, `cookie_transport`): `httponly=True`
  blocks JS from ever reading the cookie (mitigates token theft via XSS);
  `secure` is on outside local dev, so the cookie is only ever sent over
  HTTPS; `samesite="lax"` withholds the cookie on cross-site requests
  (blocks the standard CSRF pattern of another site silently POSTing to
  this API using your session).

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
