# Node Agent

The node agent will run on each supported Linux VPS and bridge the AVANO control plane to the local Xray instance.

Responsibilities planned:
- Secure enrollment and revocable node identity.
- Authenticated outbound communication with the control plane.
- Fetch and validate desired state.
- Apply changes idempotently through the supported local Xray management interface.
- Report health, version, and observed state.
- Reconcile after process or host restarts.

The agent is not implemented yet. Do not expose Xray's management API publicly. The protocol and API compatibility matrix must be pinned before implementation.
