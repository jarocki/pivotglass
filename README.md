# Pivotglass

![Pivotglass — digital looking glass portal and wordmark](docs/brand/pivotglass-looking-glass-v1.png)

**Start with a question. Preserve the evidence. Make the reasoning inspectable.**

<a id="why-it-exists"></a>Pivotglass is a local workspace for investigating threat infrastructure. You
bring a question and a starting point (a report, an alert, a suspicious
domain); Pivotglass helps you admit sources with provenance, enrich and pivot
across intelligence providers, test competing explanations, and issue a marked
report. Every result keeps its source and time, and the analyst owns the
question, each collection decision, and the judgment.

Current release: **v1.5.0** · [Changelog](CHANGELOG.md) ·
Watch: [Overview, 1:18](docs/media/series-v1.5.0/pivotglass-overview-v1.5.0.mp4) and the
[v1.5 video series](docs/media/series-v1.5.0/README.md): analyst walkthrough, pivoting,
visualization, and the report writer

## Who it is for

- **CTI analysts** who turn reporting into tracked infrastructure, actor claims, and marked reports.
- **Threat hunters** who pivot from one indicator to related infrastructure within a stated budget.
- **SOC and incident responders** who need a quick, sourced answer about an indicator and a handoff the next shift can check.
- **Learners and mentors** practising question framing and structured analysis on an offline synthetic case.

It is **not** a multiuser server, a SIEM or log pipeline, or an automatic
verdict engine. It runs on one analyst's machine, listens on `127.0.0.1` by
default, and has no login. See [capacity](docs/CAPACITY.md) and [data safety](docs/DATA_SAFETY.md).

## What you can do with it

- **Frame the question.** A Q&A coach drafts bounded questions; a Priority Intelligence Requirement (`analysis pir`) sets category, audience tier, and stop conditions, and reports a verdict computed from your records: Answered, Partially answered, or Not answered by available collection.
- **Read sources in indicator focus mode.** Open or paste a report (text, Markdown, HTML, CSV, JSON, email, PDF; up to 10 MiB). It renders sandboxed beside a list of every indicator it mentions. Tag by role, ATT&CK tactic, or cluster from the keyboard, then admit what matters with source hash and exact span. Admitting never runs enrichment.
- **Enrich across 24 sources.** With a key: Shodan, Censys, GreyNoise, AbuseIPDB, VirusTotal, AlienVault OTX, URLScan, Have I Been Pwned, and ThreatFox, URLhaus, and MalwareBazaar (one free abuse.ch Auth-Key). Without a key: WHOIS, crt.sh, Mnemonic passive DNS, Shodan InternetDB, SANS ISC, RDAP, DNS over HTTPS, Wayback Machine, CIRCL hashlookup, CISA KEV, FIRST EPSS, NVD, and IP-to-ASN from a local database.
- **Pivot in bounded rings.** `pivot <indicator> depth:1 budget:20` follows what enrichment returns, refuses private and reserved values and skips very popular ones it discovers, records every decision with its reason, and stays steerable (`pivot status|stop|skip|focus|add`).
- **See the case.** A relationship graph that draws only stored or explicitly labelled connections, plus coverage, provenance, activity, ATT&CK attack-path lanes, coverage similarity, a competing-hypotheses matrix, and likelihood-versus-confidence views. Each view shows its scope and exact data.
- **Test explanations.** Record hypotheses, assumptions, predictions, and contradictions; link evidence with a written rationale; run versioned structured analytic techniques. Pivotglass records your disposition; it does not pick a winner.
- **Issue reports.** 19 report types, from an Executive Threat Briefing to a Detection Signature Bundle. The report dialog shows the rendered report with Mermaid figures (attack graphs, relationship graphs, timelines, heatmaps, radar, pie, Pyramid of Pain) and prints it with **Print / save PDF**. Reports carry TLP 2.0 and PAP markings, state Complete or Incomplete, and can be issued as hashed, versioned DRAFT or FINAL records with a history. Output as Markdown, JSON, or STIX 2.1.
- **Export.** JSON, CSV, STIX 2.1, and GEXF for Gephi, with optional defanging.
- **Use AI only if you want it.** A configured model (Anthropic, OpenAI, Gemini, OpenRouter, Azure, or a local Ollama or OpenAI-compatible server) can answer natural-language questions and propose competing hypotheses that cite your observations. Its output is labelled as inference; a proposal changes the case only when you **Retain** it. A model cannot write evidence, own the collection lifecycle, create relationships, or issue a report. Everything above works without a model.

## Install

You need Python 3.12 or newer, Git, and [uv](https://docs.astral.sh/uv/).

```bash
git clone --branch v1.5.0 --depth 1 https://github.com/jarocki/pivotglass.git
cd pivotglass
uv sync --extra agent --frozen
uv run pivotglass --version   # pivotglass 1.5.0
```

The release includes the built web interface; Node.js is needed only to
rebuild it. Data lives in `~/.pivotglass/` and survives uninstalling. Update,
uninstall, migration, and troubleshooting are in the [Quick Start](docs/QUICKSTART.md).

## Get started in 10 minutes

No API key, model, or account is needed: the learning case is synthetic and offline.

1. **Launch:** `uv run pivotglass`. The cockpit opens at `http://127.0.0.1:8765`.
2. **Create the learning case:** type `workspace learn quickstart` in the command field and press Enter. The receipt reports zero network and model requests.
3. **Inspect one indicator:** in the **Indicators** table under **Investigate**, select `beacon-check.example`. Its evidence drawer shows the source, retrieval time, response SHA-256, and three stored relationships.
4. **See the graph:** choose **Visualize → Graph**. Four indicators, three stored relationships. Try **Coverage** and **Provenance**, and open **View exact data and caveats**.
5. **Read the open question:** enter `analysis contradictions`. Two explanations fit the same graph; the case asks for ownership evidence instead of guessing.
6. **Preview a report:** **Menu → Printable report**. Press `z` to maximize the dialog, read the figures, and choose **Print / save PDF**.

The [Quick Start](docs/QUICKSTART.md) walks through each step with what you should see.

## Get the most out of it

- <a id="the-investigation-loop"></a>**Follow the loop.** Question → competing explanations → predictions → authorized collection → test → judgment → report, and back to the question when a gap or conflict appears ([diagram](docs/USER_GUIDE.md#the-investigation-workflow)).
- **Write the question before you collect.** Set a PIR so the case knows when it is answered ([how](docs/USER_GUIDE.md#state-the-requirement-pir-category-and-tier)).
- **Bring reports in through focus mode** and tag as you read; tags drive attack-path lanes and cluster grouping ([how](docs/USER_GUIDE.md#review-a-source-in-indicator-focus-mode)).
- **Add the free keys first.** One abuse.ch Auth-Key enables three sources; the local geolocation and ASN database is a one-time download ([how](docs/USER_GUIDE.md#configuration-and-models)).
- **Pivot shallow, then widen.** Start at `depth:1` with a small budget and read `pivot status` before going deeper ([how](docs/USER_GUIDE.md#multi-hop-pivoting)).
- **Record the alternative early.** Two hypotheses and a linked rationale make the competing-hypotheses matrix useful ([method](docs/analysis/README.md)).
- **Read blanks as gaps.** An empty cell or "not assessed" is missing evidence, not a safe result ([reading the views](docs/analysis/VISUALIZATIONS.md)).
- **Issue, don't screenshot.** `report issue <type> draft` gives the report an ID, version, marking, and hash you can cite later ([reports](docs/USER_GUIDE.md#reports-and-exports), [all 19 types](docs/reports/README.md)).
- **Fit the cockpit to you.** `\` cycles width, `+`/`−` sets text size, `z` maximizes and `Shift`+`Z` pops out any pane, `⌘K` finds any command ([view](docs/USER_GUIDE.md#view-reading-and-attention)).
- **Back up the stopped data directory.** A workspace export is a handoff, not a full backup ([operations](docs/operations/OPERATIONS.md)).

## Where to go next

- [Quick Start](docs/QUICKSTART.md): install, first case, configuration, troubleshooting.
- [User Guide](docs/USER_GUIDE.md): every pane, command, and workflow.
- [Offline learning case](docs/LEARNING_WORKSPACE.md) and [worked example](docs/analysis/WORKED_EXAMPLE.md).
- [Report types](docs/reports/README.md): purpose, audience, sections, and markings.
- [Documentation index](docs/README.md): operations, architecture, integrations, and release records.
- [Support](SUPPORT.md) · [Philosophy](PHILOSOPHY.md) · [Contributing governance](AGENTS.md)

## Development

```bash
uv sync --extra agent --frozen
uv run pytest -q
uv run ruff check src tests
npm --prefix web ci && npm --prefix web test && npm --prefix web run lint && npm --prefix web run build
```

See the [repository map](docs/development/REPOSITORY_MAP.md) and
[release discipline](docs/RELEASING.md).

## License

[MIT](LICENSE).
