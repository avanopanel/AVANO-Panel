# Telegram integrations

The FastAPI control plane exposes separate webhook endpoints for the MarzNet and NetPlus bots. Configure bot tokens and webhook secrets independently using the environment variables documented in [TELEGRAM.md](../docs/TELEGRAM.md).

Initial command support:
- `/start` and `/help`
- `/catalog` with inline product selection
- `/myorders`
- Product selection creates a brand-scoped order awaiting administrator review.

No real tokens are committed. Payment links, payment-provider callbacks, customer support workflows, and subscription/file delivery remain unimplemented.
