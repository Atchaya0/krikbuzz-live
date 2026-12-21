"""Index final deliveries for bounded completed-innings discovery."""
from alembic import op
import sqlalchemy as sa

revision = "ef392c4d1bed"
down_revision = "c47a230481fd"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("deliveries", sa.Column("innings_complete", sa.Boolean(), nullable=False, server_default=sa.false()))
    deliveries = sa.table("deliveries", sa.column("payload", sa.JSON()), sa.column("innings_complete", sa.Boolean()))
    op.execute(deliveries.update().where(deliveries.c.payload["scoreboard"]["status"].as_string() == "complete").values(innings_complete=True))
    op.create_index("ix_deliveries_completed_seq", "deliveries", ["seq"],
        postgresql_where=sa.text("innings_complete IS TRUE"), sqlite_where=sa.text("innings_complete IS 1"))
    op.create_index("ix_predictions_innings_over", "predictions", ["innings_id", "over"])
    op.create_index("ix_ai_jobs_status_delivery", "ai_jobs", ["status", "delivery_id"])


def downgrade():
    op.drop_index("ix_ai_jobs_status_delivery", table_name="ai_jobs")
    op.drop_index("ix_predictions_innings_over", table_name="predictions")
    op.drop_index("ix_deliveries_completed_seq", table_name="deliveries")
    op.drop_column("deliveries", "innings_complete")
