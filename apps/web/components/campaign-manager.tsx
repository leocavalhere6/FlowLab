"use client";

import { useState } from "react";

import { apiFetch, errorMessage } from "@/lib/client";
import type { Campaign, Channel, Contact, Template } from "@/lib/types";
import { EmptyState, InlineAlert, StatusPill } from "./ui";

export function CampaignManager({ initialCampaigns, channels, contacts, templates, canManage }: Readonly<{
  initialCampaigns: Campaign[]; channels: Channel[]; contacts: Contact[]; templates: Template[]; canManage: boolean;
}>) {
  const [campaigns, setCampaigns] = useState(initialCampaigns);
  const [name, setName] = useState("");
  const [channelId, setChannelId] = useState("");
  const [templateId, setTemplateId] = useState(templates.find((item) => item.status === "ACTIVE")?.id ?? "");
  const [contactIds, setContactIds] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const activeTemplates = templates.filter((item) => item.status === "ACTIVE");
  const activeChannels = channels.filter((item) => item.is_active);

  async function create(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setError(""); setNotice("");
    try {
      const item = await apiFetch<Campaign>("campaigns", { method: "POST", body: JSON.stringify({ name, channel_id: channelId, template_id: templateId, contact_ids: contactIds }) });
      setCampaigns((current) => [item, ...current]); setName(""); setContactIds([]); setNotice(`Rascunho criado: ${item.eligible_count} elegíveis, ${item.excluded_count} excluídos.`);
    } catch (cause) { setError(errorMessage(cause)); }
  }

  async function action(id: string, actionName: "dispatch" | "cancel") {
    setError(""); setNotice("");
    try {
      const item = await apiFetch<Campaign>(`campaigns/${id}/${actionName}`, { method: "POST" });
      setCampaigns((current) => current.map((campaign) => campaign.id === item.id ? item : campaign));
      setNotice(actionName === "dispatch" ? `Despacho enfileirado com ${item.eligible_count} mensagens na outbox.` : "Campanha cancelada.");
    } catch (cause) { setError(errorMessage(cause)); }
  }

  return <div className="content-grid">{error ? <InlineAlert>{error}</InlineAlert> : null}{notice ? <div className="success-banner">{notice}</div> : null}
    {canManage ? <section className="panel form-panel"><div className="panel-heading"><div><span className="eyebrow">CAMPANHA SANDBOX</span><h2>Novo rascunho</h2></div></div>
      <form className="stack-form" onSubmit={(event) => void create(event)}><label>Nome<input required maxLength={120} value={name} onChange={(event) => setName(event.target.value)} /></label><label>Canal<select required value={channelId} onChange={(event) => setChannelId(event.target.value)}><option value="">Selecione um canal</option>{activeChannels.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.status}</option>)}</select></label><label>Template ativo<select required value={templateId} onChange={(event) => setTemplateId(event.target.value)}><option value="">Selecione um template</option>{activeTemplates.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><fieldset className="contact-picker"><legend>Contatos fictícios</legend>{contacts.length ? contacts.map((contact) => <label key={contact.id} className="checkbox-row"><input type="checkbox" checked={contactIds.includes(contact.id)} onChange={(event) => setContactIds((current) => event.target.checked ? [...current, contact.id] : current.filter((id) => id !== contact.id))} /><span>{contact.display_name}<small>{contact.contact_reference}</small></span></label>) : <p>Nenhum contato cadastrado.</p>}</fieldset><button className="primary-button" type="submit" disabled={!activeTemplates.length || !activeChannels.length}>Criar rascunho</button></form>
    </section> : null}
    <section className="panel"><div className="panel-heading"><div><span className="eyebrow">HISTÓRICO</span><h2>Campanhas do workspace</h2></div><span className="count-badge">{campaigns.length}</span></div>{campaigns.length ? <div className="record-list">{campaigns.map((item) => <article className="record-card" key={item.id}><div className="record-main"><div><h3>{item.name}</h3><p>{item.eligible_count} elegíveis · {item.excluded_count} excluídos · {item.selected_count} selecionados</p></div><StatusPill value={item.status} /></div>{item.recipients?.length ? <details className="recipient-details"><summary>Ver destinatários</summary>{item.recipients.map((recipient) => <div className="recipient-row" key={recipient.contact_id}><span>{recipient.contact_name}</span><span>{recipient.eligibility_status}{recipient.message_status ? ` · ${recipient.message_status}` : ""}</span></div>)}</details> : null}<div className="record-actions">{item.status === "DRAFT" ? <button className="primary-button" type="button" onClick={() => void action(item.id, "dispatch")}>Despachar</button> : null}{item.status === "DRAFT" || item.status === "QUEUED" ? <button className="secondary-button" type="button" onClick={() => void action(item.id, "cancel")}>Cancelar</button> : null}</div></article>)}</div> : <EmptyState title="Nenhuma campanha" description="Crie um rascunho depois de ativar um template e registrar contatos fictícios." />}</section>
  </div>;
}
