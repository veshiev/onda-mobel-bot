"""Initial schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("telegram_id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(), nullable=True),
        sa.Column("firstname", sa.String(), nullable=True),
        sa.Column("lastname", sa.String(), nullable=True),
        sa.Column("registration_date", sa.DateTime(), nullable=False),
        sa.Column("is_admin", sa.Boolean(), nullable=False))
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=True)
    op.create_table("categories",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category_type", sa.String(40), nullable=False),
        sa.Column("type_key", sa.String(40), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("furniture",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category_id", sa.String(36), sa.ForeignKey("categories.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category_name", sa.String(120), nullable=False),
        sa.Column("country_origin", sa.String(30), nullable=False),
        sa.Column("subtype", sa.String(30), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False))
    op.create_table("furniture_photos",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("furniture_id", sa.String(36), sa.ForeignKey("furniture.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_path", sa.String(512), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("cooperation_requests",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("telegram_id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_index("ix_cooperation_requests_telegram_id", "cooperation_requests", ["telegram_id"])

def downgrade():
    op.drop_index("ix_cooperation_requests_telegram_id", table_name="cooperation_requests")
    op.drop_table("cooperation_requests")
    op.drop_table("furniture_photos")
    op.drop_table("furniture")
    op.drop_table("categories")
    op.drop_index("ix_users_telegram_id", table_name="users")
    op.drop_table("users")
