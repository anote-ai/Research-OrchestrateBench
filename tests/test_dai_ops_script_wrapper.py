from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run_script(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_run_ops_sim_wrapper_runs_without_editable_install() -> None:
    result = _run_script("scripts/dai/run_ops_sim.py", "--help")
    assert result.returncode == 0
    assert "offline runtime monitoring simulation" in result.stdout
