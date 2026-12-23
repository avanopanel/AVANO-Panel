# AVANO Node Agent (telemetry milestone)

The initial agent connects outbound to the control plane over HTTPS, authenticates with its unique agent ID and secret, sends an Xray version/health heartbeat, and retrieves enabled inbound metadata.

## Run

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export AVANO_CONTROL_PLANE_URL="https://your-control-plane.example"
export AVANO_NODE_AGENT_ID="the-agent-id-created-in-AVANO"
export AVANO_NODE_AGENT_SECRET="the-unique-secret-entered-when-creating-the-node"
python agent.py
```

The secret is stored as an Argon2 hash in the control-plane database. The agent secret must be retained securely on the node; it cannot be recovered from the database.

## Current limitations

This milestone is telemetry and desired-metadata polling only. It does **not** generate or apply Xray JSON, alter the Xray process, open ports, or restart services. Do not treat a node as production-managed until configuration compilation, validation with the pinned Xray binary, atomic deployment, rollback, and restart reconciliation have been implemented and tested.

Use HTTPS. The insecure HTTP override is for isolated development only.
