"use client";

import React from "react";

export default function ExperimentsPage() {
  return (
    <div className="p-8 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold">Experiments &amp; Model Leaderboard</h1>
        <p className="text-sm text-slate-400">Side-by-side comparison of models, prompts, latency, and cost.</p>
      </header>
      <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-6 text-sm text-slate-300">
        Group evaluation runs under an experiment using <code className="text-sky-400">POST /api/v1/experiments</code>.
      </div>
    </div>
  );
}
