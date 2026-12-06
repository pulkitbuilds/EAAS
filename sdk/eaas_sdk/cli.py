import sys

import typer
from rich.console import Console
from rich.table import Table

from eaas_sdk.client import EvalForgeClient, QualityGateFailedError

app = typer.Typer(help="EvalForge EaaS CLI for CI/CD Regression Gates")
console = Console()


@app.command("run-gate")
def run_gate(
    project_id: str = typer.Option(..., envvar="EAAS_PROJECT_ID"),
    dataset_version_id: str = typer.Option(..., envvar="EAAS_DATASET_VERSION_ID"),
    model_config_id: str = typer.Option(..., envvar="EAAS_MODEL_CONFIG_ID"),
    evaluators: str = typer.Option(..., help="Comma-separated evaluator UUIDs"),
    base_url: str = typer.Option("http://localhost:8000", envvar="EAAS_BASE_URL"),
    api_key: str = typer.Option(..., envvar="EAAS_API_KEY"),
):
    """Triggers an evaluation run, prints metric table, and exits 1 if Quality Gate fails."""
    client = EvalForgeClient(base_url=base_url, api_key=api_key)
    eval_ids = [e.strip() for e in evaluators.split(",") if e.strip()]

    console.print(f"[bold cyan]Starting EvalForge Run[/bold cyan] for project={project_id}...")
    run = client.trigger_evaluation(
        project_id=project_id,
        dataset_version_id=dataset_version_id,
        model_config_id=model_config_id,
        evaluator_ids=eval_ids,
    )
    run_id = run["id"]
    console.print(f"Dispatched Run ID: [bold]{run_id}[/bold]")

    try:
        final = client.wait_for_run(run_id=run_id, enforce_gate=True)
    except QualityGateFailedError as exc:
        console.print("[bold red]QUALITY GATE FAILED[/bold red]")
        for v in exc.violations:
            console.print(
                f"  - {v['gate']} | {v['metric']}: actual={v['actual']} (expected {v['expected']})"
            )
        sys.exit(1)

    table = Table(title=f"Evaluation Summary ({run_id})")
    table.add_column("Metric", style="cyan")
    table.add_column("Score", style="green")
    for k, v in final.get("aggregate_metrics", {}).items():
        table.add_row(k, str(v))
    console.print(table)
    console.print("[bold green]QUALITY GATE PASSED[/bold green]")


if __name__ == "__main__":
    app()
