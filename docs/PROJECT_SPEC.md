FlowLab — Especificação Técnica do Projeto
Versão: 1.0
Tipo: projeto educacional de portfólio
Objetivo principal: aprender a projetar, implementar, testar e operar uma plataforma SaaS com frontend, API, banco relacional, filas, processamento assíncrono, eventos e integração entre diferentes linguagens.
Posicionamento: FlowLab é um projeto independente inspirado em padrões de produto SaaS de gestão de canais e automação de comunicação. Não é um clone oficial do ChipFlow, não utiliza sua marca, código, identidade visual ou serviços internos e não deve ser apresentado como produto afiliado a ele.

1. Visão do produto
   O FlowLab será uma plataforma multiusuário para gerenciar canais de comunicação simulados, contatos que concederam consentimento, modelos de mensagens e campanhas de comunicação legítimas. A plataforma terá um motor de processamento assíncrono capaz de receber solicitações, criar jobs, processá-los por workers, conversar com um provedor simulado e mostrar o ciclo de vida no dashboard.

O projeto reproduz desafios de engenharia encontrados em plataformas SaaS de automação: múltiplos canais, estado operacional, campanhas, filas, retries, workers, eventos, integração entre serviços, persistência, observabilidade e execução contínua.
1.1 Objetivos de aprendizagem
Ao final, o desenvolvedor deverá conseguir:

- Construir uma aplicação web com Next.js, React e TypeScript.
- Projetar uma API REST com Python e FastAPI.
- Organizar um backend modular usando separação de responsabilidades inspirada em MVC.
- Modelar dados relacionais no PostgreSQL e versionar o esquema com migrations.
- Compreender pool de conexões com PgBouncer.
- Implementar autenticação com JWT e autorização por workspace.
- Utilizar Redis como infraestrutura de filas e dados temporários.
- Gerenciar jobs com BullMQ em um serviço Node.js/TypeScript.
- Implementar processamento assíncrono com workers Python.
- Entender eventos de domínio, entrega pelo menos uma vez, idempotência, retries e Dead Letter Queue.
- Implementar uma fronteira de integração (bridge/dispatcher) entre Node.js e Python.
- Implementar um Adapter em Go para esconder detalhes de um provedor simulado.
- Executar e testar o sistema com Docker Compose.
- Registrar logs estruturados, health checks e métricas básicas.
- Trabalhar com IA de programação sem delegar decisões que o desenvolvedor não consiga explicar.
  1.2 Não objetivos e limites do projeto
  O FlowLab não implementará:
- Aquecimento/maturação de chips ou números de WhatsApp.
- Simulação de conversas humanas para aparentar atividade orgânica ou contornar mecanismos antispam.
- Automação de entrada em grupos, publicação artificial de status ou conversas P2P entre contas para alterar reputação de números.
- Evasão de bloqueios, detecção, limites, mecanismos antiabuso ou políticas de plataformas.
- Rotação de IP/proxy para contornar controles de plataforma.
- Automação de sessões pessoais por QR Code ou bibliotecas não oficiais de WhatsApp.
- Disparo de mensagens não solicitadas.
  Toda a comunicação da primeira versão será feita por um provedor sandbox/simulador. Uma integração externa futura só poderá ser considerada com APIs oficiais, autorização do provedor, consentimento demonstrável dos destinatários e respeito às políticas e limites aplicáveis.

2. Personas e permissões
   2.1 Owner

- Cria o workspace.
- Convida/remova membros.
- Gerencia canais simulados.
- Acessa todos os recursos do workspace.
- Consulta auditoria e métricas.
  2.2 Admin
- Gerencia contatos, consentimentos, templates e campanhas.
- Gerencia canais simulados.
- Consulta mensagens, filas e métricas.
- Não pode excluir o workspace nem alterar o owner.
  2.3 Operator
- Consulta contatos e canais.
- Cria templates e campanhas.
- Solicita processamento e acompanha resultados.
- Não gerencia membros nem configurações administrativas.
  2.4 Viewer
- Acesso de leitura ao dashboard, campanhas e histórico.
  A autorização deve ser validada no backend em todas as operações. O frontend pode esconder controles não permitidos, mas isso não substitui autorização no servidor.

3. Escopo funcional
   Módulo A — Autenticação e workspaces

- Cadastro e login por e-mail e senha.
- Hash de senha com algoritmo apropriado para senhas, como Argon2id.
- Emissão e validação de JWT.
- Endpoint para consultar usuário autenticado.
- Criação de workspace no onboarding.
- Associação de usuários a workspaces com papéis (OWNER, ADMIN, OPERATOR, VIEWER).
- Isolamento multi-tenant: todo acesso a recursos de negócio deve ser limitado ao workspace autorizado.
- Logout/revogação de refresh token, caso refresh tokens sejam implementados.
  Módulo B — Canais simulados
  A interface terá uma área para registrar e administrar instâncias de canal sandbox. Esses registros não representam sessões reais de WhatsApp.

Campos sugeridos:

- id
- workspace_id
- name
- provider (na primeira versão: SANDBOX)
- external_reference (identificador fictício do simulador)
- status (CONNECTED, DISCONNECTED, DEGRADED, ERROR)
- created_at, updated_at, last_health_check_at
  Funcionalidades:
- Criar, listar, editar e desativar um canal simulado.
- Consultar seu estado.
- Executar uma verificação de saúde simulada.
- Registrar mudanças de estado no histórico/auditoria.
- Exibir o canal associado a cada campanha.
  Não implementar QR Code, pareamento ou reconexão de contas reais.
  Módulo C — Contatos e consentimento
- CRUD de contatos.
- Campos mínimos: nome, endereço de contato fictício/de teste ou mascarado, tags e metadados não sensíveis.
- Registrar consentimento por finalidade/canal, incluindo origem e data.
- Registrar revogação de consentimento como evento imutável.
- Mostrar o estado atual do consentimento.
- Permitir importar um pequeno CSV de dados fictícios, validando as linhas.
- Bloquear processamento quando não houver consentimento válido.
- Revalidar o consentimento imediatamente antes de chamar o provedor.
  O consentimento não deve ser somente um booleano editável. Deve existir histórico auditável de concessão e revogação. Para demonstrações locais, utilizar exclusivamente dados fictícios.
  Módulo D — Templates de mensagens
- CRUD de templates.
- Campos: nome, finalidade, conteúdo, variáveis permitidas, estado (DRAFT, ACTIVE, ARCHIVED).
- Suporte inicial a variáveis simples, por exemplo {{ first_name }} e {{ reference_code }}.
- Preview com dados fictícios.
- Validação de variáveis desconhecidas e campos obrigatórios.
- Versionamento simples ou registro da versão utilizada em cada mensagem.
  A IA pode ser adicionada futuramente como assistente de redação para mensagens transparentes e legítimas. O conteúdo gerado deverá ser revisado pelo usuário e não poderá ser usado para fingir conversas espontâneas ou identidade humana.
  Módulo E — Campanhas
- Criar, editar, listar e cancelar campanhas.
- Selecionar um canal sandbox, um template ativo e contatos elegíveis.
- Exibir quantos contatos foram selecionados, quantos possuem consentimento válido e quantos serão excluídos da execução.
- Criar um registro por destinatário elegível.
- Agendamento básico opcional; na primeira entrega, pode ser substituído por execução imediata.
- Estados: DRAFT, SCHEDULED, QUEUED, PROCESSING, COMPLETED, PARTIALLY_COMPLETED, FAILED, CANCELLED.
- Pausar/cancelar quando possível, impedindo que novos jobs sejam iniciados.
- Exibir resumo e resultados por destinatário.
  Não implementar disparo em massa irrestrito. O sistema deve validar consentimento, estado do canal sandbox e limites de execução configurados para testes.
  Módulo F — Motor de processamento
- Criar um job por mensagem elegível.
- Registrar a solicitação de processamento no PostgreSQL.
- Publicar jobs no BullMQ por meio de um serviço Node.js/TypeScript.
- Consumir jobs com worker BullMQ.
- Encaminhar cada job ao serviço de processamento Python pela bridge interna.
- O serviço Python valida novamente a campanha, o canal e o consentimento.
- O serviço Python chama o adapter Go, que utiliza o provedor sandbox.
- Persistir resultado, estado, timestamps e tentativas.
- Implementar retry com backoff configurável para erros transitórios.
- Não repetir automaticamente erros permanentes ou violações de consentimento.
- Implementar idempotência para evitar efeitos duplicados em redelivery/retry.
- Registrar jobs definitivamente falhos em uma fila/estado de falha para inspeção (Dead Letter Queue ou mecanismo equivalente do BullMQ).
  Estados de mensagem sugeridos:

PENDING → QUEUED → PROCESSING → ACCEPTED → DELIVERED

Estados alternativos:

FAILED, CANCELLED, SKIPPED_NO_CONSENT, SKIPPED_CHANNEL_UNAVAILABLE.

ACCEPTED significa que o provedor sandbox aceitou a solicitação; DELIVERED representa uma confirmação simulada posterior. Não confundir aceitação com entrega real.
Módulo G — Dashboard e monitoramento

- Quantidade de canais sandbox por estado.
- Campanhas por estado.
- Mensagens pendentes, processando, aceitas, entregues e falhas.
- Jobs aguardando e duração média de processamento.
- Número de workers ativos/heartbeat.
- Gráfico de processamento por período.
- Últimas falhas com causa resumida.
- Filtros por campanha, período e canal.
  O dashboard deve deixar claro que os indicadores são dados de simulação.
  Módulo H — Auditoria e operação
- Registrar ações críticas: login, alteração de permissões, alteração de consentimento, criação/cancelamento de campanha e mudança de configuração.
- Logs estruturados com request_id, workspace_id, campaign_id, message_id e job_id quando aplicáveis.
- Health checks para API, banco, Redis, queue-service, processor e adapter.
- Endpoint interno de readiness/liveness para cada serviço.

4. Arquitetura lógica
   4.1 Visão geral
   Browser
   │
   ▼
   Next.js + React + TypeScript
   │ HTTPS / JSON + JWT
   ▼
   FastAPI (modular monolith)
   ├── Auth / Workspaces
   ├── Channels / Contacts / Consent
   ├── Templates / Campaigns / Messages
   ├── Dashboard / Audit
   └── PostgreSQL access
   │
   ▼
   PgBouncer
   │
   ▼
   PostgreSQL
   │
   └── Outbox Events
   │
   ▼
   Outbox Publisher (Python)
   │ HTTP interno
   ▼
   Queue Service (Node.js + TypeScript)
   │
   ▼
   BullMQ + Redis
   │
   ▼
   BullMQ Worker (Node.js)
   │
   Processing Bridge
   │ HTTP interno
   ▼
   Python Processing Service
   │ HTTP interno
   ▼
   Go Provider Adapter
   │
   ▼
   Sandbox Provider
   4.2 Decisão: monólito modular no backend
   O FastAPI será uma única aplicação implantável, organizada por módulos/domínios. Não dividir o backend em vários microsserviços sem necessidade. A separação inicial em serviços existe para estudar os limites necessários à fila, aos workers e ao adapter.

Estrutura sugerida para a API:

- routers/ ou controllers/: endpoints HTTP e tradução de request/response.
- schemas/: DTOs e validação com Pydantic.
- services/: regras de negócio e orquestração.
- repositories/: acesso e consultas persistentes.
- models/: modelos ORM.
- auth/: hashing, JWT e dependências de autorização.
- database/: engine, sessões e configuração.
- events/: contratos e outbox.
  Isso é uma organização inspirada em MVC/separação de responsabilidades, não uma obrigação de reproduzir MVC clássico de frameworks web tradicionais.
  4.3 Serviço de filas Node.js/TypeScript
  Responsabilidades:
- Receber eventos de processamento do Outbox Publisher por endpoint interno autenticado na rede privada.
- Criar jobs no BullMQ com identificadores estáveis.
- Configurar tentativas, backoff, concorrência e retenção de jobs.
- Executar o BullMQ Worker.
- Chamar a Processing Bridge.
- Interpretar resposta do serviço Python e decidir se o job concluiu ou deve falhar para permitir retry.
- Expor métricas/health do próprio serviço.
  BullMQ é uma biblioteca do ecossistema Node.js; não deve ser importada no serviço Python.
  4.4 Processing Bridge
  A bridge é uma fronteira de integração entre o BullMQ Worker e o serviço Python. Deve:
- Traduzir o payload do job para um contrato HTTP interno estável.
- Enviar job_id, message_id, campaign_id, workspace_id e correlation_id.
- Aplicar timeout.
- Tratar falhas de rede de forma explícita.
- Validar o formato da resposta.
- Evitar acoplamento do BullMQ Worker aos detalhes internos do processamento Python.
  Neste projeto, “bridge” descreve a função de integração. Isso não significa, por si só, que o componente implementa o padrão GoF Bridge.
  4.5 Python Processing Service
  Serviço independente e pequeno, responsável por executar o caso de uso de processamento de mensagem:

1. Receber e validar o contrato interno.
2. Carregar a mensagem e seus relacionamentos necessários.
3. Verificar se a campanha não foi cancelada.
4. Verificar se o canal sandbox está disponível.
5. Verificar o consentimento vigente do contato.
6. Garantir idempotência.
7. Renderizar o template com variáveis permitidas.
8. Chamar o Go Provider Adapter.
9. Persistir resultado e tentativa.
10. Emitir evento de resultado pela Outbox.
    Não precisa implementar todos os endpoints do FastAPI principal. Sua API interna deve ser mínima.
    4.6 Go Provider Adapter
    O serviço Go implementará um contrato canônico independente do provedor.

Exemplo conceitual de operação:

- Entrada: message_id, channel_id, recipient_reference, rendered_content, idempotency_key.
- Saída: provider_message_id, status, accepted_at, failure_code opcional.
  Na primeira versão, a implementação será SandboxProvider, que gera respostas simuladas previsíveis (sucesso, falha transitória ou falha permanente) com base em cenários de teste configurados. Não realiza chamadas a WhatsApp nem a contas externas.

O padrão Adapter será estudado ao separar o contrato interno do sistema da interface específica do provedor simulado.
4.7 PostgreSQL e PgBouncer

- PostgreSQL é a fonte de verdade dos dados de negócio.
- PgBouncer será introduzido depois de a aplicação funcionar diretamente com PostgreSQL.
- Configurar pool e modo de pooling conscientemente; testar compatibilidade com transações e prepared statements conforme o driver/ORM usado.
- Não armazenar como verdade permanente o estado da campanha apenas no Redis.
  4.8 Redis e BullMQ
- Redis será usado pelo BullMQ e, se necessário, por cache temporário claramente identificado.
- Não tratar Redis como substituto do PostgreSQL.
- Configurar persistência/volume local para o ambiente de desenvolvimento quando apropriado.
- Definir política de retenção de jobs completos e falhos para não crescer sem limite.

5. Fluxos críticos
   5.1 Criação de campanha e solicitação de processamento
1. Usuário autenticado cria campanha no Next.js.
1. Next.js chama FastAPI com JWT.
1. FastAPI valida usuário, papel e workspace.
1. FastAPI valida template, canal e seleção de contatos.
1. FastAPI verifica o consentimento atual de cada contato.
1. Em uma transação PostgreSQL, cria campanha, destinatários, mensagens e evento(s) na tabela outbox_events.
1. A API responde com campanha QUEUED ou PENDING_DISPATCH, conforme o desenho adotado.
1. Outbox Publisher reivindica eventos pendentes e envia-os ao Queue Service.
1. Queue Service cria jobs BullMQ com jobId estável.
1. Outbox Publisher marca o evento como publicado após confirmação do Queue Service.
   5.2 Processamento de uma mensagem
1. BullMQ Worker recebe o job.
1. Processing Bridge envia o contrato ao Python Processing Service.
1. O serviço Python carrega a mensagem e faz validações novamente.
1. Verifica cancelamento e consentimento vigente imediatamente antes da chamada ao adapter.
1. Registra início/tentativa e garante que a mesma chave de idempotência não cause dois efeitos.
1. Envia ao Go Adapter.
1. Go Adapter chama o SandboxProvider.
1. O simulador responde com resultado determinístico do cenário de teste.
1. Python persiste ACCEPTED, FAILED ou estado equivalente e registra tentativa.
1. BullMQ conclui o job ou aplica retry conforme a classificação do erro.
1. Eventos de resultado são registrados na Outbox para atualizar o estado agregado da campanha e alimentar o dashboard.
   5.3 Revogação do consentimento
1. Contato revoga consentimento.
1. API registra evento imutável de revogação e atualiza o estado efetivo.
1. Mensagens ainda não processadas são marcadas como canceladas/ignoradas quando aplicável.
1. O processor sempre revalida o consentimento antes da chamada ao provider.
1. Nenhuma mensagem deve ser enviada pelo simulador após a revogação ter sido observada pelo sistema.
   5.4 Retry e idempotência

- Falhas de rede e indisponibilidade temporária do simulador podem ser classificadas como transitórias.
- Payload inválido, consentimento ausente/revogado ou campanha cancelada são falhas permanentes/não reprocessáveis automaticamente.
- Usar uma chave de idempotência estável, por exemplo message_id + operation_version.
- A tabela de tentativas deve permitir auditar cada execução.
- O sistema deve assumir entrega pelo menos uma vez entre componentes e garantir que redelivery não cause duplicidade de efeito.
- Não prometer “exactly once”; explicar a diferença entre entrega do job e efeito idempotente.

6. Modelo de dados inicial
   O esquema final deve ser produzido por migrations e detalhado em docs/database.md. Entidades sugeridas:
   Entidade Campos/conceitos principais
   users id, email, password_hash, display_name, created_at
   workspaces id, name, created_at
   workspace_members workspace_id, user_id, role, created_at
   channels id, workspace_id, name, provider, status, external_reference
   contacts id, workspace_id, display_name, contact_reference, created_at
   consent_events id, contact_id, channel_type, action, source, occurred_at, evidence_reference
   templates id, workspace_id, name, body, variables_schema, status, version
   campaigns id, workspace_id, channel_id, template_id, status, scheduled_at, created_by
   campaign_recipients id, campaign_id, contact_id, eligibility_status
   messages id, campaign_id, recipient_id, status, rendered_content, idempotency_key
   message_attempts id, message_id, attempt_number, status, error_code, started_at, completed_at
   outbox_events id, aggregate_type, aggregate_id, event_type, payload, status, created_at, published_at
   audit_logs id, workspace_id, actor_user_id, action, resource_type, resource_id, metadata, created_at
   Regras de modelagem:

- Recursos de negócio devem ter workspace_id ou uma relação inequívoca com workspace.
- Criar índices para chaves estrangeiras, filtros frequentes e consultas de histórico.
- Criar constraints para impedir duplicidade lógica onde necessário.
- Usar timestamps UTC no banco e converter para o fuso do usuário na interface.
- Evitar guardar dados pessoais desnecessários; usar dados fictícios no desenvolvimento.
- Não armazenar tokens/senhas de provedores em texto puro.

7. Contratos de API propostos
   Prefixo público: /api/v1.
   Autenticação

- POST /auth/register
- POST /auth/login
- POST /auth/refresh (se refresh token for implementado)
- GET /auth/me
  Workspaces e membros
- GET /workspaces/current
- GET /workspaces/current/members
- POST /workspaces/current/invitations
- PATCH /workspaces/current/members/{member_id}
  Canais sandbox
- GET /channels
- POST /channels
- GET /channels/{channel_id}
- PATCH /channels/{channel_id}
- POST /channels/{channel_id}/health-check
  Contatos e consentimento
- GET /contacts
- POST /contacts
- GET /contacts/{contact_id}
- PATCH /contacts/{contact_id}
- DELETE /contacts/{contact_id} (soft delete preferencialmente)
- POST /contacts/{contact_id}/consents
- GET /contacts/{contact_id}/consents
- POST /contacts/{contact_id}/consents/revoke
  Templates
- GET /templates
- POST /templates
- GET /templates/{template_id}
- PATCH /templates/{template_id}
- POST /templates/{template_id}/preview
  Campanhas e mensagens
- GET /campaigns
- POST /campaigns
- GET /campaigns/{campaign_id}
- PATCH /campaigns/{campaign_id}
- POST /campaigns/{campaign_id}/dispatch
- POST /campaigns/{campaign_id}/pause
- POST /campaigns/{campaign_id}/cancel
- GET /campaigns/{campaign_id}/messages
- GET /messages/{message_id}
  Dashboard e operação
- GET /dashboard/summary
- GET /dashboard/processing-series
- GET /health/live
- GET /health/ready
  Rotas internas de serviço não devem ser expostas publicamente. Quando necessárias, devem ficar em rede privada Docker e exigir autenticação serviço-a-serviço.

8. Contratos de eventos
   Todos os eventos devem possuir envelope versionado e identificadores de correlação.

Exemplo conceitual:
{
"event_id": "uuid",
"event_type": "campaign.dispatch_requested.v1",
"occurred_at": "2026-01-01T12:00:00Z",
"workspace_id": "uuid",
"aggregate_id": "uuid",
"correlation_id": "uuid",
"payload": {
"campaign_id": "uuid"
}
}
Eventos iniciais:

- campaign.created.v1
- campaign.dispatch_requested.v1
- message.queued.v1
- message.processing.v1
- message.accepted.v1
- message.delivered.v1 (simulado)
- message.failed.v1
- contact.consent_granted.v1
- contact.consent_revoked.v1
- channel.status_changed.v1
  Não adicionar um broker extra na primeira versão. O Outbox no PostgreSQL e BullMQ/Redis são suficientes para estudar os padrões necessários.

9. Requisitos não funcionais
   Segurança

- JWT com expiração adequada e validação de assinatura/claims.
- Hash de senhas com Argon2id ou biblioteca confiável equivalente.
- Segredos apenas por variáveis de ambiente; nunca commitar .env real.
- Autorização por workspace em todas as consultas e mutações.
- Validação de entrada em todos os endpoints.
- CORS restrito ao frontend local/implantado.
- Rate limiting para login e endpoints sensíveis.
- Logs não devem incluir senhas, tokens ou conteúdo privado desnecessário.
- Endpoints internos acessíveis somente pela rede privada e autenticados.
  Confiabilidade
- Timeouts explícitos em chamadas entre serviços.
- Retry somente para erros transitórios.
- Idempotência no processamento.
- Graceful shutdown para workers.
- Health/readiness checks.
- Outbox para não perder a intenção de publicação após commit no PostgreSQL.
  Qualidade
- Type checking no TypeScript.
- Lint/format nos serviços.
- Testes unitários para regras de negócio.
- Testes de integração para banco e serviços.
- Teste end-to-end do fluxo campanha → fila → worker → adapter sandbox.
- Migrations reproduzíveis em banco limpo.
  Operação
- Docker Compose para desenvolvimento.
- Logs JSON ou estruturados.
- Métricas de fila e processamento.
- Limites de concorrência configuráveis.
- Volumes persistentes para PostgreSQL e Redis no ambiente local.

10. Estrutura sugerida do monorepo
    flowlab/
    ├── apps/
    │ └── web/ # Next.js + React + TypeScript
    │ ├── app/
    │ ├── components/
    │ ├── features/
    │ ├── lib/
    │ └── tests/
    │
    ├── services/
    │ ├── api/ # Python + FastAPI (monólito modular)
    │ │ ├── app/
    │ │ │ ├── auth/
    │ │ │ ├── workspaces/
    │ │ │ ├── channels/
    │ │ │ ├── contacts/
    │ │ │ ├── templates/
    │ │ │ ├── campaigns/
    │ │ │ ├── messages/
    │ │ │ ├── dashboard/
    │ │ │ ├── events/
    │ │ │ └── shared/
    │ │ ├── migrations/
    │ │ └── tests/
    │ │
    │ ├── queue-service/ # Node.js + TypeScript + BullMQ
    │ │ ├── src/
    │ │ │ ├── queues/
    │ │ │ ├── producers/
    │ │ │ ├── workers/
    │ │ │ ├── bridge/
    │ │ │ └── contracts/
    │ │ └── tests/
    │ │
    │ ├── processor/ # Python processing service/worker
    │ │ ├── app/
    │ │ │ ├── use_cases/
    │ │ │ ├── clients/
    │ │ │ ├── repositories/
    │ │ │ └── contracts/
    │ │ └── tests/
    │ │
    │ └── provider-adapter/ # Go + Sandbox Provider
    │ ├── cmd/
    │ ├── internal/
    │ │ ├── domain/
    │ │ ├── ports/
    │ │ ├── adapters/
    │ │ └── providers/
    │ └── tests/
    │
    ├── infrastructure/
    │ ├── postgres/
    │ ├── pgbouncer/
    │ ├── redis/
    │ └── docker/
    │
    ├── docs/
    │ ├── PROJECT_SPEC.md
    │ ├── architecture.md
    │ ├── database.md
    │ ├── api-contracts.md
    │ └── decisions/
    │
    ├── scripts/
    ├── .env.example
    ├── compose.yaml
    ├── AGENTS.md
    └── README.md
    A estrutura pode ser ajustada quando a implementação mostrar que alguma pasta ou serviço é desnecessário. Não criar arquivos vazios apenas para preencher o desenho.
11. Serviços do Docker Compose
    Na versão completa, o ambiente local deverá conter:
    Serviço Responsabilidade
    web Aplicação Next.js.
    api API FastAPI.
    outbox-publisher Publica eventos pendentes do PostgreSQL no Queue Service.
    queue-service API interna e BullMQ Worker/Producer em Node.js.
    processor Serviço Python que executa o caso de uso de processamento.
    provider-adapter Serviço Go com provedor sandbox.
    postgres Banco de dados.
    pgbouncer Pool de conexões.
    redis Infraestrutura BullMQ.
    Durante as primeiras fases, iniciar apenas web, api e postgres. Adicionar os demais serviços conforme o plano evoluir.
12. Plano incremental e critérios de aceite
    Fase 0 — Fundação e documentação
    Entregáveis:

- Repositório criado.
- README.md, AGENTS.md e esta especificação.
- Decisões arquiteturais iniciais registradas.
- Docker Compose mínimo com PostgreSQL.
  Aceite:
- Qualquer pessoa consegue clonar e seguir as instruções.
- A aplicação ainda não contém arquitetura distribuída prematura.
  Fase 1 — API e persistência
  Implementar:
- FastAPI.
- Configuração e validação de ambiente.
- SQLAlchemy e migrations.
- Cadastro/login/JWT.
- Workspaces e isolamento de dados.
- CRUD de canais sandbox e contatos.
- Registro e revogação de consentimento.
  Aceite:
- Testes comprovam que um usuário não acessa dados de outro workspace.
- Senhas nunca são persistidas em texto puro.
- Mensagens/campanhas não podem ser processadas sem consentimento válido.
  Fase 2 — Frontend
  Implementar:
- Next.js App Router.
- Login e sessão.
- Layout com navegação lateral.
- Dashboard inicial.
- CRUD de contatos e canais.
- Gestão de consentimento.
  Aceite:
- Fluxos principais funcionam no navegador.
- Estados de loading, erro e vazio estão tratados.
- Interface chama a API; não mantém regras de negócio duplicadas no cliente.
  Fase 3 — Templates e campanhas
  Implementar:
- CRUD e preview de templates.
- Seleção de contatos elegíveis.
- Campanhas e destinatários.
- Status de campanha e mensagem.
- Outbox transacional.
  Aceite:
- Campanha não é despachada se não houver canal sandbox ativo ou contatos elegíveis.
- A gravação da campanha e do evento de outbox ocorre na mesma transação.
  Fase 4 — BullMQ e Redis
  Implementar:
- Queue Service Node.js/TypeScript.
- Redis.
- Producers e BullMQ Worker.
- Jobs com IDs estáveis.
- Retry/backoff e classificação de erros.
- Outbox Publisher.
  Aceite:
- Evento persistido é publicado após o serviço de fila voltar a ficar disponível.
- Reprocessar o mesmo evento não cria jobs duplicados de negócio.
- Métricas básicas de jobs podem ser consultadas.
  Fase 5 — Worker Python e bridge
  Implementar:
- Processing Service Python.
- Contrato interno documentado.
- Bridge HTTP no BullMQ Worker.
- Timeouts e tratamento de falha de rede.
- Idempotência e registro de tentativas.
  Aceite:
- Job percorre Node.js → Bridge → Python.
- Falha transitória permite retry.
- Falha permanente não fica em retry infinito.
  Fase 6 — Adapter Go e simulador
  Implementar:
- Contrato canônico de provider.
- Serviço HTTP em Go.
- SandboxProvider.
- Cenários determinísticos: sucesso, falha transitória e falha permanente.
  Aceite:
- Worker Python não conhece detalhes internos do simulador.
- É possível trocar a implementação por outro provider compatível sem alterar as regras de campanha.
  Fase 7 — Operação e robustez
  Implementar:
- PgBouncer.
- Health/readiness checks.
- Logs estruturados e correlation IDs.
- Dashboard de jobs e workers.
- Graceful shutdown.
- Teste end-to-end.
- CI com lint, typecheck, testes e migrations em banco efêmero.
  Aceite:
- Todo o ambiente local sobe por Docker Compose.
- O fluxo de ponta a ponta é reproduzível.
- Falhas e tentativas são visíveis no dashboard/logs.

13. Estratégia de testes
    Unitários

- Validação de consentimento.
- Renderização de templates.
- Transições de estado.
- Classificação de erros.
- Regras de autorização.
- Idempotência.
  Integração
- API + PostgreSQL.
- Outbox Publisher + Queue Service.
- Queue Service + Redis/BullMQ.
- Bridge + Processing Service.
- Processing Service + Go Adapter.
  End-to-end
  Cenário principal:

1. Criar usuário e workspace.
2. Fazer login.
3. Criar canal sandbox.
4. Criar contato fictício e registrar consentimento.
5. Criar template.
6. Criar campanha.
7. Solicitar processamento.
8. Observar job no BullMQ.
9. Verificar execução no processor Python.
10. Verificar resposta do adapter Go.
11. Confirmar mensagem e campanha no estado final.
    Cenários negativos obrigatórios:

- Contato sem consentimento.
- Consentimento revogado depois de criar a campanha, mas antes do processamento.
- Canal sandbox indisponível.
- Timeout entre serviços.
- Erro transitório do simulador.
- Erro permanente do simulador.
- Redelivery do mesmo job.
- Campanha cancelada durante a fila.
- Usuário tentando acessar outro workspace.

14. Observabilidade mínima
    Cada execução deve ser rastreável por:

- request_id
- correlation_id
- workspace_id
- campaign_id
- message_id
- job_id
- attempt_number
  Métricas sugeridas:
- jobs_waiting_total
- jobs_active_total
- jobs_completed_total
- jobs_failed_total
- job_processing_duration_seconds
- processor_requests_total
- provider_simulator_results_total
  Os nomes são sugestões; padronizar antes de implementar. Não registrar conteúdo sensível nem tokens.

15. Decisões técnicas iniciais
1. Monólito modular primeiro: manter domínio e regras de negócio no FastAPI, sem criar microsserviços desnecessários.
1. BullMQ em Node.js: usar BullMQ apenas no serviço TypeScript/Node.js.
1. Python para regra de processamento: o serviço Python executa o caso de uso de negócio.
1. Go como adapter: Go expõe contrato interno e chama o simulador.
1. PostgreSQL como fonte de verdade: Redis/BullMQ gerenciam execução, não o estado permanente do domínio.
1. Outbox antes de depender da fila: persistir evento junto da transação de negócio.
1. At-least-once + idempotência: assumir que mensagens/jobs podem ser entregues mais de uma vez.
1. Sandbox inicialmente: nenhum envio real na primeira versão.
1. PgBouncer depois: adicionar quando houver conexão direta e testes de integração suficientes.
1. NoSQL, Rust e Java fora da primeira versão: só introduzir se houver necessidade didática ou funcional justificada e documentada.
1. Glossário de estudo

- API REST: interface HTTP para acessar recursos e executar operações.
- JWT: token assinado usado para transportar claims de autenticação/autorização.
- MVC: separação de responsabilidades entre interação, domínio/controle e persistência/apresentação, adaptada ao desenho da API.
- Monólito modular: aplicação implantada como unidade, organizada em módulos coesos.
- Redis: armazenamento em memória usado aqui como infraestrutura do BullMQ.
- BullMQ: biblioteca de filas e processamento de jobs para Node.js baseada em Redis.
- Worker: processo que executa trabalho fora do ciclo da requisição do usuário.
- Async/Await: sintaxe para compor operações assíncronas sem bloquear desnecessariamente o fluxo de I/O.
- Event-Driven Architecture: componentes reagem a eventos publicados por outros componentes.
- Transactional Outbox: padrão para persistir a intenção de publicar evento na mesma transação dos dados de negócio.
- Idempotência: executar a mesma operação mais de uma vez sem duplicar seu efeito.
- Retry/backoff: repetição controlada após falhas transitórias, com intervalo crescente ou configurado.
- Dead Letter Queue: destino de jobs que não puderam ser processados após as tentativas permitidas.
- Bridge interna: camada de comunicação entre componentes com contratos explícitos.
- Adapter: componente que traduz o contrato do domínio para a interface de um sistema externo.
- PgBouncer: pooler de conexões PostgreSQL.
- CI/CD: automação de validação e entrega/deploy.

17. Como usar IA no desenvolvimento
    A IA deve funcionar como par de programação e tutora, não como substituta da compreensão técnica.

Regras:

1. Antes de cada implementação, pedir análise do requisito e plano de mudança.
2. Implementar uma funcionalidade vertical por vez.
3. Não aceitar mudanças arquiteturais grandes sem explicação e justificativa.
4. Exigir testes para regras de negócio e casos de falha.
5. Executar os comandos localmente e revisar o diff.
6. Pedir explicação das decisões, trade-offs e limitações.
7. Atualizar documentação quando contratos ou arquitetura mudarem.
8. Nunca colocar secrets reais nos prompts, commits ou logs.
9. Não implementar integrações não oficiais, evasão de bloqueios ou automação de contas pessoais.
10. Não declarar uma fase concluída sem demonstrar seus critérios de aceite.
    Prompt-base para o OpenCode
    Você está trabalhando no FlowLab. Leia primeiro AGENTS.md e
    docs/PROJECT_SPEC.md (ou o caminho equivalente no repositório).

Trabalhe somente na tarefa solicitada. Antes de alterar arquivos:

1. Resuma o requisito e os critérios de aceite relevantes.
2. Inspecione a estrutura atual e identifique os arquivos envolvidos.
3. Proponha um plano pequeno e ordenado.
4. Aponte riscos, dependências e testes necessários.
5. Aguarde minha aprovação do plano quando a mudança afetar arquitetura,
   banco, contratos entre serviços ou segurança.

Durante a implementação:

- Preserve as tecnologias e os limites definidos na especificação.
- Prefira soluções simples, explícitas e testáveis.
- Não crie abstrações ou serviços sem necessidade.
- Não altere contratos entre serviços sem atualizar a documentação e os testes.
- Mantenha isolamento por workspace e validação de consentimento.
- Use somente o provider sandbox.
- Não implemente aquecimento de números, simulação de conversas humanas,
  evasão de bloqueios, rotação de proxy ou integração não oficial com WhatsApp.

Ao terminar:

- Execute os testes, lint e typecheck pertinentes.
- Informe os arquivos alterados e os comandos executados.
- Explique as decisões técnicas e limitações.
- Liste qualquer trabalho pendente; não afirme que algo foi testado se não foi.

18. Primeiro marco: o que implementar agora
    Não peça ao OpenCode para construir o projeto inteiro de uma vez. O primeiro objetivo é uma fundação pequena e funcional.

Tarefas iniciais:

1. Criar o repositório flowlab.
2. Criar AGENTS.md com as regras do projeto.
3. Colocar esta especificação em docs/PROJECT_SPEC.md.
4. Criar compose.yaml contendo somente PostgreSQL.
5. Criar a API FastAPI com configuração por ambiente e endpoint /health/live.
6. Conectar a API ao PostgreSQL.
7. Criar a primeira migration e um teste de integração simples.
   Critério de conclusão do primeiro marco: docker compose up inicia o PostgreSQL, a API responde ao health check e um teste confirma que a aplicação consegue acessar o banco.

Somente depois disso começar autenticação e workspaces. 19. Definição de sucesso do projeto
O FlowLab estará concluído quando um usuário conseguir operar o fluxo de ponta a ponta no dashboard e o desenvolvedor conseguir explicar e demonstrar:

- Como uma requisição passa do Next.js ao FastAPI.
- Como a API autentica e autoriza o usuário.
- Como os dados são persistidos no PostgreSQL.
- Como a Outbox evita perder eventos após o commit.
- Como o Node.js cria e consome jobs BullMQ usando Redis.
- Como a bridge conversa com o serviço Python.
- Como o worker valida regras e chama o adapter Go.
- Como o simulador devolve resultados.
- Como retries, idempotência, cancelamento e falhas são tratados.
- Como PgBouncer gerencia conexões.
- Como logs, health checks e métricas ajudam a operar o sistema.
  Princípio final: o objetivo não é acumular tecnologias no README. É construir um sistema pequeno o bastante para ser concluído e suficientemente realista para ensinar engenharia de software, integração de serviços e operação de aplicações.
