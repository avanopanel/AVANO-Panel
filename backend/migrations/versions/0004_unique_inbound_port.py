"""Enforce unique listen port for each node's inbounds."""
from alembic import op
import sqlalchemy as sa

revision = "0004_unique_inbound_port"
down_revision = "0003_bigint_counters"
branch_labels = None
depends_on = None

CONSTRAINT = "uq_inbound_node_port"

def upgrade():
    inspector = sa.inspect(op.get_bind())
    existing = {item["name"] for item in inspector.get_unique_constraints("inbounds")}
    if CONSTRAINT not in existing:
        with op.batch_alter_table("inbounds") as batch:
            batch.create_unique_constraint(CONSTRAINT, ["node_id", "listen_port"])

def downgrade():
    inspector = sa.inspect(op.get_bind())
    existing = {item["name"] for item in inspector.get_unique_constraints("inbounds")}
    if CONSTRAINT in existing:
        with op.batch_alter_table("inbounds") as batch:
            batch.drop_constraint(CONSTRAINT, type_="unique")
