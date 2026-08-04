"""Workflow-state abstractions used by the DAI runtime substrate."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Tuple

from .events import IncidentType


class WorkflowFamily(str, Enum):
    FINANCE_APPROVAL = "finance_approval"
    HR_ONBOARDING = "hr_onboarding"
    DEVOPS_DEPLOY = "devops_deploy"


class SideEffectKind(str, Enum):
    NONE = "none"
    EXTERNAL_WRITE = "external_write"
    IDENTITY_PROVISION = "identity_provision"
    DEPLOYMENT = "deployment"
    COMMUNICATION = "communication"
    PAYMENT = "payment"


@dataclass(frozen=True)
class WorkflowStageSpec:
    """One stage in a structured operational workflow."""

    stage_id: str
    description: str
    consumes: Tuple[str, ...]
    produces: Tuple[str, ...]
    preconditions: Dict[str, Any] = field(default_factory=dict)
    side_effect_kind: SideEffectKind = SideEffectKind.NONE
    reversible: bool = True
    checkpoint_before: bool = False
    supports_incidents: Tuple[IncidentType, ...] = ()


@dataclass(frozen=True)
class WorkflowCase:
    """A deterministic stateful workflow instance with gold transitions."""

    case_id: str
    family: WorkflowFamily
    initial_state: Dict[str, Any]
    stages: Tuple[WorkflowStageSpec, ...]
    expected_inputs_by_stage: Dict[str, Dict[str, Any]]
    expected_outputs_by_stage: Dict[str, Dict[str, Any]]
    expected_state_after_stage: Dict[str, Dict[str, Any]]


@dataclass(frozen=True)
class IncidentScenario:
    """One incident injection plan paired across controller policies."""

    scenario_id: str
    family: WorkflowFamily
    stage_id: Optional[str]
    incident_type: Optional[IncidentType]


@dataclass
class StageExecution:
    """A proposed stage execution before the controller commits the state update."""

    stage_id: str
    attempt: int
    observed_input_state: Dict[str, Any]
    observed_output_state: Dict[str, Any]
    latency_ms: float
    tool_health: str = "healthy"
    conflicting_fields: Tuple[str, ...] = ()
    checkpoint_mismatch: bool = False
    notes: str = ""

    def copy_output(self) -> Dict[str, Any]:
        return deepcopy(self.observed_output_state)


@dataclass
class CaseCheckpoint:
    """A reversible workflow checkpoint captured before a risky stage."""

    checkpoint_id: str
    stage_id: str
    state: Dict[str, Any]
    field_provenance: Dict[str, str]
