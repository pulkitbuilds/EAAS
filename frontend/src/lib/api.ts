import { AnalyticsResponse, EvaluationResultItem, EvaluationRun } from "@/types/eaas";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

async function apiFetch<T>(path: string, apiKey: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": apiKey,
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "API Request Failed");
  }
  return res.json();
}

export const eaasApi = {
  getAnalytics: (projectId: string, apiKey: string) =>
    apiFetch<AnalyticsResponse>(`/analytics?project_id=${projectId}`, apiKey),

  triggerRun: (
    payload: {
      project_id: string;
      dataset_version_id: string;
      model_config_id: string;
      evaluator_ids: string[];
    },
    apiKey: string
  ) =>
    apiFetch<EvaluationRun>("/evaluations", apiKey, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getRun: (runId: string, apiKey: string) =>
    apiFetch<EvaluationRun>(`/evaluations/${runId}`, apiKey),

  getRunResults: (runId: string, apiKey: string, passed?: boolean) => {
    const q = passed === undefined ? "" : `?passed=${passed}`;
    return apiFetch<{ total: number; items: EvaluationResultItem[] }>(
      `/evaluations/${runId}/results${q}`,
      apiKey
    );
  },
};
