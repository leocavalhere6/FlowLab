import { NextResponse } from "next/server";

import { ApiError, backendRequest } from "@/lib/api";
import { writeSession } from "@/lib/session";
import type { AuthResponse } from "@/lib/types";

export async function POST(request: Request) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "Corpo JSON inválido." }, { status: 400 });
  }

  if (typeof body !== "object" || body === null) {
    return NextResponse.json({ detail: "Informe os dados da conta." }, { status: 400 });
  }
  const { email, password, display_name, workspace_name } = body as Record<string, unknown>;
  if (
    typeof email !== "string" ||
    typeof password !== "string" ||
    typeof display_name !== "string" ||
    typeof workspace_name !== "string" ||
    !email ||
    !password ||
    !display_name ||
    !workspace_name
  ) {
    return NextResponse.json({ detail: "Preencha todos os campos." }, { status: 400 });
  }

  try {
    const auth = await backendRequest<AuthResponse>("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, display_name, workspace_name }),
    });
    await writeSession({ accessToken: auth.access_token, workspaceId: auth.workspace.id });
    return NextResponse.json({ user: auth.user, workspace: auth.workspace, workspaces: [auth.workspace] }, {
      status: 201,
    });
  } catch (error) {
    if (error instanceof ApiError) {
      return NextResponse.json({ detail: error.message }, { status: error.status });
    }
    return NextResponse.json(
      { detail: "API indisponível. Verifique se o backend está em execução." },
      { status: 503 },
    );
  }
}
