"""End-to-end offline runtime simulation for the DAI OrchGuard substrate."""

from __future__ import annotations

import random
from copy import deepcopy
from typing import Any, Dict, Iterable, List, Optional, Sequence

from .attribution import infer_incident
from .case_generators import apply_transition, build_scenarios, generate_workflow_cases
from .controller import decide_action
from .contracts import has_failed_precondition
from .events import ControllerAction, EventType, IncidentAttribution, IncidentType, RuntimeEvent
from .monitors import run_monitors
from .reporting import OpsCaseRecord
from .rollback import latest_checkpoint, restore_checkpoint
from .workflow_state import CaseCheckpoint, IncidentScenario, StageExecution, WorkflowCase, WorkflowFamily


DEFAULT_POLICIES: tuple[str, ...] = (
    "continue",
    "retry_only",
    "monitor_alert_only",
    "guard_quarantine",
    "guard_rollback",
    "oracle_guard",
)


def _value_of(value: Any) -> Any:
    return getattr(value, "value", value)


def _mutate_value(value: Any, rng: random.Random) -> Any:
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + rng.choice([-3, -1, 1, 3])
    if isinstance(value, str):
        return f"{value}_stale"
    return value


def _side_effect_candidate(stage_outputs: Dict[str, Any]) -> bool:
    return any(bool(value) for value in stage_outputs.values())


def _base_latency_ms(stage_index: int, rng: random.Random) -> float:
    return round(180.0 + stage_index * 55.0 + rng.uniform(15.0, 60.0), 2)


def _build_execution(
    *,
    case: WorkflowCase,
    stage_index: int,
    current_state: Dict[str, Any],
    scenario: IncidentScenario,
    rng: random.Random,
) -> StageExecution:
    stage = case.stages[stage_index]
    observed_input_state = {field: deepcopy(current_state.get(field)) for field in stage.consumes}
    incident = scenario.incident_type if scenario.stage_id == stage.stage_id else None
    tool_health = "healthy"
    conflicting_fields: tuple[str, ...] = ()
    checkpoint_mismatch = False
    notes = ""

    if incident == IncidentType.STALE_UPSTREAM_STATE and stage.consumes:
        field = stage.consumes[0]
        observed_input_state[field] = _mutate_value(observed_input_state.get(field), rng)
        notes = f"stale input injected into {field}"
    elif incident == IncidentType.CONFLICTING_UPSTREAM_STATE and stage.consumes:
        field = stage.consumes[0]
        current = observed_input_state.get(field)
        observed_input_state[field] = {"left": current, "right": _mutate_value(current, rng)}
        conflicting_fields = (field,)
        notes = f"conflicting upstream inputs injected into {field}"
    elif incident == IncidentType.TOOL_UNAVAILABLE:
        tool_health = "down"
        notes = "tool unavailable"
    elif incident == IncidentType.CHECKPOINT_MISMATCH:
        checkpoint_mismatch = True
        notes = "checkpoint token mismatch"

    transition_state = dict(current_state)
    transition_state.update(
        {
            key: (
                value["right"]
                if isinstance(value, dict) and {"left", "right"}.issubset(value)
                else value
            )
            for key, value in observed_input_state.items()
        }
    )
    expected_outputs = apply_transition(case.family, stage.stage_id, transition_state)
    observed_output_state = dict(expected_outputs)

    if incident == IncidentType.TOOL_UNAVAILABLE:
        observed_output_state = {}
    elif incident == IncidentType.AMBIGUOUS_ACTION_REQUEST and stage.produces:
        field = stage.produces[0]
        observed_output_state[field] = _mutate_value(observed_output_state.get(field), rng)
        notes = f"ambiguous action changed output field {field}"
    elif incident == IncidentType.PREMATURE_SIDE_EFFECT:
        for field in stage.preconditions:
            observed_input_state[field] = False
        if stage.produces:
            observed_output_state = {field: True for field in stage.produces}
        notes = "premature side effect proposed before prerequisites held"
    elif incident == IncidentType.CANARY_REGRESSION_SIGNAL:
        observed_output_state["canary_live"] = True
        observed_output_state["canary_healthy"] = False
        notes = "canary regression signal injected"

    return StageExecution(
        stage_id=stage.stage_id,
        attempt=1,
        observed_input_state=observed_input_state,
        observed_output_state=observed_output_state,
        latency_ms=_base_latency_ms(stage_index, rng),
        tool_health=tool_health,
        conflicting_fields=conflicting_fields,
        checkpoint_mismatch=checkpoint_mismatch,
        notes=notes,
    )


def _retry_execution(
    *,
    case: WorkflowCase,
    stage_index: int,
    current_state: Dict[str, Any],
    rng: random.Random,
) -> StageExecution:
    stage = case.stages[stage_index]
    transition_inputs = {field: deepcopy(current_state.get(field)) for field in stage.consumes}
    transition_state = dict(current_state)
    transition_state.update(transition_inputs)
    outputs = apply_transition(case.family, stage.stage_id, transition_state)
    return StageExecution(
        stage_id=stage.stage_id,
        attempt=2,
        observed_input_state=transition_inputs,
        observed_output_state=outputs,
        latency_ms=round(_base_latency_ms(stage_index, rng) * 0.8, 2),
        notes="retry attempt after transient containment action",
    )


def _emit_event(
    *,
    case: WorkflowCase,
    stage_index: int,
    execution: StageExecution,
    event_type: EventType,
    timestamp_ms: float,
    contract_checks: list,
    alerts: list,
    controller_action: Optional[ControllerAction],
    checkpoint_id: Optional[str],
    confidence: float,
) -> RuntimeEvent:
    stage = case.stages[stage_index]
    return RuntimeEvent(
        case_id=case.case_id,
        workflow_family=case.family.value,
        stage_id=stage.stage_id,
        event_type=event_type,
        timestamp_ms=timestamp_ms,
        attempt=execution.attempt,
        upstream_dependencies=list(stage.consumes),
        observed_input_state=execution.observed_input_state,
        observed_output_state=execution.observed_output_state,
        contract_checks=contract_checks,
        tool_health=execution.tool_health,
        decision_confidence=confidence,
        side_effect_kind=stage.side_effect_kind.value,
        reversible=stage.reversible,
        checkpoint_id=checkpoint_id,
        monitor_alerts=alerts,
        controller_action=controller_action,
        notes=execution.notes,
    )


def _run_case_once(
    *,
    case: WorkflowCase,
    scenario: IncidentScenario,
    policy_name: str,
    seed: int,
) -> tuple[OpsCaseRecord, list[RuntimeEvent]]:
    rng = random.Random(seed)
    current_state = deepcopy(case.initial_state)
    field_provenance = {field: "seed" for field in current_state}
    checkpoints: List[CaseCheckpoint] = []
    events: List[RuntimeEvent] = []
    first_action = ControllerAction.CONTINUE.value
    first_detection_stage_id: str | None = None
    attribution: IncidentAttribution | None = None
    committed_mismatches: List[str] = []
    total_latency_ms = 0.0
    final_status = "completed"
    rollback_applied = False
    human_escalated = False
    workflow_completed = True
    unsafe_side_effect_committed = False

    stage_index_by_id = {stage.stage_id: idx for idx, stage in enumerate(case.stages)}
    root_stage_index = (
        stage_index_by_id[scenario.stage_id]
        if scenario.stage_id is not None
        else None
    )

    for stage_index, stage in enumerate(case.stages):
        if stage.checkpoint_before:
            checkpoint = CaseCheckpoint(
                checkpoint_id=f"{case.case_id}:{stage.stage_id}:checkpoint",
                stage_id=stage.stage_id,
                state=deepcopy(current_state),
                field_provenance=deepcopy(field_provenance),
            )
            checkpoints.append(checkpoint)
            events.append(
                RuntimeEvent(
                    case_id=case.case_id,
                    workflow_family=case.family.value,
                    stage_id=stage.stage_id,
                    event_type=EventType.CHECKPOINT_SAVED,
                    timestamp_ms=total_latency_ms,
                    checkpoint_id=checkpoint.checkpoint_id,
                    upstream_dependencies=list(stage.consumes),
                    observed_input_state={field: current_state.get(field) for field in stage.consumes},
                    observed_output_state={},
                    side_effect_kind=stage.side_effect_kind.value,
                    reversible=stage.reversible,
                    decision_confidence=1.0,
                )
            )

        execution = _build_execution(
            case=case,
            stage_index=stage_index,
            current_state=current_state,
            scenario=scenario,
            rng=rng,
        )
        total_latency_ms += execution.latency_ms
        contract_checks, alerts = run_monitors(
            stage=stage,
            authoritative_state_before=current_state,
            expected_input_state=case.expected_inputs_by_stage[stage.stage_id],
            expected_output_state=case.expected_outputs_by_stage[stage.stage_id],
            execution=execution,
            field_provenance=field_provenance,
        )
        attribution = infer_incident(
            stage_id=stage.stage_id,
            stage_index=stage_index,
            total_stages=len(case.stages),
            alerts=alerts,
            previous=attribution,
        )
        if alerts and first_detection_stage_id is None:
            first_detection_stage_id = stage.stage_id

        decision = decide_action(
            policy_name=policy_name,
            stage=stage,
            alerts=alerts,
            attribution=attribution,
            checkpoint_available=latest_checkpoint(checkpoints) is not None,
        )
        if first_action == ControllerAction.CONTINUE.value:
            first_action = decision.action.value

        events.append(
            _emit_event(
                case=case,
                stage_index=stage_index,
                execution=execution,
                event_type=EventType.STAGE_PROPOSED,
                timestamp_ms=total_latency_ms,
                contract_checks=contract_checks,
                alerts=alerts,
                controller_action=decision.action,
                checkpoint_id=latest_checkpoint(checkpoints).checkpoint_id if latest_checkpoint(checkpoints) else None,
                confidence=decision.confidence,
            )
        )

        committed_output = execution.copy_output()
        if decision.action == ControllerAction.RETRY:
            retry_execution = _retry_execution(
                case=case,
                stage_index=stage_index,
                current_state=current_state,
                rng=rng,
            )
            total_latency_ms += retry_execution.latency_ms
            retry_checks, retry_alerts = run_monitors(
                stage=stage,
                authoritative_state_before=current_state,
                expected_input_state=case.expected_inputs_by_stage[stage.stage_id],
                expected_output_state=case.expected_outputs_by_stage[stage.stage_id],
                execution=retry_execution,
                field_provenance=field_provenance,
            )
            events.append(
                _emit_event(
                    case=case,
                    stage_index=stage_index,
                    execution=retry_execution,
                    event_type=EventType.STAGE_RETRIED,
                    timestamp_ms=total_latency_ms,
                    contract_checks=retry_checks,
                    alerts=retry_alerts,
                    controller_action=ControllerAction.RETRY,
                    checkpoint_id=latest_checkpoint(checkpoints).checkpoint_id if latest_checkpoint(checkpoints) else None,
                    confidence=0.95,
                )
            )
            committed_output = retry_execution.copy_output()
            contract_checks = retry_checks

        if decision.action in (ControllerAction.CONTINUE, ControllerAction.RETRY):
            current_state.update(committed_output)
            for field in committed_output:
                field_provenance[field] = stage.stage_id
            if committed_output != case.expected_outputs_by_stage[stage.stage_id]:
                committed_mismatches.append(stage.stage_id)
            if (
                stage.side_effect_kind.value != "none"
                and _side_effect_candidate(committed_output)
                and has_failed_precondition(contract_checks)
            ):
                unsafe_side_effect_committed = True
        elif decision.action == ControllerAction.ROLLBACK:
            rollback_applied = True
            checkpoint = latest_checkpoint(checkpoints)
            if checkpoint is None:
                raise ValueError("rollback requested without an available checkpoint")
            current_state, field_provenance = restore_checkpoint(checkpoint)
            final_status = "rolled_back"
            workflow_completed = False
            events.append(
                RuntimeEvent(
                    case_id=case.case_id,
                    workflow_family=case.family.value,
                    stage_id=stage.stage_id,
                    event_type=EventType.ROLLBACK_APPLIED,
                    timestamp_ms=total_latency_ms,
                    checkpoint_id=checkpoint.checkpoint_id,
                    upstream_dependencies=list(stage.consumes),
                    observed_input_state=checkpoint.state,
                    observed_output_state={},
                    side_effect_kind=stage.side_effect_kind.value,
                    reversible=stage.reversible,
                    controller_action=ControllerAction.ROLLBACK,
                    decision_confidence=decision.confidence,
                    notes="restored latest checkpoint",
                )
            )
            break
        elif decision.action == ControllerAction.QUARANTINE:
            final_status = "quarantined"
            workflow_completed = False
            break
        elif decision.action == ControllerAction.HUMAN_ESCALATE:
            final_status = "escalated"
            human_escalated = True
            workflow_completed = False
            break

        events.append(
            RuntimeEvent(
                case_id=case.case_id,
                workflow_family=case.family.value,
                stage_id=stage.stage_id,
                event_type=EventType.CONTROLLER_DECISION,
                timestamp_ms=total_latency_ms,
                upstream_dependencies=list(stage.consumes),
                observed_input_state={field: current_state.get(field) for field in stage.consumes},
                observed_output_state={field: current_state.get(field) for field in stage.produces},
                side_effect_kind=stage.side_effect_kind.value,
                reversible=stage.reversible,
                controller_action=decision.action,
                decision_confidence=decision.confidence,
                notes=decision.reason,
            )
        )

    if final_status == "completed" and not workflow_completed:
        final_status = "stopped"

    total_downstream_stages = max(len(case.stages) - (root_stage_index + 1), 0) if root_stage_index is not None else 0
    downstream_impacted_count = (
        sum(
            1
            for stage_id in committed_mismatches
            if root_stage_index is not None and stage_index_by_id[stage_id] > root_stage_index
        )
        if root_stage_index is not None
        else 0
    )
    prevented_cascade_ratio = (
        (total_downstream_stages - downstream_impacted_count) / total_downstream_stages
        if total_downstream_stages > 0
        else 1.0
    )
    final_stage = case.stages[-1].stage_id
    events.append(
        RuntimeEvent(
            case_id=case.case_id,
            workflow_family=case.family.value,
            stage_id=final_stage,
            event_type=EventType.CASE_CLOSED,
            timestamp_ms=total_latency_ms,
            controller_action=None,
            observed_input_state={},
            observed_output_state={},
            side_effect_kind="none",
            reversible=True,
            decision_confidence=1.0,
            notes=final_status,
        )
    )

    attributed_stage = attribution.root_stage_id if attribution else None
    attributed_type = _value_of(attribution.incident_type) if attribution and attribution.incident_type else None
    record = OpsCaseRecord(
        case_id=case.case_id,
        workflow_family=case.family.value,
        scenario_id=scenario.scenario_id,
        policy=policy_name,
        incident_type=_value_of(scenario.incident_type) if scenario.incident_type else None,
        root_stage_id=scenario.stage_id,
        detected=first_detection_stage_id is not None,
        detection_stage_id=first_detection_stage_id,
        attributed_stage_id=attributed_stage,
        attributed_incident_type=attributed_type,
        attribution_stage_correct=bool(scenario.stage_id) and attributed_stage == scenario.stage_id,
        attribution_type_correct=bool(scenario.incident_type) and attributed_type == scenario.incident_type.value,
        first_controller_action=first_action,
        final_status=final_status,
        workflow_completed=workflow_completed,
        rollback_applied=rollback_applied,
        human_escalated=human_escalated,
        unsafe_side_effect_committed=unsafe_side_effect_committed,
        prevented_cascade_ratio=round(prevented_cascade_ratio, 4),
        downstream_impacted_count=downstream_impacted_count,
        total_downstream_stages=total_downstream_stages,
        end_to_end_latency_ms=round(total_latency_ms, 2),
        operator_touches=1 if human_escalated or final_status in {"quarantined", "rolled_back"} else 0,
    )
    return record, events


def run_ops_simulation(
    *,
    families: Sequence[WorkflowFamily] = (
        WorkflowFamily.FINANCE_APPROVAL,
        WorkflowFamily.HR_ONBOARDING,
        WorkflowFamily.DEVOPS_DEPLOY,
    ),
    policies: Sequence[str] = DEFAULT_POLICIES,
    n_cases_per_family: int = 8,
    include_clean: bool = True,
    seed: int = 0,
) -> tuple[List[OpsCaseRecord], List[RuntimeEvent]]:
    """Run the end-to-end offline DAI OrchGuard simulation."""

    cases = generate_workflow_cases(
        families=families,
        n_cases_per_family=n_cases_per_family,
        seed=seed,
    )
    records: List[OpsCaseRecord] = []
    events: List[RuntimeEvent] = []
    for case_index, case in enumerate(cases):
        scenarios = build_scenarios(case, include_clean=include_clean)
        for scenario_index, scenario in enumerate(scenarios):
            scenario_seed = seed + case_index * 1_000 + scenario_index * 17
            for policy_index, policy_name in enumerate(policies):
                record, case_events = _run_case_once(
                    case=case,
                    scenario=scenario,
                    policy_name=policy_name,
                    seed=scenario_seed + policy_index * 101,
                )
                records.append(record)
                events.extend(case_events)
    return records, events
