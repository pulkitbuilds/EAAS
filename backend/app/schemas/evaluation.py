from datetime import datetime
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class EvaluatorCreate(BaseModel):
    project_id: UUID | None = None
    name: str = Field(..., min_length=1, max_length=128)
    slug: str = Field(..., min_length=1, max_length=128)
    category: str = Field(default="custom")
    implementation_type: str = Field(default="python")
    config: dict[str, Any] = Field(default_factory=dict)
    code_or_prompt: str | None = None
    threshold: float = Field(default=0.7, ge=0.0, le=1.0)


class EvaluatorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID | None
    name: str
    slug: str
    category: str
    implementation_type: str
    config: dict[str, Any]
    threshold: float
    is_builtin: bool
    created_at: datetime


class CreateEvaluationRequest(BaseModel):
    project_id: UUID
    experiment_id: UUID | None = None
    dataset_version_id: UUID
    model_config_id: UUID
    prompt_version_id: UUID | None = None
    evaluator_ids: list[UUID] = Field(..., min_length=1)
    execution_params: dict[str, Any] = Field(default_factory=lambda: {"concurrency": 16})


class EvaluationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    experiment_id: UUID | None
    status: str
    quality_gate_status: str
    quality_gate_report: dict[str, Any]
    total_test_cases: int
    completed_test_cases: int
    aggregate_metrics: dict[str, Any]
    total_tokens: int
    total_cost_usd: float
    duration_ms: int
    created_at: datetime


class EvaluationResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    evaluation_run_id: UUID
    test_case_id: UUID
    evaluator_id: UUID
    actual_output: dict[str, Any]
    score: float
    passed: bool
    reasoning: str | None
    latency_ms: int
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float


class ExperimentCreate(BaseModel):
    project_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)


class ExperimentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    description: str | None
    tags: list[str]
    created_at: datetime


class QualityGateRule(BaseModel):
    metric: str
    op: str = Field(..., pattern="^(>=|<=|>|<|==)$")
    threshold: float


class QualityGateCreate(BaseModel):
    project_id: UUID
    name: str = Field(..., min_length=1, max_length=128)
    rules: list[QualityGateRule] = Field(..., min_length=1)
    baseline_run_id: UUID | None = None
    max_regression_pct: float = 5.0


class QualityGateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    name: str
    is_active: bool
    rules: list[dict[str, Any]]
    baseline_run_id: UUID | None
    max_regression_pct: float


class WebhookCreate(BaseModel):
    project_id: UUID
    url: str = Field(..., min_length=1, max_length=512)
    secret: str = Field(..., min_length=8)
    events: list[str] = Field(default_factory=lambda: ["evaluation.completed"])


class WebhookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    url: str
    events: list[str]
    is_active: bool
    created_at: datetime
