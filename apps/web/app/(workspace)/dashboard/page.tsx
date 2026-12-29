import { InlineAlert, PageHeading, StatusPill } from "@/components/ui";
import { workspaceRequest } from "@/lib/server-api";
import type { DashboardSummary } from "@/lib/types";

const statuses = ["CONNECTED", "DISCONNECTED", "DEGRADED", "ERROR"] as const;

export default async function DashboardPage() {
  let summary: DashboardSummary;
  try {
    summary = await workspaceRequest<DashboardSummary>("/api/v1/dashboard/summary");
  } catch (error) {
    return (
      <>
        <PageHeading eyebrow="RESUMO DO WORKSPACE" title="Visão geral" description="Acompanhe os recursos de comunicação simulados." />
        <InlineAlert>{error instanceof Error ? error.message : "Não foi possível carregar o dashboard."}</InlineAlert>
      </>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="RESUMO DO WORKSPACE"
        title={`Olá, ${summary.workspace_name}`}
        description="Veja o estado atual dos canais, contatos e consentimentos deste ambiente."
        action={<span className="simulation-badge"><span className="live-dot" /> DADOS DE SIMULAÇÃO</span>}
      />
      <section className="metric-grid" aria-label="Resumo do workspace">
        <article className="metric-card">
          <div className="metric-label">CANAIS SANDBOX</div>
          <div className="metric-value">{summary.channels_total}</div>
          <div className="metric-foot"><span className="metric-accent">{summary.channels.CONNECTED}</span> conectados</div>
          <span className="metric-symbol blue">CH</span>
        </article>
        <article className="metric-card">
          <div className="metric-label">CONTATOS ATIVOS</div>
          <div className="metric-value">{summary.contacts_active}</div>
          <div className="metric-foot">de {summary.contacts_total} registros</div>
          <span className="metric-symbol purple">CT</span>
        </article>
        <article className="metric-card">
          <div className="metric-label">CONSENTIMENTOS VÁLIDOS</div>
          <div className="metric-value">{summary.consents_valid}</div>
          <div className="metric-foot">contatos elegíveis no sandbox</div>
          <span className="metric-symbol green">OK</span>
        </article>
      </section>

      <section className="panel status-panel">
        <div className="panel-heading">
          <div><div className="eyebrow">ESTADO OPERACIONAL</div><h2>Canais por estado</h2></div>
          <span className="panel-caption">Atualizado em tempo real pela API</span>
        </div>
        <div className="channel-status-grid">
          {statuses.map((status) => (
            <div className="status-summary" key={status}>
              <StatusPill value={status} />
              <strong>{summary.channels[status]}</strong>
              <span>{summary.channels[status] === 1 ? "canal" : "canais"}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="panel status-panel" aria-label="Fila de processamento">
        <div className="panel-heading">
          <div><div className="eyebrow">PROCESSAMENTO ASSÍNCRONO</div><h2>Jobs por estado</h2></div>
          <span className={`panel-caption${summary.worker_available ? " worker-ready" : " worker-down"}`}>
            {summary.worker_available ? "Worker disponível" : "Worker indisponível"}
          </span>
        </div>
        <div className="job-summary-grid">
          <div><span>Aguardando</span><strong>{summary.jobs.waiting}</strong></div>
          <div><span>Ativos</span><strong>{summary.jobs.active}</strong></div>
          <div><span>Concluídos</span><strong>{summary.jobs.completed}</strong></div>
          <div><span>Falhos</span><strong>{summary.jobs.failed}</strong></div>
        </div>
        {summary.recent_failures.length ? (
          <div className="recent-failures">
            <h3>Falhas recentes</h3>
            {summary.recent_failures.map((failure) => (
              <div key={`${failure.message_id}-${failure.attempt_number}`}>
                <code>{failure.error_code ?? "PROCESSING_FAILURE"}</code>
                <span>Tentativa {failure.attempt_number}</span>
              </div>
            ))}
          </div>
        ) : null}
      </section>

      <div className="dashboard-lower-grid">
        <section className="panel intro-panel">
          <div className="intro-kicker">SEU AMBIENTE, SOB CONTROLE</div>
          <h2>Consentimento primeiro.</h2>
          <p>Gerencie os canais sandbox e mantenha o histórico de consentimento dos contatos em dia. Toda operação é isolada pelo workspace ativo.</p>
          <div className="intro-points"><span><i>✓</i> Escopo por workspace</span><span><i>✓</i> Eventos auditáveis</span><span><i>✓</i> Provedor sandbox</span></div>
        </section>
        <section className="panel role-panel">
          <div className="eyebrow">SEU ACESSO</div>
          <div className="role-name">{summary.role}</div>
          <p>As permissões são verificadas pela API em todas as operações.</p>
          <div className="role-lock"><span aria-hidden="true">⌑</span> Acesso validado no servidor</div>
        </section>
      </div>
    </>
  );
}
