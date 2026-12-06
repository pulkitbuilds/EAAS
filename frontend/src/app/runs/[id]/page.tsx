"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { eaasApi } from "@/lib/api";
import { EvaluationResultItem, EvaluationRun } from "@/types/eaas";

export default function RunDetailPage() {
  const params = useParams<{ id: string }>();
  const [run, setRun] = useState<EvaluationRun | null>(null);
  const [results, setResults] = useState<EvaluationResultItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const apiKey = process.env.NEXT_PUBLIC_DEFAULT_API_KEY || "";

  useEffect(() => {
    if (!params?.id || !apiKey) return;
    Promise.all([eaasApi.getRun(params.id, apiKey), eaasApi.getRunResults(params.id, apiKey)])
      .then(([r, res]) => {
        setRun(r);
        setResults(res.items);
      })
      .catch((err) => setError(err.message));
  }, [params?.id, apiKey]);

  return (
    <div className="p-8 space-y-6">
      <header className="border-b border-slate-800 pb-4">
        <h1 className="text-2xl font-semibold">Evaluation Run {params?.id}</h1>
        {run && (
          <p className="text-sm text-slate-400">
            Status: {run.status} • Gate: {run.quality_gate_status} • {run.completed_test_cases}/{run.total_test_cases} test cases
          </p>
        )}
      </header>
      {error && <div className="text-rose-400 text-sm">{error}</div>}
      <div className="space-y-3">
        {results.map((item) => (
          <div key={item.id} className="bg-slate-900/70 border border-slate-800 rounded-xl p-4 space-y-1">
            <div className="flex items-center justify-between text-sm">
              <span className="font-mono text-slate-300">TestCase {item.test_case_id.slice(0, 8)}</span>
              <span className={item.passed ? "text-emerald-400" : "text-rose-400"}>
                {item.passed ? "PASS" : "FAIL"} ({item.score.toFixed(2)})
              </span>
            </div>
            <p className="text-xs text-slate-400">{item.reasoning}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
