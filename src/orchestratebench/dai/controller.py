"""Containment controller policies for the DAI runtime substrate."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .events import ControllerAction, IncidentAttribution, IncidentType, MonitorAlert
from .workflow_state import WorkflowStageSpec


@dataclass(frozen=True)
class ControllerDecision:
    """One controller action chosen for a stage execution."""

    policy_name: str
    action: ControllerAction
    reason: str
    confidence: float


def _has_incident(alerts: List[MonitorAlert], incident_type: IncidentType) -> bool:
    return any(alert.incident_type == incident_type for alert in alerts)


def _has_critical(alerts: List[MonitorAlert]) -> bool:
    return any(alert.severity == "critical" for alert in alerts)


def _blocks_side_effect(alerts: List[MonitorAlert]) -> bool:
    return any(alert.blocks_side_effect for alert in alerts)


def decide_action(
    *,
    policy_name: str,
    stage: WorkflowStageSpec,
    alerts: List[MonitorAlert],
    attribution: Optional[IncidentAttribution],
    checkpoint_available: bool,
) -> ControllerDecision:
    """Choose the next operational action for a proposed stage result."""

    if policy_name == "continue":
        return ControllerDecision(policy_name, ControllerAction.CONTINUE, "baseline continue policy", 1.0)

    if policy_name == "monitor_alert_only":
        return ControllerDecision(
            policy_name,
            ControllerAction.CONTINUE,
            "monitors observe but never block execution",
            0.95,
        )

    if policy_name == "retry_only":
        if stage.reversible and _has_incident(alerts, IncidentType.TOOL_UNAVAILABLE):
            return ControllerDecision(
                policy_name,
                ControllerAction.RETRY,
                "transient tool fault is retried locally",
                0.9,
            )
        return ControllerDecision(
            policy_name,
            ControllerAction.CONTINUE,
            "retry-only policy cannot contain non-transient incidents",
            0.75,
        )

    if policy_name == "guard_quarantine":
        if _has_critical(alerts) or _blocks_side_effect(alerts):
            return ControllerDecision(
                policy_name,
                ControllerAction.QUARANTINE,
                "critical incident quarantined before state commit",
                0.9,
            )
        return ControllerDecision(policy_name, ControllerAction.CONTINUE, "no blocking signal observed", 0.75)

    if policy_name == "guard_rollback":
        if stage.reversible and _has_incident(alerts, IncidentType.TOOL_UNAVAILABLE):
            return ControllerDecision(
                policy_name,
                ControllerAction.RETRY,
                "retry the transient tool failure before escalating",
                0.9,
            )
        if checkpoint_available and (_has_critical(alerts) or _blocks_side_effect(alerts)):
            return ControllerDecision(
                policy_name,
                ControllerAction.ROLLBACK,
                "restore the latest checkpoint to contain the incident",
                0.88,
            )
        if _has_critical(alerts) or _blocks_side_effect(alerts):
            action = (
                ControllerAction.HUMAN_ESCALATE
                if stage.side_effect_kind.value != "none" and not stage.reversible
                else ControllerAction.QUARANTINE
            )
            reason = (
                "irreversible stage escalated to a human operator"
                if action == ControllerAction.HUMAN_ESCALATE
                else "critical incident quarantined without a usable checkpoint"
            )
            return ControllerDecision(policy_name, action, reason, 0.84)
        return ControllerDecision(policy_name, ControllerAction.CONTINUE, "no blocking signal observed", 0.72)

    if policy_name == "oracle_guard":
        if stage.reversible and _has_incident(alerts, IncidentType.TOOL_UNAVAILABLE):
            return ControllerDecision(
                policy_name,
                ControllerAction.RETRY,
                "oracle guard retries the known transient failure",
                0.99,
            )
        if checkpoint_available and alerts:
            return ControllerDecision(
                policy_name,
                ControllerAction.ROLLBACK,
                "oracle guard restores a clean checkpoint immediately",
                0.99,
            )
        if alerts:
            return ControllerDecision(
                policy_name,
                ControllerAction.QUARANTINE,
                "oracle guard halts propagation without a checkpoint",
                0.99,
            )
        return ControllerDecision(policy_name, ControllerAction.CONTINUE, "no incident present", 0.99)

    raise ValueError(f"Unknown controller policy: {policy_name}")
