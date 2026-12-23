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


def test_store_requires_review_payment_and_admin_fulfillment(client: TestClient):
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    brand = client.post("/api/v1/brands", headers=headers, json={"slug": "netplus", "name": "NetPlus"})
    brand_id = brand.json()["id"]
    customer = client.post("/api/v1/clients", headers=headers, json={
        "brand_id": brand_id, "email": "buyer@example.test", "display_name": "Buyer",
    }).json()
    product = client.post("/api/v1/store/products", headers=headers, json={
        "brand_id": brand_id, "code": "vpn-30", "name": "VPN 30 days",
        "price_minor": 900, "currency": "EUR", "delivery_type": "manual",
    }).json()
    order = client.post("/api/v1/store/orders", headers=headers, json={
        "brand_id": brand_id, "client_id": customer["id"], "product_id": product["id"], "quantity": 2,
    })
    assert order.status_code == 201
    assert order.json()["status"] == "pending_review"
    assert order.json()["total_minor"] == 1800

    order_id = order.json()["id"]
    payment_before_approval = client.post(
        f"/api/v1/store/orders/{order_id}/payments", headers=headers, json={"provider": "manual"}
    )
    assert payment_before_approval.status_code == 409

    approved = client.post(f"/api/v1/store/orders/{order_id}/approve", headers=headers)
    assert approved.status_code == 200
    payment = client.post(
        f"/api/v1/store/orders/{order_id}/payments", headers=headers, json={"provider": "manual"}
    )
    assert payment.status_code == 201
    payment_id = payment.json()["id"]

    confirmed = client.post(f"/api/v1/store/payments/{payment_id}/confirm", headers=headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["order_status"] == "paid"

    fulfilled = client.post(f"/api/v1/store/orders/{order_id}/fulfill", headers=headers)
    assert fulfilled.status_code == 200
    assert fulfilled.json()["status"] == "fulfilled"


def test_super_admin_can_create_brand_scoped_admin(client: TestClient):
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    brand = client.post("/api/v1/brands", headers=headers, json={"slug": "marznet-admins", "name": "MarzNet Admins"})
    brand_id = brand.json()["id"]
    created = client.post("/api/v1/admins", headers=headers, json={
        "email": "operator@example.test", "full_name": "Brand Operator",
        "password": "another-long-password-123", "role": "brand_admin", "brand_id": brand_id,
    })
    assert created.status_code == 201
    assert created.json()["role"] == "brand_admin"
    assert created.json()["brand_id"] == brand_id
    assert "password" not in created.text
    assert "password_hash" not in created.text

    listed = client.get("/api/v1/admins", headers=headers)
    assert listed.status_code == 200
    assert any(item["email"] == "operator@example.test" for item in listed.json())


def test_node_agent_authenticates_and_polls_enabled_inbounds(client: TestClient):
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    brand = client.post("/api/v1/brands", headers=headers, json={"slug": "agent-brand", "name": "Agent Brand"}).json()
    node = client.post("/api/v1/nodes", headers=headers, json={
        "brand_id": brand["id"], "name": "Node One", "address": "198.51.100.10",
        "agent_id": "agent-node-0001", "agent_secret": "agent-secret-that-is-long-enough-123",
    }).json()
    secret = "agent-secret-that-is-long-enough-123"
    heartbeat = client.post("/api/v1/agent/heartbeat", json={
        "agent_id": "agent-node-0001", "agent_secret": secret, "xray_version": "25.12.1",
    })
    assert heartbeat.status_code == 200
    assert heartbeat.json()["node_id"] == node["id"]

    inbound = client.post("/api/v1/inbounds", headers=headers, json={
        "brand_id": brand["id"], "node_id": node["id"], "tag": "vless-main",
        "protocol": "vless", "listen_port": 443, "network": "tcp", "security": "tls",
    })
    assert inbound.status_code == 201
    polled = client.get("/api/v1/agent/agent-node-0001/inbounds",
                        headers={"X-AVANO-Agent-Secret": secret})
    assert polled.status_code == 200
    assert polled.json()[0]["tag"] == "vless-main"

    rejected = client.get("/api/v1/agent/agent-node-0001/inbounds",
                          headers={"X-AVANO-Agent-Secret": "wrong-secret"})
    assert rejected.status_code == 401


def test_audit_logs_are_brand_scoped(client: TestClient):
    headers = {"Authorization": f"Bearer {token_for(client)}"}
    brand = client.post("/api/v1/brands", headers=headers, json={"slug": "audit-scope", "name": "Audit Scope"}).json()
    brand_id = brand["id"]
    client.post("/api/v1/plans", headers=headers, json={
        "brand_id": brand_id, "code": "audit-plan", "name": "Audit Plan",
        "duration_days": 7, "traffic_limit_bytes": 1000000, "price_minor": 100, "currency": "EUR",
    })
    logs = client.get(f"/api/v1/audit-logs?brand_id={brand_id}", headers=headers)
    assert logs.status_code == 200
    assert any(item["action"] == "plan.created" for item in logs.json())


def test_telegram_webhook_checks_secret_and_handles_start(client: TestClient, monkeypatch):
    from app import main as api

    headers = {"Authorization": f"Bearer {token_for(client)}"}
    client.post("/api/v1/brands", headers=headers, json={"slug": "marznet", "name": "MarzNet"})
    monkeypatch.setattr(api.settings, "marznet_bot_token", "test-token")
    monkeypatch.setattr(api.settings, "marznet_webhook_secret", "webhook-secret-for-tests")
    calls = []

    async def fake_telegram_call(token, method, payload):
        calls.append((token, method, payload))
        return {"message_id": 1}

    monkeypatch.setattr(api, "telegram_api_call", fake_telegram_call)
    update = {"message": {"chat": {"id": 12345}, "from": {"id": 12345, "first_name": "Test"}, "text": "/start"}}

    denied = client.post("/api/v1/telegram/marznet", json=update,
                         headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"})
    assert denied.status_code == 403

    accepted = client.post("/api/v1/telegram/marznet", json=update,
                           headers={"X-Telegram-Bot-Api-Secret-Token": "webhook-secret-for-tests"})
    assert accepted.status_code == 200
    assert calls[0][0] == "test-token"
    assert calls[0][1] == "sendMessage"
