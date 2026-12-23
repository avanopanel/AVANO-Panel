"""Widen byte counters and minor-unit amounts to 64-bit integers."""
from alembic import op
import sqlalchemy as sa

revision = "0003_bigint_counters"
down_revision = "0002_inbounds_store"
branch_labels = None
depends_on = None

def upgrade():
    changes = [
        ("plans", "traffic_limit_bytes"),
        ("subscriptions", "used_bytes"),
        ("store_products", "price_minor"),
        ("store_orders", "total_minor"),
        ("store_payments", "amount_minor"),
    ]
    for table, column in changes:
        with op.batch_alter_table(table) as batch:
            batch.alter_column(column, existing_type=sa.Integer(), type_=sa.BigInteger())

def downgrade():
    changes = [
        ("plans", "traffic_limit_bytes"),
        ("subscriptions", "used_bytes"),
        ("store_products", "price_minor"),
        ("store_orders", "total_minor"),
        ("store_payments", "amount_minor"),
    ]
    for table, column in changes:
        with op.batch_alter_table(table) as batch:
            batch.alter_column(column, existing_type=sa.BigInteger(), type_=sa.Integer())
