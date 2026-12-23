# AVANO Panel

**A custom, multi-node management platform for Xray.**

AVANO is an independently developed Xray management panel. It is designed around a central control plane, authenticated node agents, role-based administration, and isolated service brands.

> Project status: Initial architecture and repository bootstrap. Not production-ready.

## Product scope

- Xray protocol family: VLESS, VMess, Trojan, and Shadowsocks (implementation and compatibility to be validated against the selected Xray version).
- Multi-node management through an authenticated node agent.
- Inbounds, clients, expiry, traffic accounting, and subscription lifecycle.
- Separate brand contexts for **MarzNet** and **NetPlus**.
- Telegram bot integration for both brands.
- Admin roles, audit trail, and operational visibility.
- Persian (RTL) and English interfaces.

WireGuard, non-Xray core management, payment-provider integrations, and automated production deployment are outside the initial milestone unless explicitly added to the roadmap.

## Architecture

| Component | Initial technology | Responsibility |
|---|---|---|
| Web frontend | React, TypeScript, Tailwind CSS | Admin dashboard and user interface |
| Control-plane API | Python, FastAPI | Authentication, business rules, REST API |
| Database | PostgreSQL, SQLAlchemy, Alembic | Durable application and accounting data |
| Node agent | Python (initial implementation) | Authenticated control and telemetry bridge to Xray |
| Runtime | Docker Compose | Repeatable development and deployment |

The control plane must not expose an unauthenticated Xray management API to the public internet. Node communication must use authenticated, encrypted transport. Configuration changes must be persisted and reconciled so they survive service restarts.

## Repository layout

```text
backend/          FastAPI application, domain services, migrations and tests
frontend/         React + TypeScript application
node-agent/       Per-node agent and Xray integration
telegram/         MarzNet and NetPlus bot integration boundaries
infrastructure/   Local containers and deployment templates
docs/             Architecture, security and development documentation
.github/          CI workflows and repository templates
```

## Multi-brand model

A single control plane serves multiple brands. Every brand-owned resource (plans, customers, orders, subscriptions, bot configuration, and relevant audit events) must be scoped by `brand_id`. Authorization checks must enforce that scope server-side; frontend filtering alone is not a security boundary.

Initial brand identifiers:
- `marznet`
- `netplus`

## Development principles

1. Build incrementally; keep changes reviewable.
2. Keep secrets out of Git. Use environment variables and an untracked local `.env`.
3. Validate input at API boundaries and enforce authorization in backend services.
4. Add migrations for schema changes; do not rely on manual production database edits.
5. Test protocol and node behavior against the exact supported Xray release.
6. Do not claim production readiness until security, recovery, load, and integration tests pass.

## Local development

The initial scaffold and exact setup commands will be documented as each component is introduced. Never put real bot tokens, database passwords, node credentials, private keys, or subscription signing secrets in this repository.

## Roadmap

- [x] Create repository and define initial product boundaries
- [ ] Establish architecture decisions and threat model
- [ ] Bootstrap backend, configuration, health endpoint, and tests
- [ ] Define database schema and migrations
- [ ] Implement node-agent enrollment and authenticated communication
- [ ] Implement Xray integration and configuration reconciliation
- [ ] Bootstrap frontend and authentication
- [ ] Add brand isolation and Telegram integrations
- [ ] Add CI, deployment hardening, backups, and operational documentation

## License

No license has been selected yet. All rights are reserved by default until a license is added explicitly.
