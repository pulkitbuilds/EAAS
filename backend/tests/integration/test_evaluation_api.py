from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_health_endpoint(seeded_client):
    client = seeded_client["client"]
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_auth_required(seeded_client):
    client = seeded_client["client"]
    resp = await client.get("/api/v1/projects")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_full_dataset_evaluator_gate_and_run_flow(seeded_client):
    client = seeded_client["client"]
    headers = {"X-API-Key": seeded_client["api_key"]}
    project_id = seeded_client["project_id"]

    # 1. Create Dataset
    ds_resp = await client.post(
        "/api/v1/datasets",
        headers=headers,
        json={
            "project_id": project_id,
            "name": "Fintech QA Golden",
            "test_cases": [
                {
                    "split": "test",
                    "input_payload": {"query": "What is the penalty?"},
                    "ground_truth": "90 days simple interest",
                    "context_documents": ["Early withdrawal penalty is 90 days simple interest."],
                }
            ],
        },
    )
    assert ds_resp.status_code == 201
    dataset_version_id = ds_resp.json()["id"]

    # 2. Create Custom Evaluator
    ev_resp = await client.post(
        "/api/v1/evaluators",
        headers=headers,
        json={
            "project_id": project_id,
            "name": "Exact Match",
            "slug": "exact_match",
            "category": "deterministic",
            "implementation_type": "builtin",
            "threshold": 1.0,
        },
    )
    assert ev_resp.status_code == 201
    evaluator_id = ev_resp.json()["id"]

    # 3. Create Quality Gate
    gate_resp = await client.post(
        "/api/v1/quality-gates",
        headers=headers,
        json={
            "project_id": project_id,
            "name": "Release Gate",
            "rules": [{"metric": "exact_match", "op": ">=", "threshold": 0.9}],
        },
    )
    assert gate_resp.status_code == 201

    # 4. Trigger Evaluation Run (mock Celery dispatch)
    with patch(
        "app.api.v1.evaluations.dispatch_evaluation_run.delay",
        return_value=SimpleNamespace(id="celery-task-123"),
    ):
        run_resp = await client.post(
            "/api/v1/evaluations",
            headers=headers,
            json={
                "project_id": project_id,
                "dataset_version_id": dataset_version_id,
                "model_config_id": str(uuid4()),
                "evaluator_ids": [evaluator_id],
            },
        )
    assert run_resp.status_code == 202
    run_data = run_resp.json()
    assert run_data["status"] == "pending"

    # 5. Fetch Analytics
    analytics_resp = await client.get(f"/api/v1/analytics?project_id={project_id}", headers=headers)
    assert analytics_resp.status_code == 200
    assert analytics_resp.json()["project_id"] == project_id
