from app.engine.base import EvaluationContext, MetricOutput
from app.engine.evaluators.llm_judge import LLMJudgeEvaluator


class ContextPrecisionEvaluator(LLMJudgeEvaluator):
    slug = "context_precision"
    category = "rag"
    system_rubric = (
        "Evaluate CONTEXT PRECISION: What fraction of the RETRIEVED CONTEXT chunks are genuinely useful "
        "for answering the QUERY compared to the GROUND TRUTH? Higher rank of relevant chunks yields higher score (0.0-1.0)."
    )

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        prompt = (
            f"QUERY: {ctx.input_data}\n"
            f"GROUND TRUTH: {ctx.ground_truth}\n"
            f"RETRIEVED CHUNKS:\n" + "\n".join(f"[{i+1}] {c}" for i, c in enumerate(ctx.context_documents))
        )
        return await self._run_judge(prompt)


class ContextRecallEvaluator(LLMJudgeEvaluator):
    slug = "context_recall"
    category = "rag"
    system_rubric = (
        "Evaluate CONTEXT RECALL: Measure how much of the factual information in the GROUND TRUTH "
        "can be attributed to the RETRIEVED CONTEXT chunks. Score 0.0 to 1.0."
    )

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        prompt = (
            f"GROUND TRUTH: {ctx.ground_truth}\n"
            f"RETRIEVED CHUNKS: {ctx.context_documents}"
        )
        return await self._run_judge(prompt)
