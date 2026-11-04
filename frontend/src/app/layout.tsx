import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider } from "@/components/theme-provider";
import { InteractiveBackground } from "@/components/interactive-bg";

export const metadata: Metadata = {
  title: "Graph RAG | Knowledge Graph Intelligence",
  description:
    "Interactive Graph RAG application combining Neo4j graph retrieval with OpenAI answer generation, powered by FastAPI backend.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen relative font-sans antialiased transition-colors duration-300">
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem>
          <InteractiveBackground />
          {children}
        </ThemeProvider>
      </body>
    </html>
  );
}
