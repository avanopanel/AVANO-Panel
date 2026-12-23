import asyncio
import logging
import os
import signal
from typing import Any

import httpx

logging.basicConfig(
    level=os.getenv("AVANO_AGENT_LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("avano-node-agent")

CONTROL_PLANE = os.environ["AVANO_CONTROL_PLANE_URL"].rstrip("/")
AGENT_ID = os.environ["AVANO_NODE_AGENT_ID"]
AGENT_SECRET = os.environ["AVANO_NODE_AGENT_SECRET"]
XRAY_VERSION = os.getenv("AVANO_XRAY_VERSION", "")
POLL_SECONDS = max(15, int(os.getenv("AVANO_POLL_SECONDS", "30")))


async def poll(client: httpx.AsyncClient) -> None:
    heartbeat: dict[str, Any] = {"agent_id": AGENT_ID, "agent_secret": AGENT_SECRET}
    if XRAY_VERSION:
        heartbeat["xray_version"] = XRAY_VERSION
    response = await client.post(f"{CONTROL_PLANE}/api/v1/agent/heartbeat", json=heartbeat)
    response.raise_for_status()
    inbound_response = await client.get(
        f"{CONTROL_PLANE}/api/v1/agent/{AGENT_ID}/inbounds",
        headers={"X-AVANO-Agent-Secret": AGENT_SECRET},
    )
    inbound_response.raise_for_status()
    definitions = inbound_response.json()
    log.info("Control plane reachable; %d enabled inbound definitions received.", len(definitions))
    # This first agent release reports health and reads desired inbound metadata only.
    # It deliberately does not write Xray configuration or restart the Xray service.


async def main() -> None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop.set)
        except NotImplementedError:
            pass

    timeout = httpx.Timeout(10.0, connect=5.0)
    async with httpx.AsyncClient(timeout=timeout, verify=True) as client:
        while not stop.is_set():
            try:
                await poll(client)
            except (httpx.HTTPError, ValueError) as exc:
                log.warning("Agent poll failed (%s). Credentials are not logged.", type(exc).__name__)
            try:
                await asyncio.wait_for(stop.wait(), timeout=POLL_SECONDS)
            except asyncio.TimeoutError:
                pass


if __name__ == "__main__":
    if not CONTROL_PLANE.startswith("https://") and os.getenv("AVANO_ALLOW_INSECURE_HTTP") != "true":
        raise SystemExit("AVANO_CONTROL_PLANE_URL must use HTTPS. Set AVANO_ALLOW_INSECURE_HTTP=true only for isolated development.")
    if len(AGENT_SECRET) < 32 or len(AGENT_ID) < 8:
        raise SystemExit("Node agent credentials do not meet minimum length requirements.")
    asyncio.run(main())
