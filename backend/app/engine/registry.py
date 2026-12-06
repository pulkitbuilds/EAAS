from app.engine.base import BaseEvaluator
from app.engine.evaluators.agent import AgentTrajectoryEvaluator, ToolSelectionAccuracyEvaluator
from app.engine.evaluators.deterministic import (
    ExactMatchEvaluator,
    JSONSchemaEvaluator,
    RegexValidationEvaluator,
    StringSimilarityEvaluator,
)
from app.engine.evaluators.llm_judge import (
    AnswerRelevanceEvaluator,
    FaithfulnessEvaluator,
    HallucinationDetectorEvaluator,
)
from app.engine.evaluators.rag import ContextPrecisionEvaluator, ContextRecallEvaluator

BUILTIN_EVALUATORS: dict[str, type[BaseEvaluator]] = {
    ExactMatchEvaluator.slug: ExactMatchEvaluator,
    StringSimilarityEvaluator.slug: StringSimilarityEvaluator,
    RegexValidationEvaluator.slug: RegexValidationEvaluator,
    JSONSchemaEvaluator.slug: JSONSchemaEvaluator,
    FaithfulnessEvaluator.slug: FaithfulnessEvaluator,
    HallucinationDetectorEvaluator.slug: HallucinationDetectorEvaluator,
    AnswerRelevanceEvaluator.slug: AnswerRelevanceEvaluator,
    ContextPrecisionEvaluator.slug: ContextPrecisionEvaluator,
    ContextRecallEvaluator.slug: ContextRecallEvaluator,
    ToolSelectionAccuracyEvaluator.slug: ToolSelectionAccuracyEvaluator,
    AgentTrajectoryEvaluator.slug: AgentTrajectoryEvaluator,
}


def resolve_evaluator(slug: str, threshold: float, config: dict) -> BaseEvaluator:
    cls = BUILTIN_EVALUATORS.get(slug)
    if not cls:
        raise ValueError(f"Unknown built-in evaluator slug: {slug}")
    return cls(threshold=threshold, config=config)
