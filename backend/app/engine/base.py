from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvaluationContext:
    input_data: Any
    actual_output: Any
    expected_output: Any = None
    ground_truth: str | None = None
    context_documents: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    expected_tools: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class MetricOutput:
    score: float
    passed: bool
    reasoning: str
    judge_tokens: int = 0
    judge_cost_usd: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)


class BaseEvaluator(ABC):
    slug: str
    category: str

    def __init__(self, threshold: float = 0.7, config: dict[str, Any] | None = None):
        self.threshold = threshold
        self.config = config or {}

    @abstractmethod
    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        ...
