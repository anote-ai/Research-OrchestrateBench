from __future__ import annotations

from orchestratebench.dai.reporting import summarize_case_records
from orchestratebench.dai.runtime_simulator import run_ops_simulation
from orchestratebench.dai.workflow_state import WorkflowFamily


def test_summary_rows_include_detection_and_containment_metrics() -> None:
    records, _ = run_ops_simulation(
        families=(WorkflowFamily.HR_ONBOARDING,),
        policies=("continue", "guard_quarantine"),
        n_cases_per_family=1,
        include_clean=True,
        seed=4,
    )
    rows = summarize_case_records(records)
    assert len(rows) == 2
    for row in rows:
        assert "detection_precision" in row
        assert "containment_success_rate" in row
        assert row["workflow_family"] == "hr_onboarding"
