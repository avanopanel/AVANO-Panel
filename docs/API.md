# API v0.2

Base path: `/api/v1`. Authentication uses short-lived JWT bearer tokens from `POST /auth/token` (form fields: `username` and `password`).

| Resource | Endpoints | Authorization |
|---|---|---|
| Authentication | POST /auth/token, GET /auth/me | Public token issuance; authenticated profile |
| Brands | GET/POST /brands | Read own brand; super-admin lists all and creates |
| Nodes | GET/POST /nodes | Brand-scoped |
| Plans | GET/POST /plans | Brand-scoped |
| Clients | GET/POST /clients | Brand-scoped |
| Subscriptions | GET/POST /subscriptions | Brand-scoped |

Creation requests include `brand_id`; server-side checks enforce tenant boundaries. Cross-brand references are returned as 404. Node agent secrets are hashed and excluded from responses.

This is an initial contract. Pagination, update/delete, refresh-token rotation, rate limiting, agent enrollment, and subscription delivery are future milestones.
