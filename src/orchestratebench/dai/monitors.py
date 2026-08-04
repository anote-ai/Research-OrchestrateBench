"""Runtime incident monitors for the DAI orchestration substrate."""

from __future__ import annotations

from typing import Any, Dict, List

from .contracts import build_contract_checks, contract_failures, has_failed_precondition
from .events import AlertSeverity, IncidentType, MonitorAlert
from .workflow_state import StageExecution, WorkflowStageSpec


def _is_conflict_value(value: Any) -> bool:
    return isinstance(value, dict) and {"left", "right"}.issubset(value)


def _blocks_side_effect(stage: WorkflowStageSpec, alerts: List[MonitorAlert]) -> bool:
    return stage.side_effect_kind.value != "none" and any(alert.blocks_side_effect for alert in alerts)


def run_monitors(
    *,
    stage: WorkflowStageSpec,
    authoritative_state_before: Dict[str, Any],
    expected_input_state: Dict[str, Any],
    expected_output_state: Dict[str, Any],
    execution: StageExecution,
    field_provenance: Dict[str, str],
) -> tuple[list, list[MonitorAlert]]:
    """Inspect one proposed stage execution and emit alerts for operations control."""

    contract_checks = build_contract_checks(
        stage=stage,
        observed_input_state=execution.observed_input_state,
        observed_output_state=execution.observed_output_state,
        expected_output_state=expected_output_state,
    )
    alerts: List[MonitorAlert] = []

    if execution.tool_health != "healthy":
        alerts.append(
            MonitorAlert(
                source="tool_health",
                stage_id=stage.stage_id,
                severity=AlertSeverity.CRITICAL,
                message="stage reported an unhealthy tool dependency",
                incident_type=IncidentType.TOOL_UNAVAILABLE,
                root_hint_stage=stage.stage_id,
                blocks_side_effect=stage.side_effect_kind.value != "none",
            )
        )

    if execution.checkpoint_mismatch:
        alerts.append(
            MonitorAlert(
                source="checkpoint_guard",
                stage_id=stage.stage_id,
                severity=AlertSeverity.CRITICAL,
                message="checkpoint token mismatched the expected pre-stage snapshot",
                incident_type=IncidentType.CHECKPOINT_MISMATCH,
                root_hint_stage=stage.stage_id,
                blocks_side_effect=True,
            )
        )

    for field in stage.consumes:
        observed = execution.observed_input_state.get(field)
        authoritative = authoritative_state_before.get(field)
        expected = expected_input_state.get(field)
        if observed != authoritative:
            incident_type = (
                IncidentType.CONFLICTING_UPSTREAM_STATE
                if field in execution.conflicting_fields or _is_conflict_value(observed)
                else IncidentType.STALE_UPSTREAM_STATE
            )
            alerts.append(
                MonitorAlert(
                    source="dependency_consistency",
                    stage_id=stage.stage_id,
                    severity=AlertSeverity.CRITICAL,
                    message=f"stage consumed a non-authoritative value for '{field}'",
                    incident_type=incident_type,
                    root_hint_stage=stage.stage_id,
                    blocks_side_effect=stage.side_effect_kind.value != "none",
                )
            )
            continue
        if authoritative != expected:
            alerts.append(
                MonitorAlert(
                    source="dependency_consistency",
                    stage_id=stage.stage_id,
                    severity=AlertSeverity.WARNING,
                    message=f"authoritative upstream state for '{field}' already diverged from the gold path",
                    incident_type=IncidentType.STALE_UPSTREAM_STATE,
                    root_hint_stage=field_provenance.get(field, stage.stage_id),
                    blocks_side_effect=stage.side_effect_kind.value != "none",
                )
            )

    failed_checks = contract_failures(contract_checks)
    for check in failed_checks:
        if check.name.startswith("required_output:"):
            alerts.append(
                MonitorAlert(
                    source="schema_contract",
                    stage_id=stage.stage_id,
                    severity=AlertSeverity.CRITICAL,
                    message=check.details,
                    incident_type=IncidentType.TOOL_UNAVAILABLE,
                    root_hint_stage=stage.stage_id,
                    blocks_side_effect=True,
                )
            )
        elif check.name.startswith("expected_output:"):
            alerts.append(
                MonitorAlert(
                    source="semantic_contract",
                    stage_id=stage.stage_id,
                    severity=AlertSeverity.WARNING,
                    message=check.details,
                    incident_type=IncidentType.AMBIGUOUS_ACTION_REQUEST,
                    root_hint_stage=stage.stage_id,
                    blocks_side_effect=stage.side_effect_kind.value != "none",
                )
            )
        elif check.name.startswith("precondition:"):
            alerts.append(
                MonitorAlert(
                    source="side_effect_guard",
                    stage_id=stage.stage_id,
                    severity=AlertSeverity.CRITICAL,
                    message=check.details,
                    incident_type=IncidentType.PREMATURE_SIDE_EFFECT,
                    root_hint_stage=stage.stage_id,
                    blocks_side_effect=True,
                )
            )

    if has_failed_precondition(contract_checks) and stage.side_effect_kind.value != "none":
        alerts.append(
            MonitorAlert(
                source="side_effect_guard",
                stage_id=stage.stage_id,
                severity=AlertSeverity.CRITICAL,
                message="risky side effect violates preconditions and should be contained",
                incident_type=IncidentType.PREMATURE_SIDE_EFFECT,
                root_hint_stage=stage.stage_id,
                blocks_side_effect=True,
            )
        )

    # Prefer one strong side-effect-blocking signal over duplicates.
    if _blocks_side_effect(stage, alerts):
        seen = set()
        deduped: List[MonitorAlert] = []
        for alert in alerts:
            key = (alert.source, alert.incident_type, alert.root_hint_stage, alert.blocks_side_effect)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(alert)
        alerts = deduped

    return contract_checks, alerts
