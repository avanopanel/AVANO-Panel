# Backend

FastAPI control-plane API with JWT administrator authentication, SQLAlchemy persistence, audit events, and initial brand-scoped management endpoints.

## Local setup (PowerShell)

Python 3.12+ is recommended.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:AVANO_DATABASE_URL = "sqlite:///./avano-dev.db"
$env:AVANO_JWT_SECRET = "replace-with-a-random-secret-of-at-least-32-bytes"
python -m app.bootstrap_admin --email admin@example.com --name "AVANO Admin" --password "replace-with-a-long-password"
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. Obtain a token at `POST /api/v1/auth/token` using form fields `username` (email) and `password`, then authorize Swagger with the bearer token.

## Implemented API

- `POST /api/v1/auth/token`, `GET /api/v1/auth/me`
- `GET/POST /api/v1/brands` (creation is super-admin only)
- `GET/POST /api/v1/nodes`
- `GET/POST /api/v1/plans`
- `GET/POST /api/v1/clients`
- `GET/POST /api/v1/subscriptions`
- `GET /health`, `GET /ready`

Brand admins are restricted to their assigned brand. Node agent secrets are Argon2-hashed and never included in API responses. Create operations write audit events.

## Test

```powershell
python -m pytest -q
```

## Limitations

This milestone does not yet provision Xray, deliver subscription links, process payments, or connect Telegram bots. Alembic migrations, pagination, update/delete workflows, refresh-token rotation, rate limiting, and full audit coverage remain to be implemented. Do not use the development SQLite database for production.
