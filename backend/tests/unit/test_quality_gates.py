from app.orchestrator.tasks import evaluate_quality_gates


def test_quality_gates_pass():
    gates = [
        {
            "name": "Production Gate",
            "rules": [
                {"metric": "faithfulness", "op": ">=", "threshold": 0.9},
                {"metric": "pass_rate", "op": ">=", "threshold": 0.85},
            ],
        }
    ]
    passed, violations = evaluate_quality_gates(gates, {"faithfulness": 0.94, "pass_rate": 0.90})
    assert passed is True
    assert violations == []


def test_quality_gates_fail_on_violation():
    gates = [
        {
            "name": "Production Gate",
            "rules": [{"metric": "faithfulness", "op": ">=", "threshold": 0.9}],
        }
    ]
    passed, violations = evaluate_quality_gates(gates, {"faithfulness": 0.72})
    assert passed is False
    assert len(violations) == 1
    assert violations[0]["metric"] == "faithfulness"
