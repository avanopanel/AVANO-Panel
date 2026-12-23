from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from app.config import settings
password_hash = PasswordHash.recommended()
def hash_password(password: str) -> str:
    return password_hash.hash(password)
def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)
def create_access_token(subject: str, role: str, brand_id: str | None) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": subject, "role": role, "brand_id": brand_id, "iat": now,
               "exp": now + timedelta(minutes=settings.access_token_minutes), "iss": "avano-control-plane"}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm],
                      issuer="avano-control-plane", options={"require": ["exp", "iat", "sub", "iss"]})
