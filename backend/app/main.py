from fastapi import FastAPI

app = FastAPI(
    title="AVANO Control Plane API",
    version="0.1.0",
    description="Central control-plane API for the AVANO Xray management platform.",
)


@app.get("/health", tags=["operations"])
async def health() -> dict[str, str]:
    """Liveness endpoint; does not expose secrets or infrastructure details."""
    return {"status": "ok", "service": "avano-api", "version": "0.1.0"}
