"""Liga o Alembic ao banco das configurações: uv run alembic upgrade head"""

import asyncio

from alembic import context
from sqlalchemy import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from infrastructure.database.tables import metadata
from settings import ENV_PREFIX, load_settings


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=metadata, include_schemas=True)
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    url = load_settings().database_url
    if url is None:
        raise SystemExit(f"Falta o endereço do banco, em {ENV_PREFIX}DATABASE_URL.")
    engine = create_async_engine(url.get_secret_value(), poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.run_sync(migrate)
    await engine.dispose()


asyncio.run(main())
