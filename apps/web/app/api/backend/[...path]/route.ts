import { NextResponse } from "next/server";

import { ApiError, apiBaseUrl, backendRequest } from "@/lib/api";
import { readSession } from "@/lib/session";

type Context = { params: Promise<{ path: string[] }> };

async function proxy(request: Request, context: Context): Promise<NextResponse> {
  const session = await readSession();
  if (!session) {
    return NextResponse.json({ detail: "Sessão ausente." }, { status: 401 });
  }

  const { path } = await context.params;
  const encodedPath = path.map((segment) => encodeURIComponent(segment)).join("/");
  const url = new URL(request.url);
  const query = url.search;
  const targetPath = `/api/v1/${encodedPath}${query}`;

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) {
    headers.set("Content-Type", contentType);
  }

  let body: string | undefined;
  if (request.method !== "GET" && request.method !== "HEAD") {
    body = await request.text();
  }

  try {
    const response = await backendRequest<unknown>(
      targetPath,
      { method: request.method, headers, body },
      session.accessToken,
      session.workspaceId,
    );
    if (response === undefined) {
      return new NextResponse(null, { status: 204 });
    }
    return NextResponse.json(response);
  } catch (error) {
    if (error instanceof ApiError) {
      return NextResponse.json({ detail: error.message }, { status: error.status });
    }
    return NextResponse.json({ detail: "Erro no proxy da API." }, { status: 502 });
  }
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
