"""Checkpoint helpers for DAI rollback and containment."""

from __future__ import annotations

from copy import deepcopy
from typing import Dict, List, Optional, Tuple

from .workflow_state import CaseCheckpoint


def latest_checkpoint(checkpoints: List[CaseCheckpoint]) -> Optional[CaseCheckpoint]:
    """Return the most recent saved checkpoint, if any."""

    return checkpoints[-1] if checkpoints else None


def restore_checkpoint(checkpoint: CaseCheckpoint) -> Tuple[Dict[str, object], Dict[str, str]]:
    """Return deep copies of the checkpointed state and field provenance."""

    return deepcopy(checkpoint.state), deepcopy(checkpoint.field_provenance)
