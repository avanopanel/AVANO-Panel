# AVANO Architecture (Initial)

## System boundary

AVANO is a custom control plane for Xray nodes. It is not a fork of PasarGuard. Product behavior may be studied for interoperability and usability, but implementation code and assets must be independently authored.

## Components

- **Frontend:** React + TypeScript admin interface; Persian RTL and English.
- **API:** FastAPI control plane. Owns identity, authorization, brand scoping, plans, clients, subscriptions, orders, audit records, and node orchestration.
- **Database:** PostgreSQL. SQLAlchemy models and Alembic migrations will be introduced with the first persistent domain.
- **Node agent:** A separately deployed process on each Linux node. It authenticates to the control plane and applies validated desired state to the local Xray instance.
- **Telegram integrations:** Separate adapters/configuration for MarzNet and NetPlus; shared domain services, brand-scoped data.

## Trust boundaries

The browser is untrusted. All authorization and brand isolation are enforced by the API. Nodes are treated as independently authenticated machines. The Xray management interface must remain private to the node and must not be exposed as an unauthenticated public API.

## Data isolation

Every brand-owned record is scoped by a non-null `brand_id`. API queries, mutations, background jobs, exports, and bot handlers must apply the same scope. Cross-brand access requires an explicit privileged permission and an audit event.

## Configuration lifecycle

The control plane stores desired configuration and an auditable change record. The node agent applies changes idempotently and reports observed state. Restart recovery must reconcile from durable desired state rather than relying on in-memory edits.

## Initial decisions (subject to ADRs)

- API: FastAPI
- UI: React + TypeScript
- Database: PostgreSQL
- Runtime packaging: Docker
- Node integration: authenticated agent; local Xray API remains private
- Protocol scope: Xray-supported VLESS, VMess, Trojan, Shadowsocks; exact versions and feature matrix to be pinned before implementation

## Deployment boundary

Cloudflare may provide DNS, TLS edge, and web protection where appropriate. It does not host the Xray daemon. Xray and node agents run on supported Linux VPS instances.
