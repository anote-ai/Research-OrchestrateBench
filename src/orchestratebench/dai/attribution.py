"""Failure attribution logic for the DAI runtime substrate."""

from __future__ import annotations

from typing import List, Optional

from .events import AlertSeverity, IncidentAttribution, MonitorAlert


def infer_incident(
    *,
    stage_id: str,
    stage_index: int,
    total_stages: int,
    alerts: List[MonitorAlert],
    previous: Optional[IncidentAttribution] = None,
) -> Optional[IncidentAttribution]:
    """Infer the most likely open incident from the current monitor alerts."""

    if not alerts:
        return previous

    ranked = sorted(
        alerts,
        key=lambda alert: (
            0 if alert.severity == AlertSeverity.CRITICAL else 1,
            0 if alert.root_hint_stage else 1,
        ),
    )
    best = ranked[0]
    root_stage_id = best.root_hint_stage or stage_id
    first_visible = (
        previous.first_visible_stage_id
        if previous and previous.root_stage_id == root_stage_id and previous.first_visible_stage_id
        else stage_id
    )
    remaining = max(total_stages - stage_index - 1, 0)
    confidence = 0.9 if best.severity == AlertSeverity.CRITICAL else 0.7
    if best.root_hint_stage is None:
        confidence -= 0.1
    return IncidentAttribution(
        root_stage_id=root_stage_id,
        incident_type=best.incident_type,
        first_visible_stage_id=first_visible,
        blast_radius_estimate=remaining,
        confidence=max(confidence, 0.0),
    )
