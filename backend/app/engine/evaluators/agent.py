from app.engine.base import BaseEvaluator, EvaluationContext, MetricOutput
from app.engine.evaluators.llm_judge import LLMJudgeEvaluator


class ToolSelectionAccuracyEvaluator(BaseEvaluator):
    slug = "tool_selection_accuracy"
    category = "agent"

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        invoked = [t.get("name") for t in ctx.tool_calls if t.get("name")]
        expected = ctx.expected_tools or ctx.metadata.get("expected_tools", [])
        if not expected:
            score = 1.0 if not invoked else 0.5
            return MetricOutput(score=score, passed=score >= self.threshold, reasoning="No tools expected.")

        invoked_set, expected_set = set(invoked), set(expected)
        precision = len(invoked_set & expected_set) / len(invoked_set) if invoked_set else 0.0
        recall = len(invoked_set & expected_set) / len(expected_set)
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        return MetricOutput(
            score=round(f1, 4),
            passed=f1 >= self.threshold,
            reasoning=f"Tool F1={f1:.3f} (invoked={invoked}, expected={expected})",
            details={"precision": precision, "recall": recall},
        )


class AgentTrajectoryEvaluator(LLMJudgeEvaluator):
    slug = "agent_trajectory_quality"
    category = "agent"
    system_rubric = (
        "Evaluate an AI Agent's multi-step execution trajectory (planning, tool arguments, error recovery, and final goal adherence). "
        "Penalize redundant loops, invalid tool arguments, or missed sub-goals. Score 0.0 to 1.0."
    )

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        prompt = (
            f"USER GOAL: {ctx.input_data}\n"
            f"AGENT TRAJECTORY (TOOL CALLS & OBSERVATIONS): {ctx.tool_calls}\n"
            f"FINAL RESPONSE: {ctx.actual_output}\n"
            f"EXPECTED OUTCOME: {ctx.ground_truth or ctx.expected_output}"
        )
        return await self._run_judge(prompt)
