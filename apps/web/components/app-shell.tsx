"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";

import type { SessionView } from "@/lib/types";

const navigation = [
  { href: "/dashboard", label: "Visão geral", index: "01" },
  { href: "/channels", label: "Canais sandbox", index: "02" },
  { href: "/contacts", label: "Contatos e consentimento", index: "03" },
  { href: "/templates", label: "Templates", index: "04" },
  { href: "/campaigns", label: "Campanhas", index: "05" },
];

export function AppShell({
  session,
  children,
}: Readonly<{ session: SessionView; children: React.ReactNode }>) {
  const pathname = usePathname();
  const router = useRouter();
  const [message, setMessage] = useState("");
  const [switching, setSwitching] = useState(false);

  async function selectWorkspace(workspaceId: string) {
    setSwitching(true);
    setMessage("");
    try {
      const response = await fetch("/api/session/workspace", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ workspaceId }),
      });
      const body = (await response.json()) as { detail?: string };
      if (!response.ok) {
        throw new Error(body.detail ?? "Não foi possível trocar de workspace.");
      }
      router.refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Erro ao trocar de workspace.");
    } finally {
      setSwitching(false);
    }
  }

  async function logout() {
    await fetch("/api/session", { method: "DELETE" });
    router.replace("/login");
    router.refresh();
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" href="/dashboard" aria-label="FlowLab, início">
          <span className="brand-mark">F</span>
          <span>
            <strong>FlowLab</strong>
            <small>COMMUNICATION SANDBOX</small>
          </span>
        </Link>

        <div className="workspace-label">WORKSPACE ATIVO</div>
        {session.workspaces.length > 1 ? (
          <label className="workspace-switcher">
            <span className="sr-only">Selecionar workspace</span>
            <select
              value={session.workspace.id}
              disabled={switching}
              onChange={(event) => void selectWorkspace(event.target.value)}
            >
              {session.workspaces.map((workspace) => (
                <option key={workspace.id} value={workspace.id}>
                  {workspace.name}
                </option>
              ))}
            </select>
            <span aria-hidden="true">⌄</span>
          </label>
        ) : (
          <div className="workspace-current">
            <span className="workspace-avatar">{session.workspace.name.slice(0, 1).toUpperCase()}</span>
            <span className="truncate">{session.workspace.name}</span>
          </div>
        )}

        <div className="nav-heading">AMBIENTE</div>
        <nav className="side-nav" aria-label="Navegação principal">
          {navigation.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                className={`nav-link${active ? " active" : ""}`}
                href={item.href}
                aria-current={active ? "page" : undefined}
              >
                <span className="nav-index">{item.index}</span>
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="sidebar-note">
          <span className="live-dot" />
          <span>
            <strong>Ambiente de simulação</strong>
            <small>Nenhuma mensagem real é enviada.</small>
          </span>
        </div>

        <div className="sidebar-user">
          <span className="user-avatar">{session.user.display_name.slice(0, 1).toUpperCase()}</span>
          <span className="user-meta">
            <strong>{session.user.display_name}</strong>
            <small>{session.workspace.role}</small>
          </span>
          <button className="icon-button logout-button" type="button" onClick={() => void logout()} aria-label="Sair">
            ↗
          </button>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb"><span>FLOWLAB</span><b>/</b>{navigation.find((item) => pathname.startsWith(item.href))?.label ?? "Workspace"}</div>
          <div className="topbar-status"><span className="live-dot" /> Sandbox ativo</div>
        </header>
        {message ? <div className="shell-alert" role="alert">{message}</div> : null}
        <div className="page-content">{children}</div>
      </main>
    </div>
  );
}
