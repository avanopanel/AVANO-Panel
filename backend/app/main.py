from datetime import datetime, timedelta, timezone
import secrets

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session
import jwt

from app.config import settings
from app.db import Base, engine, get_db
from app.models import AdminUser, AuditLog, Brand, Client, Inbound, Node, Plan, StoreOrder, StorePayment, StoreProduct, Subscription
from app.security import create_access_token, decode_access_token, verify_password

app = FastAPI(title=settings.app_name, version="0.2.0",
              description="AVANO Xray control-plane API.")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")
hasher = PasswordHash.recommended()


class BrandIn(BaseModel):
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,39}$")
    name: str = Field(min_length=2, max_length=100)


class NodeIn(BaseModel):
    brand_id: str
    name: str = Field(min_length=2, max_length=100)
    address: str = Field(min_length=1, max_length=255)
    agent_id: str = Field(min_length=8, max_length=80)
    agent_secret: str = Field(min_length=32, max_length=256)


class PlanIn(BaseModel):
    brand_id: str
    code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=120)
    duration_days: int = Field(gt=0, le=3650)
    traffic_limit_bytes: int = Field(gt=0)
    price_minor: int = Field(ge=0)
    currency: str = Field(default="EUR", min_length=3, max_length=3)


class ClientIn(BaseModel):
    brand_id: str
    email: str = Field(min_length=5, max_length=254)
    display_name: str = Field(min_length=1, max_length=120)
    telegram_id: str | None = None


class SubscriptionIn(BaseModel):
    brand_id: str
    client_id: str
    plan_id: str


def current_admin(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> AdminUser:
    unauthorized = HTTPException(status_code=401, detail="Invalid or expired credentials",
                                 headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = decode_access_token(token)
        admin_id = payload.get("sub")
        if not admin_id:
            raise unauthorized
    except (jwt.InvalidTokenError, TypeError):
        raise unauthorized
    admin = db.get(AdminUser, admin_id)
    if not admin or not admin.is_active:
        raise unauthorized
    return admin


def super_admin(admin: AdminUser = Depends(current_admin)) -> AdminUser:
    if admin.role != "super_admin":
        raise HTTPException(status_code=403, detail="Super-admin permission required")
    return admin


def check_brand(brand_id: str, admin: AdminUser):
    if admin.role != "super_admin" and admin.brand_id != brand_id:
        raise HTTPException(status_code=404, detail="Resource not found")


def audit(db: Session, admin: AdminUser, action: str, kind: str, resource_id: str, brand_id: str | None):
    db.add(AuditLog(brand_id=brand_id, actor_id=admin.id, action=action,
                    resource_type=kind, resource_id=resource_id))


@app.get("/health", tags=["operations"])
def health():
    return {"status": "ok", "service": "avano-api", "version": "0.2.0"}


@app.get("/ready", tags=["operations"])
def ready(db: Session = Depends(get_db)):
    from sqlalchemy import text
    db.execute(text("SELECT 1"))
    return {"status": "ready", "database": "reachable"}


@app.post("/api/v1/auth/token", tags=["authentication"])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    admin = db.scalar(select(AdminUser).where(AdminUser.email == form.username.lower()))
    if not admin or not admin.is_active or not verify_password(form.password, admin.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_access_token(admin.id, admin.role, admin.brand_id),
            "token_type": "bearer", "expires_in": settings.access_token_minutes * 60}


@app.get("/api/v1/auth/me", tags=["authentication"])
def me(admin: AdminUser = Depends(current_admin)):
    return {"id": admin.id, "email": admin.email, "full_name": admin.full_name,
            "role": admin.role, "brand_id": admin.brand_id, "is_active": admin.is_active}


@app.get("/api/v1/brands", tags=["brands"])
def list_brands(admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(Brand).order_by(Brand.name)
    if admin.role != "super_admin":
        query = query.where(Brand.id == admin.brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/brands", status_code=201, tags=["brands"])
def create_brand(payload: BrandIn, admin: AdminUser = Depends(super_admin), db: Session = Depends(get_db)):
    if db.scalar(select(Brand).where(Brand.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="Brand slug already exists")
    row = Brand(slug=payload.slug, name=payload.name)
    db.add(row)
    db.flush()
    audit(db, admin, "brand.created", "brand", row.id, row.id)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/nodes", tags=["nodes"])
def list_nodes(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(Node).order_by(Node.name)
    if admin.role != "super_admin":
        query = query.where(Node.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(Node.brand_id == brand_id)
    rows = list(db.scalars(query))
    now = datetime.now(timezone.utc)
    result = []
    for row in rows:
        last_seen = row.last_seen_at
        if last_seen is None:
            effective_status = "pending"
        else:
            if last_seen.tzinfo is None:
                last_seen = last_seen.replace(tzinfo=timezone.utc)
            effective_status = "offline" if (now - last_seen).total_seconds() > 90 else "online"
        result.append({
            "id": row.id, "brand_id": row.brand_id, "name": row.name, "address": row.address,
            "agent_id": row.agent_id, "status": effective_status, "xray_version": row.xray_version,
            "last_seen_at": row.last_seen_at, "created_at": row.created_at,
        })
    return result


@app.post("/api/v1/nodes", status_code=201, tags=["nodes"])
def create_node(payload: NodeIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(status_code=404, detail="Brand not found")
    if db.scalar(select(Node).where(Node.agent_id == payload.agent_id)):
        raise HTTPException(status_code=409, detail="Agent ID already exists")
    row = Node(brand_id=payload.brand_id, name=payload.name, address=payload.address,
               agent_id=payload.agent_id, agent_secret_hash=hasher.hash(payload.agent_secret), status="pending")
    db.add(row)
    db.flush()
    audit(db, admin, "node.created", "node", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "brand_id": row.brand_id, "name": row.name, "address": row.address,
            "agent_id": row.agent_id, "status": row.status, "xray_version": row.xray_version,
            "last_seen_at": row.last_seen_at, "created_at": row.created_at}


@app.get("/api/v1/plans", tags=["plans"])
def list_plans(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(Plan).order_by(Plan.name)
    if admin.role != "super_admin":
        query = query.where(Plan.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(Plan.brand_id == brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/plans", status_code=201, tags=["plans"])
def create_plan(payload: PlanIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(status_code=404, detail="Brand not found")
    if db.scalar(select(Plan).where(Plan.brand_id == payload.brand_id, Plan.code == payload.code)):
        raise HTTPException(status_code=409, detail="Plan code already exists for this brand")
    row = Plan(**payload.model_dump())
    db.add(row)
    db.flush()
    audit(db, admin, "plan.created", "plan", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/clients", tags=["clients"])
def list_clients(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(Client).order_by(Client.created_at.desc())
    if admin.role != "super_admin":
        query = query.where(Client.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(Client.brand_id == brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/clients", status_code=201, tags=["clients"])
def create_client(payload: ClientIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(status_code=404, detail="Brand not found")
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Invalid email address")
    if db.scalar(select(Client).where(Client.brand_id == payload.brand_id, Client.email == email)):
        raise HTTPException(status_code=409, detail="Client email already exists in this brand")
    row = Client(brand_id=payload.brand_id, email=email, display_name=payload.display_name,
                 telegram_id=payload.telegram_id)
    db.add(row)
    db.flush()
    audit(db, admin, "client.created", "client", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/subscriptions", tags=["subscriptions"])
def list_subscriptions(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(Subscription).order_by(Subscription.created_at.desc())
    if admin.role != "super_admin":
        query = query.where(Subscription.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(Subscription.brand_id == brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/subscriptions", status_code=201, tags=["subscriptions"])
def create_subscription(payload: SubscriptionIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    client = db.get(Client, payload.client_id)
    plan = db.get(Plan, payload.plan_id)
    if not client or not plan or client.brand_id != payload.brand_id or plan.brand_id != payload.brand_id:
        raise HTTPException(status_code=404, detail="Client or plan not found in this brand")
    now = datetime.now(timezone.utc)
    row = Subscription(brand_id=payload.brand_id, client_id=client.id, plan_id=plan.id,
                       status="active", starts_at=now, expires_at=now + timedelta(days=plan.duration_days))
    db.add(row)
    db.flush()
    audit(db, admin, "subscription.created", "subscription", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


class InboundIn(BaseModel):
    brand_id: str
    node_id: str
    tag: str = Field(min_length=2, max_length=80)
    protocol: str = Field(pattern=r"^(vless|vmess|trojan|shadowsocks)$")
    listen_port: int = Field(ge=1, le=65535)
    network: str = Field(default="tcp", pattern=r"^(tcp|ws|grpc|httpupgrade|xhttp|kcp|quic|domainsocket)$")
    security: str = Field(default="none", pattern=r"^(none|tls|reality)$")


class ProductIn(BaseModel):
    brand_id: str
    code: str = Field(min_length=2, max_length=60)
    name: str = Field(min_length=2, max_length=140)
    description: str | None = None
    price_minor: int = Field(ge=0)
    currency: str = Field(default="EUR", min_length=3, max_length=3)
    delivery_type: str = Field(default="manual", pattern=r"^(manual|subscription)$")


class OrderIn(BaseModel):
    brand_id: str
    client_id: str
    product_id: str
    quantity: int = Field(default=1, ge=1, le=1000)


class PaymentIn(BaseModel):
    provider: str = Field(default="manual", min_length=2, max_length=60)
    provider_reference: str | None = Field(default=None, max_length=160)


@app.get("/api/v1/inbounds", tags=["inbounds"])
def list_inbounds(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(Inbound).order_by(Inbound.created_at.desc())
    if admin.role != "super_admin":
        query = query.where(Inbound.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(Inbound.brand_id == brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/inbounds", status_code=201, tags=["inbounds"])
def create_inbound(payload: InboundIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    node = db.get(Node, payload.node_id)
    if not node or node.brand_id != payload.brand_id:
        raise HTTPException(status_code=404, detail="Node not found in this brand")
    if db.scalar(select(Inbound).where(Inbound.node_id == payload.node_id, Inbound.tag == payload.tag)):
        raise HTTPException(status_code=409, detail="Inbound tag already exists on this node")
    row = Inbound(**payload.model_dump())
    db.add(row)
    db.flush()
    audit(db, admin, "inbound.created", "inbound", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/store/products", tags=["store"])
def list_store_products(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(StoreProduct).order_by(StoreProduct.name)
    if admin.role != "super_admin":
        query = query.where(StoreProduct.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(StoreProduct.brand_id == brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/store/products", status_code=201, tags=["store"])
def create_store_product(payload: ProductIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(status_code=404, detail="Brand not found")
    if db.scalar(select(StoreProduct).where(StoreProduct.brand_id == payload.brand_id, StoreProduct.code == payload.code)):
        raise HTTPException(status_code=409, detail="Product code already exists in this brand")
    row = StoreProduct(**payload.model_dump())
    db.add(row)
    db.flush()
    audit(db, admin, "store_product.created", "store_product", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


@app.get("/api/v1/store/orders", tags=["store"])
def list_store_orders(brand_id: str | None = None, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(StoreOrder).order_by(StoreOrder.created_at.desc())
    if admin.role != "super_admin":
        query = query.where(StoreOrder.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(StoreOrder.brand_id == brand_id)
    return list(db.scalars(query))


@app.post("/api/v1/store/orders", status_code=201, tags=["store"])
def create_store_order(payload: OrderIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    check_brand(payload.brand_id, admin)
    client = db.get(Client, payload.client_id)
    product = db.get(StoreProduct, payload.product_id)
    if not client or not product or client.brand_id != payload.brand_id or product.brand_id != payload.brand_id or not product.is_active:
        raise HTTPException(status_code=404, detail="Active client or product not found in this brand")
    row = StoreOrder(brand_id=payload.brand_id, client_id=client.id, product_id=product.id,
                     quantity=payload.quantity, total_minor=product.price_minor * payload.quantity,
                     currency=product.currency, status="pending_review")
    db.add(row)
    db.flush()
    audit(db, admin, "store_order.created", "store_order", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


@app.post("/api/v1/store/orders/{order_id}/approve", tags=["store"])
def approve_store_order(order_id: str, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    row = db.get(StoreOrder, order_id)
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    check_brand(row.brand_id, admin)
    if row.status != "pending_review":
        raise HTTPException(status_code=409, detail="Order is not awaiting review")
    row.status = "awaiting_payment"
    audit(db, admin, "store_order.approved", "store_order", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


@app.post("/api/v1/store/orders/{order_id}/payments", status_code=201, tags=["store"])
def create_store_payment(order_id: str, payload: PaymentIn, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    row = db.get(StoreOrder, order_id)
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    check_brand(row.brand_id, admin)
    if row.status != "awaiting_payment":
        raise HTTPException(status_code=409, detail="Order must be approved before payment")
    payment = StorePayment(order_id=row.id, provider=payload.provider,
                           provider_reference=payload.provider_reference,
                           amount_minor=row.total_minor, currency=row.currency, status="pending")
    db.add(payment)
    db.flush()
    audit(db, admin, "store_payment.created", "store_payment", payment.id, row.brand_id)
    db.commit()
    db.refresh(payment)
    return payment


@app.post("/api/v1/store/payments/{payment_id}/confirm", tags=["store"])
def confirm_store_payment(payment_id: str, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    payment = db.get(StorePayment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    order = db.get(StoreOrder, payment.order_id)
    check_brand(order.brand_id, admin)
    if payment.status != "pending" or order.status != "awaiting_payment":
        raise HTTPException(status_code=409, detail="Payment or order is not confirmable")
    payment.status = "confirmed"
    payment.confirmed_by = admin.id
    payment.confirmed_at = datetime.now(timezone.utc)
    order.status = "paid"
    audit(db, admin, "store_payment.confirmed", "store_payment", payment.id, order.brand_id)
    db.commit()
    db.refresh(payment)
    return {"payment": payment, "order_status": order.status}


@app.post("/api/v1/store/orders/{order_id}/fulfill", tags=["store"])
def fulfill_store_order(order_id: str, admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    row = db.get(StoreOrder, order_id)
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    check_brand(row.brand_id, admin)
    if row.status != "paid":
        raise HTTPException(status_code=409, detail="Only paid orders can be fulfilled")
    row.status = "fulfilled"
    audit(db, admin, "store_order.fulfilled", "store_order", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return row


class AdminIn(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=14, max_length=256)
    role: str = Field(default="brand_admin", pattern=r"^(brand_admin|support)$")
    brand_id: str


@app.get("/api/v1/admins", tags=["administrators"])
def list_admins(admin: AdminUser = Depends(current_admin), db: Session = Depends(get_db)):
    query = select(AdminUser).order_by(AdminUser.created_at.desc())
    if admin.role != "super_admin":
        query = query.where(AdminUser.brand_id == admin.brand_id)
    rows = db.scalars(query)
    return [{"id": row.id, "email": row.email, "full_name": row.full_name, "role": row.role,
             "brand_id": row.brand_id, "is_active": row.is_active, "created_at": row.created_at}
            for row in rows]


@app.post("/api/v1/admins", status_code=201, tags=["administrators"])
def create_admin(payload: AdminIn, admin: AdminUser = Depends(super_admin), db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Invalid email address")
    if not db.get(Brand, payload.brand_id):
        raise HTTPException(status_code=404, detail="Brand not found")
    if db.scalar(select(AdminUser).where(AdminUser.email == email)):
        raise HTTPException(status_code=409, detail="Administrator email already exists")
    row = AdminUser(email=email, full_name=payload.full_name, password_hash=hasher.hash(payload.password),
                    role=payload.role, brand_id=payload.brand_id)
    db.add(row)
    db.flush()
    audit(db, admin, "admin.created", "admin", row.id, row.brand_id)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "email": row.email, "full_name": row.full_name, "role": row.role,
            "brand_id": row.brand_id, "is_active": row.is_active, "created_at": row.created_at}


class AgentHeartbeatIn(BaseModel):
    agent_id: str = Field(min_length=8, max_length=80)
    agent_secret: str = Field(min_length=32, max_length=256)
    xray_version: str | None = Field(default=None, max_length=40)


def authenticate_agent(agent_id: str, agent_secret: str, db: Session) -> Node:
    node = db.scalar(select(Node).where(Node.agent_id == agent_id))
    if not node or not hasher.verify(agent_secret, node.agent_secret_hash):
        raise HTTPException(status_code=401, detail="Invalid node credentials")
    return node


@app.post("/api/v1/agent/heartbeat", tags=["node-agent"])
def agent_heartbeat(payload: AgentHeartbeatIn, db: Session = Depends(get_db)):
    node = authenticate_agent(payload.agent_id, payload.agent_secret, db)
    node.status = "online"
    node.last_seen_at = datetime.now(timezone.utc)
    if payload.xray_version:
        node.xray_version = payload.xray_version
    db.commit()
    return {"status": "ok", "node_id": node.id, "next_poll_seconds": 30}


@app.get("/api/v1/agent/{agent_id}/inbounds", tags=["node-agent"])
def agent_inbounds(agent_id: str, x_avano_agent_secret: str = Header(alias="X-AVANO-Agent-Secret"),
                   db: Session = Depends(get_db)):
    node = authenticate_agent(agent_id, x_avano_agent_secret, db)
    rows = db.scalars(select(Inbound).where(Inbound.node_id == node.id, Inbound.is_enabled.is_(True)))
    return [{"id": row.id, "tag": row.tag, "protocol": row.protocol, "listen_port": row.listen_port,
             "network": row.network, "security": row.security} for row in rows]


@app.get("/api/v1/audit-logs", tags=["audit"])
def list_audit_logs(
    brand_id: str | None = None,
    limit: int = 100,
    admin: AdminUser = Depends(current_admin),
    db: Session = Depends(get_db),
):
    limit = min(max(limit, 1), 200)
    query = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
    if admin.role != "super_admin":
        query = query.where(AuditLog.brand_id == admin.brand_id)
    elif brand_id:
        query = query.where(AuditLog.brand_id == brand_id)
    return list(db.scalars(query))


async def telegram_api_call(token: str, method: str, payload: dict):
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(f"https://api.telegram.org/bot{token}/{method}", json=payload)
        response.raise_for_status()
        result = response.json()
        if not result.get("ok"):
            raise HTTPException(status_code=502, detail="Telegram API rejected the request")
        return result.get("result")


def telegram_client(db: Session, brand_id: str, telegram_user: dict) -> Client:
    telegram_id = str(telegram_user.get("id", ""))
    if not telegram_id:
        raise HTTPException(status_code=400, detail="Telegram user ID is missing")
    row = db.scalar(select(Client).where(Client.brand_id == brand_id, Client.telegram_id == telegram_id))
    if row:
        return row
    first = telegram_user.get("first_name", "Telegram")
    last = telegram_user.get("last_name", "")
    display_name = f"{first} {last}".strip()[:120]
    row = Client(
        brand_id=brand_id,
        email=f"telegram-{telegram_id}@telegram.invalid",
        display_name=display_name or f"Telegram {telegram_id}",
        telegram_id=telegram_id,
    )
    db.add(row)
    db.flush()
    return row


@app.post("/api/v1/telegram/{brand_slug}", tags=["telegram"])
async def telegram_webhook(
    brand_slug: str,
    request: Request,
    secret_header: str | None = Header(default=None, alias="X-Telegram-Bot-Api-Secret-Token"),
    db: Session = Depends(get_db),
):
    bot_config = {
        "marznet": (settings.marznet_bot_token, settings.marznet_webhook_secret),
        "netplus": (settings.netplus_bot_token, settings.netplus_webhook_secret),
    }
    if brand_slug not in bot_config:
        raise HTTPException(status_code=404, detail="Unknown Telegram brand")
    token, expected_secret = bot_config[brand_slug]
    if not token or not expected_secret:
        raise HTTPException(status_code=503, detail="Telegram bot is not configured")
    if not secret_header or not secrets.compare_digest(secret_header, expected_secret):
        raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret")

    brand = db.scalar(select(Brand).where(Brand.slug == brand_slug, Brand.is_active.is_(True)))
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    update = await request.json()
    message = update.get("message") or {}
    callback = update.get("callback_query") or {}
    telegram_user = message.get("from") or callback.get("from") or {}
    chat_id = (message.get("chat") or {}).get("id") or ((callback.get("message") or {}).get("chat") or {}).get("id")
    if not chat_id or not telegram_user.get("id"):
        return {"ok": True, "ignored": True}

    if callback:
        data = str(callback.get("data", ""))
        if data.startswith("buy:"):
            product_id = data[4:]
            product = db.get(StoreProduct, product_id)
            if not product or product.brand_id != brand.id or not product.is_active:
                await telegram_api_call(token, "answerCallbackQuery", {
                    "callback_query_id": callback.get("id"), "text": "محصول در دسترس نیست.",
                    "show_alert": True,
                })
                return {"ok": True}
            customer = telegram_client(db, brand.id, telegram_user)
            order = StoreOrder(
                brand_id=brand.id, client_id=customer.id, product_id=product.id, quantity=1,
                total_minor=product.price_minor, currency=product.currency, status="pending_review",
            )
            db.add(order)
            db.commit()
            await telegram_api_call(token, "answerCallbackQuery", {
                "callback_query_id": callback.get("id"), "text": "درخواست سفارش ثبت شد.",
            })
            await telegram_api_call(token, "sendMessage", {
                "chat_id": chat_id,
                "text": f"سفارش «{product.name}» ثبت شد. پس از بررسی مدیر، وضعیت پرداخت به شما اعلام می‌شود.",
            })
        else:
            await telegram_api_call(token, "answerCallbackQuery", {"callback_query_id": callback.get("id")})
        return {"ok": True}

    text_value = str(message.get("text", "")).strip()
    command = text_value.split()[0].split("@")[0].lower() if text_value else ""
    if command in ("/start", "/help"):
        await telegram_api_call(token, "sendMessage", {
            "chat_id": chat_id,
            "text": f"به فروشگاه {brand.name} خوش آمدید.\n/catalog مشاهده محصولات\n/myorders مشاهده سفارش‌ها",
        })
    elif command == "/catalog":
        products = list(db.scalars(select(StoreProduct).where(
            StoreProduct.brand_id == brand.id, StoreProduct.is_active.is_(True)
        ).order_by(StoreProduct.name).limit(30)))
        if not products:
            await telegram_api_call(token, "sendMessage", {"chat_id": chat_id, "text": "در حال حاضر محصول فعالی وجود ندارد."})
        else:
            keyboard = [[{"text": f"{p.name} · {p.price_minor} {p.currency}", "callback_data": f"buy:{p.id}"}] for p in products]
            await telegram_api_call(token, "sendMessage", {
                "chat_id": chat_id, "text": "برای ثبت درخواست، محصول موردنظر را انتخاب کنید:",
                "reply_markup": {"inline_keyboard": keyboard},
            })
    elif command == "/myorders":
        customer = db.scalar(select(Client).where(
            Client.brand_id == brand.id, Client.telegram_id == str(telegram_user["id"])
        ))
        orders = list(db.scalars(select(StoreOrder).where(
            StoreOrder.brand_id == brand.id, StoreOrder.client_id == customer.id
        ).order_by(StoreOrder.created_at.desc()).limit(5))) if customer else []
        if not orders:
            answer = "هنوز سفارشی برای حساب شما ثبت نشده است."
        else:
            answer = "آخرین سفارش‌های شما:\n" + "\n".join(
                f"• {row.id[:8]} — {row.status} — {row.total_minor} {row.currency}" for row in orders
            )
        await telegram_api_call(token, "sendMessage", {"chat_id": chat_id, "text": answer})
    else:
        await telegram_api_call(token, "sendMessage", {
            "chat_id": chat_id, "text": "دستور نامعتبر است. از /catalog یا /myorders استفاده کنید.",
        })
    return {"ok": True}
