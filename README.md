# AVANO Panel

**A custom, multi-brand Xray management platform.**

AVANO is independently developed. It is not a PasarGuard fork. The repository is under active development; the current branch is `develop` and the product is not production-ready.

## Current implementation

- React + TypeScript admin interface with Persian RTL login and resource screens.
- FastAPI control-plane API with JWT administrator authentication.
- Argon2 password hashing and a bootstrap command for the first super administrator.
- PostgreSQL-oriented SQLAlchemy data model and Alembic migrations.
- Brand-scoped management for MarzNet and NetPlus.
- Initial APIs for brands, nodes, inbounds, plans, clients, and subscriptions.
- Store product and order lifecycle: review, approval, pending payment, manual payment confirmation, and fulfillment.
- Audit events for key create and state-transition operations.
- Docker Compose for the React/Nginx frontend, FastAPI API, and PostgreSQL.
- GitHub Actions for backend tests, frontend build, and migration checks.

## Not implemented yet

The following must not be treated as operational capabilities yet:
- Xray configuration generation, application, rollback, and live traffic synchronization.
- Production Node Agent command queue and configuration reconciliation.
- Automatic subscription URL generation, signing, expiry enforcement, and client delivery.
- Live payment-provider integration and signed webhook verification.
- Advanced Telegram workflows, payment notifications, and subscription delivery for MarzNet and NetPlus.
- Full admin user/role management UI, complete CRUD, advanced filtering, exports, and analytics.
- Production deployment hardening, monitoring, backup/restore drills, and security review.

## Architecture

| Component | Technology | Status |
|---|---|---|
| Frontend | React, TypeScript, Vite | Initial authenticated UI |
| Control plane | FastAPI | Initial APIs implemented |
| Database | PostgreSQL, SQLAlchemy, Alembic | Initial schema and migrations |
| Node agent | Python + HTTPX | Heartbeat and inbound-metadata polling only |
| Xray integration | Xray local API/gRPC | Not implemented |
| Telegram | FastAPI webhooks for MarzNet + NetPlus | Basic catalog/order commands |
| Runtime | Docker Compose | API + database baseline |

## Local backend

See [backend setup](backend/README.md). The initial local development setup uses Python 3.12+ and SQLite; production mode requires PostgreSQL and a unique JWT secret.

## Docker Compose

1. Copy `.env.example` to `.env`.
2. Replace the example PostgreSQL password and JWT secret with strong unique values.
3. Set `AVANO_CORS_ORIGINS` to the exact frontend origin.
4. Run `docker compose up -d --build`.
5. Check `http://127.0.0.1:8000/health` and `/ready`.
6. Create the first super-admin using the command in [deployment documentation](docs/DEPLOYMENT.md).

The API is bound to host loopback by default. Put it behind a TLS reverse proxy before remote access. Do not expose PostgreSQL publicly.

## Security

Never commit `.env`, bot tokens, node credentials, private keys, payment secrets, or subscription signing keys. The browser is untrusted; authorization and brand isolation must be enforced server-side. The Xray management interface must remain private to the node.

See [security baseline](docs/SECURITY.md), [architecture](docs/ARCHITECTURE.md), [API reference](docs/API.md), and [store workflow](docs/STORE.md).

## Development workflow

- `main`: stable releases only.
- `develop`: integration branch.
- Use feature branches for substantial modules.
- Require CI and review before merging to `main`.
- Pin and test the exact Xray release before claiming protocol compatibility.

## Roadmap

- [x] Repository bootstrap and architecture baseline
- [x] JWT admin authentication and initial brand-scoped API
- [x] Initial node, inbound, plan, client, and subscription data APIs
- [x] Store order review/payment/fulfillment state machine (manual payment verification)
- [x] Authenticated frontend baseline
- [x] Docker Compose and initial Alembic migration foundation
- [x] Admin provisioning API and initial management UI
- [ ] Admin user/role management and complete CRUD
- [x] Initial node-agent authentication, heartbeat, and inbound-metadata polling
- [ ] Agent command queue, config compiler, and reconciliation
- [ ] Xray configuration compiler and reconciliation engine
- [ ] Subscription generation and delivery
- [ ] Payment provider adapters and webhook verification
- [x] Separate Telegram webhook endpoints and initial catalog/order commands
- [ ] Payment notifications, customer support flows, and subscription delivery
- [ ] Monitoring, backup/restore, hardening, and production acceptance tests

## License

No license has been selected. All rights are reserved by default until a license is explicitly added.
