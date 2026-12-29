# FlowLab

Projeto educacional de portfólio para estudar uma plataforma SaaS com API FastAPI, PostgreSQL,
filas BullMQ, processamento assíncrono em Python e adapter Go com provedor **sandbox**.
Não é afiliado ao ChipFlow e não utiliza integrações não oficiais com WhatsApp.
Todos os dados de desenvolvimento são fictícios.

A especificação completa está em [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) e as regras de
trabalho em [`AGENTS.md`](AGENTS.md).

## Status atual

**Fase 1 concluída (API e persistência)** — primeira fatia (fundação) + Fase 1 completa:

- `compose.yaml` com apenas PostgreSQL (volume persistente e healthcheck).
- API FastAPI modular com configuração validada, logging JSON, `X-Request-ID` e CORS restrito.
- Health checks `/api/v1/health/live` e `/api/v1/health/ready` (checa PostgreSQL).
- Cadastro/login com Argon2id + JWT HS256, rate limiting no login, `/auth/me`.
- Workspaces, membros e RBAC (`OWNER`, `ADMIN`, `OPERATOR`, `VIEWER`) com isolamento por
  `X-Workspace-ID` validado contra membership no banco.
- CRUD de canais sandbox com health check simulado determinístico.
- CRUD de contatos (soft delete) e consentimento auditável append-only (concessão,
  revogação, estado vigente e bloqueio por trigger no banco).
- Auditoria de ações críticas em `audit_logs`; 4 migrations Alembic reproduzíveis.

Fases seguintes (frontend, templates/campanhas/outbox, BullMQ/Redis, processor Python,
adapter Go, PgBouncer) serão implementadas incrementalmente.

## Pré-requisitos

- Docker + Docker Compose
- Python 3.11+

## Executar localmente

```bash
cp .env.example .env          # credenciais fictícias de desenvolvimento
docker compose up -d --wait postgres

cd services/api
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

A documentação interativa da API fica em `http://localhost:8000/docs`.

## Fluxo básico (dados fictícios)

```bash
# Cadastro: cria usuário + workspace + membership OWNER
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"owner@example.com","password":"FictitiousPass123!","display_name":"Owner","workspace_name":"Workspace Demo"}'
# Guarde access_token e workspace.id da resposta.

# Login e usuário autenticado
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"owner@example.com","password":"FictitiousPass123!"}'
curl -s http://localhost:8000/api/v1/auth/me -H "Authorization: Bearer $TOKEN"

# Todas as chamadas seguintes exigem Authorization + X-Workspace-ID
export AUTH="Authorization: Bearer $TOKEN"
export WS="X-Workspace-ID: $WORKSPACE_ID"

curl -s -X POST http://localhost:8000/api/v1/channels -H "$AUTH" -H "$WS" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Canal Sandbox","external_reference":"sandbox-demo-001"}'
curl -s -X POST http://localhost:8000/api/v1/contacts -H "$AUTH" -H "$WS" \
  -H 'Content-Type: application/json' \
  -d '{"display_name":"Contato Fictício","contact_reference":"contato-demo-001"}'
curl -s -X POST http://localhost:8000/api/v1/contacts/$CONTACT_ID/consents -H "$AUTH" -H "$WS" \
  -H 'Content-Type: application/json' \
  -d '{"channel_type":"SANDBOX","purpose":"notificacao_produto","source":"formulario-ficticio"}'
```

Contratos completos (rotas, papéis, campos e códigos de erro): [`docs/api-contracts.md`](docs/api-contracts.md).

## Testes, lint e typecheck

```bash
./scripts/test.sh
```

O script cria o banco isolado `flowlab_test`, aplica as migrations (`upgrade head`), executa
`ruff`, `mypy` e `pytest`, e faz `downgrade base` ao final.

O GitHub Actions executa os checks da API e do frontend em paralelo a cada push para `main`/
`master`, pull request e execução manual. O job da API usa PostgreSQL 16 efêmero; o job web
instala as dependências pelo lockfile, valida tipos e lint, executa Vitest e gera o build do
Next.js. Vitest permite zero testes por enquanto; os testes existentes continuam sendo executados.

## Documentação

- [`docs/api-contracts.md`](docs/api-contracts.md) — contratos HTTP públicos
- [`docs/database.md`](docs/database.md) — esquema e migrations
- [`docs/decisions/`](docs/decisions/) — decisões arquiteturais registradas
