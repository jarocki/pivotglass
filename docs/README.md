# Pivotglass documentation

These guides describe the v1.5.0 source tree. Published release status comes
from [GitHub Releases](https://github.com/jarocki/pivotglass/releases); a
version string or plan is not publication evidence.

Watch: [narrated tour](media/pivotglass-guided-demo-v1.0.0.mp4) and
[video series](media/series-v1.0.0/README.md), with
[captions and players](QUICKSTART.md#watch-with-captions). The videos predate
v1.5 and are being remade; the written guides are current.

## I want to try it

- [Quick Start](QUICKSTART.md): install, open the offline learning case, see
  the graph, and print a report in about ten minutes.
- [Offline learning case](LEARNING_WORKSPACE.md): the synthetic fixture in
  full, including export, restart, and recovery checks.

## I want to run an investigation

- [User Guide](USER_GUIDE.md): every pane, command, and workflow.
  - [Frame the question and PIR](USER_GUIDE.md#state-the-requirement-pir-category-and-tier)
  - [Bring in a report with indicator focus mode](USER_GUIDE.md#review-a-source-in-indicator-focus-mode)
  - [Enrichment](USER_GUIDE.md#enrichment-and-lifecycle-state) and [multi-hop pivoting](USER_GUIDE.md#multi-hop-pivoting)
  - [Relationship graph](USER_GUIDE.md#relationship-graph) and [visual analysis](USER_GUIDE.md#visual-analysis)
  - [Configure services and models](USER_GUIDE.md#configuration-and-models)
  - [Correct and hand off a case](USER_GUIDE.md#review-correct-and-hand-off-a-case)
- [Bounded investigation for experienced analysts](USER_GUIDE.md#experienced-path-a-bounded-investigation)
- [Provider API coverage](integrations/PROVIDER_API_COVERAGE.md): what each source is asked and why.

## I want to write and issue reports

- [Reports and exports](USER_GUIDE.md#reports-and-exports): preview, issue,
  markings, formats, figures, and printing.
- [Report types](reports/README.md): all 19 types, their audience, sections,
  provenance, and markings (generated from the definitions), with
  [worked examples](reports/examples/).

## I want to reason better

- [Scientific method and Structured Analytic Techniques](analysis/README.md)
- [Worked example](analysis/WORKED_EXAMPLE.md): why a connected cluster does
  not establish common control.
- [Reading the visualizations](analysis/VISUALIZATIONS.md): what each view can
  and cannot show.
- [Learning through practice](analysis/LEARNING.md): Q&A, reflection, and
  mentor feedback without automatic certification.

## I deploy, operate, or support it

- [Implementation](operations/IMPLEMENTATION.md) · [Infrastructure](operations/INFRASTRUCTURE.md) · [Operations and maintenance](operations/OPERATIONS.md)
- [Data ownership and safety](DATA_SAFETY.md): credentials, network actions, sharing.
- [Capacity envelope](CAPACITY.md): measured scale and enforced limits.
- [Failure and recovery](FAILURE_RECOVERY.md) · [Workspace migrations](WORKSPACE_MIGRATIONS.md)
- [Compatibility and maturity](COMPATIBILITY.md): stable, preview, and deferred contracts.
- [External integrations](EXTERNAL_INTEGRATIONS.md): Synapse, SCOT4, go-roast, Nucleotide.
- [Support](../SUPPORT.md): supported versions and safe issue reporting.

## I want to understand or change the design

- [Architecture](architecture/README.md) and [report system design](architecture/REPORTS.md)
- Reference contracts: [analytic records](ANALYTIC_METHOD.md),
  [visualization selection](VISUALIZATION_GUIDE.md),
  [layered graph](GRAPH_WORKSPACE.md),
  [framework projections](FRAMEWORK_PROJECTIONS.md),
  [procedural music](PROCEDURAL_MUSIC.md),
  [web supply chain](WEB_SUPPLY_CHAIN.md)
- [Repository map](development/REPOSITORY_MAP.md) · [Decision index](development/DECISIONS.md) · [Governance](../AGENTS.md) · [Philosophy](../PHILOSOPHY.md)

The user guide explains actions; the analysis guides explain reasoning;
reference contracts describe implemented boundaries. An integration labelled
as a target architecture is not a completed production cutover.

## Releases and history

- [Changelog](../CHANGELOG.md) · [Release discipline](RELEASING.md) · [Release trust](RELEASE_TRUST.md)
- [Release records](releases/README.md): dated QA receipts and handoffs.
- [Development history](plans/MASTER_PLAN.md), the
  [v0.9.9 completion plan](plans/V0.9.9_COMPLETION_PLAN.md) and
  [completion matrix](releases/v0.9.9/COMPLETION_MATRIX.md).
- [Marketing materials](marketing/README.md): one-pager and pitches.

Historical screenshots, walkthroughs, quality counts, and plans describe their
dated checkpoints, not the current interface or evidence that a later release
passed the same checks. Mock editorial or usability exercises are labelled
simulations, not endorsements from real users.
