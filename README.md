# Secure Notes Vault

A REST API for private notes, built with FastAPI and written with security in mind from the first commit: hashed passwords, server-side sessions, per-user data isolation, rate limiting and validated file uploads.

**Live:** https://secure-notes-vault-g8ip.onrender.com/docs (free tier: the first request may take up to a minute while the service wakes up)

<!-- Screenshot placeholder: the interactive API docs at /docs -->

## Features

- **Accounts:** register, log in and log out with [fastapi-users](https://fastapi-users.github.io/fastapi-users/). Passwords are hashed with Argon2. Sessions are random tokens stored server-side in an httpOnly, `SameSite=Lax` cookie, so logging out invalidates them immediately.
- **Private notes:** create, read, update and delete notes, and search them by title. Every query is scoped to the logged-in user. Asking for someone else's note returns `404`, the same as a note that doesn't exist, so ids can't be probed.
- **Image attachments:** up to 5 MB per file. The type is detected from the file's bytes (JPEG, PNG, GIF), not trusted from the client's `Content-Type`.
- **Rate limiting:** 5 login attempts per 15 minutes, 50 new notes per hour.
- **Hardening:** an explicit CORS allow-list, generic error messages for clients with full details kept in server logs, an admin statistics endpoint gated by a server-side superuser check, and a startup check that refuses to run without a `SECRET_KEY`.

## Tech stack

Python · FastAPI · SQLAlchemy (async) · SQLite · fastapi-users · Pydantic · Render

## API overview

| Method | Path | Description |
|---|---|---|
| `POST` | `/auth/register` | Create an account |
| `POST` | `/auth/cookie/login` | Log in (sets the session cookie) |
| `POST` | `/auth/cookie/logout` | Log out (deletes the session) |
| `GET` | `/users/me` | Current user |
| `GET` `POST` | `/notes` | List or create notes |
| `GET` | `/notes/search` | Search your notes by title |
| `GET` `PUT` `DELETE` | `/notes/{note_id}` | Read, update or delete a note |
| `GET` `POST` | `/notes/{note_id}/attachments` | List or upload attachments |
| `GET` | `/notes/{note_id}/attachments/{attachment_id}` | Download an attachment |
| `GET` | `/admin/stats` | Usage statistics (superusers only) |
| `GET` | `/health` | Health check |

Full interactive documentation is served at `/docs`.

## Run it locally

Requires Python 3.10+.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # paste as SECRET_KEY in .env

uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs. A local SQLite database (`vault.db`) is created on first run.

[`backend/README.md`](backend/README.md) explains the authentication design in detail, with `curl` examples and the deployment setup on Render.

## Project structure

```
backend/app/
  main.py          app setup, CORS, error handling
  auth.py          fastapi-users wiring (hashing, sessions, cookies)
  rate_limit.py    in-memory rate limiter
  storage.py       upload storage and file-type detection
  models/          SQLAlchemy tables
  schemas/         Pydantic request/response models
  routes/          auth, users, notes, attachments, admin, health
render.yaml        Render deployment blueprint
```
