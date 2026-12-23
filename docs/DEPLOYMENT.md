# Development deployment with Docker Compose

This is a starting point for a single-host deployment, not a complete production hardening guide.

1. Install Docker Engine and the Compose plugin on a supported Linux host.
2. Copy `.env.example` to `.env`.
3. Set a unique PostgreSQL password and a cryptographically random `AVANO_JWT_SECRET` (at least 48 characters).
4. Set `AVANO_CORS_ORIGINS` to the exact HTTPS origin serving the frontend.
5. Start services with `docker compose up -d --build`.
6. Open the web panel at `http://127.0.0.1:8080`. Check the API at `http://127.0.0.1:8000/health` and `/ready`.
7. Create the first super-admin from inside the API container:
   `docker compose exec api python -m app.bootstrap_admin --email admin@example.com --name "AVANO Admin" --password "<long-unique-password>"`.

The API binds to loopback on the host. Put it behind a correctly configured TLS reverse proxy before remote access. Do not expose PostgreSQL publicly.

The node agent's Xray configuration application, backups, monitoring, rate limits, and production security review are not included in this compose milestone. Never reuse example credentials.
