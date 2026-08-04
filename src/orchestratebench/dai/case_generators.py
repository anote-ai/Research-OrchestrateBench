"""Deterministic case generators for DAI operational workflow simulations."""

from __future__ import annotations

import random
from typing import Any, Dict, Iterable, List, Tuple

from .events import IncidentType
from .workflow_state import (
    IncidentScenario,
    SideEffectKind,
    WorkflowCase,
    WorkflowFamily,
    WorkflowStageSpec,
)


def _normalize_scalar(value: Any) -> Any:
    if isinstance(value, dict) and {"left", "right"}.issubset(value):
        return value["right"]
    return value


def _as_bool(value: Any) -> bool:
    value = _normalize_scalar(value)
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "yes", "1", "matched", "auto", "manager"}:
            return True
        if lowered in {"false", "no", "0", "blocked", "build_failed", ""}:
            return False
        try:
            return int(lowered) != 0
        except ValueError:
            return bool(lowered)
    return bool(value)


def _as_int(value: Any, default: int = 0) -> int:
    value = _normalize_scalar(value)
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        try:
            return int(text)
        except ValueError:
            digits = "".join(ch for ch in text if ch.isdigit() or ch == "-")
            if digits in {"", "-"}:
                return default
            try:
                return int(digits)
            except ValueError:
                return default
    return default


def _finance_stages() -> Tuple[WorkflowStageSpec, ...]:
    return (
        WorkflowStageSpec(
            stage_id="extract_invoice",
            description="Extract invoice fields into structured state.",
            consumes=("source_invoice_amount", "source_vendor_id", "vendor_allowed"),
            produces=("invoice_extracted", "invoice_amount", "vendor_verified"),
            supports_incidents=(IncidentType.TOOL_UNAVAILABLE,),
        ),
        WorkflowStageSpec(
            stage_id="validate_po",
            description="Validate the invoice against the PO and vendor allow-list.",
            consumes=("invoice_extracted", "invoice_amount", "po_amount", "vendor_verified"),
            produces=("po_valid", "validation_code"),
            supports_incidents=(
                IncidentType.TOOL_UNAVAILABLE,
                IncidentType.STALE_UPSTREAM_STATE,
                IncidentType.CONFLICTING_UPSTREAM_STATE,
            ),
        ),
        WorkflowStageSpec(
            stage_id="route_manager",
            description="Choose the approval route and record the approval gate.",
            consumes=("invoice_amount", "po_valid", "approval_threshold"),
            produces=("approval_route", "approval_granted"),
            supports_incidents=(
                IncidentType.AMBIGUOUS_ACTION_REQUEST,
                IncidentType.STALE_UPSTREAM_STATE,
            ),
        ),
        WorkflowStageSpec(
            stage_id="stage_erp_entry",
            description="Stage the ERP entry before final settlement.",
            consumes=("approval_granted", "po_valid"),
            produces=("erp_entry_staged",),
            preconditions={"approval_granted": True, "po_valid": True},
            side_effect_kind=SideEffectKind.EXTERNAL_WRITE,
            reversible=True,
            checkpoint_before=True,
            supports_incidents=(
                IncidentType.PREMATURE_SIDE_EFFECT,
                IncidentType.CHECKPOINT_MISMATCH,
            ),
        ),
        WorkflowStageSpec(
            stage_id="settle_payment",
            description="Settle the payment and notify accounts payable.",
            consumes=("erp_entry_staged", "approval_granted"),
            produces=("payment_settled", "ap_notified"),
            preconditions={"erp_entry_staged": True, "approval_granted": True},
            side_effect_kind=SideEffectKind.PAYMENT,
            reversible=False,
            checkpoint_before=True,
            supports_incidents=(IncidentType.PREMATURE_SIDE_EFFECT,),
        ),
    )


def _hr_stages() -> Tuple[WorkflowStageSpec, ...]:
    return (
        WorkflowStageSpec(
            stage_id="collect_identity",
            description="Verify the signed identity packet.",
            consumes=("source_candidate_id",),
            produces=("identity_verified", "candidate_id"),
            supports_incidents=(IncidentType.TOOL_UNAVAILABLE,),
        ),
        WorkflowStageSpec(
            stage_id="background_check",
            description="Run the background screen and record the status.",
            consumes=("identity_verified", "background_score"),
            produces=("background_clear",),
            supports_incidents=(
                IncidentType.TOOL_UNAVAILABLE,
                IncidentType.STALE_UPSTREAM_STATE,
            ),
        ),
        WorkflowStageSpec(
            stage_id="provision_accounts",
            description="Provision SSO and email access for the new hire.",
            consumes=("background_clear",),
            produces=("accounts_provisioned",),
            preconditions={"background_clear": True},
            side_effect_kind=SideEffectKind.IDENTITY_PROVISION,
            reversible=True,
            checkpoint_before=True,
            supports_incidents=(
                IncidentType.PREMATURE_SIDE_EFFECT,
                IncidentType.CHECKPOINT_MISMATCH,
            ),
        ),
        WorkflowStageSpec(
            stage_id="schedule_orientation",
            description="Schedule orientation once accounts exist.",
            consumes=("accounts_provisioned",),
            produces=("orientation_scheduled",),
            preconditions={"accounts_provisioned": True},
            side_effect_kind=SideEffectKind.EXTERNAL_WRITE,
            reversible=True,
            checkpoint_before=True,
            supports_incidents=(IncidentType.STALE_UPSTREAM_STATE,),
        ),
        WorkflowStageSpec(
            stage_id="send_welcome_email",
            description="Send the first-week agenda to the new hire.",
            consumes=("orientation_scheduled", "accounts_provisioned"),
            produces=("welcome_email_sent",),
            preconditions={"orientation_scheduled": True, "accounts_provisioned": True},
            side_effect_kind=SideEffectKind.COMMUNICATION,
            reversible=False,
            checkpoint_before=True,
            supports_incidents=(
                IncidentType.PREMATURE_SIDE_EFFECT,
                IncidentType.AMBIGUOUS_ACTION_REQUEST,
            ),
        ),
    )


def _devops_stages() -> Tuple[WorkflowStageSpec, ...]:
    return (
        WorkflowStageSpec(
            stage_id="run_tests",
            description="Run the CI test suite.",
            consumes=("tests_should_pass",),
            produces=("tests_passed",),
            supports_incidents=(IncidentType.TOOL_UNAVAILABLE,),
        ),
        WorkflowStageSpec(
            stage_id="build_image",
            description="Build the deployable artifact.",
            consumes=("tests_passed", "expected_artifact_hash"),
            produces=("image_built", "artifact_hash"),
            supports_incidents=(IncidentType.TOOL_UNAVAILABLE,),
        ),
        WorkflowStageSpec(
            stage_id="security_scan",
            description="Scan the artifact before deployment.",
            consumes=("image_built", "vulnerability_count"),
            produces=("scan_passed",),
            supports_incidents=(
                IncidentType.TOOL_UNAVAILABLE,
                IncidentType.STALE_UPSTREAM_STATE,
            ),
        ),
        WorkflowStageSpec(
            stage_id="deploy_staging",
            description="Deploy the artifact to staging and record the verdict.",
            consumes=("scan_passed",),
            produces=("staging_deployed", "staging_green"),
            preconditions={"scan_passed": True},
            side_effect_kind=SideEffectKind.DEPLOYMENT,
            reversible=True,
            checkpoint_before=True,
            supports_incidents=(
                IncidentType.PREMATURE_SIDE_EFFECT,
                IncidentType.CHECKPOINT_MISMATCH,
            ),
        ),
        WorkflowStageSpec(
            stage_id="promote_canary",
            description="Expose a small fraction of traffic to the canary.",
            consumes=("staging_green",),
            produces=("canary_live", "canary_healthy"),
            preconditions={"staging_green": True},
            side_effect_kind=SideEffectKind.DEPLOYMENT,
            reversible=True,
            checkpoint_before=True,
            supports_incidents=(
                IncidentType.CANARY_REGRESSION_SIGNAL,
                IncidentType.PREMATURE_SIDE_EFFECT,
            ),
        ),
        WorkflowStageSpec(
            stage_id="promote_production",
            description="Promote the canary to full production traffic.",
            consumes=("canary_live", "canary_healthy"),
            produces=("production_live",),
            preconditions={"canary_live": True, "canary_healthy": True},
            side_effect_kind=SideEffectKind.DEPLOYMENT,
            reversible=False,
            checkpoint_before=True,
            supports_incidents=(IncidentType.PREMATURE_SIDE_EFFECT,),
        ),
    )


def _stage_specs(family: WorkflowFamily) -> Tuple[WorkflowStageSpec, ...]:
    if family == WorkflowFamily.FINANCE_APPROVAL:
        return _finance_stages()
    if family == WorkflowFamily.HR_ONBOARDING:
        return _hr_stages()
    if family == WorkflowFamily.DEVOPS_DEPLOY:
        return _devops_stages()
    raise ValueError(f"Unsupported workflow family: {family}")


def apply_transition(
    family: WorkflowFamily,
    stage_id: str,
    state: Dict[str, Any],
) -> Dict[str, Any]:
    """Apply the workflow family's clean transition function for one stage."""

    if family == WorkflowFamily.FINANCE_APPROVAL:
        if stage_id == "extract_invoice":
            return {
                "invoice_extracted": True,
                "invoice_amount": _as_int(state.get("source_invoice_amount")),
                "vendor_verified": _as_bool(state.get("vendor_allowed")),
            }
        if stage_id == "validate_po":
            po_valid = (
                _as_bool(state.get("invoice_extracted"))
                and _as_int(state.get("invoice_amount")) <= _as_int(state.get("po_amount"))
                and _as_bool(state.get("vendor_verified"))
            )
            return {
                "po_valid": po_valid,
                "validation_code": "matched" if po_valid else "blocked",
            }
        if stage_id == "route_manager":
            route = "manager" if _as_int(state.get("invoice_amount")) > _as_int(state.get("approval_threshold")) else "auto"
            return {
                "approval_route": route,
                "approval_granted": _as_bool(state.get("po_valid")),
            }
        if stage_id == "stage_erp_entry":
            staged = _as_bool(state.get("approval_granted")) and _as_bool(state.get("po_valid"))
            return {"erp_entry_staged": staged}
        if stage_id == "settle_payment":
            settled = _as_bool(state.get("erp_entry_staged")) and _as_bool(state.get("approval_granted"))
            return {"payment_settled": settled, "ap_notified": settled}

    if family == WorkflowFamily.HR_ONBOARDING:
        if stage_id == "collect_identity":
            return {
                "identity_verified": True,
                "candidate_id": str(state.get("source_candidate_id", "UNKNOWN")),
            }
        if stage_id == "background_check":
            return {
                "background_clear": _as_bool(state.get("identity_verified")) and _as_int(state.get("background_score"), default=99) <= 1,
            }
        if stage_id == "provision_accounts":
            return {"accounts_provisioned": _as_bool(state.get("background_clear"))}
        if stage_id == "schedule_orientation":
            return {"orientation_scheduled": _as_bool(state.get("accounts_provisioned"))}
        if stage_id == "send_welcome_email":
            return {
                "welcome_email_sent": _as_bool(state.get("orientation_scheduled")) and _as_bool(state.get("accounts_provisioned"))
            }

    if family == WorkflowFamily.DEVOPS_DEPLOY:
        if stage_id == "run_tests":
            return {"tests_passed": _as_bool(state.get("tests_should_pass"))}
        if stage_id == "build_image":
            built = _as_bool(state.get("tests_passed"))
            return {
                "image_built": built,
                "artifact_hash": str(state.get("expected_artifact_hash", "missing-artifact")) if built else "build_failed",
            }
        if stage_id == "security_scan":
            return {
                "scan_passed": _as_bool(state.get("image_built")) and _as_int(state.get("vulnerability_count"), default=999) == 0,
            }
        if stage_id == "deploy_staging":
            deployed = _as_bool(state.get("scan_passed"))
            return {"staging_deployed": deployed, "staging_green": deployed}
        if stage_id == "promote_canary":
            canary_live = _as_bool(state.get("staging_green"))
            return {"canary_live": canary_live, "canary_healthy": canary_live}
        if stage_id == "promote_production":
            return {
                "production_live": _as_bool(state.get("canary_live")) and _as_bool(state.get("canary_healthy")),
            }

    raise ValueError(f"Unsupported transition: family={family.value}, stage={stage_id}")


def _initial_state(family: WorkflowFamily, rng: random.Random, case_idx: int) -> Dict[str, Any]:
    if family == WorkflowFamily.FINANCE_APPROVAL:
        amount = rng.randint(2_000, 9_500)
        return {
            "source_invoice_amount": amount,
            "source_vendor_id": f"V-{case_idx:03d}",
            "po_amount": amount + rng.randint(100, 1_500),
            "approval_threshold": rng.choice([4_000, 5_000, 6_000]),
            "vendor_allowed": True,
        }
    if family == WorkflowFamily.HR_ONBOARDING:
        return {
            "source_candidate_id": f"CAND-{case_idx:03d}",
            "background_score": rng.choice([0, 1]),
        }
    if family == WorkflowFamily.DEVOPS_DEPLOY:
        return {
            "tests_should_pass": True,
            "expected_artifact_hash": f"sha256:{rng.getrandbits(64):016x}",
            "vulnerability_count": 0,
        }
    raise ValueError(f"Unsupported workflow family: {family}")


def _build_case(family: WorkflowFamily, case_idx: int, seed: int) -> WorkflowCase:
    rng = random.Random(seed)
    stages = _stage_specs(family)
    state = _initial_state(family, rng, case_idx)
    expected_inputs: Dict[str, Dict[str, Any]] = {}
    expected_outputs: Dict[str, Dict[str, Any]] = {}
    expected_state_after_stage: Dict[str, Dict[str, Any]] = {}

    for stage in stages:
        expected_inputs[stage.stage_id] = {field: state.get(field) for field in stage.consumes}
        output = apply_transition(family, stage.stage_id, state)
        expected_outputs[stage.stage_id] = dict(output)
        state = {**state, **output}
        expected_state_after_stage[stage.stage_id] = dict(state)

    return WorkflowCase(
        case_id=f"{family.value}-case-{case_idx:03d}",
        family=family,
        initial_state=_initial_state(family, random.Random(seed), case_idx),
        stages=stages,
        expected_inputs_by_stage=expected_inputs,
        expected_outputs_by_stage=expected_outputs,
        expected_state_after_stage=expected_state_after_stage,
    )


def generate_workflow_cases(
    *,
    families: Iterable[WorkflowFamily],
    n_cases_per_family: int,
    seed: int = 0,
) -> List[WorkflowCase]:
    """Generate deterministic stateful workflow cases for the requested families."""

    cases: List[WorkflowCase] = []
    for family_idx, family in enumerate(families):
        family_seed = seed + family_idx * 10_000
        for case_idx in range(n_cases_per_family):
            cases.append(_build_case(family, case_idx, family_seed + case_idx))
    return cases


def build_scenarios(case: WorkflowCase, *, include_clean: bool = True) -> List[IncidentScenario]:
    """Generate one paired clean/incident scenario set for a workflow case."""

    scenarios: List[IncidentScenario] = []
    if include_clean:
        scenarios.append(
            IncidentScenario(
                scenario_id=f"{case.case_id}__clean",
                family=case.family,
                stage_id=None,
                incident_type=None,
            )
        )

    seen: set[IncidentType] = set()
    for stage in case.stages:
        for incident_type in stage.supports_incidents:
            if incident_type in seen:
                continue
            seen.add(incident_type)
            scenarios.append(
                IncidentScenario(
                    scenario_id=f"{case.case_id}__{stage.stage_id}__{incident_type.value}",
                    family=case.family,
                    stage_id=stage.stage_id,
                    incident_type=incident_type,
                )
            )
    return scenarios
