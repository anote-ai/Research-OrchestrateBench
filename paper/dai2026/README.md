# OrchGuard — DAI 2026 Industry Track Draft

This directory contains the DAI-specific paper draft for the OrchGuard runtime
monitoring and containment work.

Formatting note:

- On 2026-08-03, the DAI 2026 Industry Track call stated that submissions are
  single-blind, up to 6 pages excluding references/appendices, and should use
  the ACM LaTeX template with the `sigconf` format.

Local compile:

```bash
tectonic -p paper/dai2026/main.tex
```

The paper reads figures from:

- `outputs/dai/ops_sim_main/analysis/figures/`

and LaTeX tables from:

- `outputs/dai/ops_sim_main/analysis/tables/`

The compressed raw event trace for the main DAI run is stored at:

- `outputs/dai/ops_sim_main/events.jsonl.gz`

Regenerate the experiment assets before compiling if the underlying DAI runs
change:

```bash
python3 scripts/dai/run_ops_sim.py --cases-per-family 100 --output-dir outputs/dai/ops_sim_main --seed 42
python3 scripts/dai/analyze_ops.py --input-dir outputs/dai/ops_sim_main
python3 scripts/dai/export_tables.py --analysis-dir outputs/dai/ops_sim_main/analysis
python3 scripts/dai/make_figures.py --analysis-dir outputs/dai/ops_sim_main/analysis
```
