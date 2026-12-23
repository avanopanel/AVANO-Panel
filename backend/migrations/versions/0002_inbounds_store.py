"""Add Xray inbound and store order tables."""
from alembic import op
from app.models import Inbound, StoreOrder, StorePayment, StoreProduct

revision = "0002_inbounds_store"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    for table in (Inbound.__table__, StoreProduct.__table__, StoreOrder.__table__, StorePayment.__table__):
        table.create(bind=bind, checkfirst=True)

def downgrade():
    bind = op.get_bind()
    for table in (StorePayment.__table__, StoreOrder.__table__, StoreProduct.__table__, Inbound.__table__):
        table.drop(bind=bind, checkfirst=True)
