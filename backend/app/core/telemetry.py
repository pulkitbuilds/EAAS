from prometheus_client import Counter, Histogram

EVALUATION_RUNS_TOTAL = Counter(
    "eaas_evaluation_runs_total",
    "Total number of evaluation runs dispatched",
    ["status"],
)

EVALUATOR_DURATION_SECONDS = Histogram(
    "eaas_evaluator_duration_seconds",
    "Duration of individual evaluator executions in seconds",
    ["evaluator_slug"],
)

LLM_TOKENS_TOTAL = Counter(
    "eaas_llm_tokens_total",
    "Total LLM tokens consumed across target and judge calls",
    ["provider", "model"],
)

QUALITY_GATE_FAILURES_TOTAL = Counter(
    "eaas_quality_gate_failures_total",
    "Total quality gate failures",
    ["project_id"],
)


def setup_telemetry(app) -> None:
    """Configures OpenTelemetry FastAPI instrumentation when available."""
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)
    except Exception:
        pass
