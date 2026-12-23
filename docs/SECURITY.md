# Security Baseline

This document is a minimum design baseline, not a security certification.

- Never commit credentials, bot tokens, private keys, subscription signing keys, or production connection strings.
- Use TLS for browser/API and agent/control-plane communication.
- Give every node a unique revocable identity; support credential rotation.
- Keep Xray's local management API bound to a private interface and firewall it from public access.
- Enforce authentication, authorization, and `brand_id` isolation on the server for every operation.
- Store password verifiers using a modern password-hashing scheme; never store plaintext passwords.
- Use short-lived access tokens and a documented refresh/revocation strategy.
- Validate and constrain all configuration values before applying them to Xray.
- Record privileged actions and security-relevant changes in append-only audit events.
- Apply rate limits to authentication, bot webhooks, and subscription endpoints.
- Back up PostgreSQL and test restoration before production use.
- Treat logs as potentially sensitive; redact credentials, subscription URLs, and personal data.
- Do not deploy the initial scaffold as a production service.

Security review and threat modeling are required before enabling real customer traffic.
