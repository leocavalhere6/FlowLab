"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

export function RegisterForm() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setPending(true);
    const form = new FormData(event.currentTarget);
    try {
      const response = await fetch("/api/session/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          display_name: form.get("display_name"),
          email: form.get("email"),
          password: form.get("password"),
          workspace_name: form.get("workspace_name"),
        }),
      });
      const body = (await response.json()) as { detail?: string };
      if (!response.ok) {
        throw new Error(body.detail ?? "Não foi possível criar a conta.");
      }
      router.replace("/dashboard");
      router.refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Erro inesperado ao criar conta.");
    } finally {
      setPending(false);
    }
  }

  return (
    <form className="auth-form" onSubmit={(event) => void submit(event)}>
      <label htmlFor="display_name">Seu nome</label>
      <input id="display_name" name="display_name" autoComplete="name" maxLength={120} placeholder="Nome de demonstração" required />
      <label htmlFor="workspace_name">Nome do workspace</label>
      <input id="workspace_name" name="workspace_name" maxLength={120} placeholder="Workspace de teste" required />
      <label htmlFor="email">E-mail</label>
      <input id="email" name="email" type="email" autoComplete="email" placeholder="voce@exemplo.com" required />
      <label htmlFor="password">Senha</label>
      <input id="password" name="password" type="password" autoComplete="new-password" minLength={8} maxLength={128} placeholder="Mínimo de 8 caracteres" required />
      {error ? <div className="inline-alert" role="alert">{error}</div> : null}
      <button className="button primary full-width" type="submit" disabled={pending}>
        {pending ? <><span className="spinner small" /> Criando workspace…</> : <>Criar workspace <span aria-hidden="true">→</span></>}
      </button>
    </form>
  );
}
