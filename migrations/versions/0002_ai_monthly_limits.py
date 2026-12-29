"""Cria a tabela do limite mensal de gasto com IA."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE ai.monthly_limits (
            id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            key_hash    varchar(64)    NOT NULL,
            limit_usd   numeric(10, 2) NOT NULL,
            created_at  timestamptz    NOT NULL DEFAULT now(),
            updated_at  timestamptz    NOT NULL DEFAULT now(),
            CONSTRAINT uq_monthly_limits_key_hash UNIQUE (key_hash)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE ai.monthly_limits")
