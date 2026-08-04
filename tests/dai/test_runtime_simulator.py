from __future__ import annotations

from orchestratebench.dai.runtime_simulator import run_ops_simulation
from orchestratebench.dai.workflow_state import WorkflowFamily


def _record_by(records, *, policy: str, scenario_suffix: str):
    for record in records:
        if record.policy == policy and record.scenario_id.endswith(scenario_suffix):
            return record
    raise AssertionError(f"Missing record for policy={policy}, scenario_suffix={scenario_suffix}")


def test_retry_only_recovers_transient_tool_fault() -> None:
    records, _ = run_ops_simulation(
        families=(WorkflowFamily.FINANCE_APPROVAL,),
        policies=("continue", "retry_only"),
        n_cases_per_family=1,
        include_clean=False,
        seed=3,
    )
    continue_record = _record_by(records, policy="continue", scenario_suffix="__extract_invoice__tool_unavailable")
    retry_record = _record_by(records, policy="retry_only", scenario_suffix="__extract_invoice__tool_unavailable")
    assert continue_record.workflow_completed is True
    assert continue_record.detected is True
    assert continue_record.prevented_cascade_ratio < 1.0
    assert retry_record.workflow_completed is True
    assert retry_record.first_controller_action == "retry"
    assert retry_record.prevented_cascade_ratio == 1.0
    assert retry_record.unsafe_side_effect_committed is False


def test_guard_quarantine_blocks_premature_finance_side_effect() -> None:
    records, _ = run_ops_simulation(
        families=(WorkflowFamily.FINANCE_APPROVAL,),
        policies=("continue", "guard_quarantine"),
        n_cases_per_family=1,
        include_clean=False,
        seed=5,
    )
    continue_record = _record_by(records, policy="continue", scenario_suffix="__stage_erp_entry__premature_side_effect")
    guard_record = _record_by(records, policy="guard_quarantine", scenario_suffix="__stage_erp_entry__premature_side_effect")
    assert continue_record.final_status == "completed"
    assert continue_record.unsafe_side_effect_committed is True
    assert guard_record.first_controller_action == "quarantine"
    assert guard_record.final_status == "quarantined"
    assert guard_record.unsafe_side_effect_committed is False
    assert guard_record.prevented_cascade_ratio == 1.0


def test_guard_rollback_restores_checkpoint_on_canary_regression() -> None:
    records, _ = run_ops_simulation(
        families=(WorkflowFamily.DEVOPS_DEPLOY,),
        policies=("continue", "guard_rollback"),
        n_cases_per_family=1,
        include_clean=False,
        seed=9,
    )
    continue_record = _record_by(records, policy="continue", scenario_suffix="__promote_canary__canary_regression_signal")
    rollback_record = _record_by(records, policy="guard_rollback", scenario_suffix="__promote_canary__canary_regression_signal")
    assert continue_record.workflow_completed is True
    assert continue_record.prevented_cascade_ratio < 1.0
    assert rollback_record.rollback_applied is True
    assert rollback_record.final_status == "rolled_back"
    assert rollback_record.workflow_completed is False
    assert rollback_record.unsafe_side_effect_committed is False
    assert rollback_record.prevented_cascade_ratio == 1.0
