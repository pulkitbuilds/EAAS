"use client";

import React from "react";

const BUILTINS = [
  { slug: "exact_match", category: "Deterministic", desc: "Case-insensitive or strict string match." },
  { slug: "json_schema_validation", category: "Deterministic", desc: "Validates structured JSON against JSON Schema." },
  { slug: "faithfulness", category: "RAG", desc: "LLM-as-a-Judge groundedness check against retrieved context." },
  { slug: "hallucination_score", category: "LLM Judge", desc: "Detects unsupported or fabricated claims." },
  { slug: "context_precision", category: "RAG", desc: "Evaluates ranking and relevance of retrieved chunks." },
  { slug: "tool_selection_accuracy", category: "Agent", desc: "Computes tool invocation Precision/Recall/F1." },
];

export default function EvaluatorsPage() {
  return (
    <div className="p-8 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold">Evaluator Registry</h1>
        <p className="text-sm text-slate-400">Built-in Deterministic, LLM-as-a-Judge, RAG, Agent, and Sandboxed Python evaluators.</p>
      </header>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {BUILTINS.map((ev) => (
          <div key={ev.slug} className="bg-slate-900/70 border border-slate-800 rounded-xl p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-sm text-sky-400">{ev.slug}</span>
              <span className="text-xs px-2 py-0.5 rounded bg-slate-800 text-slate-300">{ev.category}</span>
            </div>
            <p className="text-xs text-slate-400">{ev.desc}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
