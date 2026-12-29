import { InlineAlert, PageHeading } from "@/components/ui";
import { TemplateManager } from "@/components/template-manager";
import { requireSession } from "@/lib/session";
import { workspaceRequest } from "@/lib/server-api";
import type { Template } from "@/lib/types";

export default async function TemplatesPage() {
  const session = await requireSession();
  let templates: Template[] | null = null;
  let message = "";
  try {
    templates = await workspaceRequest<Template[]>("/api/v1/templates");
  } catch (error) {
    message = error instanceof Error ? error.message : "Não foi possível carregar templates.";
  }
  return <><PageHeading eyebrow="MENSAGENS SANDBOX" title="Templates" description="Crie modelos versionados com variáveis simples e valide o resultado com preview fictício." />
    {templates ? <TemplateManager initialTemplates={templates} canManage={session.workspace.role !== "VIEWER"} canActivate={session.workspace.role === "OWNER" || session.workspace.role === "ADMIN"} /> : <InlineAlert>{message}</InlineAlert>}</>;
}
