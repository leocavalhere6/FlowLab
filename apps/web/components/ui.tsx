import type { ReactNode } from "react";

export function PageHeading({
  eyebrow,
  title,
  description,
  action,
}: Readonly<{
  eyebrow: string;
  title: string;
  description: string;
  action?: ReactNode;
}>) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action ? <div className="heading-action">{action}</div> : null}
    </div>
  );
}

export function InlineAlert({ children }: Readonly<{ children: ReactNode }>) {
  return <div className="inline-alert" role="alert">{children}</div>;
}

export function EmptyState({
  title,
  description,
}: Readonly<{ title: string; description: string }>) {
  return (
    <div className="empty-state">
      <span className="empty-mark" aria-hidden="true">∅</span>
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}

export function LoadingState({ label = "Carregando dados do workspace…" }: Readonly<{ label?: string }>) {
  return (
    <div className="loading-state" role="status">
      <span className="spinner" />
      <span>{label}</span>
    </div>
  );
}

export function StatusPill({ value, tone }: Readonly<{ value: string; tone?: "good" | "muted" | "warning" | "danger" }>) {
  const statusTone = tone ?? (
    value === "CONNECTED" || value === "GRANTED" ? "good" :
      value === "ERROR" || value === "REVOKED" ? "danger" :
        value === "DEGRADED" ? "warning" : "muted"
  );
  return <span className={`status-pill ${statusTone}`}>{value}</span>;
}
