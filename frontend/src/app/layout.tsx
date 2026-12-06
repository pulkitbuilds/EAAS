import type { Metadata } from "next";
import React from "react";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";

export const metadata: Metadata = {
  title: "EvalForge | Enterprise EaaS Platform",
  description: "Continuous LLM, RAG & Agent Evaluation-as-a-Service",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen flex bg-slate-950 text-slate-100 antialiased">
        <Sidebar />
        <main className="flex-1 overflow-y-auto">{children}</main>
      </body>
    </html>
  );
}
