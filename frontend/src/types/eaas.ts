export interface EvaluationRun {
  id: string;
  project_id: string;
  status: "pending" | "running" | "completed" | "failed" | "cancelled";
  quality_gate_status: "not_evaluated" | "passed" | "failed";
  quality_gate_report: {
    passed?: boolean;
    violations?: Array<{ gate: string; metric: string; actual: number; expected: string }>;
  };
  total_test_cases: number;
  completed_test_cases: number;
  aggregate_metrics: Record<string, number>;
  total_tokens: number;
  total_cost_usd: number;
  duration_ms: number;
}

export interface EvaluationResultItem {
  id: string;
  test_case_id: string;
  evaluator_id: string;
  actual_output: { text?: string };
  score: number;
  passed: boolean;
  reasoning: string;
  latency_ms: number;
  prompt_tokens: number;
  completion_tokens: number;
  cost_usd: number;
}

export interface AnalyticsResponse {
  project_id: string;
  total_completed_runs: number;
  average_quality_score: number;
  total_evaluation_cost_usd: number;
  trend: Array<{
    run_id: string;
    timestamp: string;
    overall_quality: number;
    faithfulness: number;
    pass_rate: number;
    p95_latency_ms: number;
    cost_usd: number;
  }>;
}
