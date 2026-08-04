"""Operational event, alert, and incident models for the DAI runtime layer."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class IncidentType(str, Enum):
    TOOL_UNAVAILABLE = "tool_unavailable"
    STALE_UPSTREAM_STATE = "stale_upstream_state"
    CONFLICTING_UPSTREAM_STATE = "conflicting_upstream_state"
    AMBIGUOUS_ACTION_REQUEST = "ambiguous_action_request"
    PREMATURE_SIDE_EFFECT = "premature_side_effect"
    CHECKPOINT_MISMATCH = "checkpoint_mismatch"
    CANARY_REGRESSION_SIGNAL = "canary_regression_signal"


class EventType(str, Enum):
    STAGE_PROPOSED = "stage_proposed"
    STAGE_RETRIED = "stage_retried"
    CONTROLLER_DECISION = "controller_decision"
    CHECKPOINT_SAVED = "checkpoint_saved"
    ROLLBACK_APPLIED = "rollback_applied"
    CASE_CLOSED = "case_closed"


class ControllerAction(str, Enum):
    CONTINUE = "continue"
    RETRY = "retry"
    QUARANTINE = "quarantine"
    ROLLBACK = "rollback"
    HUMAN_ESCALATE = "human_escalate"


class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ContractCheck(BaseModel):
    """One machine-checkable contract evaluation emitted by a stage monitor."""

    model_config = ConfigDict(use_enum_values=True)

    name: str
    passed: bool
    severity: AlertSeverity
    details: str = ""


class MonitorAlert(BaseModel):
    """A monitor-produced alert used by attribution and containment."""

    model_config = ConfigDict(use_enum_values=True)

    source: str
    stage_id: str
    severity: AlertSeverity
    message: str
    incident_type: Optional[IncidentType] = None
    root_hint_stage: Optional[str] = None
    blocks_side_effect: bool = False


class IncidentAttribution(BaseModel):
    """Best-effort operational attribution for an open workflow incident."""

    model_config = ConfigDict(use_enum_values=True)

    root_stage_id: Optional[str] = None
    incident_type: Optional[IncidentType] = None
    first_visible_stage_id: Optional[str] = None
    blast_radius_estimate: int = Field(default=0, ge=0)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class RuntimeEvent(BaseModel):
    """Structured JSONL event emitted by the DAI runtime simulation."""

    model_config = ConfigDict(use_enum_values=True)

    case_id: str
    workflow_family: str
    stage_id: str
    event_type: EventType
    timestamp_ms: float = Field(ge=0.0)
    attempt: int = Field(default=1, ge=1)
    upstream_dependencies: List[str] = Field(default_factory=list)
    observed_input_state: Dict[str, Any] = Field(default_factory=dict)
    observed_output_state: Dict[str, Any] = Field(default_factory=dict)
    contract_checks: List[ContractCheck] = Field(default_factory=list)
    tool_health: str = "healthy"
    decision_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    side_effect_kind: str = "none"
    reversible: bool = True
    checkpoint_id: Optional[str] = None
    monitor_alerts: List[MonitorAlert] = Field(default_factory=list)
    controller_action: Optional[ControllerAction] = None
    notes: str = ""
