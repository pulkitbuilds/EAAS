"use client";

import React from "react";

export default function ProjectsPage() {
  return (
    <div className="p-8 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold">Projects &amp; Workspaces</h1>
        <p className="text-sm text-slate-400">Manage tenant-isolated AI evaluation projects and API keys.</p>
      </header>
      <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-6 text-sm text-slate-300">
        Create and inspect projects via <code className="text-sky-400">POST /api/v1/projects</code> and{" "}
        <code className="text-sky-400">GET /api/v1/projects</code>.
      </div>
    </div>
  );
}
