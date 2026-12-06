import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from app.core.config import settings

try:
    import resource
except ImportError:
    resource = None  # Windows does not ship POSIX resource module


class SandboxExecutionError(Exception):
    pass


def _limit_resources() -> None:
    """Enforces strict CPU time, memory, and process limits on untrusted evaluator processes."""
    if resource is None:
        return
    mem_bytes = settings.SANDBOX_MAX_MEMORY_MB * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    resource.setrlimit(
        resource.RLIMIT_CPU,
        (settings.SANDBOX_TIMEOUT_SECONDS, settings.SANDBOX_TIMEOUT_SECONDS),
    )
    resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))


def execute_python_evaluator(code: str, payload: dict[str, Any]) -> dict[str, Any]:
    """
    Executes untrusted user Python evaluation code in a restricted subprocess
    with blocked network/filesystem primitives and strict resource limits.
    """
    harness = f"""
import json, sys, builtins, re, math, json as _json, statistics

# Strip dangerous builtins after pre-importing safe stdlib modules
for blocked in ['open', 'exec', 'eval', 'compile', '__import__']:
    if blocked in builtins.__dict__:
        del builtins.__dict__[blocked]

{code}

if __name__ == '__main__':
    data = _json.loads(sys.stdin.read())
    res = evaluate(
        input_data=data.get('input'),
        output=data.get('output'),
        expected=data.get('expected'),
        context=data.get('context'),
        metadata=data.get('metadata')
    )
    sys.stdout.write(_json.dumps(res))
"""
    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as tmp:
            tmp.write(harness)
            tmp_path = tmp.name

        run_kwargs: dict[str, Any] = {
            "input": json.dumps(payload),
            "capture_output": True,
            "text": True,
            "timeout": settings.SANDBOX_TIMEOUT_SECONDS,
            "env": {"PATH": ""},
            "cwd": Path(tempfile.gettempdir()),
        }
        if os.name == "posix" and resource is not None:
            run_kwargs["preexec_fn"] = _limit_resources

        proc = subprocess.run([sys.executable, "-I", "-S", tmp_path], **run_kwargs)
    except subprocess.TimeoutExpired as exc:
        raise SandboxExecutionError("Custom evaluator exceeded execution timeout") from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    if proc.returncode != 0:
        raise SandboxExecutionError(f"Sandbox runtime error: {proc.stderr[:500]}")

    try:
        result = json.loads(proc.stdout)
        return {
            "score": float(result.get("score", 0.0)),
            "passed": bool(result.get("passed", False)),
            "reasoning": str(result.get("reasoning", "")),
        }
    except Exception as exc:
        raise SandboxExecutionError(
            f"Invalid JSON return from custom evaluator: {proc.stdout[:200]}"
        ) from exc
