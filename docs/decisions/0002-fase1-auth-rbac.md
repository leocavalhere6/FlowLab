# ADR 0002 — Autenticação, isolamento multi-tenant e consentimento auditável (Fase 1)

- Status: aceito
- Data: 2026-12-28
- Escopo: spec §2, §3 (Módulos A–C), §6, §7, §9 e §12 (Fase 1)

## Contexto

A API precisa autenticar usuários, isolar recursos por workspace, aplicar papéis no servidor e
garantir que nenhuma mensagem seja processada sem consentimento válido e auditável.

## Decisões

1. **Argon2id (`argon2-cffi`) para senhas**: hash com sal e parâmetros da biblioteca; a coluna
   `users.password_hash` nunca armazena senha em texto puro e a verificação usa mensagem de erro
   genérica.
2. **JWT HS256 de acesso (`PyJWT`)**: claims `sub`, `iat`, `exp`, `jti`, `type`; `jwt_secret`
   tipado como `SecretStr` e carregado de variável de ambiente. Em `production`, o segredo
   fictício padrão de desenvolvimento é rejeitado na inicialização. Não há refresh tokens nesta
   versão (logout é simplesmente descartar o token no cliente; sem revogação server-side).
3. **Workspace ativo via `X-Workspace-ID` + membership no banco**: o token identifica apenas o
   usuário; toda rota de negócio valida em cada requisição que o usuário é membro do workspace
   informado. Isso permite troca de workspace sem emitir novo token e garante que remoção de
   membro invalide o acesso imediatamente. A ausência do header retorna `400`; acesso a
   workspace não autorizado retorna `403` sem revelar sua existência.
4. **RBAC validado no backend por dependência (`require_roles`)**: OWNER gerencia membros;
   OWNER/ADMIN administram canais, contatos e consentimentos; OPERATOR/VIEWER têm acesso de
   leitura a esses recursos nesta fase. Papéis de escrita de templates/campanhas entram na Fase 3.
5. **Rate limiting de login em memória** (10 tentativas / 60 s por IP + e-mail): proteção básica
   para desenvolvimento; em múltiplos processos/replicas deve ser migrado para Redis (limitação
   documentada).
6. **Onboarding transacional**: `POST /auth/register` cria usuário + workspace + membership
   `OWNER` + registros de auditoria em uma única transação PostgreSQL.
7. **Convite sem envio de e-mail**: `POST /workspaces/current/invitations` associa um usuário já
   cadastrado, adequado ao ambiente fictício local; não há serviço de e-mail nem tokens de
   convite nesta versão.
8. **Consentimento como eventos append-only**: tabela `consent_events` com `GRANTED`/`REVOKED`,
   origem, finalidade, evidência e timestamp; trigger PostgreSQL bloqueia `UPDATE`/`DELETE`.
   A validade é derivada do último evento por `(contact_id, channel_type, purpose)` somada ao
   estado ativo do contato, centralizada em `ConsentService.has_valid_consent` para reuso no
   despacho e na revalidação imediatamente antes do provedor sandbox.
9. **Soft delete de contatos**: `is_active = false` preserva o histórico de consentimento e faz
   o contato perder elegibilidade imediatamente.
10. **Verificação de saúde simulada de canais**: determinística a partir de `is_active` e de
    marcadores no `external_reference` (`degraded`, `error`), sem QR Code, pareamento ou
    chamadas externas. Toda mudança de estado é registrada em `audit_logs`.

## Consequências

- Nenhum recurso de negócio pode ser lido ou alterado sem membership validada no banco.
- A auditoria registra login, cadastro, membros/papéis, canais e consentimentos sem expor
  senhas ou tokens.
- Permissões de templates/campanhas, importação CSV de contatos e refresh tokens ficam para
  fases futuras, mantendo o escopo desta fase pequeno e verificável.
