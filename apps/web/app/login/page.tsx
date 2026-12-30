import Link from "next/link";
import { redirect } from "next/navigation";

import { LoginForm } from "@/components/login-form";
import { isGuestModeEnabled } from "@/lib/guest";
import { readSession } from "@/lib/session";

export default async function LoginPage() {
  if (await readSession()) {
    redirect("/dashboard");
  }

  return (
    <main className="auth-page">
      <section className="auth-story">
        <Link className="brand auth-brand" href="/login">
          <span className="brand-mark">F</span>
          <span>
            <strong>FlowLab</strong>
            <small>COMMUNICATION SANDBOX</small>
          </span>
        </Link>

        <div className="story-copy">
          <div className="eyebrow light">UM AMBIENTE SEGURO PARA APRENDER</div>

          <h1>
            Operação clara.
            <br />
            <em>Comunicação responsável.</em>
          </h1>

          <p>
            Organize canais simulados, contatos e consentimentos em um só lugar.
          </p>
        </div>

        <div className="story-footer">
          <span className="live-dot" />
          Dados fictícios · Provedor sandbox
        </div>
      </section>

      <section className="auth-panel-wrap">
        <div className="auth-panel">
          <div className="eyebrow">BEM-VINDO DE VOLTA</div>

          <h2>Entrar na sua conta</h2>

          <p className="muted">
            Use suas credenciais de desenvolvimento para continuar.
          </p>

          <LoginForm guestEnabled={isGuestModeEnabled()} />

          <div className="auth-switch">
            Ainda não tem conta? <Link href="/register">Criar conta</Link>
          </div>

          <div className="sandbox-callout">
            <span>i</span>
            <p>
              Este ambiente usa apenas dados fictícios e não envia mensagens
              reais.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
