# As bibliotecas, nas versões exatas do uv.lock.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS dependencies
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Os modelos, em uma etapa só deles: mudar uma rota não baixa 300 MB de novo.
FROM dependencies AS models
COPY src/settings.py src/settings.py
COPY src/domain src/domain
COPY src/infrastructure src/infrastructure
RUN PYTHONPATH=src .venv/bin/python -m infrastructure.translation.download

FROM python:3.12-slim-bookworm
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --from=dependencies /app/.venv .venv
COPY --from=models /app/models models
COPY alembic.ini ./
COPY migrations migrations
COPY src src
# Em número, porque o Kubernetes só confere que não é root quando o usuário é um número.
USER 10001:10001
CMD ["python", "src/main.py"]
