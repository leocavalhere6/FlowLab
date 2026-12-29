AGENTS.md — Regras de trabalho do FlowLab
Antes de implementar qualquer tarefa, leia docs/PROJECT_SPEC.md.
Antes de criar commits, siga também a política em docs/commit-policy.md.
Princípios

- Trabalhe em uma tarefa pequena por vez.
- Não implemente o sistema inteiro em uma única solicitação.
- Inspecione o repositório e os padrões existentes antes de criar arquivos.
- Apresente um plano antes de mudanças relevantes.
- Não faça refatorações amplas fora do escopo solicitado.
- Prefira código explícito, simples, tipado, testável e documentado.
- Preserve a separação entre controllers, schemas, services, repositories e models na API.
- Mantenha contratos HTTP entre serviços versionados e documentados.
- Não introduza microsserviços, bancos, brokers ou frameworks extras sem justificativa.
  Segurança e domínio
- Use exclusivamente dados fictícios no ambiente de desenvolvimento.
- Use exclusivamente o provedor sandbox.
- Toda operação deve respeitar o isolamento por workspace.
- Revalide consentimento imediatamente antes do processamento.
- Não registre tokens, senhas ou segredos em logs.
- Não implemente automação de contas pessoais, aquecimento de números, simulação de conversas humanas, evasão antispam, contorno de bloqueios ou rotação de proxy.
- Não integre bibliotecas não oficiais para controlar contas do WhatsApp.
  Qualidade
- Adicione ou atualize testes para cada regra de negócio alterada.
- Execute testes, lint e typecheck aplicáveis.
- Não afirme que testes passaram sem executá-los.
- Atualize a documentação quando alterar modelos, endpoints, eventos ou contratos.
- Nunca commite .env com credenciais reais.
  Ao concluir uma tarefa
  Informe:

1. O que foi implementado.
2. Quais arquivos foram alterados.
3. Quais decisões técnicas foram tomadas.
4. Quais comandos e testes foram executados e seus resultados.
5. O que ainda falta ou quais limitações existem.
