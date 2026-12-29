import type { AuthResponse, MeResponse, Workspace } from "./types";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
  }
}

export function apiBaseUrl(): string {
  return process.env.API_BASE_URL ?? "http://127.0.0.1:8000";
}

function detailFromBody(body: unknown, fallback: string): string {
  if (typeof body === "object" && body !== null && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          const loc = Array.isArray((item as { loc?: unknown }).loc)
            ? ((item as { loc: unknown[] }).loc.join("."))
            : "";
          return `${loc ? `${loc}: ` : ""}${String((item as { msg?: unknown }).msg ?? "")}`;
        })
        .join("; ");
    }
  }
  return fallback;
}

export async function backendRequest<T>(
  path: string,
  init: RequestInit = {},
  accessToken?: string,
  workspaceId?: string,
): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  if (workspaceId) {
    headers.set("X-Workspace-ID", workspaceId);
  }

  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl()}${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError(503, "API indisponível. Verifique se o backend está em execução.");
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  let body: unknown = null;
  if (text) {
    try {
      body = JSON.parse(text) as unknown;
    } catch {
      body = null;
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, detailFromBody(body, `Erro da API (${response.status}).`));
  }
  return body as T;
}

export function login(email: string, password: string): Promise<AuthResponse> {
  return backendRequest<AuthResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function getMe(accessToken: string): Promise<MeResponse> {
  return backendRequest<MeResponse>("/api/v1/auth/me", {}, accessToken);
}

export function getCurrentWorkspace(accessToken: string, workspaceId: string): Promise<Workspace> {
  return backendRequest<Workspace>(
    "/api/v1/workspaces/current",
    {},
    accessToken,
    workspaceId,
  );
}
