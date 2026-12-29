"""As tabelas. Toda mudança aqui pede uma migration nova."""

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    Uuid,
    text,
)

# Um schema por contexto, como nos outros projetos.
AI_SCHEMA = "ai"

metadata = MetaData()

# Uma linha por chamada de IA, para qualquer função e provedor. Função, provedor e situação são
# texto, e não listas fechadas no banco: uma novidade não pede migration.
calls = Table(
    "calls",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    # De quem é o gasto. A chave em si nunca vem para cá.
    Column("key_hash", String(64), nullable=False),
    # Liga à linha do log e junta as várias chamadas de um mesmo pedido.
    Column("request_id", Uuid),
    Column("feature", String(50), nullable=False),
    Column("provider", String(50), nullable=False),
    Column("model", String(100), nullable=False),
    Column("status", String(20), nullable=False),
    Column("error_code", String(50)),
    Column("duration_ms", Integer, nullable=False),
    # A soma dos itens, pronta para consultar. Vazio quando o custo é desconhecido.
    Column("cost_usd", Numeric(20, 10)),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Index("ix_calls_key_hash_created_at", "key_hash", "created_at"),
    schema=AI_SCHEMA,
)

# O que foi cobrado em cada chamada: hoje tokens; depois, segundos de áudio, imagens e o que vier.
call_items = Table(
    "call_items",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column(
        "call_id",
        ForeignKey(calls.c.id, name="fk_call_items_calls", ondelete="CASCADE"),
        nullable=False,
    ),
    Column("unit", String(50), nullable=False),
    Column("quantity", Numeric(20, 3), nullable=False),
    # O preço do dia da chamada.
    Column("price_per_million", Numeric(20, 6)),
    Column("cost_usd", Numeric(20, 10)),
    UniqueConstraint("call_id", "unit", name="uq_call_items_call_unit"),
    schema=AI_SCHEMA,
)

# O limite de gasto por mês que cada pessoa escolheu. Sem linha aqui, vale o inicial da API.
monthly_limits = Table(
    "monthly_limits",
    metadata,
    Column("id", Uuid, primary_key=True, server_default=text("gen_random_uuid()")),
    Column("key_hash", String(64), nullable=False),
    Column("limit_usd", Numeric(10, 2), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    UniqueConstraint("key_hash", name="uq_monthly_limits_key_hash"),
    schema=AI_SCHEMA,
)
