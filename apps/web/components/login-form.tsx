"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

export function LoginForm({
  guestEnabled = false,
}: Readonly<{ guestEnabled?: boolean }>) {
  const router = useRouter();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setPending(true);

    const form = new FormData(event.currentTarget);

    try {
      const response = await fetch("/api/session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: form.get("email"),
          password: form.get("password"),
        }),
      });

      const body = (await response.json()) as { detail?: string };

      if (!response.ok) {
        throw new Error(body.detail ?? "Não foi possível entrar.");
      }

      router.replace("/dashboard");
      router.refresh();
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : "Erro inesperado ao entrar.",
      );
    } finally {
      setPending(false);
    }
  }

  async function enterAsGuest() {
    setError("");
    setPending(true);

    try {
      const response = await fetch("/api/session/guest", {
        method: "POST",
      });

      const body = (await response.json()) as { detail?: string };

      if (!response.ok) {
        throw new Error(
          body.detail ?? "Não foi possível entrar como convidado.",
        );
      }

      router.replace("/dashboard");
      router.refresh();
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "Erro inesperado ao entrar como convidado.",
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <form className="auth-form" onSubmit={(event) => void submit(event)}>
      <label htmlFor="email">E-mail</label>

      <input
        id="email"
        name="email"
        type="email"
        autoComplete="email"
        placeholder="voce@exemplo.com"
        required
      />

      <div className="label-row">
        <label htmlFor="password">Senha</label>
        <Link href="/register">Precisa criar uma conta?</Link>
      </div>

      <input
        id="password"
        name="password"
        type="password"
        autoComplete="current-password"
        placeholder="Sua senha"
        required
      />

      {error ? (
        <div className="inline-alert" role="alert">
          {error}
        </div>
      ) : null}

      <button
        className="button primary full-width"
        type="submit"
        disabled={pending}
      >
        {pending ? (
          <>
            <span className="spinner small" /> Entrando…
          </>
        ) : (
          <>
            Entrar no FlowLab <span aria-hidden="true">→</span>
          </>
        )}
      </button>

      {guestEnabled ? (
        <button
          className="button secondary full-width"
          type="button"
          disabled={pending}
          onClick={() => void enterAsGuest()}
        >
          {pending ? (
            <>
              <span className="spinner small" />
              Preparando demonstração…
            </>
          ) : (
            "Entrar como convidado"
          )}
        </button>
      ) : null}
    </form>
  );
}
