# Distinct DAI Contribution Plan

## Decision Summary

### Proposed DAI paper center

The DAI paper should **not** be a revised benchmark paper. It should become a **runtime reliability systems paper** centered on:

- online incident detection,
- failure attribution,
- cascade containment,
- rollback / quarantine,
- operator-facing observability,
- and deployment trade-offs in orchestrated multi-agent workflows.

### Proposed system contribution

The new DAI contribution should be a DAI-only subsystem tentatively named **OrchGuard**:

- a dependency-aware runtime monitoring and containment layer for multi-agent orchestration workflows.

### Independence status

**Status: GREEN at the plan level.**

This plan is independent enough from the AAAI baseline **if and only if** the implementation follows the constraints in this document:

- the main paper must be about runtime monitoring and containment, not benchmark design;
- the main experiments must be new OrchGuard experiments, not Exp 1–4 repackaged;
- the main figures and tables must all be newly generated from DAI-specific runs;
- the arithmetic-chain benchmark can appear only as motivation or supporting appendix evidence;
- if implementation falls back to “same benchmark + new wording,” this plan must be downgraded to **RED** and stopped.

## New Center Research Question

The AAAI baseline asks:

- how to evaluate orchestration failure modes, routing, cascade, and decomposition.

The DAI paper must instead ask:

- **How can a deployed orchestration stack detect, attribute, and contain workflow incidents early enough to prevent unsafe downstream actions at acceptable operational cost?**

This breaks into three DAI-specific questions:

- **RQ-D1: Detection.** Can dependency-aware runtime monitors detect orchestration incidents before they propagate into irreversible downstream side effects?
- **RQ-D2: Attribution.** Which runtime signals are sufficient to localize the root stage and likely incident type strongly enough to support an operational response?
- **RQ-D3: Containment trade-off.** When is it better to continue, retry, quarantine, roll back, or escalate to a human, and what reliability / latency / operator-burden trade-off does each policy induce?

These questions are distinct from the AAAI benchmark questions and point to a different system contribution.

## New Technical Contribution

The DAI paper should contribute a new runtime system with four parts:

- **Structured workflow-state instrumentation.** Each workflow stage emits machine-checkable state transitions and event logs rather than only paper-facing success metrics.
- **Dependency-aware incident monitors.** Monitors inspect contract violations, upstream inconsistencies, tool-health signals, retry behavior, and side-effect risk in real time.
- **Failure attribution engine.** The system maps observed anomalies to a likely root stage, first visible stage, and impacted descendants.
- **Containment controller.** The controller chooses one of `continue`, `retry`, `quarantine`, `rollback`, or `human_escalate` based on incident severity, reversibility, and downstream blast radius.

The main claim is no longer “we benchmark orchestration failure.” The main claim becomes:

- **runtime observability plus dependency-aware containment reduces unsafe cascade propagation better than retry-only baselines, while exposing explicit reliability-latency trade-offs.**

## Why the AAAI Baseline Cannot Answer This Question

The current repo already has:

- failure-mode names,
- deterministic injection,
- cascade metrics,
- detection-latency fields,
- escalation-latency fields,
- enterprise workflow templates,
- and reproducibility tooling.

But it does **not** currently have:

- a runtime event schema,
- stateful workflow cases with reversible vs irreversible side effects,
- online monitors operating over event streams,
- attribution logic over traces,
- rollback semantics,
- a containment controller,
- or operator-facing operational metrics.

So the DAI contribution cannot be a light edit. It requires substantial new DAI-only code and new experiments.

## Proposed DAI System: OrchGuard

### System goal

OrchGuard sits between the orchestrator and the workflow runtime. It observes stage execution, validates state transitions, identifies likely incidents, and applies containment actions before errors spread into later steps.

### Core workflow abstraction

The existing `AgentTask` and dependency graph code can be reused, but the DAI system needs a richer workflow-state model:

- each workflow instance becomes a **case** with structured state;
- each stage has an **expected state transition contract**;
- each stage declares whether its side effect is **reversible** or **irreversible**;
- each stage can publish a **checkpoint snapshot** before risky actions.

### Event schema

Create a DAI-specific event model that is more operational than the current `ExecutionTrace`.

Minimum fields:

- `case_id`
- `workflow_family`
- `stage_id`
- `event_type`
- `timestamp_ms`
- `attempt`
- `upstream_dependencies`
- `observed_input_state`
- `observed_output_state`
- `contract_checks`
- `tool_health`
- `decision_confidence`
- `side_effect_kind`
- `reversible`
- `checkpoint_id`
- `monitor_alerts`
- `controller_action`

This event schema should be written as JSONL so the DAI paper has real trace artifacts, not just aggregate CSVs.

### Monitor families

OrchGuard should support several monitor families:

- **Schema / contract monitor.** Checks whether structured outputs satisfy stage-specific required fields and invariants.
- **Dependency consistency monitor.** Checks whether a stage consumed the correct upstream state and whether downstream state is consistent with declared dependencies.
- **Tool / environment monitor.** Checks tool unavailability, timeout, or stale external state.
- **Semantic discrepancy monitor.** Checks whether stage outputs conflict with expected task semantics or earlier validated state.
- **Side-effect risk monitor.** Flags stages that are about to perform irreversible actions without sufficient upstream confidence.

### Attribution engine

The attribution engine should infer:

- likely root stage,
- likely incident type,
- first visible stage,
- estimated blast radius if execution continues,
- and whether rollback is still safe.

This can initially be rule-based and graph-aware:

- contract violations at stage `s` with clean upstream imply local root cause;
- contradictory downstream state with clean local contract suggests upstream root cause;
- side-effect risk plus unresolved discrepancy implies quarantine before action;
- repeated unresolved alerts imply human escalation.

### Containment controller

The controller should compare several actions:

- `continue`
- `retry`
- `quarantine`
- `rollback`
- `human_escalate`

Policy logic:

- retry only when the signal looks transient and the stage is localizable;
- quarantine when confidence in the state is low but rollback is unavailable;
- rollback when a reversible checkpoint exists and downstream side effects have not crossed an irreversible boundary;
- human escalation when attribution confidence is low or the stage is irreversible.

## New Workloads for the DAI Paper

The DAI paper must move away from the arithmetic chain as its main evidence. The main workloads should be **stateful enterprise workflows** with explicit operational semantics.

### Workflow family 1: Finance approval

State should include:

- invoice fields,
- PO validation result,
- approval threshold decision,
- ERP posting status,
- notification status.

Operational semantics:

- ERP posting is a side effect;
- posting is reversible only before a settlement boundary;
- manager routing depends on validated upstream state.

### Workflow family 2: HR onboarding

State should include:

- candidate identity packet,
- screening status,
- account-provisioning state,
- orientation schedule,
- outbound communications.

Operational semantics:

- account provisioning and communications are side effects;
- mis-provisioning can be rolled back early but not after downstream scheduling / messaging;
- stale or conflicting identity state should block propagation.

### Workflow family 3: DevOps deployment

State should include:

- test status,
- artifact hash,
- vulnerability scan summary,
- staging verdict,
- canary metrics,
- production promotion status.

Operational semantics:

- canary promotion is high-risk and operationally meaningful for rollback;
- deployment promotion should be gated on validated upstream artifacts and scan results;
- rollback is meaningful and measurable.

## New Incident Set

The DAI paper should treat incidents as operational stressors, not the paper’s main novelty.

Recommended incident set:

- `tool_unavailable`
- `stale_upstream_state`
- `conflicting_upstream_state`
- `ambiguous_action_request`
- `premature_side_effect`
- `checkpoint_mismatch`
- `canary_regression_signal` for DevOps-specific runs

Mapping from AAAI baseline:

- `tool_invocation_error`, `context_pollution`, `conflicting_outputs`, `ambiguous_delegation`, and `premature_action` can inform the incident design;
- they should not be marketed as the new contribution;
- the DAI novelty is the observability and containment stack, not the taxonomy.

## New Method and Implementation Plan

### New DAI-only code areas

All DAI-specific code should live in isolated paths.

Recommended layout:

- `paper/dai2026/`
- `docs/dai/`
- `scripts/dai/`
- `configs/dai/`
- `outputs/dai/`
- `tests/dai/`
- `src/orchestratebench/dai/`

Recommended new Python modules:

- `src/orchestratebench/dai/events.py`
- `src/orchestratebench/dai/workflow_state.py`
- `src/orchestratebench/dai/contracts.py`
- `src/orchestratebench/dai/monitors.py`
- `src/orchestratebench/dai/attribution.py`
- `src/orchestratebench/dai/controller.py`
- `src/orchestratebench/dai/rollback.py`
- `src/orchestratebench/dai/case_generators.py`
- `src/orchestratebench/dai/runtime_simulator.py`
- `src/orchestratebench/dai/real_workflow_run.py`
- `src/orchestratebench/dai/reporting.py`

Recommended scripts:

- `scripts/dai/run_ops_sim.py`
- `scripts/dai/run_ops_real.py`
- `scripts/dai/analyze_ops.py`
- `scripts/dai/make_figures.py`
- `scripts/dai/export_tables.py`

Recommended configs:

- `configs/dai/workflows/finance.yaml`
- `configs/dai/workflows/hr.yaml`
- `configs/dai/workflows/devops.yaml`
- `configs/dai/controllers/baseline_continue.yaml`
- `configs/dai/controllers/retry_only.yaml`
- `configs/dai/controllers/monitor_alert_only.yaml`
- `configs/dai/controllers/guard_quarantine.yaml`
- `configs/dai/controllers/guard_rollback.yaml`

### Reusable existing infrastructure

The following pieces can be reused:

- `AgentTask`, `DependencyGraph`, and basic trace abstractions from `core.py`
- enterprise workflow templates from `data.py` as starting scaffolds
- metrics and bootstrapping utilities in `evaluate.py` and `statistics.py`
- measured-file loading / validation patterns from `measured_runs.py`
- experiment runner patterns and artifact-writing helpers from `experiments.py` and `automation.py`

### Required extensions to reused infrastructure

The reused infrastructure is insufficient by itself. It must be extended with:

- stateful workflow cases instead of generic tasks only;
- stage contracts and state-transition validators;
- event-stream emission;
- checkpoint / rollback semantics;
- controller actions beyond retry;
- DAI-specific result schemas and analysis utilities.

## Experimental Design

The DAI paper’s main evidence must come from a new experiment suite. The old Exp 1–4 results can appear only as prior motivation or appendix support.

### DAI-E1: Offline incident-detection and containment benchmark

Purpose:

- establish whether OrchGuard reduces unsafe propagation and side-effect exposure in stateful enterprise workflows.

Workloads:

- finance approval
- HR onboarding
- DevOps deployment

Policies:

- `continue`
- `retry_only`
- `monitor_alert_only`
- `guard_quarantine`
- `guard_rollback`
- `oracle_guard` as an upper bound

Planned scale:

- at least `100` cases per workflow family
- each case evaluated under each incident type
- each case paired across all controller policies

Primary outcomes:

- incident detection quality
- attribution quality
- prevented cascade
- unsafe side-effect rate
- workflow completion under policy intervention

### DAI-E2: Threshold and deployment trade-off sweep

Purpose:

- show the operational trade-off between aggressive containment and unnecessary intervention.

Design:

- sweep monitor thresholds, attribution confidence thresholds, and rollback aggressiveness;
- evaluate the Pareto frontier of reliability vs latency vs operator burden.

Primary outcomes:

- false positive rate
- unnecessary rollback rate
- escalation rate
- added latency
- retained workflow success

### DAI-E3: Real model-backed structured workflow run

Purpose:

- show that the OrchGuard findings survive live model execution and are not only simulator artifacts.

Design:

- implement role-based structured-output workflow agents for finance, HR, and DevOps;
- require JSON outputs so contracts and state transitions remain automatically checkable;
- compare `retry_only` vs `guard_quarantine` and `guard_rollback` on a smaller live run budget.

Critical requirement:

- this must **not** be a rephrased arithmetic chain;
- the ground truth must come from seeded workflow state transitions, not from arithmetic exact-match.

Primary outcomes:

- incident detection quality under live model outputs
- attribution quality
- unsafe side-effect prevention
- latency overhead under live execution

### DAI-E4: Ablation of signal families and actions

Purpose:

- identify which observability signals and containment actions are actually responsible for the gains.

Ablations:

- remove dependency consistency monitor
- remove schema / contract monitor
- remove side-effect risk gate
- disable rollback while keeping quarantine
- disable human escalation while keeping automatic actions

Primary outcomes:

- incremental detection / attribution benefit
- marginal contribution to prevented cascade
- cost of removing rollback vs quarantine

### DAI-E5: Incident timeline case studies

Purpose:

- provide industry-facing interpretability instead of only aggregate scores.

Planned case studies:

- finance mis-posting avoided by quarantine
- HR stale-identity propagation stopped before account provisioning
- DevOps canary regression contained by rollback

Artifacts:

- event timelines
- root-cause attribution chains
- controller decisions
- before / after blast radius

## New Evaluation Metrics

The DAI paper needs a new metric suite centered on operations.

### Detection metrics

- incident precision
- incident recall
- incident F1
- mean time to detection
- detection stage distance from root cause

### Attribution metrics

- root-stage top-1 accuracy
- incident-type top-1 accuracy
- first-visible-stage error
- impacted-descendant count error

### Containment metrics

- prevented cascade ratio
- unsafe downstream action rate
- unsafe irreversible side-effect rate
- mean time to containment
- containment success rate

### Rollback metrics

- rollback precision
- unnecessary rollback rate
- rollback success rate
- rollback latency overhead

### Operational trade-off metrics

- workflow completion rate
- end-to-end latency overhead
- cost overhead
- escalation rate
- operator-touch rate
- estimated operator minutes per incident

These metrics are new. They cannot be replaced by the AAAI paper’s routing accuracy or cascade-only summaries.

## Planned Main Results

No numerical values should be written until the experiments are run. The points below define the **result claims to test**, not pre-filled outcomes.

The DAI paper should aim to establish:

- **R1. Detection beats retry.** Dependency-aware monitoring detects incidents earlier and more reliably than retry-only baselines.
- **R2. Containment prevents unsafe actions.** Quarantine and rollback reduce unsafe downstream side effects more than continue or retry-only policies.
- **R3. Attribution is the enabling mechanism.** The largest containment gains come from correct root-stage attribution, not from blind extra attempts.
- **R4. Rollback is context-dependent.** Rollback is most valuable on workflows with reversible side effects; on irreversible boundaries, early quarantine and escalation matter more.
- **R5. Trade-offs are explicit.** Aggressive containment improves safety but raises false positives and latency; the paper should identify a practical operating point.
- **R6. Live runs preserve the ordering.** In real model-backed structured workflows, OrchGuard should preserve the same qualitative ordering as the offline workflow-state simulator, even if absolute rates shift.

These are distinct from the AAAI paper’s main results about routing gaps, failure-mode recoverability tiers, and arithmetic-chain cascade depth.

## Figures and Tables That Must Be New

### Required new figures

- **Figure 1.** OrchGuard architecture and event flow
- **Figure 2.** Example incident timeline with detection, attribution, and controller action
- **Figure 3.** Unsafe side-effect rate by workflow family and controller policy
- **Figure 4.** Prevented cascade ratio vs latency overhead
- **Figure 5.** Detection precision-recall or threshold trade-off curve
- **Figure 6.** Attribution accuracy by monitor-family ablation
- **Figure 7.** Rollback benefit split by reversible vs irreversible stage types
- **Figure 8.** Live model-backed workflow results across finance / HR / DevOps

### Required new tables

- **Table 1.** Workflow families, stage semantics, and rollback boundaries
- **Table 2.** Controller policies and permitted actions
- **Table 3.** Detection and attribution metrics across controllers
- **Table 4.** Containment and rollback metrics across controllers
- **Table 5.** Trade-off sweep summary
- **Table 6.** Live-run results
- **Table 7.** Monitor and action ablation

### What must not be reused as main-paper figures

The following AAAI figures must not appear as primary DAI evidence:

- `exp1_routing_ladder.png`
- `exp2_arith_vs_domain.png`
- `exp3_cascade_by_depth.png`
- `exp3_policy_cascade.png`

If they appear at all, they should be appendix or background-only.

## Paper Structure

The DAI paper should be written from scratch under `paper/dai2026/` using the official DAI Industry Track ACM template.

Recommended structure:

1. **Introduction**
2. **Operational problem and failure model**
3. **OrchGuard system design**
4. **Workflow-state workloads and incident scenarios**
5. **Experimental setup**
6. **Detection, attribution, and containment results**
7. **Deployment trade-offs and operational lessons**
8. **Limitations and responsible deployment**
9. **Conclusion**

This is intentionally different from the AAAI benchmark-paper structure.

## AAAI-to-DAI Reuse Boundaries

### Allowed as background

- the motivation that orchestration failures propagate across dependency chains
- the observation that retry is not a general containment mechanism
- the existence of failure-mode stressors
- basic workflow/task abstractions
- bootstrap and paired testing utilities

### Allowed as supporting evidence only

- arithmetic-chain recovery results
- loan-approval reframing results
- routing diagnostic
- decomposition-quality probe

### Must be redesigned

- main workloads
- main experiment suite
- primary metrics
- main figures and tables
- central system contribution
- narrative and paper structure

### Must be newly implemented

- event instrumentation
- contract validators
- attribution engine
- containment controller
- rollback semantics
- DAI-specific analysis pipeline
- DAI-specific real-run scripts

## Independence Assessment

### Research question

**GREEN**

- AAAI asks how to evaluate orchestration failures and routing.
- DAI asks how to operate orchestrated workflows safely in runtime.

### System contribution

**GREEN**

- AAAI’s core artifact is a benchmark / measurement harness.
- DAI’s core artifact is a monitoring, attribution, and containment layer.

### Main experiments

**GREEN**

- AAAI’s main experiments are routing diagnostics and controlled-chain failure probes.
- DAI’s main experiments are controller comparisons on stateful enterprise workflows plus live structured workflow runs.

### Main results

**GREEN**

- AAAI’s results are about routing mechanism, recoverability tiers, and cascade depth.
- DAI’s results will be about detection quality, attribution quality, prevented side effects, rollback usefulness, and operational trade-offs.

### Main conclusions

**GREEN**

- AAAI concludes that benchmarked orchestration failures differ by mechanism and that retry is insufficient.
- DAI will conclude how runtime monitoring and containment should be deployed, and at what trade-off.

### Code reuse

**GREEN with shared infrastructure**

- Shared code is limited to task abstractions, workflow scaffolds, metrics utilities, and some failure seeds.
- The DAI-specific logic, outputs, configs, scripts, and paper can be isolated.

## Green-Gate Conditions

The plan remains **GREEN** only if all of the following stay true during implementation:

- the DAI paper’s Results section is built from new OrchGuard experiments;
- at least one real model-backed structured workflow experiment is completed;
- rollback / quarantine are actual implemented controller actions, not only proposed text;
- unsafe side effects and containment trade-offs are measured explicitly;
- old AAAI figures and tables do not become the backbone of the DAI paper.

Immediate downgrade rules:

- downgrade to **YELLOW** if implementation produces only simulator evidence and no live workflow run;
- downgrade to **RED** if the main evidence remains arithmetic-chain-based;
- downgrade to **RED** if the new paper’s primary novelty is still benchmark framing or failure taxonomy.

## Recommended Next Step

If we proceed, the next implementation stage should start by building the minimal DAI runtime substrate in isolation:

- workflow-state case generators,
- event schema,
- contract monitors,
- attribution engine,
- controller actions,
- and one end-to-end offline experiment script.

Only after that substrate exists should we run the full DAI experiment suite and begin writing `paper/dai2026/`.
