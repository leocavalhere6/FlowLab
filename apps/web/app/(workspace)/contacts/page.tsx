import { ContactManager } from "@/components/contact-manager";
import { InlineAlert, PageHeading } from "@/components/ui";
import { requireSession } from "@/lib/session";
import { workspaceRequest } from "@/lib/server-api";
import type { Contact } from "@/lib/types";

export default async function ContactsPage() {
  const session = await requireSession();
  let contacts: Contact[];
  try {
    contacts = await workspaceRequest<Contact[]>("/api/v1/contacts");
  } catch (error) {
    return (
      <>
        <PageHeading eyebrow="CONTATOS E CONSENTIMENTO" title="Contatos" description="Consulte contatos fictícios e acompanhe permissões de comunicação." />
        <InlineAlert>{error instanceof Error ? error.message : "Não foi possível carregar os contatos."}</InlineAlert>
      </>
    );
  }

  return (
    <>
      <PageHeading
        eyebrow="DADOS FICTÍCIOS DO WORKSPACE"
        title="Contatos e consentimento"
        description="A validade é derivada do histórico auditável de concessão e revogação."
        action={<span className="simulation-badge"><span className="live-dot" /> CONSENTIMENTO AUDITÁVEL</span>}
      />
      <ContactManager initialContacts={contacts} canManage={session.workspace.role === "OWNER" || session.workspace.role === "ADMIN" || session.workspace.role === "GUEST"} />
    </>
  );
}
