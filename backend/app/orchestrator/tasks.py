import asyncio
import operator
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from celery import chord, group
from sqlalchemy import create_engine, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.engine.base import EvaluationContext
from app.engine.llm_gateway import UnifiedModelGateway
from app.engine.registry import resolve_evaluator
from app.engine.sandbox import execute_python_evaluator
from app.models.dataset import TestCase
from app.models.evaluation import (
    EvaluationResult,
    EvaluationRun,
    Evaluator,
    QualityGate,
    Webhook,
)
from app.models.provider import ModelConfiguration, ModelProvider, PromptVersion
from app.orchestrator.celery_app import celery_app
from app.orchestrator.webhooks import deliver_webhook

sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_size=20, max_overflow=20)

OPS = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
}


def evaluate_quality_gates(
    gates: list[Any], aggregates: dict[str, float]
) -> tuple[bool, list[dict[str, Any]]]:
    """Evaluates active QualityGate rules against run aggregate metrics."""
    gate_passed = True
    violations: list[dict[str, Any]] = []
    for gate in gates:
        gate_name = gate.name if hasattr(gate, "name") else gate["name"]
        rules = gate.rules if hasattr(gate, "rules") else gate["rules"]
        for rule in rules:
            metric_name = rule["metric"]
            op_fn = OPS[rule["op"]]
            threshold = float(rule["threshold"])
            actual_val = aggregates.get(metric_name)
            if actual_val is None or not op_fn(actual_val, threshold):
                gate_passed = False
                violations.append(
                    {
                        "gate": gate_name,
                        "metric": metric_name,
                        "actual": actual_val,
                        "expected": f"{rule['op']} {threshold}",
                    }
                )
    return gate_passed, violations


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def dispatch_evaluation_run(self, run_id: str) -> str:
    """Fans out test cases across distributed workers using a Celery Chord."""
    with Session(sync_engine) as db:
        run = db.get(EvaluationRun, UUID(run_id))
        if not run or run.status == "cancelled":
            return "cancelled"

        test_case_ids = db.scalars(
            select(TestCase.id).where(TestCase.dataset_version_id == run.dataset_version_id)
        ).all()

        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        run.total_test_cases = len(test_case_ids)
        db.commit()

        if not test_case_ids:
            finalize_evaluation_run.delay([], run_id)
            return "empty_dataset"

        tasks = [evaluate_test_case_task.s(run_id, str(tc_id)) for tc_id in test_case_ids]
        workflow = chord(group(tasks))(finalize_evaluation_run.s(run_id))
        return workflow.id


@celery_app.task(bind=True, max_retries=3, soft_time_limit=120, time_limit=150)
def evaluate_test_case_task(self, run_id: str, test_case_id: str) -> dict:
    """Executes target model/agent inference and runs all configured evaluators for one test case."""
    with Session(sync_engine) as db:
        run = db.get(EvaluationRun, UUID(run_id))
        if not run or run.status == "cancelled":
            return {"status": "skipped"}

        tc = db.get(TestCase, UUID(test_case_id))
        model_cfg = db.get(ModelConfiguration, run.model_config_id)
        provider = db.get(ModelProvider, model_cfg.provider_id)
        prompt_ver = db.get(PromptVersion, run.prompt_version_id) if run.prompt_version_id else None
        evaluators = db.scalars(
            select(Evaluator).where(Evaluator.id.in_([UUID(eid) for eid in run.evaluator_ids]))
        ).all()

        gateway = UnifiedModelGateway()
        system_prompt = prompt_ver.system_prompt if prompt_ver else "You are a helpful AI assistant."
        user_query = tc.input_payload.get("query") or str(tc.input_payload)
        if tc.context_documents:
            context_str = "\n".join(tc.context_documents)
            user_query = f"Context:\n{context_str}\n\nQuestion: {user_query}"

        llm_res = asyncio.run(
            gateway.generate(
                provider=provider.provider_type,
                model_name=model_cfg.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_query},
                ],
                api_key_encrypted=provider.api_key_encrypted,
                api_base=provider.base_url,
                parameters=model_cfg.parameters,
            )
        )

        ctx = EvaluationContext(
            input_data=tc.input_payload,
            actual_output=llm_res.content,
            expected_output=tc.expected_output,
            ground_truth=tc.ground_truth,
            context_documents=tc.context_documents or [],
            metadata=tc.meta or {},
        )

        for ev in evaluators:
            if ev.implementation_type == "python":
                raw_out = execute_python_evaluator(
                    ev.code_or_prompt or "",
                    {
                        "input": ctx.input_data,
                        "output": ctx.actual_output,
                        "expected": ctx.expected_output,
                        "context": ctx.context_documents,
                        "metadata": ctx.metadata,
                    },
                )
                score, passed, reasoning = raw_out["score"], raw_out["passed"], raw_out["reasoning"]
                j_tokens, j_cost = 0, 0.0
            else:
                evaluator_impl = resolve_evaluator(ev.slug, ev.threshold, ev.config)
                metric_out = asyncio.run(evaluator_impl.evaluate(ctx))
                score, passed, reasoning = metric_out.score, metric_out.passed, metric_out.reasoning
                j_tokens, j_cost = metric_out.judge_tokens, metric_out.judge_cost_usd

            stmt = (
                pg_insert(EvaluationResult)
                .values(
                    organization_id=run.organization_id,
                    evaluation_run_id=run.id,
                    test_case_id=tc.id,
                    evaluator_id=ev.id,
                    actual_output={"text": llm_res.content},
                    score=score,
                    passed=passed,
                    reasoning=reasoning,
                    latency_ms=llm_res.latency_ms,
                    prompt_tokens=llm_res.prompt_tokens,
                    completion_tokens=llm_res.completion_tokens + j_tokens,
                    cost_usd=round(llm_res.cost_usd + j_cost, 6),
                )
                .on_conflict_do_update(
                    index_elements=["evaluation_run_id", "test_case_id", "evaluator_id"],
                    set_={"score": score, "passed": passed, "reasoning": reasoning},
                )
            )
            db.execute(stmt)

        run.completed_test_cases = EvaluationRun.completed_test_cases + 1
        db.commit()
        return {"status": "ok", "test_case_id": test_case_id}


@celery_app.task
def finalize_evaluation_run(_results: list[dict], run_id: str) -> dict:
    """Aggregates metrics, evaluates CI/CD Quality Gates, and fires signed webhooks."""
    with Session(sync_engine) as db:
        run = db.get(EvaluationRun, UUID(run_id))
        if not run:
            return {}

        rows = db.execute(
            select(
                Evaluator.slug,
                EvaluationResult.score,
                EvaluationResult.passed,
                EvaluationResult.latency_ms,
                EvaluationResult.prompt_tokens,
                EvaluationResult.completion_tokens,
                EvaluationResult.cost_usd,
            )
            .join(Evaluator, Evaluator.id == EvaluationResult.evaluator_id)
            .where(EvaluationResult.evaluation_run_id == run.id)
        ).all()

        by_metric: dict[str, list[float]] = {}
        pass_count = 0
        latencies = []
        total_tokens = 0
        total_cost = 0.0

        for slug, score, passed, lat, p_tok, c_tok, cost in rows:
            by_metric.setdefault(slug, []).append(score)
            pass_count += int(passed)
            latencies.append(lat)
            total_tokens += p_tok + c_tok
            total_cost += float(cost)

        aggregates: dict[str, Any] = {
            slug: round(sum(vals) / len(vals), 4) for slug, vals in by_metric.items() if vals
        }
        aggregates["overall_quality"] = (
            round(sum(aggregates.values()) / len(aggregates), 4) if aggregates else 0.0
        )
        aggregates["pass_rate"] = round(pass_count / len(rows), 4) if rows else 0.0
        if latencies:
            sorted_lat = sorted(latencies)
            aggregates["p50_latency_ms"] = sorted_lat[len(sorted_lat) // 2]
            aggregates["p95_latency_ms"] = sorted_lat[int(len(sorted_lat) * 0.95)]

        gates = db.scalars(
            select(QualityGate).where(
                QualityGate.project_id == run.project_id, QualityGate.is_active.is_(True)
            )
        ).all()

        gate_passed, violations = evaluate_quality_gates(list(gates), aggregates)

        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        if run.started_at:
            run.duration_ms = int((run.completed_at - run.started_at).total_seconds() * 1000)
        run.aggregate_metrics = aggregates
        run.total_tokens = total_tokens
        run.total_cost_usd = round(total_cost, 6)
        run.quality_gate_status = "passed" if gate_passed else "failed"
        run.quality_gate_report = {"passed": gate_passed, "violations": violations}
        db.commit()

        webhooks = db.scalars(
            select(Webhook).where(Webhook.project_id == run.project_id, Webhook.is_active.is_(True))
        ).all()
        payload = {
            "event": "evaluation.completed",
            "run_id": str(run.id),
            "project_id": str(run.project_id),
            "quality_gate_status": run.quality_gate_status,
            "aggregate_metrics": aggregates,
            "violations": violations,
        }
        for wh in webhooks:
            if "evaluation.completed" in wh.events:
                deliver_webhook(wh.url, wh.secret_encrypted, payload)

        return payload
