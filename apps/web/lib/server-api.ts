import { redirect } from "next/navigation";

import { backendRequest } from "./api";
import { readSession } from "./session";

export async function workspaceRequest<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const session = await readSession();
  if (!session) {
    redirect("/login");
  }
  return backendRequest<T>(path, init, session.accessToken, session.workspaceId);
}
