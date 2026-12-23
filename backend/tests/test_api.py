from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import AdminUser
from app.security import hash_password

@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    with TestingSession() as db:
        db.add(AdminUser(email="root@example.test", full_name="Root", password_hash=hash_password("test-password-very-long"),
                         role="super_admin", brand_id=None))
        db.commit()
    def override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

def token_for(client: TestClient, email="root@example.test", password="test-password-very-long") -> str:
    response = client.post("/api/v1/auth/token", data={"username": email, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]

def test_login_and_me(client: TestClient):
    token = token_for(client)
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["role"] == "super_admin"

def test_brand_scoped_resources_and_node_secret_redaction(client: TestClient):
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    brand = client.post("/api/v1/brands", headers=headers, json={"slug": "marznet", "name": "MarzNet"})
    assert brand.status_code == 201
    brand_id = brand.json()["id"]

    node = client.post("/api/v1/nodes", headers=headers, json={
        "brand_id": brand_id, "name": "Frankfurt-01", "address": "203.0.113.10",
        "agent_id": "node-agent-frankfurt-01", "agent_secret": "x" * 40,
    })
    assert node.status_code == 201
    assert "agent_secret" not in node.text
    assert "agent_secret_hash" not in node.text

    plan = client.post("/api/v1/plans", headers=headers, json={
        "brand_id": brand_id, "code": "basic-30", "name": "Basic 30",
        "duration_days": 30, "traffic_limit_bytes": 10737418240,
        "price_minor": 500, "currency": "EUR",
    })
    assert plan.status_code == 201
    customer = client.post("/api/v1/clients", headers=headers, json={
        "brand_id": brand_id, "email": "pilot@example.test", "display_name": "Pilot",
    })
    assert customer.status_code == 201
    sub = client.post("/api/v1/subscriptions", headers=headers, json={
        "brand_id": brand_id, "client_id": customer.json()["id"], "plan_id": plan.json()["id"],
    })
    assert sub.status_code == 201
    assert sub.json()["status"] == "active"

def test_authentication_required_for_management(client: TestClient):
    response = client.get("/api/v1/brands")
    assert response.status_code == 401
