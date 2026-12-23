from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "avano-api", "version": "0.2.0"}

def test_ready_returns_ready() -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "reachable"}
