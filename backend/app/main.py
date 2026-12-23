from datetime import datetime, timedelta, timezone
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session
import jwt

from app.config import settings
from app.db import Base, engine, get_db
from app.models import AdminUser, AuditLog, Brand, Client, Node, Plan, Subscription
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
    return list(db.scalars(query))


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
