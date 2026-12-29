# ADR 0001 — Fundação do primeiro marco

- Status: aceito
- Data: 2026-12-28
- Escopo: spec §18 e Fase 0 / início da Fase 1

## Contexto

O repositório contém apenas a especificação e as regras de trabalho. O primeiro marco deve
entregar uma base executável e testável sem introduzir arquitetura distribuída prematuramente.

## Decisões

1. **Compose mínimo com apenas PostgreSQL** (`postgres:16-alpine`), com volume persistente e
   healthcheck via `pg_isready`. A API é executada localmente nesta fase; os demais serviços
   entram quando seus casos de uso existirem.
2. **FastAPI como monólito modular** em `services/api/`, separando `config`, `database`,
   `models`, `schemas`, `routers` e `shared`, para manter a separação exigida pelo `AGENTS.md`.
3. **SQLAlchemy 2.0 + Alembic + psycopg 3** (driver síncrono): transações explícitas e
   migrations reproduzíveis em banco limpo. PgBouncer e pool assíncrono ficam para a Fase 7,
   após haver testes de integração suficientes (spec §4.7 e §15).
4. **Health checks separados**: `/live` não depende de infraestrutura; `/ready` executa
   `SELECT 1` e responde `503` se o banco estiver indisponível.
5. **Observabilidade desde o início**: logging estruturado em JSON e propagação de
   `X-Request-ID` via `ContextVar`, sem registrar senhas ou tokens.
6. **UUID e `TIMESTAMPTZ`** no modelo inicial de `users`, com `password_hash` reservado para
   Argon2id na Fase 1.
7. **Testes de integração com PostgreSQL real** usando banco dedicado `flowlab_test`,
   `upgrade head` antes e `downgrade base` ao final, validando também a reversibilidade da migration.

## Consequências

- A fundação é pequena, executável com um comando e já verificável por testes reais.
- Contratos de autenticação, workspace e serviços internos ainda não existem e serão
  documentados junto com suas respectivas fases.
- Credenciais em `.env.example` são fictícias e exclusivas de desenvolvimento local.
