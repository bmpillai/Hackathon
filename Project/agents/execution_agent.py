from __future__ import annotations

import asyncio
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Optional


@dataclass
class ExecutionReport:
    """Structured report for running a generated Playwright script."""

    success: bool
    script_path: str
    stdout: str
    stderr: str
    screenshots: list[str]
    video: Optional[str]
    execution_time_seconds: float
    return_code: Optional[int]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ExecutionAgent:
    """Execute a generated Playwright script and collect execution artifacts."""

    def __init__(self, workspace_dir: str | None = None) -> None:
        self.workspace_dir = Path(workspace_dir or ".").resolve()
        self.screenshots_dir = self.workspace_dir / "screenshots"
        self.videos_dir = self.workspace_dir / "videos"
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)

    def execute(self, script_path: str | Path) -> ExecutionReport:
        """Run the script and return a structured report."""
        script = Path(script_path).resolve()
        if not script.exists():
            raise FileNotFoundError(f"Script not found: {script}")

        started_at = time.perf_counter()
        stdout_buffer = io.StringIO()
        stderr_buffer = io.StringIO()
        return_code: Optional[int] = None

        with contextlib.redirect_stdout(stdout_buffer), contextlib.redirect_stderr(stderr_buffer):
            try:
                completed = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=str(self.workspace_dir),
                    capture_output=True,
                    text=True,
                    timeout=600,
                )
                return_code = completed.returncode
                stdout_buffer.write(completed.stdout)
                stderr_buffer.write(completed.stderr)
            except subprocess.TimeoutExpired as exc:
                return_code = None
                stderr_buffer.write(f"Execution timed out: {exc}\n")

        execution_time = round(time.perf_counter() - started_at, 3)
        screenshots = self._collect_artifacts(self.screenshots_dir)
        video = self._collect_single_artifact(self.videos_dir)

        return ExecutionReport(
            success=return_code == 0,
            script_path=str(script),
            stdout=stdout_buffer.getvalue(),
            stderr=stderr_buffer.getvalue(),
            screenshots=screenshots,
            video=video,
            execution_time_seconds=execution_time,
            return_code=return_code,
        )

    def _collect_artifacts(self, directory: Path) -> list[str]:
        if not directory.exists():
            return []
        return sorted(str(path.resolve()) for path in directory.glob("**/*") if path.is_file())

    def _collect_single_artifact(self, directory: Path) -> Optional[str]:
        if not directory.exists():
            return None
        files = sorted(path.resolve() for path in directory.glob("**/*") if path.is_file())
        return str(files[0]) if files else None
