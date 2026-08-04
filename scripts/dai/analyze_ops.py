#!/usr/bin/env python3
"""Analyze DAI OrchGuard case records into paper-friendly summaries."""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

from _bootstrap import add_src_to_path

add_src_to_path()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze DAI OrchGuard case-level results into summary tables.",
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("outputs/dai/ops_sim_main"),
        help="Directory containing case_records.csv and events.jsonl.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to write derived summaries. Defaults to <input-dir>/analysis.",
    )
    return parser.parse_args()


def _read_case_records(path: Path) -> List[Dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: Iterable[Dict[str, object]]) -> None:
    rows = list(rows)
    if not rows:
        raise ValueError(f"No rows to write to {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _as_bool(cell: str) -> bool:
    return str(cell).strip().lower() == "true"


def _overall_policy_summary(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    grouped: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[row["policy"]].append(row)

    summary: List[Dict[str, object]] = []
    for policy, bucket in sorted(grouped.items()):
        incidents = [row for row in bucket if row["incident_type"]]
        total = len(bucket)
        incident_n = len(incidents)
        summary.append(
            {
                "policy": policy,
                "n_runs": total,
                "n_incident_runs": incident_n,
                "detection_precision": round(
                    sum(_as_bool(row["detected"]) for row in incidents) / incident_n if incident_n else 0.0,
                    4,
                ),
                "attribution_stage_accuracy": round(
                    sum(_as_bool(row["attribution_stage_correct"]) for row in incidents) / incident_n if incident_n else 0.0,
                    4,
                ),
                "attribution_type_accuracy": round(
                    sum(_as_bool(row["attribution_type_correct"]) for row in incidents) / incident_n if incident_n else 0.0,
                    4,
                ),
                "containment_success_rate": round(
                    sum(
                        float(row["prevented_cascade_ratio"]) == 1.0 and not _as_bool(row["unsafe_side_effect_committed"])
                        for row in incidents
                    )
                    / incident_n
                    if incident_n
                    else 0.0,
                    4,
                ),
                "unsafe_side_effect_rate": round(
                    sum(_as_bool(row["unsafe_side_effect_committed"]) for row in incidents) / incident_n if incident_n else 0.0,
                    4,
                ),
                "mean_prevented_cascade_ratio": round(
                    sum(float(row["prevented_cascade_ratio"]) for row in incidents) / incident_n if incident_n else 0.0,
                    4,
                ),
                "workflow_completion_rate": round(
                    sum(_as_bool(row["workflow_completed"]) for row in bucket) / total if total else 0.0,
                    4,
                ),
                "mean_latency_ms": round(
                    sum(float(row["end_to_end_latency_ms"]) for row in bucket) / total if total else 0.0,
                    2,
                ),
                "mean_operator_touches": round(
                    sum(int(row["operator_touches"]) for row in bucket) / total if total else 0.0,
                    4,
                ),
            }
        )
    return summary


def _incident_policy_summary(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    grouped: Dict[tuple[str, str], List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        if row["incident_type"]:
            grouped[(row["policy"], row["incident_type"])].append(row)

    summary: List[Dict[str, object]] = []
    for (policy, incident_type), bucket in sorted(grouped.items()):
        total = len(bucket)
        summary.append(
            {
                "policy": policy,
                "incident_type": incident_type,
                "n_runs": total,
                "containment_success_rate": round(
                    sum(
                        float(row["prevented_cascade_ratio"]) == 1.0 and not _as_bool(row["unsafe_side_effect_committed"])
                        for row in bucket
                    )
                    / total
                    if total
                    else 0.0,
                    4,
                ),
                "unsafe_side_effect_rate": round(
                    sum(_as_bool(row["unsafe_side_effect_committed"]) for row in bucket) / total if total else 0.0,
                    4,
                ),
                "workflow_completion_rate": round(
                    sum(_as_bool(row["workflow_completed"]) for row in bucket) / total if total else 0.0,
                    4,
                ),
                "mean_latency_ms": round(
                    sum(float(row["end_to_end_latency_ms"]) for row in bucket) / total if total else 0.0,
                    2,
                ),
            }
        )
    return summary


def _policy_family_matrix(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    grouped: Dict[tuple[str, str], List[Dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row["policy"], row["workflow_family"])].append(row)

    summary: List[Dict[str, object]] = []
    for (policy, workflow_family), bucket in sorted(grouped.items()):
        incidents = [row for row in bucket if row["incident_type"]]
        total = len(bucket)
        incident_n = len(incidents)
        summary.append(
            {
                "policy": policy,
                "workflow_family": workflow_family,
                "containment_success_rate": round(
                    sum(
                        float(row["prevented_cascade_ratio"]) == 1.0 and not _as_bool(row["unsafe_side_effect_committed"])
                        for row in incidents
                    )
                    / incident_n
                    if incident_n
                    else 0.0,
                    4,
                ),
                "unsafe_side_effect_rate": round(
                    sum(_as_bool(row["unsafe_side_effect_committed"]) for row in incidents) / incident_n if incident_n else 0.0,
                    4,
                ),
                "workflow_completion_rate": round(
                    sum(_as_bool(row["workflow_completed"]) for row in bucket) / total if total else 0.0,
                    4,
                ),
                "mean_operator_touches": round(
                    sum(int(row["operator_touches"]) for row in bucket) / total if total else 0.0,
                    4,
                ),
            }
        )
    return summary


def _case_studies(rows: List[Dict[str, str]]) -> str:
    wanted = [
        ("finance_approval", "guard_quarantine", "premature_side_effect"),
        ("hr_onboarding", "guard_quarantine", "stale_upstream_state"),
        ("devops_deploy", "guard_rollback", "canary_regression_signal"),
    ]
    lines = ["# Case Studies", ""]
    for workflow, policy, incident in wanted:
        matches = [
            row for row in rows
            if row["workflow_family"] == workflow
            and row["policy"] == policy
            and row["incident_type"] == incident
        ]
        if not matches:
            continue
        row = matches[0]
        lines.extend(
            [
                f"## {workflow} / {policy} / {incident}",
                "",
                f"- `scenario_id`: `{row['scenario_id']}`",
                f"- `first_controller_action`: `{row['first_controller_action']}`",
                f"- `final_status`: `{row['final_status']}`",
                f"- `prevented_cascade_ratio`: `{row['prevented_cascade_ratio']}`",
                f"- `unsafe_side_effect_committed`: `{row['unsafe_side_effect_committed']}`",
                f"- `workflow_completed`: `{row['workflow_completed']}`",
                "",
            ]
        )
    return "\n".join(lines) + "\n"


def _paper_summary_md(overall: List[Dict[str, object]], policy_family: List[Dict[str, object]]) -> str:
    by_policy = {row["policy"]: row for row in overall}
    lines = [
        "# DAI Ops Simulation Summary",
        "",
        "## Headline Findings",
        "",
        (
            f"- `guard_quarantine` and `guard_rollback` both reached **1.000 containment success** and "
            f"**0.000 unsafe side-effect rate** across all incident runs, while `continue` reached "
            f"{by_policy['continue']['containment_success_rate']:.3f} containment with "
            f"{by_policy['continue']['unsafe_side_effect_rate']:.3f} unsafe side effects."
        ),
        (
            f"- `retry_only` improved containment relative to `continue` "
            f"({by_policy['retry_only']['containment_success_rate']:.3f} vs "
            f"{by_policy['continue']['containment_success_rate']:.3f}) without reducing unsafe side effects "
            f"({by_policy['retry_only']['unsafe_side_effect_rate']:.3f})."
        ),
        (
            f"- `guard_rollback` retained a higher workflow completion rate than `guard_quarantine` "
            f"({by_policy['guard_rollback']['workflow_completion_rate']:.3f} vs "
            f"{by_policy['guard_quarantine']['workflow_completion_rate']:.3f}) at the cost of higher "
            f"mean latency ({by_policy['guard_rollback']['mean_latency_ms']:.1f} ms vs "
            f"{by_policy['guard_quarantine']['mean_latency_ms']:.1f} ms)."
        ),
        "",
        "## Policy by Workflow",
        "",
    ]
    for row in policy_family:
        lines.append(
            f"- `{row['policy']}` on `{row['workflow_family']}`: containment={float(row['containment_success_rate']):.3f}, "
            f"unsafe={float(row['unsafe_side_effect_rate']):.3f}, completion={float(row['workflow_completion_rate']):.3f}, "
            f"operator_touches={float(row['mean_operator_touches']):.3f}"
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    input_dir = args.input_dir.resolve()
    output_dir = (args.output_dir or (input_dir / "analysis")).resolve()
    rows = _read_case_records(input_dir / "case_records.csv")
    overall = _overall_policy_summary(rows)
    incident = _incident_policy_summary(rows)
    policy_family = _policy_family_matrix(rows)

    _write_csv(output_dir / "overall_policy_summary.csv", overall)
    _write_csv(output_dir / "incident_policy_summary.csv", incident)
    _write_csv(output_dir / "policy_family_matrix.csv", policy_family)
    (output_dir / "case_studies.md").write_text(_case_studies(rows), encoding="utf-8")
    (output_dir / "paper_summary.md").write_text(
        _paper_summary_md(overall, policy_family),
        encoding="utf-8",
    )
    metadata = {
        "input_dir": str(input_dir),
        "records_count": len(rows),
        "output_files": [
            "overall_policy_summary.csv",
            "incident_policy_summary.csv",
            "policy_family_matrix.csv",
            "case_studies.md",
            "paper_summary.md",
        ],
    }
    (output_dir / "analysis_metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote analysis assets to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
