import time
from typing import Any

import httpx


class QualityGateFailedError(Exception):
    def __init__(self, violations: list[dict[str, Any]]):
        self.violations = violations
        super().__init__(f"Quality Gate Failed: {violations}")


class EvalForgeClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            base_url=f"{self.base_url}/api/v1",
            headers={"X-API-Key": api_key, "Content-Type": "application/json"},
            timeout=timeout,
        )

    def create_dataset(
        self, project_id: str, name: str, test_cases: list[dict[str, Any]]
    ) -> dict[str, Any]:
        resp = self._client.post(
            "/datasets",
            json={"project_id": project_id, "name": name, "test_cases": test_cases},
        )
        resp.raise_for_status()
        return resp.json()

    def trigger_evaluation(
        self,
        project_id: str,
        dataset_version_id: str,
        model_config_id: str,
        evaluator_ids: list[str],
        experiment_id: str | None = None,
        prompt_version_id: str | None = None,
    ) -> dict[str, Any]:
        resp = self._client.post(
            "/evaluations",
            json={
                "project_id": project_id,
                "experiment_id": experiment_id,
                "dataset_version_id": dataset_version_id,
                "model_config_id": model_config_id,
                "prompt_version_id": prompt_version_id,
                "evaluator_ids": evaluator_ids,
            },
        )
        resp.raise_for_status()
        return resp.json()

    def wait_for_run(
        self,
        run_id: str,
        poll_interval: float = 2.0,
        timeout: float = 600.0,
        enforce_gate: bool = True,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            resp = self._client.get(f"/evaluations/{run_id}")
            resp.raise_for_status()
            data = resp.json()
            if data["status"] in {"completed", "failed", "cancelled"}:
                if enforce_gate and data.get("quality_gate_status") == "failed":
                    raise QualityGateFailedError(
                        data.get("quality_gate_report", {}).get("violations", [])
                    )
                return data
            time.sleep(poll_interval)
        raise TimeoutError(f"Evaluation run {run_id} did not finish within {timeout}s")
