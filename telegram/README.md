# Telegram Integrations

AVANO will integrate two separate bot identities:
- MarzNet
- NetPlus

Bot tokens and webhook secrets must be stored outside Git and configured independently per brand. Both adapters should call shared backend services; business data and permissions remain scoped by `brand_id`.

No real bot tokens or provider credentials belong in this repository. Bot webhook authentication, replay protection, rate limiting, and audit behavior must be implemented before production use.
