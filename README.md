# FlowLab

Projeto educacional de portfólio para estudar uma plataforma SaaS com API FastAPI, PostgreSQL,
filas BullMQ, processamento assíncrono em Python e adapter Go com provedor **sandbox**.
Não é afiliado ao ChipFlow e não utiliza integrações não oficiais com WhatsApp.
Todos os dados de desenvolvimento são fictícios.

A especificação completa está em [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) e as regras de
trabalho em [`AGENTS.md`](AGENTS.md).

## Status atual

**Fases 4 e 5 implementadas (fila e processamento Python)** sobre as Fases 0–3:

- `compose.yaml` com PostgreSQL, Redis, migração, API, outbox publisher, Queue Service e Processor.
- API FastAPI modular com configuração validada, logging JSON, `X-Request-ID` e CORS restrito.
- Health checks `/api/v1/health/live` e `/api/v1/health/ready` (checa PostgreSQL).
- Cadastro/login com Argon2id + JWT HS256, rate limiting no login, `/auth/me`.
- Workspaces, membros e RBAC (`OWNER`, `ADMIN`, `OPERATOR`, `VIEWER`) com isolamento por
  `X-Workspace-ID` validado contra membership no banco.
- CRUD de canais sandbox com health check simulado determinístico.
- CRUD de contatos (soft delete) e consentimento auditável append-only (concessão,
  revogação, estado vigente e bloqueio por trigger no banco).
- Auditoria de ações críticas em `audit_logs`; 6 migrations Alembic reproduzíveis.
- Frontend Next.js com cadastro, login e sessão em cookie `HttpOnly`.
- Layout responsivo com navegação, workspace ativo e troca entre workspaces associados.
- Dashboard inicial com contagens da API e indicação explícita de simulação.
- Gestão de canais sandbox: criação, edição, ativação/desativação e health check simulado.
- Gestão de contatos: criação, edição, desativação e histórico de concessão/revogação de
  consentimento.
- Templates versionados com variáveis permitidas, preview fictício e estados de rascunho,
  ativo e arquivado.
- Campanhas sandbox com seleção de contatos, contagem de elegibilidade, revalidação de
  consentimento ao despachar, cancelamento e mensagens idempotentes.
- Outbox transacional `campaign.dispatch_requested.v1` publicada no Queue Service com redelivery
  idempotente e jobs BullMQ com IDs estáveis, retry exponencial e estado consultável.
- Bridge HTTP autenticada com timeout entre o worker BullMQ e o Processing Service Python.
- Processing Service revalida workspace, estado do canal e consentimento; registra tentativas
  idempotentes em `message_attempts`.
- Páginas web de templates e campanhas; os processos backend são iniciados pelo Compose.
- Estados de carregamento, erro e vazio nas áreas principais; autorização de escrita refletida
  pela interface e validada novamente pela API.

Fases seguintes: adapter Go e simulador sandbox (Fase 6), depois PgBouncer e observabilidade
operacional ampliada (Fase 7). Nesta etapa o Processing Service deixa mensagens no estado
`PROCESSING`, aguardando a integração do provider da Fase 6. Ainda não há teste end-to-end de
navegador.

## Pré-requisitos

- Docker + Docker Compose
- Python 3.11+
- Node.js 22+

## Executar localmente

```bash
cp .env.example .env          # credenciais fictícias de desenvolvimento
docker compose up -d --build --wait
```

A documentação interativa da API fica em `http://localhost:8000/docs`.

Em outro terminal, inicie o frontend:

```bash
cp apps/web/.env.example apps/web/.env.local
cd apps/web
npm ci
npm run dev
```

A interface fica em `http://localhost:3000`. O cadastro cria um usuário fictício e um workspace
OWNER na API local.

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

O GitHub Actions executa os checks da API e do frontend em paralelo em cada push, pull request
e execução manual. O job da API usa PostgreSQL 16 efêmero; o job web instala as dependências
pelo lockfile, valida tipos e lint, executa Vitest e gera o build do Next.js.

## Documentação

- [`docs/api-contracts.md`](docs/api-contracts.md) — contratos HTTP públicos
- [`docs/frontend.md`](docs/frontend.md) — páginas, sessão e proxy web para a API
- [`docs/database.md`](docs/database.md) — esquema e migrations
- [`docs/decisions/`](docs/decisions/) — decisões arquiteturais registradas
