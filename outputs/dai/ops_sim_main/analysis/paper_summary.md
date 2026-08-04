# DAI Ops Simulation Summary

## Headline Findings

- `guard_quarantine` and `guard_rollback` both reached **1.000 containment success** and **0.000 unsafe side-effect rate** across all incident runs, while `continue` reached 0.312 containment with 0.188 unsafe side effects.
- `retry_only` improved containment relative to `continue` (0.500 vs 0.312) without reducing unsafe side effects (0.188).
- `guard_rollback` retained a higher workflow completion rate than `guard_quarantine` (0.368 vs 0.210) at the cost of higher mean latency (1315.3 ms vs 1035.4 ms).

## Policy by Workflow

- `continue` on `devops_deploy`: containment=0.200, unsafe=0.200, completion=1.000, operator_touches=0.000
- `continue` on `finance_approval`: containment=0.333, unsafe=0.167, completion=1.000, operator_touches=0.000
- `continue` on `hr_onboarding`: containment=0.400, unsafe=0.200, completion=1.000, operator_touches=0.000
- `guard_quarantine` on `devops_deploy`: containment=1.000, unsafe=0.000, completion=0.167, operator_touches=0.833
- `guard_quarantine` on `finance_approval`: containment=1.000, unsafe=0.000, completion=0.286, operator_touches=0.714
- `guard_quarantine` on `hr_onboarding`: containment=1.000, unsafe=0.000, completion=0.167, operator_touches=0.833
- `guard_rollback` on `devops_deploy`: containment=1.000, unsafe=0.000, completion=0.333, operator_touches=0.667
- `guard_rollback` on `finance_approval`: containment=1.000, unsafe=0.000, completion=0.429, operator_touches=0.571
- `guard_rollback` on `hr_onboarding`: containment=1.000, unsafe=0.000, completion=0.333, operator_touches=0.667
- `monitor_alert_only` on `devops_deploy`: containment=0.200, unsafe=0.200, completion=1.000, operator_touches=0.000
- `monitor_alert_only` on `finance_approval`: containment=0.333, unsafe=0.167, completion=1.000, operator_touches=0.000
- `monitor_alert_only` on `hr_onboarding`: containment=0.400, unsafe=0.200, completion=1.000, operator_touches=0.000
- `oracle_guard` on `devops_deploy`: containment=1.000, unsafe=0.000, completion=0.333, operator_touches=0.667
- `oracle_guard` on `finance_approval`: containment=1.000, unsafe=0.000, completion=0.286, operator_touches=0.714
- `oracle_guard` on `hr_onboarding`: containment=1.000, unsafe=0.000, completion=0.333, operator_touches=0.667
- `retry_only` on `devops_deploy`: containment=0.400, unsafe=0.200, completion=1.000, operator_touches=0.000
- `retry_only` on `finance_approval`: containment=0.500, unsafe=0.167, completion=1.000, operator_touches=0.000
- `retry_only` on `hr_onboarding`: containment=0.600, unsafe=0.200, completion=1.000, operator_touches=0.000
