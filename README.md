# ChicoAPI

A API do [ChicoAI](https://github.com/BrunoAlbuMaia/ChicoAI). Primeiro um tradutor, para ajudar na imersão em inglês. Depois, um agente.

> Em desenvolvimento. Por enquanto a API só diz que está no ar. A tradução entra na Sprint 2.

## Ligar

**Precisa de:** [uv](https://docs.astral.sh/uv/getting-started/installation/). Ele baixa o Python 3.12 sozinho.

```powershell
uv sync
uv run python src/main.py
```

Abra http://127.0.0.1:8000/health/live. A documentação das rotas fica em http://127.0.0.1:8000/docs.

A API atende só o próprio computador. Para desligar, `Ctrl+C`.

## Configurar

Nada é obrigatório. Para mudar a porta ou os logs, copie `.env.example` para `.env` e edite.

## Conferir

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run lint-imports
uv run pytest
```

São as mesmas conferências feitas pelo GitHub a cada envio.

## Pastas

| Pasta | O que tem |
|---|---|
| `src/application` | Entrada HTTP: rotas e controllers |
| `src/service` | Regras de negócio |
| `src/domain` | Entidades, interfaces e erros |
| `src/infrastructure` | Tradução, IA, banco e o que mais for externo |
| `tests` | Testes de unidade e de integração |
