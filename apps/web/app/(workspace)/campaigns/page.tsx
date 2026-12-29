import { CampaignManager } from "@/components/campaign-manager";
import { InlineAlert, PageHeading } from "@/components/ui";
import { requireSession } from "@/lib/session";
import { workspaceRequest } from "@/lib/server-api";
import type { Campaign, Channel, Contact, Template } from "@/lib/types";

export default async function CampaignsPage() {
  const session = await requireSession();
  let data: [Campaign[], Channel[], Contact[], Template[]] | null = null;
  let message = "";
  try {
    data = await Promise.all([
      workspaceRequest<Campaign[]>("/api/v1/campaigns"), workspaceRequest<Channel[]>("/api/v1/channels"),
      workspaceRequest<Contact[]>("/api/v1/contacts"), workspaceRequest<Template[]>("/api/v1/templates"),
    ]);
  } catch (error) {
    message = error instanceof Error ? error.message : "Não foi possível carregar campanhas.";
  }
  return <><PageHeading eyebrow="EXECUÇÃO CONTROLADA" title="Campanhas" description="Selecione um canal sandbox, um template ativo e contatos. Consentimento é revalidado ao despachar." />
    {data ? <CampaignManager initialCampaigns={data[0]} channels={data[1]} contacts={data[2]} templates={data[3]} canManage={session.workspace.role !== "VIEWER"} /> : <InlineAlert>{message}</InlineAlert>}</>;
}
