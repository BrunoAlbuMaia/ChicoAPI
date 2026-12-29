# ChicoAPI

A API do [ChicoAI](https://github.com/BrunoAlbuMaia/ChicoAI). Primeiro um tradutor, para ajudar na imersão em inglês. Depois, um agente.

> Em desenvolvimento. A API já traduz entre português e inglês, sem internet ou com IA, e o Chico já a usa.

## Ligar

**Precisa de:** [uv](https://docs.astral.sh/uv/getting-started/installation/). Ele baixa o Python 3.12 sozinho.

```powershell
uv sync
uv run python -m infrastructure.translation.download
uv run python src/main.py
```

A segunda linha baixa os modelos de tradução, cerca de 300 MB, e só é necessária na primeira vez.

## Traduzir

Abra http://127.0.0.1:8000/docs, clique em **POST /v1/translations**, depois em **Try it out**, escreva o texto e clique em **Execute**.

Ou pelo PowerShell:

```powershell
$corpo = @{ text = "Essa música não sai da minha cabeça!" } | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:8000/v1/translations -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($corpo))
```

A API descobre o idioma e traduz para o outro. Em palavras soltas ela pode se enganar: nesse caso, informe `source` com `pt` ou `en`.

### Com IA

Para traduções melhores, envie a sua chave da [OpenAI](https://platform.openai.com/api-keys) no cabeçalho `X-AI-Key`. O modelo é opcional, no campo `model`. Sem ele, vale o `gpt-6-luna`.

```http
POST /v1/translations
X-AI-Key: sua-chave
Content-Type: application/json

{ "text": "Bora marcar um café?", "model": "gpt-6-luna" }
```

O texto vai para a OpenAI, e o uso é cobrado na conta da chave. A API não guarda a chave.

Na resposta, `engine` diz quem traduziu: `ai` ou `local`. Se a IA falhar, o modelo local traduz e `warning` diz o motivo.

### Consumo de IA

Com um PostgreSQL configurado, a API anota o que cada chamada de IA gastou, sem o texto e sem a chave. Para usar um neste computador, com o Docker ligado:

```powershell
docker compose up -d
# No .env: CHICO_DATABASE_URL=postgresql://chico:chico@127.0.0.1:5433/chico
uv run alembic upgrade head
```

`GET /v1/usage`, com a mesma `X-AI-Key`, mostra o consumo e o limite do mês, do primeiro ao último dia, no horário do Brasil. O custo é estimado pelos preços em `src/infrastructure/ai/prices.py`. O valor oficial é o do painel da OpenAI.

`PUT /v1/usage/limit`, com `{"limit_usd": 2.50}`, muda o limite, que começa em 1 dólar. Ao atingi-lo, o modelo local traduz até o mês virar.

Sem configurar nada, a API atende só o próprio computador. Para desligar, `Ctrl+C`.

## Configurar

Nada é obrigatório. Para mudar a porta ou os logs, copie `.env.example` para `.env` e edite.

Para atender por outro endereço, preencha `CHICO_PUBLIC_HOST` e `CHICO_ACCESS_TOKEN`. Um não funciona sem o outro. Quem chama envia `Authorization: Bearer <token>`.

## Publicar no Kubernetes

O GitHub publica sozinho cada envio para a `main`, no namespace `prd` e só por HTTPS. A imagem já leva os modelos.

Antes do primeiro envio, crie no GitHub o ambiente `prd` com os secrets `KUBECONFIG`, a chave do cluster em base64, e `ACCESS_TOKEN`, com 32 letras ou mais. `DISCORD_WEBHOOK` é opcional.

## Conferir

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run lint-imports
uv run pytest
```

São as mesmas conferências feitas pelo GitHub a cada envio. Os testes com os modelos de verdade só rodam onde eles foram baixados.

## Pastas

| Pasta | O que tem |
|---|---|
| `src/application` | Entrada HTTP: rotas e controllers |
| `src/service` | Regras de negócio |
| `src/domain` | Entidades, interfaces e erros |
| `src/infrastructure` | Tradução, IA, banco e o que mais for externo |
| `tests` | Testes de unidade e de integração |

## Créditos

Os modelos de tradução derivam do [OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT), da Universidade de Helsinque, com licença [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/):

- **Português para inglês:** versão do [Argos Translate](https://github.com/argosopentech/argos-translate).
- **Inglês para português:** [opus-mt-tc-big-en-pt](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-pt), [convertido por gabrielsmash](https://huggingface.co/gabrielsmash/opus-mt-tc-big-en-pt-ct2-int8).

Eles rodam com o [CTranslate2](https://github.com/OpenNMT/CTranslate2). O idioma é descoberto com o [py3langid](https://github.com/adbar/py3langid).
