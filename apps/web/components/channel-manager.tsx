"use client";

import { useState } from "react";

import { apiFetch, errorMessage } from "@/lib/client";
import { formatTimestamp } from "@/lib/format";
import type { Channel } from "@/lib/types";
import { EmptyState, InlineAlert, StatusPill } from "./ui";

export function ChannelManager({
  initialChannels,
  canManage,
}: Readonly<{ initialChannels: Channel[]; canManage: boolean }>) {
  const [channels, setChannels] = useState(initialChannels);
  const [name, setName] = useState("");
  const [reference, setReference] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);
  const [busyId, setBusyId] = useState("");
  const [editingId, setEditingId] = useState("");
  const [editName, setEditName] = useState("");
  const [editReference, setEditReference] = useState("");

  async function createChannel(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    setSaving(true);
    try {
      const channel = await apiFetch<Channel>("channels", {
        method: "POST",
        body: JSON.stringify({ name, external_reference: reference }),
      });
      setChannels((current) => [channel, ...current]);
      setName("");
      setReference("");
      setNotice("Canal sandbox criado.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setSaving(false);
    }
  }

  async function checkHealth(channel: Channel) {
    setBusyId(channel.id);
    setError("");
    setNotice("");
    try {
      const updated = await apiFetch<Channel>(`channels/${channel.id}/health-check`, { method: "POST" });
      setChannels((current) => current.map((item) => item.id === updated.id ? updated : item));
      setNotice(`Verificação simulada concluída: ${updated.status}.`);
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusyId("");
    }
  }

  async function toggleChannel(channel: Channel) {
    setBusyId(channel.id);
    setError("");
    setNotice("");
    try {
      const updated = await apiFetch<Channel>(`channels/${channel.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !channel.is_active }),
      });
      setChannels((current) => current.map((item) => item.id === updated.id ? updated : item));
      setNotice(updated.is_active ? "Canal ativado." : "Canal desativado.");
    } catch (cause) {
      setError(errorMessage(cause));
    } finally {
      setBusyId("");
    }
  }

  function startEditing(channel: Channel) {
    setEditingId(channel.id);
    setEditName(channel.name);
    setEditReference(channel.external_reference);
    setError("");
  }

  async function saveChannel(channelId: string) {
    setBusyId(channelId);
    setError("");
    setNotice("");
    try {
      const updated = await apiFetch<Channel>(`channels/${channelId}`, {
        method: "PATCH",
        body: JSON.stringify({ name: editName, external_reference: editReference }),
      });
      setChannels((current) => current.map((item) => item.id === updated.id ? updated : item));
      setEditingId("");
      setNotice("Canal atualizado.");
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
          <div className="panel-heading">
            <div><div className="eyebrow">NOVA INSTÂNCIA</div><h2>Adicionar canal</h2></div>
            <span className="provider-chip">SANDBOX</span>
          </div>
          <form className="resource-form channel-form" onSubmit={(event) => void createChannel(event)}>
            <label>Nome do canal<input value={name} onChange={(event) => setName(event.target.value)} maxLength={120} placeholder="Ex.: Canal de demonstração" required /></label>
            <label>Referência fictícia<input value={reference} onChange={(event) => setReference(event.target.value)} maxLength={120} placeholder="Ex.: sandbox-demo-001" required /></label>
            <button className="button primary" type="submit" disabled={saving}>{saving ? "Criando…" : "Adicionar canal"} <span aria-hidden="true">+</span></button>
          </form>
        </section>
      ) : null}

      <section className="panel list-panel">
        <div className="panel-heading">
          <div><div className="eyebrow">WORKSPACE ATIVO</div><h2>Instâncias cadastradas <span className="count-badge">{channels.length}</span></h2></div>
          <span className="panel-caption">Provedor: SANDBOX</span>
        </div>
        {error ? <InlineAlert>{error}</InlineAlert> : null}
        {notice ? <div className="success-message" role="status">{notice}</div> : null}
        {channels.length === 0 ? (
          <EmptyState title="Nenhum canal cadastrado" description={canManage ? "Adicione uma instância sandbox para começar a testar o fluxo." : "Um owner ou admin pode adicionar canais sandbox a este workspace."} />
        ) : (
          <div className="resource-list">
            {channels.map((channel) => (
              <article className="resource-row" key={channel.id}>
                <span className={`channel-icon ${channel.is_active ? "enabled" : "disabled"}`}>CH</span>
                <div className="resource-main">
                  {editingId === channel.id ? (
                    <div className="inline-edit">
                      <input aria-label="Nome do canal" value={editName} onChange={(event) => setEditName(event.target.value)} maxLength={120} />
                      <input aria-label="Referência do canal" value={editReference} onChange={(event) => setEditReference(event.target.value)} maxLength={120} />
                    </div>
                  ) : (
                    <><div className="resource-title-row"><strong>{channel.name}</strong><StatusPill value={channel.status} /></div><div className="resource-subline"><span>Ref. <code>{channel.external_reference}</code></span><span>{channel.is_active ? "Instância ativa" : "Instância desativada"}</span></div></>
                  )}
                  <div className="resource-subline quiet">{channel.last_health_check_at ? `Última verificação: ${formatTimestamp(channel.last_health_check_at)} UTC` : "Ainda sem verificação de saúde"}</div>
                </div>
                {canManage ? (
                  <div className="row-actions">
                    {editingId === channel.id ? <><button className="text-button" type="button" disabled={busyId === channel.id} onClick={() => void saveChannel(channel.id)}>Salvar</button><button className="text-button" type="button" onClick={() => setEditingId("")}>Cancelar</button></> : <><button className="button secondary compact" type="button" disabled={!channel.is_active || busyId === channel.id} onClick={() => void checkHealth(channel)}>{busyId === channel.id ? "Aguarde…" : "Verificar"}</button><button className="text-button" type="button" disabled={busyId === channel.id} onClick={() => startEditing(channel)}>Editar</button><button className="text-button" type="button" disabled={busyId === channel.id} onClick={() => void toggleChannel(channel)}>{channel.is_active ? "Desativar" : "Ativar"}</button></>}
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
