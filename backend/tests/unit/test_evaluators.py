import pytest

from app.engine.base import EvaluationContext
from app.engine.evaluators.agent import ToolSelectionAccuracyEvaluator
from app.engine.evaluators.deterministic import (
    ExactMatchEvaluator,
    JSONSchemaEvaluator,
    RegexValidationEvaluator,
    StringSimilarityEvaluator,
)
from app.engine.sandbox import SandboxExecutionError, execute_python_evaluator


@pytest.mark.asyncio
async def test_exact_match_evaluator():
    ev = ExactMatchEvaluator(threshold=1.0, config={"case_insensitive": True})
    res = await ev.evaluate(
        EvaluationContext(input_data="Capital of France?", actual_output="paris", expected_output="Paris")
    )
    assert res.passed is True
    assert res.score == 1.0


@pytest.mark.asyncio
async def test_string_similarity_and_regex():
    sim = StringSimilarityEvaluator(threshold=0.8)
    sim_res = await sim.evaluate(
        EvaluationContext(input_data="q", actual_output="hello world", expected_output="hello world!")
    )
    assert sim_res.passed is True

    regex = RegexValidationEvaluator(threshold=1.0, config={"pattern": r"^\d{3}-\d{4}$"})
    assert (await regex.evaluate(EvaluationContext(input_data="q", actual_output="555-1234"))).passed is True
    assert (await regex.evaluate(EvaluationContext(input_data="q", actual_output="abc"))).passed is False


@pytest.mark.asyncio
async def test_json_schema_evaluator():
    schema = {
        "type": "object",
        "required": ["answer", "confidence"],
        "properties": {"confidence": {"type": "number"}},
    }
    ev = JSONSchemaEvaluator(threshold=1.0, config={"schema": schema})
    valid = await ev.evaluate(
        EvaluationContext(input_data="q", actual_output='{"answer":"yes","confidence":0.95}')
    )
    invalid = await ev.evaluate(EvaluationContext(input_data="q", actual_output='{"answer":"yes"}'))
    assert valid.passed is True
    assert invalid.passed is False


@pytest.mark.asyncio
async def test_tool_selection_f1():
    ev = ToolSelectionAccuracyEvaluator(threshold=0.8)
    res = await ev.evaluate(
        EvaluationContext(
            input_data="Book flight",
            actual_output="Done",
            tool_calls=[{"name": "search_flights"}, {"name": "book_flight"}],
            expected_tools=["search_flights", "book_flight"],
        )
    )
    assert res.score == 1.0
    assert res.passed is True


def test_sandbox_executes_safe_code():
    safe_code = """
def evaluate(input_data=None, output=None, expected=None, context=None, metadata=None):
    ok = str(output).strip() == str(expected).strip()
    return {"score": 1.0 if ok else 0.0, "passed": ok, "reasoning": "checked"}
"""
    res = execute_python_evaluator(safe_code, {"input": "hi", "output": "ok", "expected": "ok"})
    assert res["passed"] is True
    assert res["score"] == 1.0


def test_sandbox_blocks_malicious_imports():
    malicious_code = """
import os
def evaluate(**kwargs):
    return {"score": 1.0, "passed": True}
"""
    with pytest.raises(SandboxExecutionError):
        execute_python_evaluator(malicious_code, {"input": "hi", "output": "hi"})
