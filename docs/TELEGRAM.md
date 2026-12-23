# Telegram integrations

AVANO exposes separate webhook endpoints for the two brands:

- `POST /api/v1/telegram/marznet`
- `POST /api/v1/telegram/netplus`

Configure each bot with its own token and webhook secret in the deployment environment:

- `AVANO_MARZNET_BOT_TOKEN`
- `AVANO_MARZNET_WEBHOOK_SECRET`
- `AVANO_NETPLUS_BOT_TOKEN`
- `AVANO_NETPLUS_WEBHOOK_SECRET`

Never put real values in Git. Telegram sends the webhook secret in the `X-Telegram-Bot-Api-Secret-Token` header; AVANO checks it before processing updates.

## Webhook registration

Use Telegram's official `setWebhook` method from a secure operator environment. Set the URL to the public HTTPS address of the matching endpoint and pass the same secret configured in AVANO. Do not paste bot tokens into issues, logs, or source files.

## Initial commands

- `/start` and `/help`: welcome and command summary.
- `/catalog`: list active brand products with inline purchase buttons.
- `/myorders`: show the user's latest five orders.
- Product selection creates a brand-scoped client if needed and a store order in `pending_review`.

The order then follows the administrative workflow documented in [STORE.md](STORE.md): review, approval, external payment verification, manual confirmation, and fulfillment.

## Limitations

This initial webhook does not send payment links, accept payment proof, deliver subscription URLs/files, or support customer support conversations. The bot tokens and webhook secrets are not stored in the database. Configure webhook URLs only after the API is served through HTTPS.
