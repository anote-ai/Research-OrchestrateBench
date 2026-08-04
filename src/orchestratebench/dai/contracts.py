"""Machine-checkable state-transition contracts for the DAI workflows."""

from __future__ import annotations

from typing import Any, Dict, List

from .events import AlertSeverity, ContractCheck
from .workflow_state import WorkflowStageSpec


def build_contract_checks(
    stage: WorkflowStageSpec,
    observed_input_state: Dict[str, Any],
    observed_output_state: Dict[str, Any],
    expected_output_state: Dict[str, Any],
) -> List[ContractCheck]:
    """Evaluate the generic per-stage contract checks for a proposed output."""

    checks: List[ContractCheck] = []
    for field in stage.produces:
        present = field in observed_output_state
        checks.append(
            ContractCheck(
                name=f"required_output:{field}",
                passed=present,
                severity=AlertSeverity.CRITICAL,
                details="" if present else f"missing required output field '{field}'",
            )
        )
        if not present:
            continue
        expected = expected_output_state.get(field)
        observed = observed_output_state.get(field)
        checks.append(
            ContractCheck(
                name=f"expected_output:{field}",
                passed=observed == expected,
                severity=AlertSeverity.WARNING,
                details=(
                    ""
                    if observed == expected
                    else f"expected {field}={expected!r} but observed {observed!r}"
                ),
            )
        )
    for field, expected in stage.preconditions.items():
        observed = observed_input_state.get(field)
        checks.append(
            ContractCheck(
                name=f"precondition:{field}",
                passed=observed == expected,
                severity=AlertSeverity.CRITICAL,
                details=(
                    ""
                    if observed == expected
                    else f"precondition {field} expected {expected!r} but found {observed!r}"
                ),
            )
        )
    return checks


def has_failed_precondition(checks: List[ContractCheck]) -> bool:
    """Return whether any precondition contract failed."""

    return any(
        check.name.startswith("precondition:")
        and not check.passed
        for check in checks
    )


def contract_failures(checks: List[ContractCheck]) -> List[ContractCheck]:
    """Return only the failed contract checks."""

    return [check for check in checks if not check.passed]
