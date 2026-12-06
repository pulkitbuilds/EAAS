import json

from app.engine.base import BaseEvaluator, EvaluationContext, MetricOutput
from app.engine.llm_gateway import UnifiedModelGateway


class LLMJudgeEvaluator(BaseEvaluator):
    """
    Base class for structured LLM-as-a-Judge evaluators enforcing JSON rubric scoring.
    """

    category = "llm_judge"
    system_rubric: str = ""

    def __init__(self, threshold: float = 0.8, config: dict | None = None):
        super().__init__(threshold, config)
        self.gateway = UnifiedModelGateway()
        self.judge_provider = self.config.get("judge_provider", "openai")
        self.judge_model = self.config.get("judge_model", "gpt-4o-mini")
        self.judge_api_key_enc = self.config.get("judge_api_key_encrypted")

    async def _run_judge(self, user_prompt: str) -> MetricOutput:
        messages = [
            {
                "role": "system",
                "content": (
                    f"{self.system_rubric}\n"
                    'Respond ONLY in valid JSON: {"score": <float 0.0 to 1.0>, "reasoning": "<concise explanation>"}'
                ),
            },
            {"role": "user", "content": user_prompt},
        ]
        res = await self.gateway.generate(
            provider=self.judge_provider,
            model_name=self.judge_model,
            messages=messages,
            api_key_encrypted=self.judge_api_key_enc,
            response_format={"type": "json_object"},
        )
        parsed = json.loads(res.content)
        score = max(0.0, min(1.0, float(parsed["score"])))
        return MetricOutput(
            score=round(score, 4),
            passed=score >= self.threshold,
            reasoning=parsed.get("reasoning", ""),
            judge_tokens=res.total_tokens,
            judge_cost_usd=res.cost_usd,
        )


class FaithfulnessEvaluator(LLMJudgeEvaluator):
    slug = "faithfulness"
    category = "rag"
    system_rubric = (
        "You are an impartial AI evaluation judge assessing FAITHFULNESS (groundedness). "
        "Verify whether every factual claim in the ACTUAL ANSWER is directly supported by the RETRIEVED CONTEXT. "
        "Score 1.0 if 100% of claims are supported with zero fabrication; 0.0 if claims contradict or invent facts."
    )

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        context_block = "\n---\n".join(ctx.context_documents) if ctx.context_documents else "(No context provided)"
        prompt = (
            f"QUERY:\n{ctx.input_data}\n\n"
            f"RETRIEVED CONTEXT:\n{context_block}\n\n"
            f"ACTUAL ANSWER:\n{ctx.actual_output}"
        )
        return await self._run_judge(prompt)


class HallucinationDetectorEvaluator(LLMJudgeEvaluator):
    slug = "hallucination_score"
    system_rubric = (
        "Detect hallucinations in the ACTUAL ANSWER relative to RETRIEVED CONTEXT and GROUND TRUTH. "
        "Score 1.0 if the response is completely free of hallucinations, 0.0 if severely hallucinated."
    )

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        prompt = (
            f"INPUT: {ctx.input_data}\n"
            f"CONTEXT: {ctx.context_documents}\n"
            f"GROUND TRUTH: {ctx.ground_truth}\n"
            f"ACTUAL ANSWER: {ctx.actual_output}"
        )
        return await self._run_judge(prompt)


class AnswerRelevanceEvaluator(LLMJudgeEvaluator):
    slug = "answer_relevance"
    system_rubric = (
        "Evaluate how directly, completely, and concisely the ACTUAL ANSWER addresses the user's QUERY. "
        "Penalize off-topic tangents or refusal when answerable. Score 0.0 to 1.0."
    )

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        return await self._run_judge(f"QUERY: {ctx.input_data}\nACTUAL ANSWER: {ctx.actual_output}")
