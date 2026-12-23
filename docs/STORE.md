# Store order lifecycle

The first store API is provider-neutral and does not pretend that a payment gateway is connected.

1. An order is created in `pending_review`.
2. An authorized brand administrator reviews and approves it; status becomes `awaiting_payment`.
3. A payment record can then be created with provider metadata. It remains `pending`.
4. An administrator verifies the payment outside AVANO and explicitly confirms it; payment becomes `confirmed`, order becomes `paid`.
5. Only a paid order can be marked `fulfilled` by an administrator.

The current implementation supports manual confirmation only. It does not collect card data, call a payment provider, or automatically deliver files/configurations. Those require a selected provider, signed callback verification, idempotency, and an audited fulfillment adapter.
