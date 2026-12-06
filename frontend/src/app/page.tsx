"use client";

import React, { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { eaasApi } from "@/lib/api";
import { AnalyticsResponse } from "@/types/eaas";

export default function EvaluationOverviewDashboard() {
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const projectId = process.env.NEXT_PUBLIC_DEFAULT_PROJECT_ID || "";
  const apiKey = process.env.NEXT_PUBLIC_DEFAULT_API_KEY || "";

  useEffect(() => {
    if (!projectId || !apiKey) {
      setLoading(false);
      setError("Configure NEXT_PUBLIC_DEFAULT_PROJECT_ID and NEXT_PUBLIC_DEFAULT_API_KEY.");
      return;
    }
    eaasApi
      .getAnalytics(projectId, apiKey)
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [projectId, apiKey]);

  const latest = data?.trend[data.trend.length - 1];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-8 space-y-8">
      <header className="flex items-center justify-between border-b border-slate-800 pb-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">EvalForge Enterprise Observability</h1>
          <p className="text-sm text-slate-400">
            Continuous LLM, RAG &amp; Agent Regression Monitoring
            {data ? ` • Project ${data.project_id.slice(0, 8)}` : ""}
          </p>
        </div>
        <span className="px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
          Quality Gates Active
        </span>
      </header>

      {loading && <div className="text-slate-400">Loading telemetry &amp; evaluation analytics...</div>}
      {error && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-300">
          {error}
        </div>
      )}

      {data && (
        <>
          <section className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <KpiCard title="Avg Quality Score" value={`${(data.average_quality_score * 100).toFixed(1)}%`} />
            <KpiCard
              title="Latest Faithfulness"
              value={latest ? `${(latest.faithfulness * 100).toFixed(1)}%` : "N/A"}
            />
            <KpiCard
              title="Latest P95 Latency"
              value={latest ? `${latest.p95_latency_ms} ms` : "N/A"}
            />
            <KpiCard title="Total Evaluation Spend" value={`$${data.total_evaluation_cost_usd.toFixed(4)}`} />
          </section>

          <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-6">
              <h2 className="text-sm font-medium text-slate-300 mb-4">Quality &amp; Faithfulness Trend</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="run_id" tickFormatter={(v) => v.slice(0, 6)} stroke="#64748b" />
                    <YAxis domain={[0, 1]} stroke="#64748b" />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                    <Legend />
                    <Area
                      type="monotone"
                      dataKey="overall_quality"
                      stroke="#38bdf8"
                      fill="#38bdf8"
                      fillOpacity={0.2}
                    />
                    <Area
                      type="monotone"
                      dataKey="faithfulness"
                      stroke="#10b981"
                      fill="#10b981"
                      fillOpacity={0.2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-6">
              <h2 className="text-sm font-medium text-slate-300 mb-4">P95 Latency (ms) Across Runs</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="run_id" tickFormatter={(v) => v.slice(0, 6)} stroke="#64748b" />
                    <YAxis stroke="#64748b" />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
                    <Bar dataKey="p95_latency_ms" fill="#818cf8" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

function KpiCard({ title, value }: { title: string; value: string }) {
  return (
    <div className="bg-slate-900/70 border border-slate-800 rounded-xl p-5">
      <div className="text-xs uppercase tracking-wider text-slate-400">{title}</div>
      <div className="mt-2 text-2xl font-bold text-white">{value}</div>
    </div>
  );
}
