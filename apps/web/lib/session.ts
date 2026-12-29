import { cookies } from "next/headers";
import { redirect } from "next/navigation";

import { ApiError, getMe, getCurrentWorkspace } from "./api";
import type { SessionView } from "./types";

export const SESSION_COOKIE = "flowlab_session";

export interface SessionData {
  accessToken: string;
  workspaceId: string;
}

export function parseSessionCookie(value: string | undefined): SessionData | null {
  if (!value) {
    return null;
  }
  try {
    const parsed: unknown = JSON.parse(value);
    if (typeof parsed !== "object" || parsed === null) {
      return null;
    }
    const { accessToken, workspaceId } = parsed as Record<string, unknown>;
    if (typeof accessToken !== "string" || typeof workspaceId !== "string") {
      return null;
    }
    if (!accessToken || !workspaceId) {
      return null;
    }
    return { accessToken, workspaceId };
  } catch {
    return null;
  }
}

export async function readSession(): Promise<SessionData | null> {
  const store = await cookies();
  return parseSessionCookie(store.get(SESSION_COOKIE)?.value);
}

export async function writeSession(data: SessionData): Promise<void> {
  const store = await cookies();
  store.set(SESSION_COOKIE, JSON.stringify(data), {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: 60 * 30,
  });
}

export async function clearSession(): Promise<void> {
  const store = await cookies();
  store.delete(SESSION_COOKIE);
}

export async function loadSessionView(session: SessionData): Promise<SessionView | null> {
  try {
    const me = await getMe(session.accessToken);
    const workspace = await getCurrentWorkspace(session.accessToken, session.workspaceId);
    return { user: me.user, workspace, workspaces: me.workspaces };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null;
    }
    throw error;
  }
}

export async function requireSession(): Promise<SessionView> {
  const session = await readSession();
  if (!session) {
    redirect("/login");
  }
  const view = await loadSessionView(session);
  if (!view) {
    await clearSession();
    redirect("/login");
  }
  return view;
}
