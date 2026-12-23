# API v0.3

Base path: `/api/v1`. Administrator authentication uses short-lived JWT bearer tokens from `POST /auth/token` (form fields: `username` and `password`).

| Resource | Endpoints | Authorization |
|---|---|---|
| Authentication | POST /auth/token, GET /auth/me | Token issuance; authenticated profile |
| Brands | GET/POST /brands | Read own brand; super-admin lists all and creates |
| Administrators | GET/POST /admins | Super-admin creates brand-scoped administrators |
| Audit | GET /audit-logs | Brand-scoped event history |
| Nodes | GET/POST /nodes | Brand-scoped |
| Node agent | POST /agent/heartbeat, GET /agent/{agent_id}/inbounds | Unique node ID + Argon2-verified shared secret |
| Inbounds | GET/POST /inbounds | Brand-scoped; node must belong to same brand |
| Plans | GET/POST /plans | Brand-scoped |
| Clients | GET/POST /clients | Brand-scoped |
| Subscriptions | GET/POST /subscriptions | Brand-scoped |
| Store products | GET/POST /store/products | Brand-scoped |
| Store orders | GET/POST /store/orders | Brand-scoped |
| Store workflow | POST approve, POST payments, POST payment confirm, POST fulfill | Brand-scoped administrator |
| Telegram | POST /telegram/{brand_slug} | Per-bot Telegram webhook secret header |

## Security behavior

- JWTs have a configured short expiry.
- Passwords and node-agent secrets are Argon2-hashed.
- Brand isolation is enforced in API queries and writes.
- Cross-brand references are returned as 404.
- Node agent authentication is separate from administrator JWT authentication.
- Secrets are not included in node API responses.
- Key create and state-transition operations write audit events.

## Important boundaries

The node-agent API currently supports heartbeat and inbound-metadata polling only. It does not compile, apply, validate, or restart Xray configuration.

The store supports manual payment verification only. An administrator must independently verify a payment before clicking the confirmation action. No card data or payment-provider callback is processed by AVANO yet.

This is an initial API contract. Pagination, update/delete workflows, refresh-token rotation, rate limiting, full audit coverage, and production abuse controls remain future work.
