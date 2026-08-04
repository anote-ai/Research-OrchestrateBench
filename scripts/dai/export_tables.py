#!/usr/bin/env python3
"""Export paper-friendly markdown and LaTeX tables from DAI analysis outputs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

POLICY_LABELS = {
    "continue": "Continue",
    "monitor_alert_only": "Monitor+Alert",
    "retry_only": "Retry Only",
    "guard_quarantine": "Guard Quarantine",
    "guard_rollback": "Guard Rollback",
    "oracle_guard": "Oracle Guard",
}

INCIDENT_LABELS = {
    "ambiguous_action_request": "Ambiguous request",
    "canary_regression_signal": "Canary regression",
    "checkpoint_mismatch": "Checkpoint mismatch",
    "conflicting_upstream_state": "Conflicting upstream state",
    "premature_side_effect": "Premature side effect",
    "stale_upstream_state": "Stale upstream state",
    "tool_unavailable": "Tool unavailable",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export markdown and LaTeX tables from DAI OrchGuard analysis outputs.",
    )
    parser.add_argument(
        "--analysis-dir",
        type=Path,
        default=Path("outputs/dai/ops_sim_main/analysis"),
        help="Directory containing analysis CSV outputs.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to write markdown and LaTeX tables. Defaults to <analysis-dir>/tables.",
    )
    return parser.parse_args()


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fmt(v: str) -> str:
    try:
        num = float(v)
    except ValueError:
        return v
    if abs(num - round(num)) < 1e-9 and num > 9:
        return str(int(round(num)))
    return f"{num:.3f}"


def _display(col: str, value: str) -> str:
    if col == "policy":
        return POLICY_LABELS.get(value, value)
    if col == "incident_type":
        return INCIDENT_LABELS.get(value, value)
    return _fmt(value)


def _latex_escape(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    return "".join(replacements.get(ch, ch) for ch in text)


def _markdown_table(rows: list[dict[str, str]], columns: list[str]) -> str:
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join(["---"] * len(columns)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_display(col, row[col]) for col in columns) + " |")
    return "\n".join(lines) + "\n"


def _latex_table(
    rows: list[dict[str, str]],
    columns: list[str],
    headers: list[str],
    caption: str,
    label: str,
    align: str,
) -> str:
    lines = [
        "\\begin{table}[t]",
        "\\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        "\\small",
        "\\resizebox{\\columnwidth}{!}{%",
        f"\\begin{{tabular}}{{{align}}}",
        "\\toprule",
        " & ".join(headers) + " \\\\",
        "\\midrule",
    ]
    for row in rows:
        lines.append(
            " & ".join(_latex_escape(_display(col, row[col])) for col in columns) + " \\\\"
        )
    lines.extend(["\\bottomrule", "\\end{tabular}", "}", "\\end{table}", ""])
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    analysis_dir = args.analysis_dir.resolve()
    output_dir = (args.output_dir or (analysis_dir / "tables")).resolve()
    overall = _read_csv(analysis_dir / "overall_policy_summary.csv")
    overall_cols = [
        "policy",
        "containment_success_rate",
        "unsafe_side_effect_rate",
        "workflow_completion_rate",
        "mean_latency_ms",
        "mean_operator_touches",
    ]
    overall_headers = [
        "Policy",
        "Containment",
        "Unsafe",
        "Completion",
        "Latency (ms)",
        "Operator touches",
    ]
    incident = _read_csv(analysis_dir / "incident_policy_summary.csv")
    incident_filtered = [
        row for row in incident
        if row["policy"] in {"continue", "retry_only", "guard_quarantine", "guard_rollback"}
    ]
    incident_cols = [
        "policy",
        "incident_type",
        "containment_success_rate",
        "unsafe_side_effect_rate",
        "workflow_completion_rate",
    ]
    incident_headers = [
        "Policy",
        "Incident",
        "Containment",
        "Unsafe",
        "Completion",
    ]
    _write(output_dir / "overall_policy_summary.md", _markdown_table(overall, overall_cols))
    _write(
        output_dir / "overall_policy_summary.tex",
        _latex_table(
            overall,
            overall_cols,
            overall_headers,
            "Overall operational trade-offs across OrchGuard controller policies.",
            "tab:overalltradeoff",
            "lrrrrr",
        ),
    )
    _write(output_dir / "incident_policy_summary.md", _markdown_table(incident_filtered, incident_cols))
    _write(
        output_dir / "incident_policy_summary.tex",
        _latex_table(
            incident_filtered,
            incident_cols,
            incident_headers,
            "Containment behavior by incident type for the main controller variants.",
            "tab:incidenttradeoff",
            "llrrr",
        ),
    )
    print(f"Wrote tables to {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
