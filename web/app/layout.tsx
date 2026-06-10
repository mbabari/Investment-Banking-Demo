import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Investment Banking Graph Demo",
  description: "Neo4j-powered ownership, influence and cross-border exposure intelligence",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
