"""Add Xray inbound and store order tables."""
from alembic import op
import sqlalchemy as sa

revision = "0002_inbounds_store"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "inbounds",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("brand_id", sa.String(36), sa.ForeignKey("brands.id"), nullable=False),
        sa.Column("node_id", sa.String(36), sa.ForeignKey("nodes.id"), nullable=False),
        sa.Column("tag", sa.String(80), nullable=False),
        sa.Column("protocol", sa.String(30), nullable=False),
        sa.Column("listen_port", sa.Integer(), nullable=False),
        sa.Column("network", sa.String(30), nullable=False),
        sa.Column("security", sa.String(30), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("node_id", "tag", name="uq_inbound_node_tag"),
        sa.UniqueConstraint("node_id", "listen_port", name="uq_inbound_node_port"),
    )
    op.create_index("ix_inbounds_brand_id", "inbounds", ["brand_id"])
    op.create_index("ix_inbounds_node_id", "inbounds", ["node_id"])

    op.create_table(
        "store_products",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("brand_id", sa.String(36), sa.ForeignKey("brands.id"), nullable=False),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("name", sa.String(140), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("price_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("delivery_type", sa.String(30), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("brand_id", "code", name="uq_store_product_brand_code"),
    )
    op.create_index("ix_store_products_brand_id", "store_products", ["brand_id"])

    op.create_table(
        "store_orders",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("brand_id", sa.String(36), sa.ForeignKey("brands.id"), nullable=False),
        sa.Column("client_id", sa.String(36), sa.ForeignKey("clients.id"), nullable=False),
        sa.Column("product_id", sa.String(36), sa.ForeignKey("store_products.id"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("total_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("admin_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_store_orders_brand_id", "store_orders", ["brand_id"])
    op.create_index("ix_store_orders_client_id", "store_orders", ["client_id"])

    op.create_table(
        "store_payments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("store_orders.id"), nullable=False),
        sa.Column("provider", sa.String(60), nullable=False),
        sa.Column("provider_reference", sa.String(160), nullable=True),
        sa.Column("amount_minor", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("confirmed_by", sa.String(36), sa.ForeignKey("admin_users.id"), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_store_payments_order_id", "store_payments", ["order_id"])


def downgrade():
    op.drop_index("ix_store_payments_order_id", table_name="store_payments")
    op.drop_table("store_payments")
    op.drop_index("ix_store_orders_client_id", table_name="store_orders")
    op.drop_index("ix_store_orders_brand_id", table_name="store_orders")
    op.drop_table("store_orders")
    op.drop_index("ix_store_products_brand_id", table_name="store_products")
    op.drop_table("store_products")
    op.drop_index("ix_inbounds_node_id", table_name="inbounds")
    op.drop_index("ix_inbounds_brand_id", table_name="inbounds")
    op.drop_table("inbounds")
