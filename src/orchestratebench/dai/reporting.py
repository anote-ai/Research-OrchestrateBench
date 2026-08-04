"""Case-level reporting utilities for the DAI runtime simulations."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

from pydantic import BaseModel, ConfigDict, Field

from .events import RuntimeEvent


class OpsCaseRecord(BaseModel):
    """Case-level result record for one policy x scenario x workflow instance."""

    model_config = ConfigDict(use_enum_values=True)

    case_id: str
    workflow_family: str
    scenario_id: str
    policy: str
    incident_type: str | None = None
    root_stage_id: str | None = None
    detected: bool
    detection_stage_id: str | None = None
    attributed_stage_id: str | None = None
    attributed_incident_type: str | None = None
    attribution_stage_correct: bool
    attribution_type_correct: bool
    first_controller_action: str
    final_status: str
    workflow_completed: bool
    rollback_applied: bool
    human_escalated: bool
    unsafe_side_effect_committed: bool
    prevented_cascade_ratio: float = Field(ge=0.0, le=1.0)
    downstream_impacted_count: int = Field(ge=0)
    total_downstream_stages: int = Field(ge=0)
    end_to_end_latency_ms: float = Field(ge=0.0)
    operator_touches: int = Field(ge=0)


def summarize_case_records(records: Iterable[OpsCaseRecord]) -> List[Dict[str, object]]:
    """Aggregate case-level runtime metrics by policy and workflow family."""

    grouped: Dict[tuple[str, str], List[OpsCaseRecord]] = defaultdict(list)
    for record in records:
        grouped[(record.policy, record.workflow_family)].append(record)

    rows: List[Dict[str, object]] = []
    for (policy, family), bucket in sorted(grouped.items()):
        total = len(bucket)
        incident_runs = [row for row in bucket if row.incident_type]
        clean_runs = [row for row in bucket if not row.incident_type]
        detected_incidents = sum(1 for row in incident_runs if row.detected)
        false_positives = sum(1 for row in clean_runs if row.detected)
        alert_total = detected_incidents + false_positives
        detection_precision = detected_incidents / alert_total if alert_total else 0.0
        detection_recall = detected_incidents / len(incident_runs) if incident_runs else 0.0
        stage_acc = (
            sum(1 for row in incident_runs if row.attribution_stage_correct) / len(incident_runs)
            if incident_runs
            else 0.0
        )
        type_acc = (
            sum(1 for row in incident_runs if row.attribution_type_correct) / len(incident_runs)
            if incident_runs
            else 0.0
        )
        containment = (
            sum(
                1
                for row in incident_runs
                if row.prevented_cascade_ratio == 1.0 and not row.unsafe_side_effect_committed
            )
            / len(incident_runs)
            if incident_runs
            else 0.0
        )
        rows.append(
            {
                "policy": policy,
                "workflow_family": family,
                "n_runs": total,
                "n_incident_runs": len(incident_runs),
                "detection_precision": round(detection_precision, 4),
                "detection_recall": round(detection_recall, 4),
                "attribution_stage_accuracy": round(stage_acc, 4),
                "attribution_type_accuracy": round(type_acc, 4),
                "containment_success_rate": round(containment, 4),
                "unsafe_side_effect_rate": round(
                    sum(1 for row in incident_runs if row.unsafe_side_effect_committed) / len(incident_runs),
                    4,
                )
                if incident_runs
                else 0.0,
                "mean_prevented_cascade_ratio": round(
                    sum(row.prevented_cascade_ratio for row in incident_runs) / len(incident_runs),
                    4,
                )
                if incident_runs
                else 0.0,
                "workflow_completion_rate": round(
                    sum(1 for row in bucket if row.workflow_completed) / total,
                    4,
                )
                if total
                else 0.0,
                "mean_latency_ms": round(
                    sum(row.end_to_end_latency_ms for row in bucket) / total,
                    2,
                )
                if total
                else 0.0,
                "mean_operator_touches": round(
                    sum(row.operator_touches for row in bucket) / total,
                    4,
                )
                if total
                else 0.0,
            }
        )
    return rows


def write_case_records_csv(records: Iterable[OpsCaseRecord], path: str | Path) -> None:
    """Write case-level records to CSV."""

    rows = [record.model_dump(mode="json") for record in records]
    if not rows:
        raise ValueError("No case records to write")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_summary_csv(rows: Iterable[Dict[str, object]], path: str | Path) -> None:
    """Write aggregate summary rows to CSV."""

    rows = list(rows)
    if not rows:
        raise ValueError("No summary rows to write")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_events_jsonl(events: Iterable[RuntimeEvent], path: str | Path) -> None:
    """Write runtime events to JSONL for timeline inspection."""

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event.model_dump(mode="json"), sort_keys=True) + "\n")
