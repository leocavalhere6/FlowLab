import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "FlowLab · Sandbox de comunicação",
  description: "Gerencie canais sandbox, contatos e consentimentos do FlowLab.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
