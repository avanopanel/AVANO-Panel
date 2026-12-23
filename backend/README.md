# Backend

FastAPI control-plane API. The first milestone intentionally exposes only a liveness endpoint; authentication, persistence, and node operations will be added behind explicit design and tests.

## Local setup

Use Python 3.12 or newer.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Check `http://127.0.0.1:8000/health`.

Run tests:

```powershell
python -m pytest
```

Do not expose this development server directly to the public internet.
