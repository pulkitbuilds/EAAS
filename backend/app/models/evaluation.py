from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONBType, StringArrayType, TenantMixin, TimestampMixin


class Evaluator(Base, TenantMixin, TimestampMixin):
    __tablename__ = "evaluators"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    slug: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    implementation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    config: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    code_or_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    threshold: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Experiment(Base, TenantMixin, TimestampMixin):
    __tablename__ = "experiments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[list[str]] = mapped_column(StringArrayType, default=list, nullable=False)
    runs: Mapped[list["EvaluationRun"]] = relationship(back_populates="experiment")


class EvaluationRun(Base, TenantMixin, TimestampMixin):
    __tablename__ = "evaluation_runs"
    __table_args__ = (Index("ix_eval_runs_project_status", "project_id", "status"),)

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    experiment_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("experiments.id", ondelete="SET NULL"), index=True, nullable=True
    )
    dataset_version_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("dataset_versions.id", ondelete="RESTRICT"), nullable=False
    )
    model_config_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("model_configurations.id", ondelete="RESTRICT"), nullable=False
    )
    prompt_version_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("prompt_versions.id", ondelete="SET NULL"), nullable=True
    )
    evaluator_ids: Mapped[list[str]] = mapped_column(StringArrayType, nullable=False)
    execution_params: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)

    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False)
    quality_gate_status: Mapped[str] = mapped_column(String(32), default="not_evaluated", nullable=False)
    quality_gate_report: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)

    total_test_cases: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_test_cases: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    aggregate_metrics: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_cost_usd: Mapped[float] = mapped_column(Numeric(12, 6), default=0.0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    celery_task_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    experiment: Mapped["Experiment | None"] = relationship(back_populates="runs")
    results: Mapped[list["EvaluationResult"]] = relationship(back_populates="run")


class EvaluationResult(Base, TenantMixin, TimestampMixin):
    __tablename__ = "evaluation_results"
    __table_args__ = (
        Index("ix_eval_results_run_id_passed", "evaluation_run_id", "passed"),
        Index(
            "ix_eval_results_idempotency",
            "evaluation_run_id",
            "test_case_id",
            "evaluator_id",
            unique=True,
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    evaluation_run_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("evaluation_runs.id", ondelete="CASCADE"), nullable=False
    )
    test_case_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False
    )
    evaluator_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("evaluators.id", ondelete="RESTRICT"), nullable=False
    )
    actual_output: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Numeric(10, 6), default=0.0, nullable=False)
    trace_metadata: Mapped[dict] = mapped_column(JSONBType, default=dict, nullable=False)

    run: Mapped["EvaluationRun"] = relationship(back_populates="results")


class QualityGate(Base, TenantMixin, TimestampMixin):
    __tablename__ = "quality_gates"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    rules: Mapped[list[dict]] = mapped_column(JSONBType, nullable=False)
    baseline_run_id: Mapped[UUID | None] = mapped_column(Uuid, nullable=True)
    max_regression_pct: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)


class Webhook(Base, TenantMixin, TimestampMixin):
    __tablename__ = "webhooks"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    url: Mapped[str] = mapped_column(String(512), nullable=False)
    secret_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    events: Mapped[list[str]] = mapped_column(
        StringArrayType, default=lambda: ["evaluation.completed"], nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
