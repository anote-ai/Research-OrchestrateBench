# AAAI Baseline Audit

## Scope

This document audits the current repository as the baseline for any future DAI Industry Track work.

- Audit date: 2026-07-30
- Working branch at audit time: `dai-2026-submission`
- Goal of this stage: determine what the existing AAAI-oriented repository actually contributes, what evidence it really contains, what can be reused as background or infrastructure, and what must not be recycled as the main DAI contribution.

The audit covered:

- Narrative and paper files: `README.md`, `REPRODUCIBILITY.md`, `DESIGN_DOC.md`, `PAPER.md`, `REVIEW.md`, `paper/main.tex`, `paper/README.md`, `paper/AI_DISCLOSURE.md`
- Source code: the full `src/orchestratebench/` package
- Scripts: the full `scripts/` directory
- Tests: the full `tests/` directory
- Data and examples: `data/measured/`, `examples/`
- Generated figures and artifacts: `figures/`, `artifacts/`
- Repository docs: `docs/README.md`, `docs/orchestrabench-visual-study-guide.html`
- Supplementary packages: `AAAI_40859_Code_and_Data_Supplement.zip`

Repository structure note:

- There is no top-level `configs/`, `experiments/`, or `supplement/` directory in the current repo.
- Experiment logic lives mainly in `src/orchestratebench/experiments.py`, `src/orchestratebench/real_run.py`, `scripts/`, `artifacts/`, and `data/measured/`.
- The current branch also contains DAI packaging files under `submission/dai/` plus `scripts/build_dai_submission_zip.py` and `tests/test_dai_submission_zip.py`. These are packaging additions on this branch, not part of the scientific AAAI baseline.

## Executive Summary

The existing repository is fundamentally a **benchmark and mechanism-study codebase** for multi-agent orchestration reliability, not an industry system for operating or hardening real orchestration in production.

Its actual center of gravity is:

- a routing benchmark,
- a failure taxonomy plus injection harness,
- controlled cascade and recovery measurement,
- a small measured real-model probe over a **verifiable arithmetic dependency chain**,
- a decomposition-quality probe,
- paper-oriented analysis, figures, and reproducibility packaging.

Its strongest current claims are about:

- routing-mechanism weakness of keyword/flag heuristics,
- the difference between overt tool faults and latent semantic faults,
- cascade propagation under controlled dependency chains,
- retry being ineffective for latent failures,
- decomposition structure quality under a controlled arithmetic task family.

It does **not** currently implement or evaluate:

- runtime monitoring for deployed orchestrators,
- online failure detection from telemetry,
- failure attribution from live traces,
- containment actions such as circuit breaking or rollback,
- operational observability for engineers,
- deployment trade-off analysis under SLOs,
- production or production-like orchestration logs.

Therefore, the repository as it stands does **not** already contain a distinct DAI Industry Track contribution. It contains reusable infrastructure and useful motivation, but not yet an industry-centered system contribution.

## Repository Provenance Map

| Area | What it actually contains | Audit conclusion |
| --- | --- | --- |
| `README.md`, `DESIGN_DOC.md`, `PAPER.md`, `paper/main.tex` | The benchmark story, the four research questions, experiment descriptions, figures, and claimed findings | The intended contribution is consistently framed as a benchmark / measurement study of orchestration decisions |
| `REVIEW.md` | Internal critique of the paper and evidence base | Confirms the main structural risk: the paper sells a benchmark but evidence is mostly a single-model arithmetic-chain mechanism probe |
| `src/orchestratebench/core.py` | Task schema, routing actions, execution traces, fixed/heuristic/retry policies, simulated orchestrator | Benchmark core, not a production runtime |
| `src/orchestratebench/data.py` | Synthetic finance / HR / DevOps workflow templates plus linear pipeline generator | Provides synthetic workload scaffolds; these are mostly not the source of the main measured claims |
| `src/orchestratebench/failures.py` | Five failure modes and deterministic offline failure injection / cascade measurement | Core benchmark infrastructure |
| `src/orchestratebench/experiments.py` | Offline seeded experiment runners and summaries | Explicitly described by the code as a mechanism demo, not reportable measured evidence |
| `src/orchestratebench/real_run.py` | Live model-backed measured runs over a verifiable arithmetic dependency chain and a loan-approval reframing | This is the real measured evidence base behind Exp 2, Exp 3, Exp 4, policy probe, ablation, and model sweep |
| `src/orchestratebench/routing_comparison.py` | Experiment 1 gold-labeled routing diagnostic with optional LLM router | Focused intent-routing diagnostic, not an end-to-end production workload |
| `src/orchestratebench/tfidf_router.py` | Mid-strength offline description-reading baseline | Added to show that the heuristic failure is about mechanism, not just “LLM vs non-LLM” |
| `scripts/` | Reproduction, analysis, figure generation, claim auditing, cross-model reruns, archive building | Strong reproducibility pipeline |
| `data/measured/` | Committed measured CSVs used for the paper | The paper’s reportable numbers come from these files |
| `artifacts/` | Auto-harness outputs, summaries, and pipeline manifests | Useful for mechanism validation, not the primary measured evidence |
| `figures/` | Paper figures regenerated from committed measured CSVs | Current figure set is benchmark-focused, not operations-focused |
| `AAAI_40859_Code_and_Data_Supplement.zip` | Anonymous supplement packaging of code, tests, figures, and measured CSVs | Reinforces that the contribution being packaged is the benchmark + measured probes |
| `submission/dai/`, `scripts/build_dai_submission_zip.py` | DAI submission packaging added on this branch | Packaging only; not a new scientific contribution |

## What the AAAI Version Is Actually About

### True research question

The repository consistently asks a research-style orchestration benchmark question:

- When should an orchestrator decompose, route, call a tool, execute code, or reason directly?
- When does intelligent routing outperform fixed or rule-based routing?
- Can orchestration failures be attributed to a specific failure mode and injected stage?
- How far does a seeded error propagate through a dependency chain?
- Does decomposition improve delegation quality even when final correctness is unchanged?

This is materially different from an industry question such as:

- How should a deployed orchestration platform detect failures in real time?
- How should it attribute, contain, roll back, or surface them to operators?
- What observability signals or interventions improve production reliability at acceptable cost?

### True technical contribution

The implemented technical contribution is a **benchmarking and measurement stack**:

- a task and workflow abstraction,
- simple baseline routing policies,
- a five-mode orchestration failure taxonomy,
- deterministic failure injection and cascade scoring,
- a routing diagnostic with gold labels,
- a controlled real-model probe over a verifiable dependency chain,
- statistics, reporting, figures, and reproducibility tooling.

The key phrase is **measurement infrastructure**, not **operational reliability system**.

### Core innovation versus supporting machinery

Core innovation in the current repo:

- framing orchestration reliability as a benchmark object,
- treating failure mode, cascade radius, and routing mechanism as first-class evaluation axes,
- providing a reproducible injection harness and analysis pipeline,
- adding a controlled measured probe that makes recovery and cascade observable with exact ground truth.

Supporting machinery in the current repo:

- workflow templates in finance / HR / DevOps,
- CLI wrappers and export scripts,
- bootstrap / permutation statistics,
- figure generation,
- code-and-data supplement packaging.

## Experimental Design and Evidence Base

### Experiment 1: routing diagnostic

What it is:

- A **26-case gold-labeled routing diagnostic** over four routing decisions.
- Cases are split into aligned and adversarial subsets.
- Policies include `fixed`, `heuristic`, optional `llm`, `oracle`, and offline `tfidf_description`.

What it shows:

- `fixed`: 23.08% overall
- `heuristic_flags`: 61.54% overall, 100% aligned, 0% adversarial
- `tfidf_description`: 92.31% overall, 87.5% aligned, 100% adversarial
- The paper reports the live `LLMPolicy` at 100% on this focused set.

Interpretation:

- The strongest defensible claim is that **keyword / flag matching fails when surface flags decouple from intent**.
- This is a focused routing-mechanism diagnostic, not a general production-routing evaluation.

### Experiment 2: failure-mode recovery

What it is:

- A **real model-backed controlled probe** over a **verifiable arithmetic dependency chain**.
- One failure is injected into the prompt at one stage.
- Recovery and cascade are measured by exact numeric correctness downstream.
- A loan-approval version reuses the **same underlying arithmetic computation** with domain-themed prompts.

Measured headline results from `scripts/analyze_measured.py`:

- Arithmetic chain, `N=150`:
- `tool_invocation_error`: final success `1.000`, mean cascade `0.000`
- `ambiguous_delegation`: final success `0.300`, mean cascade `1.400`
- `context_pollution`: final success `0.000`, mean cascade `2.000`
- `conflicting_outputs`: final success `0.000`, mean cascade `2.000`
- `premature_action`: final success `0.000`, mean cascade `2.000`

- Loan-approval reframing, `N=150`:
- `tool_invocation_error`: final success `0.700`
- `ambiguous_delegation`: final success `0.400`
- the three latent semantic modes remain `0.000` final success

Interpretation:

- The main finding is a **three-tier fault pattern**: overt tool faults are recoverable, ambiguity is partially recoverable, latent semantic faults are catastrophic.
- The domain result is **framing robustness**, not a new independent dataset or workflow evaluation.

### Experiment 3: cascade by depth

What it is:

- The same controlled chain is extended to different depths.
- One fault is injected, and downstream cascade radius is measured.

Measured headline results from `exp3_real.csv`, `N=750`:

- latent cascade mean by depth 3 to 7: `0.925`, `1.850`, `2.800`, `3.633`, `4.667`
- tool fault cascade remains `0.000`

Interpretation:

- This is primarily a **structural controlled-chain result**.
- Internal review explicitly flags that much of the monotone growth is close to construction rather than a surprising empirical discovery.

### Experiment 4: decomposition quality

What it is:

- Controlled composite arithmetic tasks comparing `decompose` vs `monolithic`.
- The primary signal is decomposition structure, not final-answer correctness.

Measured headline results from `exp4_real.csv`, `N=40`:

- `decompose` delegation fidelity: `1.000`
- `monolithic` delegation fidelity: `0.366`
- paired difference: `+0.634`
- exact permutation `p = 1.91e-06`

Interpretation:

- The repo contributes a decomposition-quality probe, but again under a controlled arithmetic task family.

### Policy probe, ablation, and model sweep

What they are:

- `exp2_policy_real.csv` and `exp3_policy_real.csv` compare baseline policies vs `llm` vs `oracle`
- `exp2_ablation_real.csv` compares `llm` vs `llm_noupstream`
- `exp2_crossmodel.csv` compares Sonnet / Opus / Haiku on Exp 2

What they show:

- latent recovery, Exp 2 pooled:
- baseline: about `0.083`
- `llm`: about `0.833`
- `oracle`: `1.000`

- ablation:
- `llm`: latent recovery `0.667`
- `llm_noupstream`: latent recovery `0.083`

- cross-model sweep:
- severity ordering is broadly similar across the three Claude variants, but all runs remain on the same controlled chain.

Interpretation:

- The `llm` policy result is **not** a clean deployable routing result.
- The repo itself documents that the improvement largely comes from giving the model the **trusted upstream value**, which acts as a confound and turns the result into a trusted-state probe.

## Data Sources

| Source type | Actual source in repo | What it supports | What it does not support |
| --- | --- | --- | --- |
| Synthetic gold-labeled routing set | `routing_comparison.py`, `data/measured/exp1_baselines.csv` | Focused routing-mechanism diagnostic | Broad production-routing claims |
| Synthetic workflow templates | `data.py`, `measured_templates.py` | Benchmark scaffolding and possible future workloads | Evidence that the current paper already evaluated real enterprise workflows |
| Controlled real-model probe | `real_run.py`, `data/measured/exp2_real.csv`, `exp3_real.csv`, `exp4_real.csv` | Measured recovery, cascade, and decomposition under exact ground truth | Production telemetry, runtime observability, live incident management |
| Domain reframing | `exp2_domain_real.csv`, `_domain_prompt()` | Construct-validity check on prompt framing | Independent industrial dataset or operational environment |
| Deterministic auto-harness | `experiments.py`, `failures.py`, `artifacts/exp23_pipeline/` | Mechanism checks, pipeline testing, figure/report generation | Primary real-world evidence |
| Supplement package | `AAAI_40859_Code_and_Data_Supplement.zip` | Reproducible anonymous archive of the benchmark | New science beyond the benchmark itself |

## Main Conclusions of the AAAI Baseline

The current repository supports the following main conclusions:

- Rule-based routing can fail systematically when task intent is not recoverable from simple flags.
- Reading richer task descriptions can recover much of that routing gap.
- Overt tool failures are much easier to contain than latent semantic failures.
- Retry alone does not repair latent failures and can delay detection.
- In controlled dependency chains, latent faults propagate downstream while tool faults may not.
- Decomposition structure can be meaningfully evaluated separately from final-answer correctness.

These are valid **research benchmark conclusions**. They are not yet **industry operations conclusions**.

## What Counts as Core AAAI Innovation

These are the elements that appear to be the genuine core of the current work:

- benchmark framing for orchestration reliability,
- failure taxonomy and injection methodology,
- routing-mechanism diagnostic,
- controlled recovery / cascade measurement with exact ground truth,
- decomposition-quality metricization,
- reproducibility and code/data packaging.

These define the scientific identity of the current paper. Reusing them as the main DAI novelty would create substantial overlap.

## What Can Be Reused for DAI Only as Background or Infrastructure

These can be reused safely as supporting substrate if the DAI paper has a genuinely new center:

- the package structure under `src/orchestratebench/`
- workflow and stage abstractions in `core.py`
- synthetic workflow templates in `data.py`
- failure-mode names and prompt-injection helpers as baseline stressors
- CSV schemas in `measured_runs.py` and `measured_templates.py`
- statistical utilities in `statistics.py`
- analysis and export tooling in `paper_reports.py` and CLI wrappers
- figure-generation and reporting scripts as infrastructure
- the arithmetic-chain and loan-approval results as motivation or supporting evidence only, clearly demoted
- tests that validate data loading, metrics, and benchmark mechanics

## What Must Not Be Reused as the Main DAI Contribution

The following items are too close to the current AAAI identity and must not be presented as the primary DAI contribution again:

- “We introduce a benchmark for orchestration failure / routing / cascade.”
- “We propose a five-mode orchestration failure taxonomy” as the headline novelty.
- “LLM routing closes a 0% to 100% adversarial gap” as the main result.
- “Latent failures cascade while tool faults do not” as the main result.
- “Cascade radius grows with pipeline depth” as the main result.
- “Retry is ineffective for latent modes” as the main result, unless used only as prior motivation for a new operational method.
- “Decompose beats monolithic on delegation fidelity” as the main result.
- “Loan-approval reframing preserves the ordering” as the main result.
- “LLM routing with trusted upstream contains cascade” as the main result.
- Repackaging the same measured CSVs, figures, or tables into a new venue submission without a new research center.

The current figures are baseline-only figures:

- `figures/exp1_routing_ladder.png`
- `figures/exp2_arith_vs_domain.png`
- `figures/exp3_cascade_by_depth.png`
- `figures/exp3_policy_cascade.png`

They may be cited or referenced as prior evidence, but they cannot anchor a distinct DAI paper by themselves.

## What the Internal Review Already Admits

`REVIEW.md` is unusually important for this audit because it summarizes the repo’s own understanding of its limitations.

The core internal admission is:

- the paper “sells itself as a benchmark” but the evidence is mostly a **single-model, single-agent-simulation, arithmetic-chain mechanism probe**

That assessment is consistent with the code and data:

- `experiments.py` explicitly says its output is a mechanism demo, not reportable results
- `real_run.py` explicitly says the measured runs are over a verifiable arithmetic chain, not a domain workload
- the loan-approval result is the **same computation reframed**
- the policy-conditioned `llm` result depends heavily on the trusted-upstream hint

This matters for DAI because an Industry Track paper usually needs a stronger operational or systems center than the current repo provides.

## Gaps Relative to a Distinct DAI Industry Track Contribution

The current repo lacks the modules that would normally define an operations-centered industry paper:

- no runtime event or trace ingestion layer
- no observability schema for agent, tool, and orchestration events
- no online failure detector operating on telemetry rather than injected prompts
- no failure-attribution engine over live traces
- no containment policy such as quarantine, rollback, escalation gating, or circuit breaking
- no operator-facing diagnostics, alerts, or dashboards
- no deployment trade-off study involving latency, false positives, operator burden, or SLO impact
- no production or production-like incident dataset
- no evaluation protocol centered on operational outcomes such as MTTD, false-alarm rate, rollback precision, containment success, or on-call burden

In other words, the repo currently measures **how orchestrated chains fail under controlled injections**. It does not yet solve **how to operate an orchestration system safely in production**.

## Non-Baseline Additions Already Present on This Branch

These files are present on `dai-2026-submission` but should not be mistaken for a new DAI scientific contribution:

- `submission/dai/README.md`
- `submission/dai/CODE_AVAILABILITY.md`
- `submission/dai/SUPPORTING_INFO_CAPTION.md`
- `scripts/build_dai_submission_zip.py`
- `tests/test_dai_submission_zip.py`

They are packaging artifacts for supplementary submission material. They do not change the underlying research question, method, or evidence base.

## Bottom Line

The current repository is a solid and honest **AAAI-style benchmark / mechanism-study baseline** with strong reproducibility support.

It is **not** yet a distinct DAI Industry Track project.

To become one, the next stage must introduce:

- a new center research question grounded in operational orchestration reliability,
- a new system contribution rather than a new paper wrapper,
- new experiments whose main evidence is not the existing arithmetic-chain benchmark,
- new figures, tables, and claims derived from that new system,
- and a clear separation between reused benchmark infrastructure and new DAI-specific science.
