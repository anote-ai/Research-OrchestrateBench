#!/usr/bin/env python3
"""Run the DAI OrchGuard offline operations simulation and export artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from _bootstrap import add_src_to_path

add_src_to_path()

from orchestratebench.dai.case_generators import generate_workflow_cases
from orchestratebench.dai.reporting import (
    summarize_case_records,
    write_case_records_csv,
    write_events_jsonl,
    write_summary_csv,
)
from orchestratebench.dai.runtime_simulator import DEFAULT_POLICIES, run_ops_simulation
from orchestratebench.dai.workflow_state import WorkflowFamily


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "configs" / "dai" / "ops_sim_defaults.json"


def _parse_families(raw: str) -> tuple[WorkflowFamily, ...]:
    names = [item.strip() for item in raw.split(",") if item.strip()]
    if not names:
        raise argparse.ArgumentTypeError("At least one workflow family is required.")
    try:
        return tuple(WorkflowFamily(name) for name in names)
    except ValueError as exc:
        valid = ", ".join(family.value for family in WorkflowFamily)
        raise argparse.ArgumentTypeError(f"Unsupported workflow family. Valid options: {valid}") from exc


def _parse_policies(raw: str) -> tuple[str, ...]:
    names = tuple(item.strip() for item in raw.split(",") if item.strip())
    if not names:
        raise argparse.ArgumentTypeError("At least one controller policy is required.")
    return names


def _load_config(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise SystemExit(f"Expected JSON object in config file: {path}")
    return payload


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the DAI OrchGuard offline runtime monitoring simulation.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG if DEFAULT_CONFIG.exists() else None,
        help="Optional JSON config with defaults for families, policies, case count, and output dir.",
    )
    parser.add_argument(
        "--families",
        type=_parse_families,
        default=None,
        help="Comma-separated workflow families. Valid: finance_approval, hr_onboarding, devops_deploy.",
    )
    parser.add_argument(
        "--policies",
        type=_parse_policies,
        default=None,
        help="Comma-separated controller policies.",
    )
    parser.add_argument(
        "--cases-per-family",
        type=int,
        default=None,
        help="Number of deterministic workflow cases to generate per family.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Deterministic random seed.",
    )
    parser.add_argument(
        "--include-clean",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Whether to include clean control runs for detection precision.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Directory to write case_records.csv, summary.csv, events.jsonl, and metadata.json.",
    )
    return parser.parse_args()


def _resolve_settings(args: argparse.Namespace) -> dict:
    config = _load_config(args.config) if args.config is not None else {}
    families = args.families or _parse_families(",".join(config.get("families", [family.value for family in WorkflowFamily])))
    policies = args.policies or _parse_policies(",".join(config.get("policies", list(DEFAULT_POLICIES))))
    cases_per_family = args.cases_per_family if args.cases_per_family is not None else int(config.get("cases_per_family", 8))
    seed = args.seed if args.seed is not None else int(config.get("seed", 0))
    include_clean = args.include_clean if args.include_clean is not None else bool(config.get("include_clean", True))
    output_dir = args.output_dir or Path(config.get("output_dir", "outputs/dai/ops_sim"))
    return {
        "families": families,
        "policies": policies,
        "cases_per_family": cases_per_family,
        "seed": seed,
        "include_clean": include_clean,
        "output_dir": output_dir,
    }


def _write_metadata(path: Path, settings: dict, records_count: int, events_count: int) -> None:
    payload = {
        "families": [family.value for family in settings["families"]],
        "policies": list(settings["policies"]),
        "cases_per_family": settings["cases_per_family"],
        "seed": settings["seed"],
        "include_clean": settings["include_clean"],
        "records_count": records_count,
        "events_count": events_count,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    settings = _resolve_settings(args)
    output_dir = (ROOT / settings["output_dir"]).resolve() if not settings["output_dir"].is_absolute() else settings["output_dir"]

    records, events = run_ops_simulation(
        families=settings["families"],
        policies=settings["policies"],
        n_cases_per_family=settings["cases_per_family"],
        include_clean=settings["include_clean"],
        seed=settings["seed"],
    )
    summary_rows = summarize_case_records(records)

    write_case_records_csv(records, output_dir / "case_records.csv")
    write_summary_csv(summary_rows, output_dir / "summary.csv")
    write_events_jsonl(events, output_dir / "events.jsonl")
    _write_metadata(output_dir / "metadata.json", settings, len(records), len(events))

    print(f"Wrote {len(records)} case records and {len(events)} events to {output_dir}")
    print(f"{'policy':18s}  {'workflow':18s}  {'det.prec':>8s}  {'det.rec':>8s}  {'contain':>8s}  {'unsafe':>8s}")
    for row in summary_rows:
        print(
            f"{str(row['policy']):18s}  "
            f"{str(row['workflow_family']):18s}  "
            f"{float(row['detection_precision']):8.3f}  "
            f"{float(row['detection_recall']):8.3f}  "
            f"{float(row['containment_success_rate']):8.3f}  "
            f"{float(row['unsafe_side_effect_rate']):8.3f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
