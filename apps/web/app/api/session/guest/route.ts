import { NextResponse } from "next/server";

import { ApiError, getMe, login } from "@/lib/api";
import { guestCredentials } from "@/lib/guest";
import { writeSession } from "@/lib/session";

export async function POST() {
  const credentials = guestCredentials();

  if (!credentials) {
    return NextResponse.json(
      { detail: "A sessão de convidado está desativada." },
      { status: 404 },
    );
  }

  try {
    const auth = await login(credentials.email, credentials.password);

    const identity = await getMe(auth.access_token);

    const workspace = identity.workspaces.find((item) => item.role === "GUEST");

    if (!workspace) {
      return NextResponse.json(
        {
          detail: "O workspace de demonstração ainda não está preparado.",
        },
        { status: 503 },
      );
    }

    await writeSession({
      accessToken: auth.access_token,
      workspaceId: workspace.id,
    });

    return NextResponse.json({
      user: identity.user,
      workspace,
      workspaces: [workspace],
    });
  } catch (error) {
    if (error instanceof ApiError) {
      return NextResponse.json(
        { detail: error.message },
        { status: error.status },
      );
    }

    return NextResponse.json(
      {
        detail: "API indisponível. Verifique se o backend está em execução.",
      },
      { status: 503 },
    );
  }
}
