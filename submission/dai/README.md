# S1 Code and Data Archive

This archive is the DAI 2026 supplementary code-and-data package for the
OrchestrateBench manuscript ("OrchestraBench: Evaluating Multi-Agent
Orchestration Failure Modes, Recovery, and Decomposition Quality").

It contains the code, committed measured data, examples, figures, tests, and
reproducibility notes needed to inspect and rerun the repository-side analyses
described in the paper. The archive intentionally excludes manuscript sources,
temporary renderings, and local output directories that are not required for
peer review of the computational artifacts.

## Archive contents

- `src/` — package source code
- `scripts/` — command-line entrypoints and helper scripts
- `tests/` — unit tests and smoke tests
- `data/measured/` — committed measured CSV inputs used by the analyzers
- `figures/` — figure assets referenced by the paper
- `examples/` — minimal measured-input templates
- `PROJECT_README.md` — repository overview and main usage guide
- `REPRODUCIBILITY.md` — provenance and artifact semantics
- `CODE_AVAILABILITY.md` — ready-to-paste DAI code availability statement
- `SUPPORTING_INFO_CAPTION.md` — ready-to-paste supporting-information caption
- `MANIFEST.txt` — build metadata and complete file listing for this archive

## Quick start

Install the package in editable mode and run the core checks:

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest -q
```

Useful entrypoints:

```bash
python3 scripts/analyze_measured.py
python3 scripts/reproduce_exp1.py
./scripts/run_exp23_pipeline.py --with-ci --exp3-modes context_pollution,tool_invocation_error
```

## Reproduction scope

- `python3 scripts/analyze_measured.py` recomputes the measured-analysis numbers
  from the committed CSVs in `data/measured/`.
- `python3 scripts/reproduce_exp1.py` reruns the Experiment 1 routing
  diagnostic.
- The Exp 2/3 auto-harness pipeline can be rerun entirely from this archive.
- Live model-backed runs require credentials such as `ANTHROPIC_API_KEY`, as
  documented in `PROJECT_README.md` and `REPRODUCIBILITY.md`.

## Notes for reviewers

- The top-level `MANIFEST.txt` records the git branch, commit, build time, and
  whether the archive was produced from a dirty worktree.
- If the manuscript receives an archival repository DOI after acceptance, the
  `CODE_AVAILABILITY.md` wording can be updated with that persistent link.
