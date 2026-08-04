# Code Availability

The custom code, committed measured datasets, examples, and figure assets used
in this study are provided in the supplementary archive
`S1_OrchestrateBench_Code_and_Data.zip`.

At submission time, the same project is maintained in the repository:

`https://github.com/anote-ai/Research-OrchestrateBench`

The main analysis results based on the committed measured CSVs can be
regenerated offline with:

```bash
python3 scripts/analyze_measured.py
```

The Experiment 1 routing diagnostic can be rerun with:

```bash
python3 scripts/reproduce_exp1.py
```

The Exp 2/3 mechanism pipeline can be rerun with:

```bash
./scripts/run_exp23_pipeline.py --with-ci --exp3-modes context_pollution,tool_invocation_error
```

Model-backed runs require the corresponding credentials (for example,
`ANTHROPIC_API_KEY`) as described in `PROJECT_README.md` and
`REPRODUCIBILITY.md`. Manuscript sources, temporary renderings, and local output
folders are not required to inspect or rerun the computational artifacts in
this supplement.
