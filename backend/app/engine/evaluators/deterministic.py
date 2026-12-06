import difflib
import json
import re

import jsonschema

from app.engine.base import BaseEvaluator, EvaluationContext, MetricOutput


class ExactMatchEvaluator(BaseEvaluator):
    slug = "exact_match"
    category = "deterministic"

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        actual = str(ctx.actual_output).strip()
        expected = str(ctx.expected_output or ctx.ground_truth or "").strip()
        if self.config.get("case_insensitive", True):
            actual, expected = actual.lower(), expected.lower()
        match = actual == expected
        score = 1.0 if match else 0.0
        return MetricOutput(
            score=score,
            passed=score >= self.threshold,
            reasoning="Exact string match succeeded." if match else f"Expected '{expected}', got '{actual}'.",
        )


class StringSimilarityEvaluator(BaseEvaluator):
    slug = "string_similarity"
    category = "deterministic"

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        actual = str(ctx.actual_output)
        expected = str(ctx.expected_output or ctx.ground_truth or "")
        ratio = difflib.SequenceMatcher(None, actual, expected).ratio()
        return MetricOutput(
            score=round(ratio, 4),
            passed=ratio >= self.threshold,
            reasoning=f"Normalized SequenceMatcher similarity = {ratio:.4f}",
        )


class RegexValidationEvaluator(BaseEvaluator):
    slug = "regex_validation"
    category = "deterministic"

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        pattern = self.config.get("pattern", ".*")
        matched = bool(re.search(pattern, str(ctx.actual_output)))
        score = 1.0 if matched else 0.0
        return MetricOutput(
            score=score,
            passed=score >= self.threshold,
            reasoning=f"Output {'matched' if matched else 'failed'} regex pattern `{pattern}`.",
        )


class JSONSchemaEvaluator(BaseEvaluator):
    slug = "json_schema_validation"
    category = "deterministic"

    async def evaluate(self, ctx: EvaluationContext) -> MetricOutput:
        schema = self.config.get("schema", {"type": "object"})
        try:
            parsed = (
                ctx.actual_output
                if isinstance(ctx.actual_output, (dict, list))
                else json.loads(str(ctx.actual_output))
            )
            jsonschema.validate(instance=parsed, schema=schema)
            return MetricOutput(score=1.0, passed=True, reasoning="Valid JSON matching configured JSON Schema.")
        except (json.JSONDecodeError, jsonschema.ValidationError) as exc:
            return MetricOutput(score=0.0, passed=False, reasoning=f"JSON Schema validation failed: {exc}")
