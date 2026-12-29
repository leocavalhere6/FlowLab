# FlowLab

FlowLab é um projeto educacional de portfólio que demonstra a construção de uma plataforma SaaS para gerenciar canais simulados, contatos com consentimento, templates e campanhas. O projeto reúne frontend, API, persistência relacional, eventos, filas, processamento assíncrono e um provedor sandbox.

O ambiente usa somente dados fictícios e não envia mensagens reais. Não é afiliado a serviços de mensagens e não controla contas pessoais nem integra bibliotecas não oficiais do WhatsApp.

## O que o projeto demonstra

- Autenticação por e-mail e senha com hash Argon2id e JWT.
- Workspaces com papéis e isolamento de acesso.
- Canais sandbox, contatos e histórico auditável de consentimento.
- Templates versionados com variáveis permitidas e preview fictício.
- Campanhas com validação de elegibilidade e consentimento.
- Outbox transacional, Queue Service em Node.js/TypeScript e jobs BullMQ no Redis.
- Processing Service em Python, bridge HTTP interna e adapter de provider em Go.
- Simulação determinística de resultados, idempotência e tentativas registradas.
- Health checks, logs estruturados e correlation/request IDs.

## Estado atual

O repositório contém a aplicação vertical do cadastro até o processamento sandbox. Os serviços principais definidos no Compose são:

| Serviço | Responsabilidade |
| --- | --- |
| `web` | Interface Next.js, sessão do navegador e BFF para a API |
| `api` | FastAPI modular para autenticação, workspaces e recursos de produto |
| `postgres` | Persistência dos dados e eventos de negócio |
| `pgbouncer` | Pool de conexões PostgreSQL usado pelos serviços da aplicação |
| `redis` | Infraestrutura BullMQ |
| `outbox-publisher` | Publica eventos pendentes da outbox no Queue Service |
| `queue-service` | API interna, criação e consumo dos jobs BullMQ e bridge HTTP |
| `processor` | Validação final e processamento de mensagens em Python |
| `provider-adapter` | Contrato canônico e provedor sandbox em Go |
| `migrate` | Aplica migrations Alembic antes dos serviços de aplicação |
| `demo-seed` | Prepara workspace e conta fictícia de convidado no ambiente local |

O dashboard apresenta os dados como simulação. As operações de campanha revalidam consentimento e estado do canal no processamento. A entrega de eventos entre serviços é pelo menos uma vez; a idempotência reduz efeitos duplicados, sem prometer execução distribuída “exactly once”.

Limitações atuais: não há integração com provedores reais nem teste end-to-end de navegador. A confirmação de entrega exibida pelo sistema é simulada. O sandbox tem cenários determinísticos para exercitar resultados e falhas; ele não representa comportamento de uma plataforma externa.

## Requisitos

- Docker com Docker Compose v2
- Node.js 22 ou superior (para executar o frontend fora do Compose)
- Python 3.11 ou superior (para scripts e testes locais da API)
- Go 1.23 ou superior (para testes locais do adapter)

## Iniciar o ambiente completo

Na raiz do repositório:

```bash
cp .env.example .env
docker compose up -d --build --wait
```

O `.env.example` contém somente valores fictícios de desenvolvimento. Não use esses valores em produção e nunca commite credenciais reais.

URLs locais:

- Frontend: <http://localhost:3000>
- API e OpenAPI: <http://localhost:8000/docs>
- Health da API: <http://localhost:8000/api/v1/health/ready>

O Compose constrói e inicia os serviços, aplica migrations e executa a preparação do workspace convidado antes de liberar o frontend. Para ver os logs:

```bash
docker compose logs -f web api queue-service processor provider-adapter
```

Para parar os serviços sem apagar os volumes:

```bash
docker compose down
```

Para apagar também os dados locais de PostgreSQL e Redis:

```bash
docker compose down -v
```

Esse último comando remove os dados armazenados nos volumes locais.

## Executar o frontend fora do Compose

Com o backend iniciado pelo Compose, configure o ambiente do Next.js e rode o frontend:

```bash
cp apps/web/.env.example apps/web/.env.local
cd apps/web
npm ci
npm run dev
```

Acesse <http://localhost:3000>. O arquivo `apps/web/.env.local` é ignorado pelo Git. As variáveis de convidado precisam estar configuradas para que o botão **Entrar como convidado** apareça. Reinicie o Next.js após alterar o arquivo.

## Acesso de demonstração

No ambiente local padrão, o Compose habilita o acesso de convidado e cria a conta fictícia configurada pelas variáveis `GUEST_EMAIL` e `GUEST_PASSWORD` no `.env`. Os valores de exemplo são:

- E-mail: `guest@flowlab.example.com`
- Senha: `dev_only_guest_access_change_me`

Essa conta usa um workspace isolado com papel `GUEST`. O modo de convidado deve permanecer desabilitado em produção; a API rejeita configuração de produção com essa opção ativada. Para entrar com uma conta própria, use o formulário de cadastro.

## Fluxo principal

1. Cadastre uma conta fictícia ou entre no workspace de demonstração.
2. Crie um canal sandbox e um contato fictício.
3. Registre consentimento para o canal e finalidade pretendidos.
4. Crie um template, defina as variáveis permitidas e ative-o.
5. Crie uma campanha usando o canal, o template e contatos elegíveis.
6. Despache a campanha. A API grava a campanha e o evento na outbox.
7. O publisher entrega o evento ao Queue Service, que cria um job BullMQ com identificador estável.
8. O worker chama o Processing Service pela bridge interna.
9. O processor revalida campanha, canal e consentimento antes de chamar o adapter Go.
10. O adapter consulta o simulador sandbox; o resultado e as tentativas ficam registrados para consulta.

Cada recurso de negócio é limitado ao workspace selecionado. A interface pode ocultar ações conforme o papel, mas a autorização é validada novamente pela API.

## Configuração

As variáveis principais estão documentadas no [`.env.example`](.env.example). Entre elas:

| Variável | Uso local |
| --- | --- |
| `ENVIRONMENT` | Ambiente da aplicação (`development`, `test` ou `production`) |
| `POSTGRES_*` | Credenciais e banco local PostgreSQL |
| `*_PORT` | Portas publicadas pelo Compose |
| `JWT_SECRET` | Assinatura de tokens da API |
| `INTERNAL_SERVICE_TOKEN` | Autenticação entre serviços internos |
| `GUEST_MODE_ENABLED`, `GUEST_EMAIL`, `GUEST_PASSWORD` | Conta/workspace de demonstração |
| `SANDBOX_SCENARIO` | Cenário retornado pelo provider sandbox |
| `WORKER_CONCURRENCY` | Concorrência do worker BullMQ |
| `PROCESSOR_TIMEOUT_MS` | Timeout da chamada da bridge ao processor |
| `OUTBOX_POLL_INTERVAL_SECONDS`, `OUTBOX_BATCH_SIZE` | Publicação dos eventos pendentes |
| `CORS_ORIGINS` | Origens permitidas pela API |

Todos os valores do exemplo são para desenvolvimento. A API exige segredos explícitos em produção e recusa o modo convidado nesse ambiente. Consulte [`services/api/app/config.py`](services/api/app/config.py) e os arquivos de configuração dos serviços para os limites e padrões restantes.

## API

A API pública usa o prefixo `/api/v1`. Os contratos completos, incluindo papéis, campos e respostas de erro, estão em [`docs/api-contracts.md`](docs/api-contracts.md).

Principais grupos de rotas:

- Autenticação: `/auth/register`, `/auth/login`, `/auth/me`
- Workspaces: `/workspaces/current` e membros do workspace
- Canais: `/channels`
- Contatos e consentimentos: `/contacts`
- Templates: `/templates`
- Campanhas e mensagens associadas: `/campaigns`
- Operação: `/dashboard/*` e `/health/*`

As rotas internas de processamento e fila não são contratos públicos; elas usam autenticação serviço a serviço e ficam destinadas à rede interna do Compose. Para chamadas de negócio autenticadas, envie o JWT como `Authorization: Bearer ...` e o workspace ativo em `X-Workspace-ID`.

## Testes e verificações

Para validar API, fila e adapter com as ferramentas definidas pelo repositório:

```bash
./scripts/test.sh
```

O script inicia PostgreSQL e Redis pelo Compose, prepara um banco separado de testes, instala as dependências de desenvolvimento da API e executa:

- API: Ruff, mypy e pytest com cobertura
- Queue Service: typecheck, build TypeScript e Vitest
- Provider Adapter: `go test -race -cover` e `go vet`

Verificações do frontend:

```bash
cd apps/web
npm ci
npm test
npm run lint
npm run typecheck
npm run build
```

Para iniciar o sistema completo e executar o smoke test da API:

```bash
./scripts/smoke-test.sh
```

O workflow de CI está em [`.github/workflows/ci.yml`](.github/workflows/ci.yml). Ele valida API e frontend em jobs separados.

## Estrutura do repositório

```text
apps/web/                  Next.js, React, TypeScript e testes do frontend
services/api/              FastAPI modular, domínio, migrations e testes
services/queue-service/    Queue Service Node.js/TypeScript com BullMQ
services/provider-adapter/ Adapter Go e provider sandbox
compose.yaml               Ambiente de desenvolvimento local
scripts/                   Testes e smoke test
docs/                      Especificação, contratos e decisões arquiteturais
```

O Processor Python é implementado no módulo `services/api/app/processor/` e executado como processo separado pelo Compose. O outbox publisher também é um processo separado da API, implementado em `services/api/app/outbox_publisher.py`.

## Segurança e limites do domínio

- Use somente dados fictícios no desenvolvimento e o provider sandbox.
- Toda operação de negócio precisa respeitar o isolamento por workspace.
- O consentimento é auditável e revalidado imediatamente antes do processamento.
- Não registre tokens, senhas ou segredos em logs.
- Não implemente automação de contas pessoais, aquecimento de números, simulação de conversas humanas, evasão antispam, contorno de bloqueios, rotação de proxy ou bibliotecas não oficiais para controlar WhatsApp.
- Não use o projeto para disparar mensagens não solicitadas.

## Documentação

- [`docs/PROJECT_SPEC.md`](docs/PROJECT_SPEC.md) — visão, requisitos, arquitetura e plano incremental
- [`docs/api-contracts.md`](docs/api-contracts.md) — contratos HTTP e regras dos endpoints
- [`docs/frontend.md`](docs/frontend.md) — páginas, sessão e BFF do Next.js
- [`docs/database.md`](docs/database.md) — modelo de dados e migrations
- [`docs/decisions/`](docs/decisions/) — decisões arquiteturais registradas
- [`AGENTS.md`](AGENTS.md) — regras de trabalho do repositório
