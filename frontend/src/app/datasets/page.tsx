"use client";

import React from "react";

export default function DatasetsPage() {
  return (
    <div className="p-8 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold">Golden Datasets &amp; Versions</h1>
        <p className="text-sm text-slate-400">Immutable SHA-256 versioned test suites with train/validation/test splits.</p>
      </header>
      <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-6 text-sm text-slate-300">
        Upload JSONL/CSV or inline test cases via <code className="text-sky-400">POST /api/v1/datasets</code>.
      </div>
    </div>
  );
}
