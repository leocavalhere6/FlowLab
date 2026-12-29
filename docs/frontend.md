# Frontend web

O frontend usa Next.js App Router, React e TypeScript em `apps/web`. As páginas server-side
validam a sessão antes de carregar recursos; interações do navegador usam Route Handlers do
Next como BFF e o FastAPI continua sendo a fonte de autenticação, autorização e regras de
negócio.

## Sessão e rotas internas

| Método e rota | Descrição |
| --- | --- |
| `POST /api/session` | Autentica por e-mail/senha no FastAPI e cria a sessão local. Corpo: `email`, `password` e `workspaceId` opcional. |
| `GET /api/session` | Retorna o usuário e os workspaces da sessão atual. |
| `DELETE /api/session` | Remove o cookie de sessão do navegador. |
| `POST /api/session/register` | Cria a conta e o workspace OWNER pelo endpoint público de cadastro da API e inicia a sessão. |
| `POST /api/session/workspace` | Seleciona um workspace que pertence ao usuário autenticado. Corpo: `workspaceId`. |
| `/api/backend/{path}` | Proxy autenticado para `/api/v1/{path}` no FastAPI; encaminha o JWT e `X-Workspace-ID` somente do lado servidor. |

O cookie `flowlab_session` é `HttpOnly`, `SameSite=Lax`, limitado ao caminho `/` e marcado
`Secure` em produção. O token de acesso não é retornado para código do navegador. O proxy não
substitui a autorização: cada endpoint FastAPI revalida membership, workspace e papel.

## Páginas da Fase 2

- `/login` e `/register`: autenticação e onboarding fictício.
- `/dashboard`: resumo agregado da API, marcado como simulação.
- `/channels`: CRUD de canais sandbox e health check simulado.
- `/contacts`: contatos e eventos de consentimento, incluindo concessão e revogação.

Estados de carregamento, falha e lista vazia são apresentados pela interface. O frontend não
replica regras de consentimento ou autorização; ele envia a operação à API e mostra a resposta.

## Desenvolvimento local

Com PostgreSQL e FastAPI em execução, configure `apps/web/.env.local` a partir do exemplo e
execute:

```bash
cd apps/web
npm ci
npm run dev
```

`API_BASE_URL` é lida apenas por código de servidor/Route Handlers.
