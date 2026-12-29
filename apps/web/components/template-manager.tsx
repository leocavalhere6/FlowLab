"use client";

import { useState } from "react";

import { apiFetch, errorMessage } from "@/lib/client";
import type { Template } from "@/lib/types";
import { EmptyState, InlineAlert, StatusPill } from "./ui";

export function TemplateManager({ initialTemplates, canManage, canActivate }: Readonly<{
  initialTemplates: Template[]; canManage: boolean; canActivate: boolean;
}>) {
  const [templates, setTemplates] = useState(initialTemplates);
  const [name, setName] = useState("");
  const [purpose, setPurpose] = useState("notificacao_produto");
  const [body, setBody] = useState("Olá {{ first_name }}, sua referência é {{ reference_code }}.");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [preview, setPreview] = useState<Record<string, string>>({});

  async function create(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setNotice("");
    try {
      const item = await apiFetch<Template>("templates", { method: "POST", body: JSON.stringify({
        name, purpose, body, allowed_variables: [...new Set([...body.matchAll(/{{\s*(\w+)\s*}}/g)].map((match) => match[1]))],
      }) });
      setTemplates((current) => [item, ...current]); setName(""); setNotice("Template de rascunho criado.");
    } catch (cause) { setError(errorMessage(cause)); }
  }

  async function changeStatus(template: Template, status: "ACTIVE" | "ARCHIVED") {
    setError("");
    try {
      const updated = await apiFetch<Template>(`templates/${template.id}`, { method: "PATCH", body: JSON.stringify({ status }) });
      setTemplates((current) => current.map((item) => item.id === updated.id ? updated : item));
    } catch (cause) { setError(errorMessage(cause)); }
  }

  async function runPreview(template: Template) {
    setError("");
    try {
      const values = Object.fromEntries(template.allowed_variables.map((key) => [key, key === "first_name" ? "Alex" : "DEMO-001"]));
      const result = await apiFetch<{ rendered_body: string }>(`templates/${template.id}/preview`, { method: "POST", body: JSON.stringify({ values }) });
      setPreview((current) => ({ ...current, [template.id]: result.rendered_body }));
    } catch (cause) { setError(errorMessage(cause)); }
  }

  return <div className="content-grid">
    {error ? <InlineAlert>{error}</InlineAlert> : null}{notice ? <div className="success-banner">{notice}</div> : null}
    {canManage ? <section className="panel form-panel"><div className="panel-heading"><div><span className="eyebrow">NOVO MODELO</span><h2>Criar template</h2></div></div>
      <form className="stack-form" onSubmit={(event) => void create(event)}><label>Nome<input required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} /></label><label>Finalidade<input required maxLength={80} value={purpose} onChange={(event) => setPurpose(event.target.value)} /></label><label>Conteúdo<textarea required maxLength={4000} rows={4} value={body} onChange={(event) => setBody(event.target.value)} /></label><p className="field-hint">Variáveis disponíveis: <code>{"{{ first_name }}"}</code> e <code>{"{{ reference_code }}"}</code>.</p><button className="primary-button" type="submit">Salvar rascunho</button></form>
    </section> : null}
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">WORKSPACE</span><h2>Templates cadastrados</h2></div><span className="count-badge">{templates.length}</span></div>
      {templates.length ? <div className="record-list">{templates.map((template) => <article className="record-card" key={template.id}><div className="record-main"><div><h3>{template.name}</h3><p>{template.purpose} · versão {template.version}</p></div><StatusPill value={template.status} /></div><p className="template-copy">{template.body}</p>{preview[template.id] ? <div className="preview-result">Preview: {preview[template.id]}</div> : null}<div className="record-actions"><button className="secondary-button" type="button" onClick={() => void runPreview(template)}>Preview fictício</button>{canActivate && template.status === "DRAFT" ? <button className="secondary-button" type="button" onClick={() => void changeStatus(template, "ACTIVE")}>Ativar</button> : null}{canActivate && template.status === "ACTIVE" ? <button className="secondary-button" type="button" onClick={() => void changeStatus(template, "ARCHIVED")}>Arquivar</button> : null}</div></article>)}</div> : <EmptyState title="Nenhum template" description="Crie um template para habilitar a criação de campanhas." />}
    </section>
  </div>;
}
