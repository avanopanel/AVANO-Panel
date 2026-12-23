import argparse
from sqlalchemy import select
from app.db import Base, SessionLocal, engine
from app.models import AdminUser
from app.security import hash_password
def main():
    parser = argparse.ArgumentParser(description="Create first AVANO super administrator.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--password", required=True)
    args = parser.parse_args()
    if len(args.password) < 14:
        parser.error("Password must contain at least 14 characters.")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        email = args.email.strip().lower()
        if db.scalar(select(AdminUser).where(AdminUser.email == email)):
            parser.error("Administrator already exists.")
        db.add(AdminUser(email=email, full_name=args.name.strip(), password_hash=hash_password(args.password),
                         role="super_admin", brand_id=None))
        db.commit()
    print(f"Created super administrator: {email}")
if __name__ == "__main__":
    main()
