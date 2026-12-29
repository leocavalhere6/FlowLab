import { NextResponse } from "next/server";

import { ApiError, getMe } from "@/lib/api";
import { readSession, writeSession } from "@/lib/session";

export async function POST(request: Request) {
  const session = await readSession();
  if (!session) {
    return NextResponse.json({ detail: "Sessão ausente." }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Corpo JSON inválido." }, { status: 400 });
  }
  const workspaceId = (body as Record<string, unknown> | null)?.workspaceId;
  if (typeof workspaceId !== "string" || !workspaceId) {
    return NextResponse.json({ detail: "Informe o workspace." }, { status: 400 });
  }

  try {
    const me = await getMe(session.accessToken);
    const workspace = me.workspaces.find((item) => item.id === workspaceId);
    if (!workspace) {
      return NextResponse.json({ detail: "Acesso negado ao workspace." }, { status: 403 });
    }
    await writeSession({ accessToken: session.accessToken, workspaceId });
    return NextResponse.json({ workspace });
  } catch (error) {
    const status = error instanceof ApiError ? error.status : 503;
    const detail = error instanceof Error ? error.message : "Erro ao trocar workspace.";
    if (status === 401) {
      await writeSession({ ...session, workspaceId: "" });
    }
    return NextResponse.json({ detail }, { status });
  }
}
