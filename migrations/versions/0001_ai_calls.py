"""Cria as tabelas de consumo de IA."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS ai")
    op.execute("""
        CREATE TABLE ai.calls (
            id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            key_hash     varchar(64)  NOT NULL,
            request_id   uuid,
            feature      varchar(50)  NOT NULL,
            provider     varchar(50)  NOT NULL,
            model        varchar(100) NOT NULL,
            status       varchar(20)  NOT NULL,
            error_code   varchar(50),
            duration_ms  integer      NOT NULL,
            cost_usd     numeric(20, 10),
            created_at   timestamptz  NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX ix_calls_key_hash_created_at ON ai.calls (key_hash, created_at)")
    op.execute("""
        CREATE TABLE ai.call_items (
            id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            call_id            uuid           NOT NULL,
            unit               varchar(50)    NOT NULL,
            quantity           numeric(20, 3) NOT NULL,
            price_per_million  numeric(20, 6),
            cost_usd           numeric(20, 10),
            CONSTRAINT fk_call_items_calls
                FOREIGN KEY (call_id) REFERENCES ai.calls (id) ON DELETE CASCADE,
            CONSTRAINT uq_call_items_call_unit UNIQUE (call_id, unit)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE ai.call_items")
    op.execute("DROP TABLE ai.calls")
    # Sem CASCADE: se houver outra tabela no schema, para em vez de apagar.
    op.execute("DROP SCHEMA ai")
