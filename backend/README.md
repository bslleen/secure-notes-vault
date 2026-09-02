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
      note.py            # Note table (owner_id FK -> user.id)
    schemas/
      user.py           # Pydantic read/create/update shapes for User
      note.py            # Pydantic read/create/update shapes for Note
    routes/
      health.py        # GET /health
      auth.py            # POST /auth/register, /auth/cookie/login, /auth/cookie/logout
      users.py           # GET /users/me (protected)
      notes.py           # Notes CRUD, scoped to the logged-in user (protected)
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

## Notes

Private, per-user notes. Every route requires a session (`current_active_user`)
and every query is scoped to `Note.owner_id == user.id` — there is no
"get any note by id" path in this codebase.

```bash
# create
curl -b cookies.txt -X POST http://127.0.0.1:8000/notes \
  -H "Content-Type: application/json" \
  -d '{"title":"First note","body":"..."}'

# list your own notes
curl -b cookies.txt http://127.0.0.1:8000/notes

# get / update / delete one (only works if you own it)
curl -b cookies.txt http://127.0.0.1:8000/notes/<note_id>
curl -b cookies.txt -X PUT http://127.0.0.1:8000/notes/<note_id> -d '{"body":"..."}'
curl -b cookies.txt -X DELETE http://127.0.0.1:8000/notes/<note_id>
```

Trying to read/update/delete another user's note (or one that doesn't
exist) returns **404**, not 403 — a 403 would confirm the id belongs to
someone else, so both cases look identical from the outside.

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

## Deployment (Render)

**Live URL:** https://secure-notes-vault-g8ip.onrender.com

Deployed on [Render](https://render.com) using the `render.yaml` Blueprint
at the repo root, which declares the service, build/start commands, and
which env vars it needs — without any real secret value ever living in
that file or in git.

### First-time setup (one-time, do this in the Render dashboard)

1. Push this repo to GitHub (already done).
2. In the Render dashboard: **New → Blueprint**, connect the `bslleen/mx20`
   GitHub repo. Render reads `render.yaml` automatically.
3. Click **Apply**. Render provisions one free web service (`secure-notes-vault`)
   built from `backend/`.
4. Env vars come from `render.yaml`:
   - `APP_ENV=production`, `DATABASE_URL=sqlite:///./vault.db` — plain
     values, safe to commit since they contain no secret.
   - `SECRET_KEY` — declared with `generateValue: true`. Render generates a
     random value itself and stores it as an encrypted env var on the
     service; it's never written to `render.yaml`, never typed by you,
     and never appears in this repo.
5. Once the build finishes, copy the assigned `*.onrender.com` URL from
   the dashboard into the "Live URL" line above.

### Redeploying

Render redeploys automatically on every push to `main`. To trigger one
manually: **Dashboard → secure-notes-vault → Manual Deploy → Deploy latest
commit**.

### Known limitation at this stage

Render's free tier uses an **ephemeral disk** — every redeploy wipes the
filesystem, which resets the SQLite database (all signed-up users are
lost). Fine for proving HTTPS/auth work over a real network; before this
has real users, swap `DATABASE_URL` for a managed Postgres instance
instead of SQLite-on-disk.

### Why HTTPS is automatic here

Render terminates TLS at its edge for every `*.onrender.com` service.
Checked directly against the live cert (`openssl s_client` against
`secure-notes-vault-g8ip.onrender.com:443`): it's issued by **Google Trust
Services** for the shared `onrender.com` domain, short-lived (~3 months)
and auto-renewed — not Let's Encrypt, which is what an earlier draft of
this doc assumed. (Adding a *custom* domain to a Render service does use
Let's Encrypt via ACME, per Render's docs — this project just isn't using
a custom domain.) Either way the mechanism is the same idea: an automated
CA proves domain ownership and issues/renews a cert with no manual
purchase, upload, or renewal, and no config in this repo. Plain HTTP
requests are redirected to HTTPS by default (verified: `curl -I
http://secure-notes-vault-g8ip.onrender.com/health` returns `301` to the
`https://` URL). The app itself only ever speaks plain HTTP on `$PORT`
internally; Render's edge is what makes the public URL HTTPS.
