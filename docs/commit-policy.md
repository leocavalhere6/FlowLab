# Política de branches e commits

Esta política vale para qualquer pessoa ou agente que altere o FlowLab. Deve ser seguida
sempre que o usuário solicitar um commit.

## Branches

- Nunca crie commits diretamente em `main`.
- Se a branch atual já for uma branch de trabalho, permaneça nela.
- Se a branch atual for `main`, crie uma branch de trabalho antes de preparar commits.
- Use nomes de branch curtos e descritivos, por exemplo `feat/contact-import` ou
  `fix/consent-validation`.
- Não faça push, merge ou rebase de branches sem solicitação explícita.

## Commits

- Faça commits pequenos e atômicos: cada commit deve representar uma mudança coerente e
  revisável. Separe mudanças independentes em commits distintos.
- Escreva todas as mensagens de commit em inglês.
- Siga Conventional Commits no formato `type(scope): summary`, usando um tipo adequado como
  `feat`, `fix`, `docs`, `ci`, `test`, `refactor` ou `chore`.
- Use um resumo profissional, específico e conciso, iniciado por verbo no imperativo quando
  isso soar natural. Exemplo: `ci: add API and web validation workflow`.
- Antes de cada commit, confira a branch atual e o diff staged.
- Faça stage somente dos arquivos pertencentes à mudança solicitada. Preserve mudanças
  preexistentes e não relacionadas no workspace.
- Não inclua segredos, credenciais reais ou arquivos locais de ambiente.
- Após commitar, confira o histórico recente e o estado do workspace.

## Aplicação por agentes

Todos os agentes que trabalham no FlowLab devem seguir estas regras quando receberem do
usuário uma solicitação para commitar arquivos. Em caso de dúvida sobre quais arquivos fazem
parte da solicitação, mantenha o stage restrito ao escopo explícito e relate o que ficou de
fora.
