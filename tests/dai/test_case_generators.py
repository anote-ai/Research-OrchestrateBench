from __future__ import annotations

from orchestratebench.dai.case_generators import build_scenarios, generate_workflow_cases
from orchestratebench.dai.workflow_state import WorkflowFamily


def test_build_scenarios_includes_clean_and_distinct_incidents() -> None:
    case = generate_workflow_cases(
        families=(WorkflowFamily.FINANCE_APPROVAL,),
        n_cases_per_family=1,
        seed=11,
    )[0]
    scenarios = build_scenarios(case, include_clean=True)
    assert scenarios[0].incident_type is None
    incident_types = [scenario.incident_type.value for scenario in scenarios[1:]]
    assert "tool_unavailable" in incident_types
    assert "premature_side_effect" in incident_types
    assert len(incident_types) == len(set(incident_types))
