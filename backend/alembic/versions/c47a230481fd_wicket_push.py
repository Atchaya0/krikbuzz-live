"""Persist opt-in wicket push subscriptions and outstanding events."""
from alembic import op
import sqlalchemy as sa

revision = "c47a230481fd"
down_revision = "24960e433a55"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("push_subscriptions",
        sa.Column("endpoint", sa.Text(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("keys", sa.JSON(), nullable=False))
    op.create_index("ix_push_subscriptions_user_id", "push_subscriptions", ["user_id"])
    op.create_table("push_events",
        sa.Column("delivery_id", sa.Integer(), sa.ForeignKey("deliveries.id"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade():
    op.drop_table("push_events")
    op.drop_index("ix_push_subscriptions_user_id", table_name="push_subscriptions")
    op.drop_table("push_subscriptions")
