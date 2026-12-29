# Contratos HTTP — API pública (`/api/v1`)

Todas as respostas são JSON. Erros usam o formato `{"detail": "..."}` (ou lista de erros de
validação do FastAPI). Toda resposta inclui o cabeçalho `X-Request-ID` (propagado quando
fornecido pela chamada).

## Autenticação e isolamento

- `Authorization: Bearer <JWT>` obrigatório em todos os endpoints, exceto `/auth/register`,
  `/auth/login` e `/health/*`.
- JWT HS256 com `sub` (user_id), `iat`, `exp`, `jti` e `type: "access"`; expiração configurada
  por `ACCESS_TOKEN_EXPIRE_MINUTES` (padrão 30). Sem refresh tokens nesta versão.
- `X-Workspace-ID: <UUID>` obrigatório nos endpoints de workspace e recursos de negócio.
  O backend valida membership do usuário antes de qualquer leitura ou mutação: header ausente
  ou inválido → `400`; usuário sem membership → `403` (sem revelar existência do workspace).
- Papéis: `OWNER`, `ADMIN`, `OPERATOR`, `VIEWER` (spec §2). Autorização sempre validada no
  servidor.

## Health

| Método e rota | Descrição | Resposta |
| --- | --- | --- |
| `GET /api/v1/health/live` | Liveness do processo | `200 {"status":"ok","service":"api"}` |
| `GET /api/v1/health/ready` | Readiness com `SELECT 1` no PostgreSQL | `200 {"status":"ready","database":"ok"}` ou `503 {"status":"unavailable","database":"error"}` |

Oops typo "路径" — fix to "Caminho" or "Rota".

## Dashboard

| Método e rota | Papel | Descrição |
| --- | --- | --- |
| `GET /api/v1/dashboard/summary` | qualquer membro | → `DashboardSummaryResponse` com `simulation: true`, dados do workspace, `channels` por estado (`CONNECTED`, `DISCONNECTED`, `DEGRADED`, `ERROR`), `channels_total`, `contacts_total`, `contacts_active` e `consents_valid` (contatos ativos com ao menos uma finalidade/canal com consentimento vigente) |

Os indicadores são agregados no servidor e representam dados de simulação. Indicadores de
campanhas, mensagens, filas e workers serão acrescentados conforme as Fases 3 e 7.

## Autenticação

| Método e rota | Papel | Corpo / retorno |
| --- | --- | --- |
| `POST /api/v1/auth/register` | público | `{"email","password"(8-128),"display_name","workspace_name"}` → `201 AuthResponse`; cria usuário, workspace e membership `OWNER` na mesma transação; e-mail duplicado → `409` |
| `POST /api/v1/auth/login` | público | `{"email","password"}` → `200 AuthResponse`; credenciais inválidas → `401`; limite de tentativas por IP+e-mail → `429` |
| `GET /api/v1/auth/me` | autenticado | → `200 {"user": UserResponse, "workspaces": [WorkspaceSummary]}` |

`AuthResponse`: `{"access_token", "token_type": "bearer", "expires_in", "user": UserResponse,
"workspace": WorkspaceSummary}`. `UserResponse`: `id`, `email`, `display_name`, `created_at`.
`WorkspaceSummary`: `id`, `name`, `role`.

## Workspaces e membros

| Método e rota | Papel | Descrição |
| --- | --- | --- |
| `GET /api/v1/workspaces/current` | qualquer membro | → `WorkspaceResponse` (`id`, `name`, `role`, `created_at`) |
| `GET /api/v1/workspaces/current/members` | qualquer membro | → `list[MemberResponse]` |
| `POST /api/v1/workspaces/current/invitations` | `OWNER` | `{"email","role":"ADMIN"\|"OPERATOR"\|"VIEWER"}` → `201 MemberResponse`; associa usuário já cadastrado (sem envio de e-mail); duplicidade → `409`, usuário inexistente → `404` |
| `PATCH /api/v1/workspaces/current/members/{member_id}` | `OWNER` | `{"role":"ADMIN"\|"OPERATOR"\|"VIEWER"}` → `200 MemberResponse`; alterar `OWNER` → `403` |
| `DELETE /api/v1/workspaces/current/members/{member_id}` | `OWNER` | → `204`; remover `OWNER` → `403` |

`MemberResponse`: `id`, `user_id`, `email`, `display_name`, `role`, `created_at`.

## Canais sandbox

| Método e rota | Papel | Descrição |
| --- | --- | --- |
| `GET /api/v1/channels` | qualquer membro | → `list[ChannelResponse]` do workspace |
| `POST /api/v1/channels` | `OWNER`, `ADMIN` | `{"name","external_reference"}` → `201 ChannelResponse`; inicia `DISCONNECTED`, `provider = SANDBOX`; referência duplicada no workspace → `409` |
| `GET /api/v1/channels/{channel_id}` | qualquer membro | → `ChannelResponse`; fora do workspace → `404` |
| `PATCH /api/v1/channels/{channel_id}` | `OWNER`, `ADMIN` | `{"name"?,"external_reference"?,"is_active"?}` → `200 ChannelResponse`; `is_active: false` força `DISCONNECTED` |
| `POST /api/v1/channels/{channel_id}/health-check` | `OWNER`, `ADMIN` | Verificação simulada determinística: inativo → `DISCONNECTED`; referência contém `degraded` → `DEGRADED`; contém `error` → `ERROR`; caso contrário → `CONNECTED`. Atualiza `last_health_check_at` e registra auditoria |

`ChannelResponse`: `id`, `workspace_id`, `name`, `provider`, `external_reference`, `status`,
`is_active`, `last_health_check_at`, `created_at`, `updated_at`.

## Contatos e consentimento

| Método e rota | Papel | Descrição |
| --- | --- | --- |
| `GET /api/v1/contacts` | qualquer membro | → lista de contatos ativos do workspace |
| `POST /api/v1/contacts` | `OWNER`, `ADMIN` | `{"display_name","contact_reference","tags"?,"metadata"?}` → `201 ContactResponse`; `metadata` aceita apenas valores não sensíveis (`string`, `number`, `boolean`, `null`); referência duplicada → `409` |
| `GET /api/v1/contacts/{contact_id}` | qualquer membro | → `ContactResponse` (inclui `is_active`) |
| `PATCH /api/v1/contacts/{contact_id}` | `OWNER`, `ADMIN` | campos opcionais → `200 ContactResponse` |
| `DELETE /api/v1/contacts/{contact_id}` | `OWNER`, `ADMIN` | → `204`; soft delete (`is_active = false`), preserva histórico |
| `POST /api/v1/contacts/{contact_id}/consents` | `OWNER`, `ADMIN` | `{"channel_type":"SANDBOX","purpose","source","evidence_reference"?}` → `201 ConsentEventResponse` (`GRANTED`); contato desativado → `409` |
| `GET /api/v1/contacts/{contact_id}/consents` | qualquer membro | → `{"events": [ConsentEventResponse], "current": [ConsentStatusItem]}` ordenado do mais recente para o mais antigo |
| `POST /api/v1/contacts/{contact_id}/consents/revoke` | `OWNER`, `ADMIN` | corpo igual ao de concessão → `201 ConsentEventResponse` (`REVOKED`) |

`ContactResponse`: `id`, `workspace_id`, `display_name`, `contact_reference`, `tags`,
`metadata`, `is_active`, `created_at`, `updated_at`.
`ConsentEventResponse`: `id`, `contact_id`, `channel_type`, `purpose`, `action`, `source`,
`evidence_reference`, `occurred_at`.
`ConsentStatusItem`: `channel_type`, `purpose`, `action`, `occurred_at`, `valid` (último evento
foi `GRANTED` e contato está ativo).

Consentimento é append-only e auditado: `has_valid_consent(db, workspace_id, contact_id,
channel_type, purpose)` retorna `true` somente quando o último evento para a tupla é `GRANTED`
e o contato está ativo. Revogação posterior bloqueia imediatamente novas elegibilidades.

## Templates

As operações de escrita aceitam `OWNER`, `ADMIN` e `OPERATOR`; ativar/arquivar exige
`OWNER` ou `ADMIN`. Todos os recursos são isolados por `X-Workspace-ID`.

| Método e rota | Descrição |
| --- | --- |
| `GET /api/v1/templates` | Lista templates do workspace |
| `POST /api/v1/templates` | Cria rascunho: `name`, `purpose`, `body`, `allowed_variables` |
| `GET /api/v1/templates/{template_id}` | Consulta template |
| `PATCH /api/v1/templates/{template_id}` | Edita rascunho/conteúdo ou muda estado para `ACTIVE`/`ARCHIVED`; edição de conteúdo incrementa versão |
| `POST /api/v1/templates/{template_id}/preview` | Recebe `values` e retorna texto renderizado; exige exatamente valores para as variáveis usadas |

Variáveis aceitas: `first_name` e `reference_code`. O preview usa valores fornecidos pelo
cliente, e o despacho usa nome e referência fictícios do contato.

## Campanhas e despacho

Escrita exige papel `OWNER`, `ADMIN` ou `OPERATOR`; qualquer membro pode ler.

| Método e rota | Descrição |
| --- | --- |
| `GET /api/v1/campaigns` | Lista campanhas e contagens do workspace |
| `POST /api/v1/campaigns` | Cria rascunho com `name`, `channel_id`, `template_id`, `contact_ids`; valida pertença ao workspace, template ativo e limite configurado |
| `GET /api/v1/campaigns/{campaign_id}` | Consulta campanha e elegibilidade por destinatário |
| `PATCH /api/v1/campaigns/{campaign_id}` | Altera o nome enquanto estiver em rascunho |
| `POST /api/v1/campaigns/{campaign_id}/dispatch` | Revalida canal conectado e consentimento; grava mensagens e evento `campaign.dispatch_requested.v1` na mesma transação |
| `POST /api/v1/campaigns/{campaign_id}/cancel` | Cancela rascunho ou despacho ainda pendente na outbox |

O despacho cria mensagens `PENDING` e um evento de outbox `PENDING`; esta fase ainda não
publica jobs nem chama provedor. Repetir despacho de campanha `QUEUED` retorna o recurso sem
duplicar mensagens/evento. O limite é `MAX_CAMPAIGN_RECIPIENTS` (padrão 100, máximo 1000).
Sem destinatário consentido, retorna `409` e conserva a reavaliação de elegibilidade.

## Contratos internos

Todos os endpoints abaixo ficam na rede Docker privada e exigem `Authorization: Bearer
<INTERNAL_SERVICE_TOKEN>`. O token compartilhado é somente configuração fictícia de
desenvolvimento; produção exige um segredo dedicado. Logs nunca incluem esse cabeçalho.

### Outbox Publisher → Queue Service

`POST /internal/v1/events/campaign-dispatch-requested` recebe o envelope persistido com
`event_id`, `event_type`, `workspace_id`, `aggregate_id`, `correlation_id`, `occurred_at` e
`payload` (`campaign_id`, `workspace_id`, `message_ids`). O Queue Service valida UUIDs,
versão e consistência do workspace/campaign e responde `202` depois de aceitar todos os jobs.
IDs BullMQ estáveis no formato `message-{message_id}` deduplicam redelivery do mesmo evento.
O publisher marca o evento `PUBLISHED` e as mensagens `QUEUED` somente após o `202`; erro
mantém a outbox pendente para retry.

### BullMQ Worker → Processing Service

`POST /internal/v1/messages/process` recebe `job_id`, `workspace_id`, `campaign_id`,
`message_id`, `correlation_id` e `attempt_number` (1–5). O Processor bloqueia a linha da
mensagem, confirma todas as relações dentro do workspace, revalida estado do canal e o
consentimento vigente e registra uma tentativa única por `(message_id, attempt_number)`.
Revogação resulta em `SKIPPED_NO_CONSENT` sem retry; canal indisponível resulta em
`SKIPPED_CHANNEL_UNAVAILABLE`; campanha cancelada resulta em `CANCELLED`.

O Queue Service usa timeout configurado, retry exponencial de até cinco tentativas para
falhas de rede/HTTP 5xx/429 e não repete HTTP 4xx. Jobs falhos ficam retidos para inspeção;
`GET /internal/v1/metrics` expõe contagens waiting/active/completed/failed/delayed. Os
health checks da fila estão em `/health/live` e `/health/ready`; no Processor, em
`/internal/v1/health/live` e `/internal/v1/health/ready`.

Nesta fase o Processor deixa a mensagem em `PROCESSING` e responde
`provider_stage: PENDING_PHASE_6`: o adapter Go/provider sandbox e os estados finais de
aceitação/entrega ainda pertencem à Fase 6.
