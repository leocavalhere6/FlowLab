import Link from "next/link";
import { redirect } from "next/navigation";

import { RegisterForm } from "@/components/register-form";
import { readSession } from "@/lib/session";

export default async function RegisterPage() {
  if (await readSession()) redirect("/dashboard");
  return (
    <main className="auth-page">
      <section className="auth-story">
        <Link className="brand auth-brand" href="/login">
          <span className="brand-mark">F</span>
          <span><strong>FlowLab</strong><small>COMMUNICATION SANDBOX</small></span>
        </Link>
        <div className="story-copy">
          <div className="eyebrow light">COMECE PELO ESSENCIAL</div>
          <h1>Seu workspace.<br /><em>Seu espaço de teste.</em></h1>
          <p>Crie uma conta fictícia e explore os fluxos com segurança.</p>
        </div>
        <div className="story-footer"><span className="live-dot" /> Sandbox isolado por workspace</div>
      </section>
      <section className="auth-panel-wrap">
        <div className="auth-panel">
          <div className="eyebrow">NOVO WORKSPACE</div>
          <h2>Criar sua conta</h2>
          <p className="muted">Você será o owner do workspace criado.</p>
          <RegisterForm />
          <div className="auth-switch">Já tem uma conta? <Link href="/login">Entrar</Link></div>
          <div className="sandbox-callout"><span>i</span><p>Use somente dados fictícios neste ambiente de desenvolvimento.</p></div>
        </div>
      </section>
    </main>
  );
}
