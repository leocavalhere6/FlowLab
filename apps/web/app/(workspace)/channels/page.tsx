import { ChannelManager } from "@/components/channel-manager";
import { InlineAlert, PageHeading } from "@/components/ui";
import { requireSession } from "@/lib/session";
import { workspaceRequest } from "@/lib/server-api";
import type { Channel } from "@/lib/types";

export default async function ChannelsPage() {
  const session = await requireSession();
  let channels: Channel[];
  try {
    channels = await workspaceRequest<Channel[]>("/api/v1/channels");
  } catch (error) {
    return (
      <>
        <PageHeading eyebrow="CANAIS" title="Canais sandbox" description="Gerencie instâncias fictícias do provedor de comunicação." />
        <InlineAlert>{error instanceof Error ? error.message : "Não foi possível carregar os canais."}</InlineAlert>
      </>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="INFRAESTRUTURA DE TESTE"
        title="Canais sandbox"
        description="Cada canal é uma instância simulada. Nenhuma conta externa é conectada."
        action={<span className="simulation-badge"><span className="live-dot" /> PROVIDER SANDBOX</span>}
      />
      <ChannelManager initialChannels={channels} canManage={session.workspace.role === "OWNER" || session.workspace.role === "ADMIN"} />
    </>
  );
}
