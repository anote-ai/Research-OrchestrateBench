"""Helpers for running DAI script wrappers from a fresh clone."""

from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"


def add_src_to_path() -> None:
    """Ensure the local package is importable without an editable install."""

    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
