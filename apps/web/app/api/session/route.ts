import { NextResponse } from "next/server";

import { ApiError, getMe, login } from "@/lib/api";
import { clearSession, loadSessionView, readSession, writeSession } from "@/lib/session";

export async function GET() {
  const session = await readSession();
  if (!session) {
    return NextResponse.json({ detail: "Sessão ausente." }, { status: 401 });
  }
  try {
    const view = await loadSessionView(session);
    if (!view) {
      await clearSession();
      return NextResponse.json({ detail: "Sessão expirada." }, { status: 401 });
    }
    return NextResponse.json(view);
  } catch (error) {
    const status = error instanceof ApiError ? error.status : 503;
    const detail = error instanceof Error ? error.message : "Erro ao carregar sessão.";
    return NextResponse.json({ detail }, { status });
  }
}

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Corpo JSON inválido." }, { status: 400 });
  }

  const { email, password, workspaceId } = (body ?? {}) as Record<string, unknown>;
  if (typeof email !== "string" || typeof password !== "string" || !email || !password) {
    return NextResponse.json({ detail: "Informe e-mail e senha." }, { status: 400 });
  }

  try {
    const auth = await login(email, password);
    const me = await getMe(auth.access_token);
    const selectedId =
      typeof workspaceId === "string" &&
      me.workspaces.some((workspace) => workspace.id === workspaceId)
        ? workspaceId
        : auth.workspace.id;

    await writeSession({ accessToken: auth.access_token, workspaceId: selectedId });
    const workspace = me.workspaces.find((item) => item.id === selectedId) ?? auth.workspace;
    return NextResponse.json({ user: me.user, workspace, workspaces: me.workspaces });
  } catch (error) {
    if (error instanceof ApiError) {
      return NextResponse.json(
        {
          detail:
            error.status === 401
              ? "E-mail ou senha inválidos."
              : error.status === 429
                ? "Muitas tentativas de login. Tente novamente mais tarde."
                : error.message,
        },
        { status: error.status },
      );
    }
    return NextResponse.json(
      { detail: "API indisponível. Verifique se o backend está em execução." },
      { status: 503 },
    );
  }
}

export async function DELETE() {
  await clearSession();
  return new NextResponse(null, { status: 204 });
}
