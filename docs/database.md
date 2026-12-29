# Banco de dados

PostgreSQL 16 é a fonte de verdade dos dados de negócio. O esquema é versionado exclusivamente
por migrations Alembic em `services/api/migrations/versions/`; não se utiliza `create_all` em
produção.

Todas as colunas de tempo usam `TIMESTAMPTZ` (UTC no banco, conversão para o fuso do usuário
na interface). Chaves primárias são UUID. Recursos de negócio possuem `workspace_id` ou relação
inequívoca com um workspace, permitindo isolamento multi-tenant em todas as consultas.

## Migrações aplicadas

| Revisão | Conteúdo |
| --- | --- |
| `0001_initial_users` | Tabela `users` |
| `0002_auth_workspaces_audit` | `workspaces`, `workspace_members`, `audit_logs` |
| `0003_channels` | `channels` (somente `provider = 'SANDBOX'`) |
| `0004_contacts_consents` | `contacts`, `consent_events` e trigger append-only |

### `users`

| Coluna | Tipo | Restrições |
| --- | --- | --- |
| `id` | `UUID` | PK |
| `email` | `VARCHAR(255)` | `NOT NULL`, `UNIQUE`, índice `ix_users_email` |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` (Argon2id; nunca senha em texto puro) |
| `display_name` | `VARCHAR(120)` | `NOT NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL`, default `now()` |

### `workspaces` e `workspace_members`

`workspaces`: `id`, `name` (`VARCHAR(120)`), `created_at`, `updated_at`.

`workspace_members`: `id`, `workspace_id` (FK CASCADE), `user_id` (FK CASCADE),
`role` (`OWNER`, `ADMIN`, `OPERATOR`, `VIEWER` com CHECK), `created_at`.
Restrição `UNIQUE (workspace_id, user_id)`; índices em `workspace_id` e `user_id`.

Papéis (spec §2): `OWNER` gerencia membros e tem acesso total; `ADMIN` gerencia canais,
contatos, consentimentos, templates e campanhas (não altera membros nem o owner);
`OPERATOR` consulta contatos/canais e cria templates/campanhas; `VIEWER` é somente leitura.

### `audit_logs`

`id`, `workspace_id` (FK SET NULL; nulo em ações pré-workspace como login),
`actor_user_id` (FK SET NULL), `action`, `resource_type`, `resource_id`, `metadata` (`JSONB`),
`created_at`. Índices em `workspace_id` e `actor_user_id`.
Registra login, cadastro, criação de workspace, alteração de membros/papéis e ações em
canais e consentimentos. Nunca armazena senhas ou tokens.

### `channels`

`id`, `workspace_id` (FK CASCADE), `name`, `provider` (CHECK `= 'SANDBOX'`),
`external_reference`, `status` (`CONNECTED`, `DISCONNECTED`, `DEGRADED`, `ERROR`),
`last_health_check_at`, `is_active`, `created_at`, `updated_at`.
`UNIQUE (workspace_id, external_reference)`; índices em `workspace_id` e `(workspace_id, status)`.
Representa apenas instâncias simuladas — não há QR Code, pareamento ou sessão real.

### `contacts` e `consent_events`

`contacts`: `id`, `workspace_id` (FK CASCADE), `display_name`, `contact_reference`,
`tags` (`JSONB`, lista de strings), `metadata` (`JSONB`, valores não sensíveis),
`is_active` (soft delete), `created_at`, `updated_at`.
`UNIQUE (workspace_id, contact_reference)`; índices em `workspace_id` e `(workspace_id, is_active)`.

`consent_events`: `id`, `workspace_id` (FK CASCADE), `contact_id` (FK CASCADE),
`channel_type`, `purpose`, `action` (`GRANTED` ou `REVOKED` com CHECK), `source`,
`evidence_reference` (opcional), `occurred_at`, `created_at`.
Índice `(contact_id, channel_type, purpose, occurred_at)` para consultar o evento vigente.

**Imutabilidade:** o trigger `trg_consent_events_append_only` bloqueia `UPDATE` e `DELETE` em
`consent_events`. O estado efetivo é derivado do último evento por `(contact_id, channel_type, purpose)`
e da flag `contacts.is_active`. A função `has_valid_consent` em `app/contacts/service.py`
é o ponto único de verificação reutilizado pelo despacho (Fase 3) e pelo processor (Fase 5).

### `templates`

`id`, `workspace_id` (FK CASCADE), `created_by`, `name`, `purpose`, `body`,
`allowed_variables` (`JSONB`), `status` (`DRAFT`, `ACTIVE`, `ARCHIVED`), `version`,
`created_at`, `updated_at`. Templates arquivados não podem ser reativados; mensagens guardam
a versão e conteúdo renderizado usados no despacho.

### `campaigns`, `campaign_recipients` e `messages`

Campanhas vinculam workspace, canal sandbox e template; estado começa em `DRAFT`. Cada
destinatário selecionado tem estado `ELIGIBLE`, `EXCLUDED_NO_CONSENT` ou `EXCLUDED_INACTIVE`.
Na solicitação de despacho, consentimento é verificado novamente. Cada elegível recebe uma
mensagem com `idempotency_key` única, versão do template, conteúdo renderizado e estado
`PENDING`. A unicidade de `recipient_id` evita mensagens duplicadas por reenvio.

### `outbox_events`

Armazena `campaign.dispatch_requested.v1`, `correlation_id`, payload com campanha, workspace e
IDs das mensagens, status (`PENDING`, `PUBLISHED`, `CANCELLED`) e timestamps. O outbox
publisher envia eventos pendentes ao Queue Service e só marca `PUBLISHED` após resposta `202`;
falhas deixam o evento pendente para nova entrega.

### `message_attempts`

`id`, `workspace_id`, `message_id`, `attempt_number`, `status`, `error_code`, `started_at` e
`completed_at`. `UNIQUE (message_id, attempt_number)` torna a gravação de uma tentativa
idempotente; o worker Python e BullMQ usam o número de tentativa do job para conciliar
redelivery e histórico.

## Ambientes

- Desenvolvimento: banco `flowlab`, criado por `compose.yaml`.
- Testes de integração: banco `flowlab_test`, criado por `scripts/test.sh` e configurado por
  `TEST_DATABASE_URL` / `DATABASE_URL`. Antes de cada teste, `TRUNCATE ... CASCADE` limpa os
  dados sem desativar o trigger append-only; ao final, `alembic downgrade base` valida a
  reversibilidade das migrations.
