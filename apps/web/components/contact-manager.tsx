"use client";

import { useState } from "react";

import { apiFetch, errorMessage } from "@/lib/client";
import { formatTimestamp } from "@/lib/format";
import type { ConsentEvent, ConsentHistory, ConsentStatusItem, Contact } from "@/lib/types";
import { EmptyState, InlineAlert, StatusPill } from "./ui";

export function ContactManager({
  initialContacts,
  canManage,
}: Readonly<{ initialContacts: Contact[]; canManage: boolean }>) {
  const [contacts, setContacts] = useState(initialContacts);
  const [displayName, setDisplayName] = useState("");
  const [reference, setReference] = useState("");
  const [tags, setTags] = useState("");
  const [purpose, setPurpose] = useState("notificacao_produto");
  const [source, setSource] = useState("interface_flowlab");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);
  const [expandedId, setExpandedId] = useState("");
  const [history, setHistory] = useState<Record<string, ConsentHistory>>({});
  const [historyLoadingId, setHistoryLoadingId] = useState("");
  const [editingId, setEditingId] = useState("");
  const [editName, setEditName] = useState("");
  const [editReference, setEditReference] = useState("");
  const [busyId, setBusyId] = useState("");

  async function createContact(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    setSaving(true);
    try {
      const contact = await apiFetch<Contact>("contacts", {
        method: "POST",
        body: JSON.stringify({
          display_name: displayName,
          contact_reference: reference,
          tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean),
          metadata: {},
        }),
      });
      setContacts((current) => [contact, ...current]);
      setDisplayName("");
      setReference("");
      setTags("");
      setNotice("Contato fictício criado.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setSaving(false);
    }
  }

  async function openHistory(contactId: string) {
    if (expandedId === contactId) {
      setExpandedId("");
      return;
    }
    setExpandedId(contactId);
    setError("");
    if (history[contactId]) return;
    setHistoryLoadingId(contactId);
    try {
      const result = await apiFetch<ConsentHistory>(`contacts/${contactId}/consents`);
      setHistory((current) => ({ ...current, [contactId]: result }));
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setHistoryLoadingId("");
    }
  }

  function startEditing(contact: Contact) {
    setEditingId(contact.id);
    setEditName(contact.display_name);
    setEditReference(contact.contact_reference);
    setError("");
  }

  async function saveContact(contactId: string) {
    setBusyId(contactId);
    setError("");
    setNotice("");
    try {
      const updated = await apiFetch<Contact>(`contacts/${contactId}`, {
        method: "PATCH",
        body: JSON.stringify({ display_name: editName, contact_reference: editReference }),
      });
      setContacts((current) => current.map((contact) => contact.id === contactId ? updated : contact));
      setEditingId("");
      setNotice("Contato atualizado.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusyId("");
    }
  }

  async function deactivateContact(contactId: string) {
    setBusyId(contactId);
    setError("");
    setNotice("");
    try {
      await apiFetch<void>(`contacts/${contactId}`, { method: "DELETE" });
      setContacts((current) => current.filter((contact) => contact.id !== contactId));
      setExpandedId("");
      setNotice("Contato desativado. O histórico de consentimento foi preservado.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusyId("");
    }
  }

  async function recordConsent(contactId: string, action: "grant" | "revoke", item?: ConsentStatusItem) {
    setBusyId(contactId);
    setError("");
    setNotice("");
    const consentPurpose = item?.purpose ?? purpose.trim();
    if (!consentPurpose) {
      setError("Informe a finalidade do consentimento.");
      setBusyId("");
      return;
    }
    try {
      await apiFetch<ConsentEvent>(
        `contacts/${contactId}/consents${action === "revoke" ? "/revoke" : ""}`,
        {
          method: "POST",
          body: JSON.stringify({
            channel_type: "SANDBOX",
            purpose: consentPurpose,
            source: action === "revoke" ? "revogacao_interface" : source.trim(),
          }),
        },
      );
      const updated = await apiFetch<ConsentHistory>(`contacts/${contactId}/consents`);
      setHistory((current) => ({ ...current, [contactId]: updated }));
      setNotice(action === "grant" ? "Concessão registrada no histórico." : "Revogação registrada no histórico.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusyId("");
    }
  }

  return (
    <div className="resource-layout">
      {canManage ? (
        <section className="panel create-panel">
          <div className="panel-heading"><div><div className="eyebrow">NOVO REGISTRO</div><h2>Adicionar contato</h2></div><span className="provider-chip">FICTÍCIO</span></div>
          <form className="resource-form contact-form" onSubmit={(event) => void createContact(event)}>
            <label>Nome de exibição<input value={displayName} onChange={(event) => setDisplayName(event.target.value)} maxLength={120} placeholder="Ex.: Contato Demonstração" required /></label>
            <label>Referência de teste<input value={reference} onChange={(event) => setReference(event.target.value)} maxLength={120} placeholder="Ex.: contato-demo-001" required /></label>
            <label>Tags <span className="optional-label">opcional, separadas por vírgula</span><input value={tags} onChange={(event) => setTags(event.target.value)} placeholder="demonstração, onboarding" /></label>
            <button className="button primary" type="submit" disabled={saving}>{saving ? "Salvando…" : "Adicionar contato"} <span aria-hidden="true">+</span></button>
          </form>
        </section>
      ) : null}

      <section className="panel list-panel">
        <div className="panel-heading">
          <div><div className="eyebrow">DIRETÓRIO DO WORKSPACE</div><h2>Contatos <span className="count-badge">{contacts.length}</span></h2></div>
          <span className="panel-caption">Referências fictícias</span>
        </div>
        {error ? <InlineAlert>{error}</InlineAlert> : null}
        {notice ? <div className="success-message" role="status">{notice}</div> : null}
        {contacts.length === 0 ? (
          <EmptyState title="Nenhum contato por aqui" description={canManage ? "Adicione um registro fictício para começar a acompanhar consentimentos." : "Um owner ou admin pode adicionar contatos a este workspace."} />
        ) : (
          <div className="resource-list">
            {contacts.map((contact) => {
              const consentHistory = history[contact.id];
              const currentValid = consentHistory?.current.filter((item) => item.valid).length ?? 0;
              return (
                <article className="contact-card" key={contact.id}>
                  <div className="resource-row contact-row">
                    <span className="contact-icon">{contact.display_name.slice(0, 1).toUpperCase()}</span>
                    <div className="resource-main">
                      {editingId === contact.id ? (
                        <div className="inline-edit">
                          <input aria-label="Nome do contato" value={editName} onChange={(event) => setEditName(event.target.value)} maxLength={120} />
                          <input aria-label="Referência do contato" value={editReference} onChange={(event) => setEditReference(event.target.value)} maxLength={120} />
                        </div>
                      ) : (
                        <><div className="resource-title-row"><strong>{contact.display_name}</strong><StatusPill value={!consentHistory ? "STATUS NÃO CONSULTADO" : currentValid ? `${currentValid} CONSENTIDO` : "SEM CONSENTIMENTO"} tone={!consentHistory ? "muted" : currentValid ? "good" : "warning"} /></div><div className="resource-subline"><span>Ref. <code>{contact.contact_reference}</code></span><span>{contact.tags.length ? contact.tags.join(" · ") : "Sem tags"}</span></div></>
                      )}
                    </div>
                    <div className="row-actions">
                      <button className="button secondary compact" type="button" onClick={() => void openHistory(contact.id)}>{expandedId === contact.id ? "Fechar histórico" : "Consentimento"}</button>
                      {canManage && editingId === contact.id ? <><button className="text-button" type="button" disabled={busyId === contact.id} onClick={() => void saveContact(contact.id)}>Salvar</button><button className="text-button" type="button" onClick={() => setEditingId("")}>Cancelar</button></> : null}
                      {canManage && editingId !== contact.id ? <><button className="text-button" type="button" onClick={() => startEditing(contact)}>Editar</button><button className="text-button danger-text" type="button" disabled={busyId === contact.id} onClick={() => void deactivateContact(contact.id)}>Desativar</button></> : null}
                    </div>
                  </div>

                  {expandedId === contact.id ? (
                    <div className="consent-panel">
                      <div className="consent-heading"><div><div className="eyebrow">HISTÓRICO IMUTÁVEL</div><strong>Consentimento para SANDBOX</strong></div><span className="panel-caption">Concessões e revogações são registradas como eventos.</span></div>
                      {historyLoadingId === contact.id ? <div className="loading-state compact-loading" role="status"><span className="spinner" /> Carregando eventos…</div> : null}
                      {consentHistory && consentHistory.current.length === 0 ? <div className="consent-empty">Ainda não há eventos de consentimento para este contato.</div> : null}
                      {consentHistory?.current.length ? (
                        <div className="consent-status-list">{consentHistory.current.map((item) => (
                          <div className="consent-status-row" key={`${item.channel_type}-${item.purpose}`}>
                            <div><strong>{item.purpose}</strong><small>{item.channel_type} · {formatTimestamp(item.occurred_at)} UTC</small></div>
                            <StatusPill value={item.valid ? "VÁLIDO" : item.action} tone={item.valid ? "good" : "muted"} />
                            {canManage && item.valid ? <button className="text-button danger-text" type="button" disabled={busyId === contact.id} onClick={() => void recordConsent(contact.id, "revoke", item)}>Revogar</button> : null}
                          </div>
                        ))}</div>
                      ) : null}
                      {consentHistory?.events.length ? <details className="event-history"><summary>Ver {consentHistory.events.length} eventos registrados</summary><ol>{consentHistory.events.map((event) => <li key={event.id}><StatusPill value={event.action} /> <span>{event.purpose}</span><time>{formatTimestamp(event.occurred_at)} UTC</time></li>)}</ol></details> : null}
                      {canManage ? (
                        <form className="consent-form" onSubmit={(event) => { event.preventDefault(); void recordConsent(contact.id, "grant"); }}>
                          <label>Finalidade<input value={purpose} onChange={(event) => setPurpose(event.target.value)} maxLength={80} required /></label>
                          <label>Origem do consentimento<input value={source} onChange={(event) => setSource(event.target.value)} maxLength={120} required /></label>
                          <button className="button secondary" type="submit" disabled={busyId === contact.id}>{busyId === contact.id ? "Salvando…" : "Registrar concessão"}</button>
                        </form>
                      ) : null}
                    </div>
                  ) : null}
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
