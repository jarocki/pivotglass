# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.0.0] - 2026-12-04

Pivotglass 2.0 brings together everything since 1.5.0: a new-user README with screenshots, re-narrated films, a public repository that holds only the current product, a security fix with a second line of defence for report figures, fixes for every known issue carried from 1.5.0 (#62–#67), and current dependencies. 1.5.1 was tagged but never published as a GitHub Release; its changes, listed under 1.5.1 below, are part of 2.0.0.

### Changed (breaking)

- Issuing an Incomplete report as FINAL is refused unless the analyst confirms it: add `incomplete-ok` (`report issue <type> final incomplete-ok | <reason>`), or tick the acknowledgement in the cockpit's report dialog. The revision history records which sections had no content and that the analyst acknowledged it. Scripts that issued FINAL regardless must add the word (#62).

### Fixed

- Pivotglass reopens the workspace you used last when it starts again. If that workspace was deleted, it opens `default` and says so in the terminal (#63).
- Day mode lightens the whole page, including the gaps between panes (#64).
- Printed report tables wrap ordinary words at spaces instead of splitting them; hashes and other code may still break anywhere (#65).
- The classic console and REPL show report citations and provenance as plain text instead of raw `<sub>` tags; the Markdown file is unchanged (#66).
- PCA view series are told apart by marker shape as well as hue; IPv6 has its own colour (it shared IPv4's), and hostnames, autonomous systems and X.509 certificates have colours of their own (#67).

### Security

- DOMPurify is upgraded to 3.5.0, fixing GHSA-hrxw-jjj6-2g2j (#69). The advisory needs `SAFE_FOR_TEMPLATES`, which Pivotglass never enabled, so it was not reachable. The release was 12 days old, two short of the two-week dependency rule; the owner chose to ship the fix now, after its registry signature, lockfile integrity, and source diff were checked ([web supply chain](docs/WEB_SUPPLY_CHAIN.md#v200-dependency-update)).
- Report figures are sanitized a second time, with the cockpit's own pinned DOMPurify, before they enter the page. Mermaid's bundle carries its own DOMPurify (3.4.17), which a dependency pin cannot upgrade. The new `scripts/check_report_figures.py` proves in a browser that every example figure passes through unchanged and that scripts, event handlers, `javascript:` links, and form controls are stripped.

### Dependencies

- Compatible upgrades published at least two weeks earlier (on or before 2026-11-20): Next.js 16.4.6, React 19.3.1, pdf.js 6.5.438, Chart.js 4.6.1, and the Python lock within each package's major version (SQLAlchemy 2.1, pydantic 2.14, openai 2.54, litellm 1.108/1.110, among others). No major version changes; flint-chart stays at 0.4.0 because 0.5 is a breaking 0.x release.

## [1.5.1] - 2026-12-03

A clearer first impression: a new-user README with screenshots, re-narrated films, and a public repository that holds only the current product.

### Changed

- The README is rewritten for new users in plain language, with focused screenshots of focus mode, a requirement verdict, the bundled graph, report figures, and the character menu.
- The v1.5.0 films are re-narrated with Descript's stock Cedric Narrator voice. Their manifests now record each film's playback tempo and score (seed, engine hash, phase schedule).
- The repository publishes only the current product and its documentation. Media from before v1.5.0 (the v1.0.0 tour and series, the v0.9 demo sources, and version-stamped screenshots) is removed from the tree; it remains in the tagged releases. The User Guide and analysis guides use v1.5 captures, or drop a screenshot where no current one exists. Historical release records link earlier media at the `v1.5.0` tag.
- Marketing drafts, review notes, the release pre-push guard, and the secret scanner are maintainer-local and no longer published on `main`; they remain in the history and the tagged releases. `.gitignore` keeps only generic rules (environments, `.env`, caches, build output); maintainer-only paths are ignored through the local `.git/info/exclude`.
- The release procedure checks that the source archive holds exactly the tracked files.
- The documentation link check reads only tracked files and reports a link to an untracked file, which would be broken once published.

### Security

- `npm audit` reports a high-severity DOMPurify advisory (GHSA-hrxw-jjj6-2g2j) that applies only to its `SAFE_FOR_TEMPLATES` mode. Pivotglass and Mermaid never enable that mode, so the issue is not reachable here; the dependency is upgraded once the fixed release meets the two-week rule (#69).

## [1.5.0] - 2026-12-02

### Fixed

- The report picker reset its TLP and PAP to the report type's defaults whenever a new result appeared (and in a popped-out window before the type list loaded), so **Issue** could send a different marking from the one on screen. It now starts from the marking of the report shown.
- Indicator focus mode advertised `Enter` to investigate, but Enter only closed the source and copied the value into the command field. Focus mode now has an **Investigate N** button and `Shift`+`I`: they investigate the selection, or every indicator the filter shows, through the queue, one entry per indicator. It replaces **Pivot N new** (filter `is:new` for the same set).
- Choosing a report format with nothing to export (YARA with no rules, Navigator with no techniques, Mermaid with no graph) failed silently: the error appeared behind the report dialog. It now shows in the dialog. `report` usage lists every output format. Ctrl+C or Ctrl+D at the first-run model wizard of `pivotglass tui` ends with "Setup cancelled" instead of a traceback. Enter in the command palette runs the top match. The evidence drawer shows the handling marking its sources attached.
- Print / save PDF in the report dialog printed the raw Markdown, clipped to the visible page. The dialog now shows the report rendered (headings, tables, figures) and prints it as a normal multi-page document. Raw HTML in section text is escaped on the server and sanitised again in the page.
- The Report writer and other command results opened in a narrow fixed-width dialog. The dialog now has the same maximize (`z`) and pop-out (`Shift`+`Z`) controls as every pane; a popped-out result is handed to its window as shown, not re-run.
- The Campaign Timeline section showed source-reported first- and last-seen events with the indicator live (`drop.example.org first seen`); it is now defanged in Markdown like every other indicator.
- A pivot run no longer spends a request on IP to ASN when the local ASN database is not installed: the module reports that it is not ready, with the install hint, before the budget is charged.
- A neighbour a source reports (an IP a domain resolves to, a nameserver, the AS announcing an IP, an InternetDB hostname) is now stored as an explicit relationship. Before, the link lived in a one-value field on the neighbour, so an IP shared by two domains, or already in the workspace, lost all but the first link in the graph.
- In focus mode the keyboard hints no longer stretch down the indicator list, and the grouping menu reads "No grouping" rather than a second "Source order".
- Organisation input could reach the model through sections that derive from it without saying so (kill-chain telemetry, choke points, dwell times) and through gap lines; those sections now declare organisation provenance and withheld views drop their gaps. `workspace merge` no longer copies organisation input or its share-with-model consent into another workspace.
- The model's `preview_report` tool could reach the full `report` command and issue reports or write analyst-attributed text. It now accepts only a report type and is read-only.
- Defanging a URL value with no scheme (`host.example/path`) crashed the report and produced `hxxp[:]//` in the cockpit; both now defang the dots only. Non-HTTP schemes keep their name (`ftp[:]//`).
- ThreatFox, URLhaus, and MalwareBazaar failed with a raw "401 Unauthorized": abuse.ch now requires an Auth-Key. One stored key (`api_keys.abusech`, `PIVOTGLASS_ABUSECH_API_KEY`) is sent as the `Auth-Key` header to all three. Each service now has its own Configuration card with Enabled toggle, base URL, and a **Test** (POST where the API requires it). Without a key a hunt records them as not configured. URLhaus and MalwareBazaar requests use the documented form fields (#20).
- The connection-count histogram bins whole numbers instead of 0.1-wide slivers (#36). The coverage-similarity scatter colours points by indicator type from the same hues as the graph (#37).
- A dossier radar with fewer than three covered facets is shown as a compact coverage list; facet names read TTPs, not Ttps (#38).

### Added

- **v1.5.0 video series.** Five narrated films (about ten minutes) from actual captures of synthetic offline cases: Overview, Analyst walkthrough, PIVOT Glass, Visualize/Challenge/Report, and a new Report Writer film. Each has captions, a chaptered transcript, a poster, an edit manifest, and a caption-enabled player, under `docs/media/series-v1.5.0/`. The score comes from the cockpit's own music engine. README, Quick Start, User Guide, and the documentation index now link these films; the v1.0.0 series and tour remain as published history.
- The cockpit's theme music develops over a session instead of replaying one 15–35 second loop. Each cycle is a section (statement, variation, build, peak, breakdown, bridge, rest, coda, arrival) in roughly four-minute arcs that rotate and move between key areas, prepared by a pivot and approach chord; no exact repeat for 22–30 minutes. The phase is audible in every theme: idle leaves room (half-time, no hats, regular rests), investigating drives forward, caution holds tension without alarm, and a finished investigation resolves on the tonic before settling. Melodies land on chord tones, the pad voice-leads with tied notes, and a counter-line moves against the melody. Hats, note density and high register have per-theme budgets enforced by tests; synthesis has real vibrato, gentler filter sweeps, a lighter compressor that the drums bypass, and a darker reverb. The calm themes now sit about 3 dB under the others rather than 12. `web/scripts/render_music_review.py` renders any theme and phase to WAV through the real engine for listening review.
- `pivot <indicator> [depth:1-3] [budget:1-200]` runs a bounded multi-hop pivot in the web cockpit, the cyberdeck and the classic REPL through one authority: breadth first over the modules subscribed to each indicator type, every request gated by the pivot policy and counted against the analyst's budget (default depth 1, 20 requests), steerable with `pivot stop|skip|focus|unfocus|add|status`, every skip and rejection recorded with its reason, and evidence stored exactly as for a one-hop enrichment with no autopivot run underneath (#22).
- Cluster suggestions from shared pivot values: the same TLS certificate or ASN plus JARM (strong), an identical nameserver set (moderate), or the same registrar within a 14-day registration window (weak), read from every source's observations. The analyst accepts (a cluster tag whose note records the shared values) or rejects with a reason (a ledger judgment, so it is not offered again). `cluster suggest|accept|reject` in every interface and under Investigate → Indicators (#30).
- The Threat Hunting Package lists the ATT&CK data components that can observe each mapped technique, derived as ATT&CK 19.2 models detection (detection strategy → analytics → data components), when the pinned ATT&CK content is installed; otherwise it says so.
- Keyless infrastructure pivots: live DNS records (A, AAAA, NS, MX, TXT, CNAME) over DNS-over-HTTPS through a public resolver, never from the operator host (`osint/dns_doh`), and IP to ASN, AS organisation, and prefix from the local DB-IP database (`osint/ip_asn`). Resolved addresses, nameservers, mail exchangers, CNAME targets, and the AS are pivotable observations, and the graph now links RDAP and passive-DNS nameservers and resolutions to the queried name (#21).
- **Attack path lanes** visualization: tagged indicators placed in the 14 ATT&CK tactic lanes (TA0043 to TA0040) by tactic tag, by technique tag through the installed ATT&CK content, or, marked as inferred, by role tag; empty lanes stay visible and unresolved technique tags are listed as not placed. The tactic tag dimension now accepts technique IDs such as `T1071.001`, typed bare in the tag palette (#31).
- Focus mode renders an email's HTML part through the same allowlist sanitizer and sandboxed frame as HTML reports, with the headers shown above it. A message with plain-text and HTML versions shows both, labelled, in message order, so indicator anchoring stays exact; tracking images are never fetched. The text and HTML extraction and the rendering share one walk over the message parts (#28).
- Focus-mode triage at a glance: each row shows first seen in the workspace and the observing source; `is:new` and `is:known` filter terms; sorts by new first, first seen and value as well as source order; and **Pivot N new** queues every listed indicator not yet in the workspace. Documentation, private, loopback and other special-purpose addresses and reserved domains (RFC 2606/6761, including URLs and email addresses) are now labelled *Reserved or special-purpose value*, as context that is never offered for set-aside (#29).
- Focus mode exports the filtered list with `e` or the Export button: CSV (defanged or live values) with role, tactic, cluster and other tags, source document, observing sources and first-seen time, or a validated STIX 2.1 bundle that keeps real values. Spreadsheet formula prefixes are neutralised. Indicator context now reports `first_seen`, the earliest evidence observation (#33).
- The evidence drawer lists the analyst notes on an indicator and stays open after saving one. Graph node notes and drawer notes go through one store keyed by the indicator, so a note added in either place appears in both; a note must attach to an indicator stored in the workspace and is at most 4,000 characters. Existing notes already used that key and needed no migration (#40).
- The graph draws five or more same-type nodes whose only connection is the same hub as one bundle node ("47 IPv4") that expands on click, so large analyst groups and resolution pools no longer flood the canvas. Selected, pinned and filter-matched nodes always draw on their own; counts and the accessible inventory stay exact. CVE nodes now have a label and colour (#41).
- Vulnerability sources, all keyless: CISA Known Exploited Vulnerabilities (`cti/cisa_kev`, one cached catalog fetch per 6 hours; a CVE not in the catalog still records *checked, not listed in version X*), FIRST EPSS (`cti/first_epss`, score, percentile, model date), and NVD CVE API 2.0 (`cti/nvd_cve`, description, CVSS 2.0/3.x/4.0 by source, CWEs, affected versions, references; limited to 5 requests per 30 seconds process-wide, with 403/429/503 reported as rate limited). A CVE is now an indicator type; CVEs reported by Shodan InternetDB or the Shodan host module pivot to all three. Each CVE is one workspace object whose fields merge across sources, with every source's answer kept as its own evidence observation (#58).
- A Priority Intelligence Requirement on every investigation: a category (threat actor and campaign, TTPs, brand and footprint, vulnerability, third-party, geopolitical, strategic and M&A) and a tier (tactical, operational, strategic). The category adds the stop conditions that define an answer and states honestly how well Pivotglass collection can serve it. The notebook panel, Pursuit Brief, and report show a deterministic verdict: Answered, Partially answered, or Not answered by available collection. `analysis pir` in every interface. Workspace schema v14 adds the two fields; existing investigations read "unspecified" (#60).
- A report system. Reports are assembled from elements that each state their provenance (evidence, method, analyst, model draft, organisation input); report types are validated YAML definitions. Every report carries one header contract (ID, version, DRAFT/FINAL, TLP 2.0, PAP, audience, requirement, validity, producer, Admiralty-rated sources), states Complete or Incomplete, and ends with Gaps and Limitations and Sources. Renders as Markdown (defanged), JSON and STIX 2.1 with the official TLP 2.0 marking definitions. `report issue` records an immutable, hashed, versioned issue with a revision history; `report history` and `report open` read issues back. The cockpit report dialog has a type, format and marking picker. Workspace schema v15 adds `report_issues` (#50, #51).
- Eighteen CTI report types defined from the starting templates, rewritten: Executive Threat Briefing, Strategic Threat Landscape, Threat-Informed Risk Assessment, Threat Activity Alert, Campaign and Intrusion Analysis, Vulnerability Exploitation Brief, Threat Actor Profile, Diamond Model, ACH Attribution Matrix, Actor Capability Radar, Infrastructure Clustering Graph, Kill Chain Mapping, ATT&CK Navigator Layer, Attack Graph and Tree, Forensic Intrusion Timeline, Threat Hunting Package, Detection Signature Bundle, and Defensive Coverage Assessment. Each states its purpose, audience, tier, default marking, validity, formats and sections with provenance and guidance; each file names the template it replaces and what changed. A type whose sections are not built yet is listed but will not render. The reference in `docs/reports/` is generated from the definitions and checked for drift. PIR suggestions now show report titles (#52).
- Every report type has a generated worked example in `docs/reports/examples/`, built from the synthetic test workspace with reserved values only and checked for drift. ACH rows, graph edges and Diamond events are now ordered by what the reader sees, so the same workspace always yields the same report (#52).
- Defensive Coverage Assessment now builds, so all 18 report types do: techniques in scope (observed or in the control inventory), coverage gaps derived by the stated rule from the strongest control per technique, and an emulation plan that cites Atomic Red Team tests by GUID from a pinned, hash-verified index (commit 04a53f01, MIT) that the operator installs (#57).
- Executive Threat Briefing, Strategic Threat Landscape and Forecast, and Threat-Informed Risk Assessment now build. Analysts record the BLUF, overview, trends and period with `report write`, the overall risk with separate severity and confidence (`report risk`), most-likely, worst and best scenarios with ICD 203 likelihood, impact and signposts (`report scenario`), and risk scenarios with current control status, recommended control and residual risk (`report risk-scenario`). Sector targeting is marked against our profile; the attack surface lists open ports and known vulnerabilities collected for the external assets we own (`external_assets` in the profile); the actor matrix adds intent to target us (`intent` claim) and mean rubric capability (#53).
- Cyber Kill Chain Mapping, ATT&CK Navigator Layer, Attack Graph and Tree, and Forensic Intrusion Timeline now build. Kill-chain control status is recorded per phase (`report control <phase> <status> | <basis>`) from the shared vocabulary. The Navigator layer targets ATT&CK 19.2, Navigator 5.3.2 and layer 4.5, scores each technique by independent sources and uses one gradient. The attack tree honours AND/OR gates from the environment model and computes choke points as the share of ways to the objective each node severs (Mermaid download marks AND gates and assumed steps). Dwell time and time to contain come from telemetry marked `first-malicious`, `detection` and `containment` (#56).
- Organisation input: `org import` a YAML or JSON file with the organisation profile (industry, regions, technology, critical assets, vendors, capability benchmark), control inventory (visibility, alerting and prevention per technique, with last test) and environment model (entry points, assets, objective, AND/OR gates); `org telemetry` imports host and network events normalised to UTC. Everything is validated on import and stored append-only per workspace (schema v16). New sections read it: scope and assets, organisational exposure (our sectors, our technology versions against NVD ranges and KEV, our control gaps), control coverage, defence benchmark, objective, and forensic timeline. The Vulnerability Exploitation Brief now builds. Organisation input is withheld from the model unless `org share-with-model on` (#59).
- Threat Hunting Package and Detection Signature Bundle now build. Sigma, Suricata and SPL/KQL/EQL are generated from the indicators suitable for blocking; Sigma stays `experimental` until a passed validation is recorded, Suricata sids are stable and in the local range, and YARA comes only from analyst-supplied sample strings (`report yara`). `report validate`, `report outcome` and `report write` record tests, hunt results (negative ones included) and hunt text. Rule files download as `.sigma.yml`, `.rules` and `.yar`. The Pyramid of Pain places hashes, addresses, domains, URLs, tools and mapped techniques (#57).
- Threat Activity Alert and Campaign and Intrusion Analysis Report now build. Analysts write the threat summary, narrative and mechanism with `report write <section> | <text>`, set severity with `report severity <level> | <reason>`, and add owned, dated recommendations with `report recommend`; each is a ledger record with its author. The alert's indicator table shows role and tactic tags, source count and a suggested expiry, and leaves out indicators tagged benign, victim, hosting or false positive; triage steps are generated from the remaining indicator types. The campaign timeline uses dates reported by sources, not collection times; the narrative lists each kill-chain phase and marks the unobserved ones. The vulnerability sections (metadata, exploitation status, adoption, mechanism, patching) read the CISA KEV, EPSS and NVD records, and "not in KEV" is never reported as "not exploited"; the Vulnerability Exploitation Brief waits only for organisation exposure (#59) (#54).
- Five analytical report types now build: Threat Actor Profile, Diamond Model Intrusion Analysis, ACH Attribution Matrix, Actor Capability Radar, and Infrastructure Clustering Graph. Actor sections read structured analyst claims (`actor:<name>` with predicates such as `alias`, `motivation`, `capability:<axis>`). The ACH matrix comes from recorded evidence links, with diagnosticity from the spread of scores, a weighted inconsistency tally and a sensitivity check. Diamond events group mappings that share evidence; activity threads link events that share a vertex value. Capability scores use a five-level rubric per axis. The infrastructure graph gives each connection its truth class, time bounds and evidence, draws cluster boundaries, and ranks pivot points. Diamond and graph types also render as Mermaid (#55).
- One report contract module owns the shared vocabularies: ICD 203 likelihood and confidence (reused from the analytic ledger), TLP 2.0, PAP, Admiralty source ratings, severity, control status, and a stated rule that derives coverage-gap status. Examples are checked against RFC 2606/5737/3849 reserved values (#51).
- Reports draw their figures. Each graph-shaped section is followed by a Mermaid figure built only from that section's content: the attack graph (entry points, objectives, observed and assumed steps, choke points), the relationship graph, Diamond events and threads, the kill chain by control status, historical, campaign, intrusion and collection timelines, heatmaps for ATT&CK techniques by tactic, the Navigator layer, the ACH matrix and control coverage, the capability radar, indicators by type, and the Pyramid of Pain. Indicators are defanged as in the text; values a figure cannot show truthfully, such as an unscored capability axis, are named in the caption rather than drawn as zero. The figures travel in the Markdown, so any Mermaid-aware viewer draws them.
- `pivotglass config show|set|check|enable|disable|repair` from the terminal, using the same authority as the cockpit's config command. `config set <service>` prompts for the key without echoing it and never takes it as an argument (#19).

### Changed

- Evidence owns the main area at full width, as Visualize already did, instead of an inspector beside Activity, and shows the nine dossier dimensions as a readable list instead of the hex grid. Investigate gains a persistent indicator table grouped by cluster or role, and an ACH line with the hypothesis count, the least inconsistent hypothesis and the strongest disconfirming item, one click from the full matrix; it reuses the report's ACH computation (#32).
- The terminal UI uses plain panel labels (Command, Status, Hunt status) instead of per-persona vehicle and HUD names such as "ORBITAL ARRAY" or "TACTICAL HUD". Personas keep their voice, colours, pursuit titles and rail glyphs. The mode payload's `cockpit` object now carries only the two rail glyphs (#34).
- Every "key not configured" message names commands that exist: Configuration, `pivotglass config set <key>`, or the `PIVOTGLASS_*` variable, from one helper. The messages that named `pivotglass config setup` and `config set api_keys.<x> <key>` are gone; a test fails if source text names a config subcommand the CLI does not accept. The LLM-provider hint names the real `PIVOTGLASS_<PROVIDER>_API_KEY` variables, and a broken `config.toml` hint says to move the file aside (#19).
- Provenance is a dense timeline, one row per event, with details on demand (#39).
- The dossier report is now the **Investigation Report** type of the report system, with the same content plus the shared header, provenance per section, Gaps and Limitations, and Sources. `core/dossier_report.py` is removed. The LLM tool `generate_dossier_report` is now the read-only `preview_report(report_type)`; issuing stays an analyst command (#50).
- `core/module_credentials.py` is now `core/module_config.py`.
- `autopivot on` now starts a depth-1 pivot run after each enrichment that returns results, seeded with those results and fully gated, instead of the event-bus cascade. Its budget is `auto_pivot_policy.max_per_cascade` per enrichment within `max_per_session`; it stores every hop as evidence, records `auto_pivoted` trail entries, shows in `pivot status` and stops with `pivot stop`. The `dry_run` option is a plan-only run that executes nothing. `core/event_bus.py` is removed; `DEFAULT_SUBSCRIPTIONS` lives in `modules/pivoting/subscriptions.py`; tool results carry `autopivot` instead of `cascade_results`/`cascade_count`.
- Indicators you type as pivot seeds (`pivot <indicator>`, `pivot add`) skip the top-1k popularity and confidence gates, so `pivot google.com` now queries it; private, loopback, link-local and reserved values are still refused. Each decision records "analyst-named seed; popularity gate not applied".
- The dossier-aware ranking now orders every pivot run's frontier within each depth; decisions carry `dossier_weight`.
- In the cyberdeck a bare `stop|focus|add|skip` steers the running battery, otherwise the active pivot run, and says so when neither is running; `pivot <verb>` always steers the pivot run and no longer waits behind a model turn.

## [1.4.1] - 2026-11-21

### Security

- The AI error explainer took only the endpoint from the provider configuration, not its key guard. With a local or OpenAI-compatible endpoint, no stored key, and `OPENAI_API_KEY` in the environment, explaining an error could send that OpenAI key to the named endpoint. It now applies the same key and endpoint settings as every other model call. Introduced in 1.4.0 (#42).

## [1.4.0] - 2026-11-21

### Added

- Every AI provider and intelligence service shows its API base URL in Configuration and accepts an override for an API gateway or proxy. The override applies to the credential test, model list, enrichment lookups, and model calls (#42).
- Provider entries for Azure OpenAI / AI Foundry, any OpenAI-compatible endpoint, and a local OpenAI-compatible server (LM Studio, MLX, llama.cpp) (#43).
- Local IP geolocation: every public IP shows a flag, country, city, and ASN in the coverage matrix, graph, and evidence drawer, from DB-IP Lite databases downloaded on request in Configuration. No case IP leaves the machine to be located (#44).
- Known-good recognition: public resolvers, revocation servers, empty-file and other false-positive hashes, research scanners, and shared cloud, CDN, shortener and dynamic-DNS infrastructure are labelled offline from a bundled MISP warninglist subset (CC0), with the list and version, in focus mode, the coverage matrix, the graph, and the evidence drawer. Known-good and scanner matches can be set aside (tagged *Benign / noise*) one at a time or for a whole source; shared infrastructure and sinkholes are context only (#45).
- AI-proposed hypotheses (the Dossier's puzzle pieces): **Propose with AI** in the Workbench asks the configured model for up to four competing hypotheses, each citing the observations that support or contradict it and naming the missing pieces to check next. Citations are validated against the brief the model received; anything uncited or fabricated is dropped. Proposals are inference until the analyst retains one, which turns its citations into evidence links. Missing pieces become collection requirements awaiting review. The Dossier shows retained hypotheses and pending proposals (#47).
- Keyless context sources, each a module with its own base URL, Enabled toggle, and reachability test in Configuration (#46): Mnemonic passive DNS (`osint/mnemonic_pdns`, resolutions with first/last seen), Shodan InternetDB (`osint/shodan_internetdb`, ports, hostnames, CPEs, tags, CVEs), SANS ISC (`osint/sans_isc`, DShield reports and feed membership), RDAP (`osint/rdap`, registration dates, registrar, nameservers, IP network ownership; no personal contact data), and the Wayback Machine (`osint/wayback`, first/last capture and capture months). "No data" answers (InternetDB and RDAP 404, an empty passive DNS or archive result) record nothing instead of failing; quota answers (HTTP 429, Mnemonic's 402) are reported as rate limits.
- CIRCL hashlookup (`cti/hashlookup`): a known file (NSRL and other known-software sets) is context, not a verdict. A hash in no set records nothing (#45).

### Changed

- The built-in local model is `ollama/qwen3.5:9b`; `qwen2.5:8b` was never a published tag. Documentation examples no longer name retired models (#43).
- LiteLLM 1.103.5 (from 1.84.0) so current Claude, OpenAI, and Gemini models carry capability and cost metadata. It adds boto3 as a dependency. `uv.lock` records a 2026-11-07 resolution cut-off so new packages are at least two weeks old.
- Attention: acknowledged records leave the list (a toggle shows them), **Acknowledge all** clears the queue, and each record offers **Open** for its indicator and for each indicator it found, named by value.
- Coverage-matrix row hover shows only the location (with source and date) and the dimensions that still lack evidence.

### Fixed

- File evidence that carries several hashes (MalwareBazaar, CIRCL hashlookup) could not be stored: the STIX conversion passed `hashes` twice and raised `TypeError`. The supplied hashes are now merged with the queried one.
- OpenAI-style custom endpoints could fall back to `OPENAI_API_KEY` and send it to a gateway the analyst named; each now has its own key with no vendor fallback.
- **Acknowledge** in Attention did nothing: event ids contain `:` and arrived percent-encoded, so the server never matched them, and the failure was silent.
- Dragging a relationship-graph node after panning or zooming made it jump away from the pointer.
- The GreyNoise credential test returned "Unexpected status 404". It queried 8.8.8.8 on the Community API, which returns 404 for any IP not seen scanning; it now uses `/ping`, which checks the key.

### Removed

- PassiveTotal / RiskIQ integration: the service no longer responds.

## [1.3.0] - 2026-11-19

### Added

- Visualize is canvas-first. One header row holds Graph, Coverage, and Provenance tabs with record counts plus a single list of every view (empty views last, marked "no data"); the question is the headline; the visualization fills the rest of the window and refits on resize.
- Relationship graph: node colour is indicator type and node size is degree, so hubs are the first thing the eye meets; only hubs, the selection, and the hovered node are labelled; hovering brightens a node's neighbourhood and dims the rest; zoom moves positions without shrinking text; a fit-to-view control; an **Analyst groups** toggle; layouts moved into a **Layouts** menu; legend and zoom float on the canvas.
- Graph inspector docked beside the canvas: **Open evidence**, pin, collapse, the node's saved analyst notes with an add-note box (`Command/Control+Enter` saves), and **Rename on this graph** behind a disclosure.
- The indicator evidence drawer can be maximized in place or popped out into its own window (`?solo=evidence&ref=…`).
- Standard icon controls for maximize, restore, pop out, collapse, close, zoom, fit, undo, and redo, from one icon authority (`web/app/icons.tsx`), each with an accessible name and tooltip.
- Indicator focus mode. Opening, dropping, or pasting a source opens it full
  screen with its indicator list beside the rendered source. The focused
  indicator is highlighted and scrolled into view, and every later occurrence
  of a known indicator is marked. Keyboard: `j`/`k` move, `n`/`p` mention,
  `space` select, `a` admit, `t` tag, `g` group, `/` filter, `v` rendered or
  text view, `Enter` prepare investigation, `Esc` close.
- Details on demand. Hovering an indicator shows a translucent card with what
  the case already knows (entity, relationships, observing sources, other
  stored sources, tags, last investigation) and what this source shows
  (structural derivations, nearby indicators labelled "position only"). The
  card is backed by one batch indicator-context endpoint.
- Multidimensional indicator tags: infrastructure role, ATT&CK tactic,
  cluster, and review status. Tags follow the indicator across sources and
  through admission, can be grouped and filtered, and are exported and merged
  with the workspace. Grouping by ATT&CK tactic orders indicators along the
  attack path.
- Safe rendered previews of HTML, Markdown, and PDF sources. HTML and
  Markdown are rebuilt from an allowlist and shown in a sandboxed frame that
  cannot run script. PDF pages are drawn by pdf.js.
- PDF text extraction with page markers. PDFs now yield indicator candidates.
  Pages without a text layer are named.
- Paste text or an indicator list directly as a source.
- REPL `show modules` and `exit`.
- **Menu** moves to the top left and opens as a drawer. Section headings are
  plain labels; every action is a bordered button, and the selected option in
  each choice group is filled and ticked.
- View controls under **Menu → View**: width (Column, Wide, Full), text size
  (four steps that scale every label and value, including the rendered source),
  and density. Keys: `\` cycles width, `+` and `−` change text size. One
  versioned preference replaces the earlier reading setting, which migrates.
- Every pane can be maximized in place (`z`, Esc restores) or popped out into
  its own window (`Shift`+`Z`). A maximized Sources pane is a full-height
  paste area.
- Copy from focus mode: `c` copies the focused indicator, `y` copies the
  selection defanged, `Y` exactly as stored. Defanging matches the server's
  export rule, checked against shared test cases.

### Changed

- The mini-game menu item is named **Diversion** (it was "Themes").
- Pane title controls are icons instead of the words Maximize, Pop out, and Hide.
- Provenance timestamps show to the second; the full value is on hover.
- Intake is one step: preview opens focus mode, and admitting stores the
  source and the selected indicators together. Intake sits directly under the
  command field.
- Removed slogan text from the cockpit masthead and footer. The masthead is
  one bar: name, workspace, the three tabs, status, Menu, and Help.
- Interface cleanup from an eight-lens critique (see
  `docs/plans/V1.3.0_UI_CRITIQUE.md`). Every interface size is a rem token,
  so nothing renders below 12 px at the standard size. Caps, letter-spacing,
  and monospace are now reserved for the wordmark, values, and keycaps,
  including in the workbench, help, configuration, and visualizations. Pane,
  tab, and menu labels share one vocabulary. Wide screens show Sources and
  Next step beside Activity.
- The Pursuit Brief is now the compact **Next step** pane: one action, with
  progress, open work, and recent change on demand. A **Guidance** chip marks
  it as workflow guidance rather than evidence.
- Guidance no longer opens unasked or blurs the page. New installations start
  at Expert guidance; a one-line **Show me how** offer stays in the empty
  Activity pane.
- Motion defaults to Reduced (no flicker, fog, or glow), and narration
  defaults to Brief. Character personas keep their voice and artwork but no
  longer skew or rotate panes.
- An enrichment whose service has no configured credential is recorded as
  skipped, **not configured**. It no longer counts as a failure or raises
  attention. A configured key that is rejected remains a source fault.
- Workspace schema v13 adds `indicator_tag_events`. The export format and the
  supported migration range now derive from the schema version.
- Next.js 16.4.5 and `source-map-js` 1.2.2 resolve build-environment
  advisories. See `docs/WEB_SUPPLY_CHAIN.md`.
- The data-safety boundary now covers sanitized source markup and PDF bytes
  in the browser. See `docs/DATA_SAFETY.md`.

### Fixed

- Saving a graph node note looked like it did nothing: the wide box under "Presentation label" read as the note field, the real note box was a narrow one beside it, and a saved note was never shown again.
- The relationship graph was drawn on a fixed 760×430 canvas letterboxed into the pane, with nodes clamped into rows along its edges and labels overprinting one another.
- The 48 drawn graph nodes were all one type (degree ties broken alphabetically); they are now dealt round-robin by type after hubs.
- **Open evidence** on an analyst promotion group node raised "unknown evidence reference", and the note box beneath it returned 404. Graph nodes now carry an `evidence` flag from the server; group nodes show neither and say they are analyst bookkeeping.
- On wide panes the graph settled into a central disc and left most of the width empty. The layout now follows the canvas's aspect ratio.
- Graph labels overprinted each other around hubs. Labels are placed right, left, above, or below their node to avoid other labels; the selection, the hovered node, and the three largest hubs are always named.
- The coverage matrix, provenance trail, and hierarchy were capped at 420–600 px regardless of window height; URLs in the coverage matrix broke mid-hostname.
- The evidence drawer could render under the masthead.
- crt.sh results no longer store email addresses, certificate labels, or case
  and trailing-dot duplicates as `domain-name` observations.
- An unreadable PDF is stored as partial source evidence instead of failing
  ingestion.
- Starting an investigation validates the target before recording a pivot
  trail event.
- The REPL `hunt` result names a real pivot action.
- The Activity pane no longer renders blank: it had deferred its own
  rendering (`content-visibility`) behind a 720 px placeholder.
- Escape closes the menu. Command suggestions appear only while typing.
- A long stored-source name no longer widens the Sources column and hides its
  controls behind Activity. Grid panes now shrink to their column, and source
  rows truncate the name with the full value on hover.
- Pane headers wrap their controls at large text instead of clipping them;
  graph node types no longer overprint their labels; dossier dimensions are
  readable tiles; the menu's text-size options fit at every size.
- The web cockpit ships a local favicon (no more 404 on every load) (#35).

### Removed

- The twelve "recent indicator" rows with Queue buttons under every visualization (queueing remains in the evidence drawer), the duplicated "Question" labels, the "12 evidence views" count, and the empty selection placeholder under the coverage matrix.
- The unused synchronous web investigation path, which returned undecoded
  diagnostic markers. All surfaces use the streaming investigation path.
- The DECK button (it duplicated More), the keyboard-focus pill, the footer
  Help link, the always-on command hint, the "Novice practice" band, and the
  "Awaiting target lock" art.

## [1.2.0] - 2026-09-30

### Added

- Shodan DNS domain lookup is a separate, bounded pivot with source record
  times, optional history, and a visible query-credit warning.
- URLScan can now search up to ten existing scans for a domain or IPv4 address
  without submitting a new scan. Returned scan IDs and times remain visible.
- URLScan submission accepts an optional scan country and up to ten analyst
  tags, matching the current provider API. The existing unlisted visibility
  default and explicit submission path remain in place.
- URLScan and Shodan DNS observations have source-labelled evidence summaries;
  existing scan IDs, observation times, and DNS record times are visible.

### Fixed

- Credential checks preserve existing URL query parameters. An empty `params`
  argument had silently removed Shodan's API key and AbuseIPDB's test IP,
  producing false HTTP 401 and 422 failures. AbuseIPDB now uses a known
  accepted example IP for its `/check` test; analyst lookups remain unchanged.
- OTX now routes IPv6 indicators to the IPv6 endpoint and records related IPv6
  addresses with the correct STIX type. The module no longer advertises URL and
  file-hash support that it does not implement.
- URLScan polling derives its destination from the returned scan UUID instead
  of following a response-supplied URL with the analyst's API key.

## [1.1.0] - 2026-09-30

### Fixed

- Saving an intelligence-service credential now persists the operator-entered
  value even when its immediate access test fails or the provider is unreachable.
  The test result remains separate from the save result; disabled services stay
  disabled until explicitly enabled.
- VirusTotal and URLScan credential tests use documented API endpoints. Network
  test failures no longer echo exception text that may contain credential-bearing
  URLs. HTTP 403 and 429 results no longer claim a bad or verified key without
  proof. Disabled-service failures provide an actionable configuration message.
- The Configuration interface explains the save, test, and enable steps.
  Per-field masked presence labels show what is stored without returning secret
  values or lengths to the browser, and TEST reuses stored values when inputs
  are blank.
- HIBP validation now checks an authenticated endpoint with a required user
  agent instead of treating its public breach catalogue as proof of access.
- Censys Platform configuration accepts an optional organization ID alongside
  the required PAT and sends both through the test and host-lookup paths. This
  lets organization accounts use their entitled API access while Free accounts
  continue to use PAT-only access.

## [1.0.0] - 2026-09-29

The owner approved the bounded local, single-analyst investigation scope after
the final assurance review. The v0.9.9 work was a release candidate and is
published here as v1.0.0; external integrations and additional intake formats
retain their documented preview or deferred status.

### Documentation and enablement

- Added four faster Descript-narrated films: Overview, Analyst Walkthrough, PIVOT Glass, and Visualization/Reporting. Actual captures, aligned captions, transcripts and original procedural music are preserved with edit/score manifests.
- Added original Digital Looking Glass wordmark and transparent portal emblem.
- Reports now retain structured technique inputs and outputs, safely fenced as JSON, while preserving pending analyst disposition and distinguishing authored analysis from evidence.


- Completed the documentation and demonstration work left open at the v0.9.8
  publication checkpoint. Rewrote the product landing story and documentation
  routes, made the first investigation offline before provider configuration,
  and added executable scientific-method practice, experienced workflows,
  correction/recovery, and a reviewable handoff checklist.
- Replaced historical screenshots in current guides with actual v0.9.9
  synthetic-case captures. Added a five-minute tour using Descript’s Jesse neural
  voice, actual speech chapter timing, readable external captions, a poster,
  transcript, and public source captures. Owner listening review remains open.
- Added implementation, infrastructure, operations and maintenance guides with
  local deployment boundaries, stopped-copy backup and restore verification,
  task ownership and cadence, deliberate collection, and automation limits.
- Added audience-specific elevator pitches, product and website copy, and
  LinkedIn, Mastodon, and Signal drafts. Repository copy does not publish posts
  or change a website; external publication remains a separate owner action.
- Reconciled the original v0.9.8 and v0.9.9 requests in a completion matrix,
  separating delivered artifacts, current qualification, and public release
  readback from the later owner-approved v1.0.0 assurance pass.

### Added

- Added **SAVE MARKDOWN** beside report **PRINT / SAVE PDF**, downloading the
  exact generated report text with a safe workspace/version filename.
- Exposed analyst evidence linking through the browser and full-screen terminal:
  `analysis link` validates existing observation/assertion and target ledger
  IDs, records a supports/contradicts stance with a required rationale, and
  returns a receipt. Linking does not run collection, create observations,
  accept a hypothesis, or change confidence.

### Fixed

- Render report file indicators as their preferred hashes or names instead of
  internal object IDs, and replace internal-tool empty-state suggestions with
  actual operator commands.
- Handle promotion-group references in relationship-degree summaries without
  indexing them as stored indicators, preventing a joint-admission graph from
  failing during state refresh. Group markers are excluded from indicator
  histogram rows; explicit membership edges count for their stored-entity endpoints.

## [0.9.8] - 2026-09-27

- Patch locked Python and browser dependencies following advisory audits; repeat
  qualification against the updated locks.

### Release preparation

- Renamed the command, distribution, Python package, plugin namespace, and
  configuration environment to Pivotglass; explicit stopped-home migration
  preserves prior data and legacy serialized provenance remains readable.
- Reworked the Markdown story, task guides, architecture diagrams, scientific
  process, SAT walkthroughs, visualization examples, and analyst learning path
  through experienced-analysis and newcomer editorial review roles.
- Organized dated release records under `docs/releases/`, detailed planning under
  `docs/plans/`, and the generated decision registry under `docs/development/`.
- Added navigation/anchor checks and migration/CLI regression coverage; ran every
  Python and browser test and recorded exact release qualification results.
- Updated pinned Next.js, sharp, and browser-mapping dependencies after current
  advisory checks; preserved exact dependency lock and signature verification.
- Recorded the owner-directed 0.9.9 enablement scope and the separate final quality
  pass and owner approval required before version 1.0.0.

### Added

- Novice investigative-question Q&A with provenance coaching, explicit unknowns,
  editable questions, individual notebook saves, workspace-scoped local drafts,
  reflection, and rotating OJT practice lessons. Guidance levels now change only
  by analyst choice; participation counts do not imply expertise.

### Fixed

- Synchronized Code Rain's fast violin and glass-harp parts with its percussion;
  late browser scheduling skips missed attacks and drums bypass melodic reverb.

- Wrapped full indicator values in evidence, queue, candidate, coverage, and graph displays.
- Separated intake search/sort controls from selection and admission actions.

- Restored command/deck focus after interacting with Investigation Activity;
  the DECK menu now remains above cockpit panes.
- Added persistent-source review so stored documents can be reopened, checked,
  and used for later candidate admission without duplicate storage.
- Display the complete source SHA-256 in the library and review panel.
- Centered command-result, evidence-detail, and utilities dialogs in the
  visible viewport, with bounded internal scrolling for long content.

### Added

- Developed original yearning strings for Code Rain, occasional spacious organ
  interludes for Deep Orbit, organ and detuned pub piano for Sleuth, and martial
  synth/dance/drum gestures for Ironclad; preserved the approved Analyst and Nightgrid.

- Refined Nightgrid with 1980s new-wave synths and a rave build, Analyst with
  quieter ambient EDM, and Rascal with original comic accordion and bassoon fills.

- Added a direct provenance history graph and persisted analyst promotion groups,
  shown as analyst-grouped edges without claiming observed threat relationships.
- Reworked Nightgrid and Code Rain with electronic synth voices and dance drums;
  made Deep Orbit sparse and quieter with radar pings and low drones.

- Deterministic defanging for common IP, URL, domain, and email spellings,
  while preserving raw spans and normalization notes.
- Export choices for preserving or defanging typed indicator values via
  `export FORMAT --defang yes|no`.
- Added candidate filtering and sorting, select-visible/select-all-matches,
  Shift-click range selection, and explicit removal from the admission set.
  Stored-source admission now returns a visible receipt instead of silently
  clearing the selection.
- Added filtering and sorting for stored sources, plus filtered, paginated
  multiselect when reviewing candidates from a saved source.
- Added optional AI-generated Advisor speech through an already configured
  OpenAI key, with device speech fallback and explicit disclosure in the UI.
- Replaced public character labels with Ironclad, Rascal, Sleuth, and Nightgrid;
  historical internal identifiers remain compatible.
- Gave Code Rain a four-on-floor kick, backbeat snare, offbeat accents, and
  synth-bass motion in its original procedural score.

## [0.9.7] — 2026-09-08

This patch release makes intake the first-class beginning of an investigation,
closes the candidate-to-entity admission gap, and introduces guidance that
reduces as each analyst becomes familiar with Pivotglass workflows.

### Added

- Added explicit larger-text and optional attention-spotlight preferences, plus
  **Quiet workspace** in Help and More. Quiet mode turns off presentation
  distractions without suppressing work, errors, or manual Help.
- Added visible report/export routes, candidate review pagination, library
  failure/retry feedback, and a post-admission indicator-to-command handoff.
- Added a documented mock usability review, distinct from real user research.

- Simplified the Indicator Constellation with readable dimension names,
  familiar shape-and-color coverage marks, source-labelled country flags,
  keyboard-accessible viewport tooltips, and stable details below the grid.
  Coverage remains explicitly separate from confidence and threat verdicts.

- Added explicit check-box selection for document and indicator-list candidates.
  The source may be stored by itself, or stored together with only the entities
  the analyst selected.
- Added stable preview-selection keys bound to source SHA-256, exact parser span,
  normalized value, extraction rule, and rule version. Tampered or stale
  selections fail before the source or any entity is stored.
- Added candidate admission through the existing STIX and immutable-observation
  authority, with document hash, parser transformation, raw-artifact reference,
  source-dependence group, and analyst pivot receipts.
- Added persisted Novice, Adept, and Expert guidance. New users receive a
  five-step walkthrough; unsolicited tips become less frequent after completed
  workflows and stop at Expert. Analysts can pin a level or reset the tutorial.
- Added optional delayed pointer/focus spotlight. It is off by default; pointer
  hovering never moves keyboard focus. Walkthrough highlighting remains separate
  and dismissible.

### Changed

- Utilities uses the shared modal focus trap and restores its opener on close.
  TUI Help fits the terminal, scrolls, and restores command/history position.
- Document writes validate the originating workspace before mutation, and late
  library responses cannot replace a newer workspace or ingestion result.
- Tutorial actions now locate the actual preview control and admitted indicators.

- Moved **Add indicators & reports** from Visualize into Investigate, immediately
  after the Pursuit Brief and alongside manual indicator entry.
- Preserved analyst-facing values for admitted vulnerabilities and ATT&CK
  techniques in the shared entity store.

### Safety

- Preview is non-persistent. Extracted strings remain candidates until explicit
  source admission and explicit selection.
- Candidate admission records the analyst's decision and provenance; it does
  not validate a report, assign maliciousness, create a threat relationship, or
  attribute an actor.
- Guidance and focus effects are presentation-only. They never change evidence,
  analytical confidence, or investigation state.

## [0.9.6] — 2026-09-07

This patch release completes the governed local-document workflow and makes
the investigation path visible without confusing navigation with threat
evidence. It also fixes the Constellation's embedded dark palette in Day mode.

### Added

- Added explicit **Ingest into workspace** after local preview. Admission
  verifies that the selected bytes still match the preview hash, then stores
  the content-addressed original, occurrence, parser and extraction receipts,
  exact-span entity candidates, and a visible admission receipt.
- Added a persistent, display-safe document library that survives browser
  refresh and application restart without returning original bytes to ordinary
  browser state.
- Added schema-v12 append-only pivot events and a **Chronological trail**
  visualization. `timeline pivots` provides the same workflow history in
  Pivotglass and the terminal interface.
- Projected admitted document occurrences and candidates into the governed
  layered investigation graph. Candidate/entity bridges require an exact
  normalized match to independently admitted evidence and remain explicitly
  non-validating.
- Added document metadata, receipts, candidates, and pivot history to portable
  workspace exports. Workspace merge now copies original document bytes only
  after verifying their content hash.

### Fixed

- Replaced the Constellation's hard-coded dark shell, headers, row labels, and
  cells with character-palette surfaces so all seven themes remain legible in
  Day and Night modes.
- Retained stable-size hover explanations and selection behavior so
  Constellation and Enrichment Activity rows do not redraw under the pointer.

### Safety

- Preview remains non-persistent. Admission is a separate explicit action.
- A stored candidate remains a text match—not an admitted entity, threat
  relationship, verdict, or attribution. A pivot edge records analyst workflow,
  not adversary activity.
- Workspace clear/delete removes admitted document records and managed source
  bytes only after exact confirmation. Migration backups and generated reports
  remain separately recoverable.

## [0.9.5] — 2026-09-06

This final pre-1.0 usability checkpoint joins bounded local document parsing
and temporary exact-location entity candidates in the browser, strengthens
hostile-input tests, and makes stable, preview, deferred, data-ownership, and
capacity boundaries explicit.

### Added

- Added `workspace learn <name>` across Pivotglass, TUI, chat, and basic
  console surfaces. It creates a source-marked, offline synthetic investigation
  spanning immutable provenance, connected evidence, competing hypotheses,
  confidence, likelihood, contradiction, gaps, report, export, restart, and
  file-level recovery without a key, model, account, or network request.
- Added a reproducible offline capacity receipt and a published local envelope
  for 5,000 stored entities, 1,000-node connected relationship views, bounded
  Constellation rows, document parsing, and exports.
- Added a focused failure/recovery contract for missing configuration,
  provider loss, retry, cooperative cancellation, stale browser assets,
  migration rejection, hostile documents, and preview-integration outages.
- Added a deterministic release-trust generator that inventories every exact
  Python and npm lockfile component into CycloneDX 1.5 and CSV, then binds the
  final wheel, source archive, and inventories with a SHA-256 manifest.
- Added an owner-key signing and clean public-readback ceremony plus clear
  supported-version and safe issue-reporting guidance. The private
  vulnerability-reporting route remains an explicit owner-approval gate.
- Added a frozen-candidate handoff that separates verified local receipts from
  owner decisions, external publication writes, and v1.0-only capabilities.
- Defined the tagged source checkout with `uv sync --frozen` as the single
  reproducible pre-1.0 installation. Wheel installation remains a verified
  package-compatibility path, but no longer implies exact lockfile resolution.
- Added temporary exact-location entity candidates to the browser document
  preview. Each candidate exposes raw and normalized value, type, line/column,
  character and UTF-8 byte span, and extraction rule/version.
- Added browser rendering bounds: extract at most 2,000 candidates and display
  the first 100 in a scrollable disclosure.
- Added hostile-input coverage for active HTML, external references, prompt
  injection text, archives/binary input, encrypted/ordinary PDF recognition,
  input/output exhaustion, oversized browser payloads, and filename traversal.
- Added compatibility/maturity, capacity, and data
  ownership/network/recovery documentation.
- Added current synthetic-data screenshots for the Pursuit Brief, scientific
  workbench, local document preview, compact-mobile layout, Investigation
  Constellation, relationship graph, configuration center, character themes,
  and deterministic report.
- Replaced the v0.7 walkthrough with a 2:02 v0.9.5 guided video using the
  offline learning workspace, current interface, English captions, accessible
  transcript, and the product's original Default, Sherlock, and Neuromancer
  scores.

### Fixed

- Stopped Enrichment Activity and Investigation Constellation rows from
  oscillating under the pointer. Hover explanations no longer insert layout
  content or repeatedly redraw while the pointer crosses text inside one cell;
  clicking still pins the detailed selection.
- Prevented harmless sub-second Git checkout timestamp skew from misclassifying
  the committed web export as stale while retaining detection of genuinely old
  assets.
- Added exact-confirmed workspace clear parity to Pivotglass and the full-screen
  terminal, and made every interface reject deletion of the active workspace.
- Restored focus to the exact overlay opener after Escape, including when a
  browser throttles animation frames in a background tab.
- Replaced the compositor-sensitive blurred scan band with a diffuse gradient
  fog treatment and disabled decorative compositor layers at phone widths.
- Kept the mobile command rail in document flow so it cannot cover the Pursuit
  Brief or hide the next analyst action.

### Safety

- Dense relationship views now degrade to a deterministic, disclosed subset
  instead of failing the cockpit. Omitted nodes and edges remain stored, their
  exact count is shown, and complete graph export remains available.
- All-provider-failure investigations now terminate as `failed`, not `empty`.
  Cancellation received during the final active enrichment now terminates as
  `cancelled` after the active call returns.
- Browser document and candidate preview remains temporary and local. It makes
  no model/network request and writes no file, receipt, evidence, entity,
  relationship, framework mapping, graph node, verdict, or attribution.
- Text that tells Pivotglass to ignore instructions remains source text; it is
  never interpreted as authority.
- Office parsing, archive expansion, OCR, PDF extraction, URL/RSS intake,
  persistent browser admission, portable document export/purge, live model
  proposal invocation, and stable SCOT/Synapse authority remain explicitly
  deferred or preview.

## [0.9.4] — 2026-08-31

This analytical-review release creates a durable boundary between extracted
source text, optional model/tool proposals, human disposition, framework
comparison, and materialized investigation truth.

### Added

- Added immutable entity, relationship, and behavior proposals that must cite
  one or more exact document entity candidates and carry their complete source
  spans.
- Added secret-safe model receipts containing provider/model identifiers and
  prompt/response SHA-256 digests without persisting raw model traffic.
- Added syntax-checked ATT&CK candidate references pinned to the current 19.2
  perspective. References remain visibly unverified until catalog and evidence
  mapping review occurs.
- Added explicit `unmatched_candidate_behavior` comparison state. An unmatched
  description is a candidate behavior or framework gap, not an automatically
  discovered TTP.
- Added append-only human proposal dispositions with reason, admitted evidence
  references, alternative explanations, formal confidence, and confidence
  rationale.

### Safety

- A model cannot disposition its own proposal. Acceptance requires an explicit
  human action, at least one real evidence-observation reference, at least one
  alternative explanation, and a formal confidence level with rationale.
- Proposal acceptance creates no STIX object, graph node, relationship,
  framework mapping, control deployment, external publication, or actor
  attribution.

## [0.9.3] — 2026-08-31

This longitudinal-analysis release makes document candidates reproducible and
graph-cluster change inspectable without promoting extraction or presentation
state into evidence.

### Added

- Added deterministic extraction for plain IPv4/IPv6 addresses, domains,
  HTTP(S) URLs, email addresses, MD5/SHA-1/SHA-256 values, CVE identifiers, and
  ATT&CK technique identifiers.
- Added exact occurrence and parser-receipt provenance, raw and normalized
  values, character and UTF-8 byte offsets, line and column, bounded context,
  rule/version, normalization notes, and candidate review state.
- Added idempotent extraction receipts and schema-v10 candidate persistence.
  Running the same extractor configuration against the same parser output
  reuses its receipt and creates no duplicate candidates.
- Added bounded evidence-cluster snapshots and exact longitudinal diffs for
  added, removed, reclassified, and cluster-membership changes.
- Added shared `graph snapshot list`, `graph snapshot capture <analyst>`, and
  `graph snapshot diff <before> <after>` commands.

### Safety

- Entity candidates create no STIX objects, evidence observations,
  relationships, graph nodes, verdicts, or attribution.
- Longitudinal output calls an edge a contradiction only when the governed
  graph contains an explicitly recorded contradiction relation. Other changes
  remain changes, not inferred conflict or confidence shifts.
- Snapshot size limits fail before writing a partial record.

## [0.9.2] — 2026-08-31

This evidence-organization release qualifies Flint 0.4 for Pivotglass's
question-first visualizations, makes admitted graph neighborhoods readable as
provenance-bearing clusters, and establishes a bounded document-preview path
without automatically changing investigation truth.

### Added

- Added stable evidence-cluster summaries over connected components of edges
  already admitted by the graph authority. Each summary exposes contributing
  entities and edges, truth classes, provenance diversity, observed times,
  mapped framework behavior, and Dossier gaps while explicitly refusing actor
  or campaign attribution.
- Added the shared `graph clusters` web/TUI command.
- Added schema-v9 document content, occurrence, and parser-receipt records plus
  a content-addressed local storage foundation with backup-first migration.
- Added a preview-only browser intake for text, Markdown, HTML, CSV, JSON,
  JSONL, RFC 5322 email, and recognized PDF input. It reports parsed, partial,
  failed, truncated, and skipped content and performs no evidence admission,
  entity extraction, relationship creation, model request, or network action.

### Changed

- Upgraded Microsoft Flint from 0.3.0 to exactly 0.4.0 after seeded intent
  comparison, dependency review, production build verification, and an
  isolated 0.3.0 rollback rehearsal.
- Made visualization choice and interpretation more explicit with one
  analyst-question selector, compact `Why this fits` and `How to read it`
  notes, exact plotted-data access, and a denser keyboard-operable
  Investigation Constellation.

### Safety

- Document parsing is local, bounded, and visibly distinct from evidence
  admission. Active HTML is not run; email attachments and unqualified PDF
  extraction are surfaced as skipped rather than silently omitted.
- Evidence clusters are navigation summaries over existing graph truth. They
  do not infer common control, campaign membership, actor identity, or
  confidence.

## [0.9.1] — 2026-08-30

This analyst-flow release makes the cockpit calm by default without removing
its expert capabilities. A deterministic Pursuit Brief now answers what is
being investigated, what changed, what remains unresolved, and which single
action would most reduce uncertainty. The interface keeps evidence,
inference, progress, and character atmosphere visibly separate.

### Added

- Added a Python-owned, read-only Pursuit Brief projection with one ranked next
  action, authoritative basis references, explicit permission class, and
  confirmation requirements. Polling the brief performs no enrichment, write,
  or network action.
- Added four separate progress measures for Dossier coverage, scientific
  lifecycle, active enrichment, and analyst review. Pivotglass does not blend
  them into a persuasive but ambiguous investigation score.
- Added first-view gap guidance for contradictions, pending reviews, failed or
  queued enrichment, weak Dossier dimensions, missing competing hypotheses,
  stop conditions, and recorded information requirements.
- Added unit and web-state coverage for empty, contradictory, failed,
  partially complete, and pending-review pursuits.
- Added deterministic reading guidance to every visualization intent. The
  selected view now names its chart family and explains both why it fits the
  analyst question and how to read it without overstating the data.

### Changed

- Reduced primary navigation to **Investigate**, **Evidence**, **Visualize**,
  and **More**. Configuration, status, commands, themes, badges, and display
  controls remain available under **More** and through keyboard commands.
- Made the focused single-column investigation flow the default for the new UX
  version. Evidence details open on demand; the complete Scientific Workbench
  remains one action away.
- Replaced global monospace presentation with a high-legibility system typeface
  for prose and controls while preserving monospace for indicators, commands,
  raw evidence, and technical values.
- Simplified visible labels and raised mobile body-copy size while retaining
  character atmosphere, semantic status colors, and every analytical
  capability.
- Compressed the Investigation Constellation into a dense Lite Brite matrix,
  kept search and sort visible, collapsed secondary filters, and added
  viewport-safe hover and keyboard-focus explainers for each Dossier dimension,
  coverage state, and exact evidence count.
- Bounded the Constellation vertically, added one-entry roving keyboard grid
  navigation and a persistent selected-peg marker, and moved pinned detail
  above the matrix.
- Replaced the multi-row visualization button wall with one analyst-question
  selector so the question, rationale, and evidence remain visually primary.

### Safety

- Next-action guidance is a deterministic projection, not evidence or an
  autonomous decision maker. Remote enrichment, analyst assertions,
  relationship creation, confidence changes, and external publication still
  require their existing explicit authorities and approvals.

## [0.9.0] — 2026-08-26

This early-availability minor release turns the 0.9 development line into a
coherent public checkpoint. It adds evidence-backed framework perspectives, an
editable two-layer investigation graph, question-first visual analysis, and
governed Synapse, SCOT4, go-roast, and Nucleotide integration boundaries.
External mutations remain previewed, explicitly approved, reconciled, and
disabled when their required authority or live validation is absent.

### Added

- Completed the v0.9 framework projection authority with schema v5 mappings for
  ATT&CK, Cyber Kill Chain, and Diamond Model views. Mappings retain pinned
  content versions, evidence references, mapper provenance, confidence
  rationale, analyst disposition, and explicit gaps.
- Added a digest- and version-verified Enterprise ATT&CK 19.2 STIX adapter,
  Navigator 4.5 export, explicit non-linear Kill Chain transitions, and Diamond
  events that preserve unknown core vertices and provisional state.
- Added shared TUI/Pivotglass framework commands for human mapping, review,
  revocation, content-manifest inspection, and Navigator export. Mapping
  proposals now fail when an observation reference is not present in the
  workspace.
- Added a collapsed Framework Perspectives lens to Pivotglass. Background
  state contains only versions and disposition counts; evidence references and
  analytical rationale require an explicit command.
- Added the W-090-03 two-layer graph with a read-only
  `investigation-graph-1.0` projection. Entity, epistemic, and bridge edges all
  retain provenance; conservative property pivots remain labeled as derived
  navigation rather than observed relationships. Use `graph layers` in either
  interface to inspect the current projection.
- Added schema-v8, presentation-only graph layouts. Pivotglass can save, load,
  overwrite, and delete named node/viewport arrangements; layouts survive
  restarts, travel with workspace export/merge, report graph drift, and cannot
  contain evidence nodes or relationships. The migration preserves bounded
  coordinates, filters, viewport, and pins from the earlier development shape.
- Added bounded, shell-free go-roast and Nucleotide analysis adapters with
  secret-safe receipts, caveat-preserving review proposals, explicit human
  disposition, and a separate idempotent path from accepted proposals to typed
  inferred assertions. Materialization preserves lineage and never creates an
  evidence observation or observed relationship.
- Added persisted Nucleotide fingerprint history and upstream field-by-field
  comparison. Logical request receipts are stable across temporary files,
  lookup-corpus drift is visible, and comparisons create neither formal
  confidence nor actor identity.
- Added explicit SCOT pivot acceptance into a durable scientific-lifecycle
  enrichment queue. Pivotglass web hands accepted targets to the ordinary
  deterministic planner, writes running and terminal states back to the same
  provenance-bearing item, and prevents completed requests from restarting.
- Added deterministic Synapse cutover-readiness and SCOT publication-readiness
  reports. They bind configuration and receipts to the exact current plans,
  disclose remaining live-system blockers, expose no secrets, and authorize no
  cutover or remote action.
- Added a deterministic PCA view of indicator evidence-coverage profiles.
  Pivotglass standardizes only comparable, varying Dossier dimensions,
  excludes missing or deferred inputs without imputation, labels explained
  variance, and exports every plotted point with its exact feature profile.
  The view explicitly describes proximity as coverage similarity rather than
  a graph relationship, attribution, verdict, or confidence score.
- Added an Analysis of Competing Hypotheses matrix over the scientific
  notebook ledger. It crosses every linked observation or assertion with every
  competing hypothesis, preserves supporting, contradicting, and mixed
  analyst-recorded stances, and exposes unassessed cells without inferring
  neutrality from missing judgments.
- Added a keyboard-operable scientific-investigation hierarchy that preserves
  path, depth, record kind, and lifecycle status across workspace,
  investigation, question, hypothesis, and other workflow items. Tree position
  is explicitly presentation of membership, not evidentiary support or
  causality.
- Added a likelihood-interval view that renders each persisted probability
  range while keeping the latest formal analytic confidence assessment,
  rationale, and assessor visibly separate. Invalid intervals are omitted and
  counted rather than repaired or guessed.
- Added presentation-only graph multiselect with modifier-key and keyboard
  operation, a visible selected-node count, and bulk pin, unpin, and clear
  actions. Temporary selections are deliberately excluded from saved layouts
  and never become graph evidence.
- Added annotated directional analyst relations from a two-node graph
  selection. The shared command authority validates real entity endpoints,
  constrains the relation name, requires an annotation, and persists a human
  judgment that is drawn distinctly from observed relationships and property
  pivots.
- Added reason-required revision and retraction for manual graph judgments.
  Revisions create a linked replacement; retractions withdraw the active edge;
  both preserve the former assertion and append an auditable lifecycle event.
- Preserved node-level graph annotations from the saved-workspace work merged
  on `main`. Notes reuse the existing analyst-note authority, require a real
  current graph node, and remain visibly separate from evidence and relations.
- Added exact JSON, spreadsheet-safe CSV, and Gephi-ready GEXF exports for the
  full entity, epistemic, and bridge graph or an explicit layer. Exports retain
  every edge's truth class, provenance references, rationale, and direction.
- Linked recorded go-roast proposals to exact matching immutable OAST-domain
  observations and projected those citations into the epistemic graph. Added a
  deterministic correlation review that groups shared decoded fragments,
  reports provenance diversity, and flags incompatible decoder outputs without
  asserting identity, observed contradiction, or confidence.
- Linked recorded Nucleotide URL-attribution proposals to exact matching
  immutable workspace observations and their source-dependence metadata. The
  structural citation preserves what was analyzed without treating a template
  match as proof that Nuclei generated the request.
- Added a preventive release contract. Pull requests that change shipped
  behavior must advance the semantic version, synchronize every manifest and
  operator guide, and provide a dated changelog section. A tracked pre-push
  guard applies the same check to direct `main` and release-tag pushes.

### Security

- Restricted browser mutation endpoints to same-origin JSON requests while
  preserving authenticated SCOT pivot intake and non-browser JSON clients.
  Cross-site form posts can no longer dispatch approval-gated Synapse or SCOT
  commands through the local cockpit.
- Enforced MCP and SCOT REST response limits while streaming, before a remote
  server can cause the complete response to be buffered in memory. Integration
  clients request identity encoding and reject compressed responses before
  decompression can exceed the decoded-byte budget.
- Made inbound SCOT timestamp validation fail safely for unrepresentable epoch
  values and made every compiled SCOT link/readback operation identity unique.
  Duplicate operation identities are rejected again at the approval boundary.
- Updated the exact Nano ID override from 3.3.17 to 3.3.18 after the release
  audit identified GHSA-2v37-7h3g-55p8. Production and full npm audits return
  zero known vulnerabilities.
- Tightened the redacted repository secret scanner so code references and
  reserved `.test` credential fixtures do not mask real findings behind false
  positives; real assignments and credential-bearing non-test URLs remain
  covered by focused tests.

## [0.8.5] — 2026-08-07

### Changed

- Completed the v0.8.5 cockpit clarity redesign: the primary workflow is now
  framed as Pursuit, with plain-language navigation, a persistent focus view,
  secondary charts and service panels tucked away on demand, and progressive
  disclosure for analytic review and next-best-information work.

### Added

- Added a shared Utilities drawer for Activity & Errors, Attention Needed,
  configuration, and operational controls.
- Added a contextual Inspector toggle that keeps the Dossier available on
  narrow screens without forcing the full right rail into the reading path.

## [0.8.0] — 2026-08-06

### Added

- Added workspace schema v4 with a persisted scientific-investigation root and
  lifecycle links for questions, hypotheses, assumptions, predictions,
  signposts, collection requirements, stop conditions, observations, method
  runs, conclusions, limitations, and knowledge gaps.
- Added a Pivotglass Scientific Notebook with lifecycle progress, assumption
  register, competing-hypothesis controls, contradiction queue, and a
  deterministic ACH matrix whose empty cells remain explicitly unknown.
- Added shared TUI/Pivotglass lifecycle, contradiction, and Structured Analytic
  Technique commands with explicit human disposition of model-authored work.
- Added method-aware Markdown reporting and complete portable JSON export of
  the scientific record, including confidence basis, likelihood,
  contradictions, limitations, and unresolved gaps.
- Added deterministic Priority Intelligence Requirement ranking and
  source-linked Next Best Information suggestions. Analyst-set priority remains
  authoritative; derived suggestions remain non-evidence until explicitly
  adopted.
- Added a scrolling Activity & Errors terminal with filtering, pause-follow,
  clear-view, sanitized download, fixed-log diagnostic detail, and a masked
  operational-authority registry for explicit degraded behavior.
- Expanded the durable achievement catalog to 40 graduated badges with
  accessible, achievement-specific artwork and labeled rarity colors.
- Added character-voiced Analyst Advisor guidance based on bounded
  local state, character-and-topic artwork, and optional device-local speech
  that remains explicitly labeled as narration rather than evidence.
- Added restrained theme-derived musical acknowledgements for newly awarded
  badges and newly filled Dossier facets. Acknowledgements never enable muted
  audio, replay existing progress, or change investigation state.

### Changed

- Pivotglass web enrichment failures now become sanitized lifecycle events in
  the cockpit instead of printing user-facing Rich error panels in the launch
  terminal. Raw diagnostic detail remains local in the fixed debug log.

- Formal analytic-confidence records now require explicit source quality,
  source independence, corroboration, assumptions, knowledge gaps, and
  analytic-rigor factors; likelihood remains a separate probability judgment.
- Schema-v3 workspaces migrate backup-first to schema v4. Existing analytic
  records remain authoritative and the legacy Predictions Log is linked without
  being deleted or rewritten.
- Reworked the Investigation Constellation into a compact Lite Brite display
  whose starburst, striped, octagonal, and recessed shapes redundantly encode
  filled, partial, deferred, and empty Dossier states.
- Preserved larger literal RGB status blocks for Enrichment Activity, ordered
  recent work newest-first, and shared one deterministic lifecycle color
  authority across activity views.
- Strengthened every public character score with a more recognizable ensemble,
  articulation, rhythmic identity, and orchestral or atmospheric role while
  retaining local, procedural, opt-in playback.
- Moved non-modal Advisor cards near the top of the current viewport so they
  remain visible without stealing keyboard focus or covering evidence.
- Changed Analyst Advisor and configuration suggestions to appear only after
  extended inactivity: five minutes in Full narration mode or eight minutes in
  Brief mode, with a fifteen-minute cooldown and resets for meaningful analyst
  or investigation activity.
- Updated the locked web runtime to Next.js 16.3.0 and PostCSS 8.5.23 after the
  release audit identified the inherited PostCSS source-map advisory.
- Added deterministic value and non-overlapping-interval conflict candidates,
  structured analytic claims, and formal confidence warnings that count source
  dependence groups rather than duplicated reporting feeds. Candidates remain
  method-derived suggestions until an analyst explicitly records them.

## [0.7.0] — 2026-08-01

This early-availability release consolidates the unreleased 0.6 development
checkpoints into one verified minor release.

### Added

- Added a concise Quick Start, a task-oriented User Guide, a documentation
  index, and an accessible transcript for the guided demonstration.
- Added the finished two-minute guided video and current screenshots covering
  startup, masked credential setup, model selection, the Investigation
  Constellation, relationship graph, and reporting.
- Added one shared model and API configuration authority for the terminal
  cyberdeck and Pivotglass. `model show`, `model list`, `model check`,
  `model select`, enable/disable, repair, and advisor controls now execute
  locally instead of falling through to model synthesis.
- Added a viewport-centered Pivotglass Configuration center with masked
  credential state, explicit credential tests, per-service enable/disable,
  safe credential removal, live provider model catalogs, and model selection.
- Added account-visible model profiles whose strengths and limitations are
  derived from provider availability and optional local LiteLLM capability
  metadata, with explicit caveats where quota, latency, quality, or capability
  are not proven.
- Added throttled, asynchronous configuration suggestions in every public
  character voice. Suggestions are local deterministic narration, never
  evidence; they spend no tokens, make no background provider requests, do not
  steal focus, and can be disabled.
- Added the persistent Investigation Constellation: stored indicators form
  rows, the nine canonical Dossier dimensions form columns, and every cell
  shows its deterministic empty, partial, filled, or deferred state from the
  indicator and evidence in its direct graph neighborhood.

### Changed

- Intelligence-service disable controls now prevent the disabled module from
  resolving credentials or running while preserving the stored credential.
- Model disable now blocks every synthesis call while deterministic commands
  and investigation tools remain available.
- Expanded shared command completion and operator documentation for the new
  model and configuration command families.
- Hardened command-completion stacking with an explicit top-level interaction
  layer and opaque surface, keeping every row above Systems, Intelligence, and
  maximized panes; dialogs remain above the completion layer.
- Made Constellation newest-last-seen first by default, with reversible search,
  IoC-type, mapped-completeness, first/last-seen, direct-relatedness, and sort
  controls. Enrichment lifecycle remains a separate secondary matrix.

### Security

- Ordinary configuration payloads expose credential source and health only.
  A newly entered secret exists transiently in the masked field and explicit
  local save/test request; stored secrets are not returned by routine polling,
  repopulated into fields, logged, exported, or sent to a model.

### Visualization, graph, and atmosphere

#### Added

- Added the Pivotglass 0.6.0 semantic visualization foundation: a bounded
  Python-owned intent schema, deterministic question-to-view policy, and an
  allow-listed TypeScript adapter that compiles supported charts through Flint.
- Added question-first visual analysis for stored evidence composition,
  dossier completeness, UTC activity concentration, indicator-by-enrichment job
  state, and stored relationships. Every view includes source scope,
  missing-data treatment, an accessible exact-data table, empty/error states,
  caveats, and CSV or JSON export.

#### Changed

- Replaced the ad hoc Artifact Field chart with a unified Visual Analysis
  workspace and removed the decorative hand-drawn geography from the
  analytical surface.
- Made relationship overviews bounded and filterable, show actual indicator
  values, distinguish explicit relationships from property pivots, and state
  plainly when stored indicators have no relationship edges.
- Replaced the static relationship overview with a deterministic force-directed
  investigation graph. Analysts can drag, pan, zoom, center, filter, select,
  and open evidence for actual IoC nodes and provenance-backed directional
  edges without changing stored evidence.
- Added an in-pane restore control and corrected stacking so maximized cockpit
  panes remain readable and escapable.
- Replaced the hairline screen sweep with a broad, soft-edged fog band that
  remains behind evidence and focus indicators and respects reduced motion.
- Raised command completion above every ordinary and maximized cockpit pane,
  bounded it to the viewport, and added a one-time preference migration that
  reveals Visual Analysis for existing installations.
- Expanded the character arcade with larger shuffled question banks and
  seeded, replayable scenarios. Neuromancer now has eight increasingly
  difficult 5×5–7×7 Jack In runs with trace pressure, black ICE, data caches,
  scoring, same-map retries, and fresh generated identities.
- Added deterministic arcade-engine tests covering content variation and 800
  generated Neuromancer maps, each verified to retain a route to the exit.
- Made the editable-checkout web launcher reject stale static exports and
  disabled browser caching for exported assets so `pivotglass` cannot silently serve
  an older cockpit after source changes.

#### Security

- Updated Next.js from 16.2.10 to 16.2.12, rebuilt the packaged Pivotglass
  static assets, and restored a zero-vulnerability `npm audit` result.

## [0.5.2] — 2026-07-28

### Added

- Added reviewed signature-line banks for every public character. Deterministic
  surfaces rotate local lines, while the existing bounded dossier-narration
  path occasionally asks the configured model for one original line under an
  explicit rule that flavor is never evidence.
- Added workspace create, list, switch, delete, export, and merge services;
  shared TUI/Pivotglass command completion; relationship-aware evidence detail;
  and additive VirusTotal, AbuseIPDB, and URLScan metadata.
- Added release demonstrations of the real TUI and Pivotglass interfaces to the
  README and user guide.

### Changed

- Consolidated the public character deck into seven strongly differentiated
  identities: Default (Analyst), Chuck Norris, HAL9000, Troll, Sherlock Holmes,
  Neuromancer, and The Matrix, while retaining compatibility with stored legacy
  mode identifiers.
- Added themed Day/Night palettes, a reliable high-contrast override, visible
  keyboard focus, reduced-motion initialization, and matching terminal
  accessibility palette controls.
- Added a browser-persistent, operator-controlled investigation queue with
  reordering, Run Next/Run All, retry, removal, and explicit lifecycle states.
- Reworked every public mode's procedural score around an original motif,
  harmonic arc, meter, form, orchestration, phrase-level variation, and smooth
  web transitions so the identities remain cinematic without repeating a
  fixed recording or closely imitating a referenced work.
- Replaced synthetic computer-like voices with modeled piano, strings, winds,
  brass, choir, acoustic percussion, expressive envelopes, and room ambience;
  added character-specific cinematic ensembles shared by web and terminal.
- Expanded Pivotglass from an indicator-only launcher into a local-first analyst
  command surface supporting workspace search, graph, dossier gaps, timeline,
  linked notes, reports, exports, pivots, and grounded model questions.
- Restored deterministic terminal routing for previously advertised workspace,
  search, graph, dossier, report, timeline, note, hint, challenge, export, and
  auto-pivot commands.
- Corrected relationship graph/export construction to include persisted STIX
  relationships, and added browser JSON and CSV export.
- Reworked cockpit interaction density with viewport-centered Help, temporary
  full-screen panes, literal 3×3-pixel task LEDs, source-backed geo/malware
  context, one-click indicator queues, conditional maps, and linked annotations.
- Rebuilt Flow Dojo as a functional 8-bit miniscroller and expanded character
  environments with Unicode rain, visible white-rabbit sightings, animated
  cameos, climbing Ninja, and Computer glitch events.
- Added character-specific diversions: a chess conclusion for Sherlock Holmes,
  a safe shutdown sequence for HAL9000, an ICE-routing jack-in for Neuromancer,
  and a power-grid breaker puzzle for The Matrix; realigned Chuck Norris to
  leather, brass, and gold and Neuromancer to dead-channel blue-grey.
- Rebuilt the terminal soundtrack around declarative character scores,
  phrase-level motif transformation, harmonic direction, counterpoint,
  expressive synthesis, and intentional loop form while preserving local,
  deterministic, opt-in, presentation-only playback.
- Refined M4TR1X with an original sample-informed electronic motor, sub-bass
  foundation, bright machine spectrum, and steady eighth-note pressure without
  bundling or reproducing the reference recording.
- Refined Sensei with an original spacious drone form, slow harmonic breathing,
  bowl-like partials, grounded bass, and isolated swells derived from the
  reference's broad emotional and spectral arc.
- Refined The Sprawl with an original descending spectral grid, irregular
  machine signals, obscured tonal center, and late-form noise bloom derived
  from the reference's broad structural and timbral behavior.
- Refined Ninja with an original 140 BPM stealth-to-impact form, clipped motif
  cells, shadow bass, measured footstep pulse, and steep dynamic reveal derived
  from the Apple Music reference's broad pacing and production behavior.
- Refined The Detective with an original crooked three-beat investigation
  pulse, dry clue cells, uneven knocks, rain atmosphere, and abrupt second-act
  reveal derived from the reference's broad dramatic and rhythmic behavior.
- Refined The Computer with an original dreamy cyberspace current, suspended
  luminous harmony, star-like motif points, steady 128 BPM orbit, and restrained
  dynamic arc derived from the reference's broad atmospheric behavior.
- Refined Strategist with an original four-stage long-range build, measured
  pulse, foundation bass, restrained plan motif, widening horizon harmony, and
  final-act arrival derived from the reference's broad structural behavior.
- Refined Default with an original open field-and-sky form, gentle 64 BPM
  stride, seed-like motif, consonant spacing, and gradual hopeful lift derived
  from the reference's broad emotional and registral behavior.
- Made terminal soundtrack volume linear and peak-normalized with useful
  headroom at maximum, and preserved the enabled/muted choice while switching
  character themes.

### Fixed

- Kept Pivotglass keyboard focus visible and recoverable, restored command
  completion parity with the TUI, and ensured viewport overlays and artifact
  hover details are not clipped by their source panes.
- Made soundtrack start, stop, and character changes cross-fade without
  disruptive transients while preserving the operator's enabled state.
- Preserved human-readable indicator values throughout the graph, queue, and
  evidence surfaces instead of exposing backend STIX identifiers.

### Verified

- Release verification is recorded in
  [`docs/QA_V0.5.2.md`](docs/releases/v0.5.2/QA_V0.5.2.md).

## [0.5.1] — 2026-07-21

### Added

- Accessible 3×3 RGB task constellation with non-color lifecycle marks,
  hover/focus previews, bounded attention twinkles, and complete per-enrichment
  transition and evidence drill-down.
- Persistent collapsible panes, active-pane navigation, interactive dossier
  cells, task-oriented contextual Help, and the optional Sensei Flow Dojo.
- Phrase-based multi-voice web soundtrack and a 32-second layered terminal
  movement with motifs, riffs, lead passages, imitative counterpoint, and
  releases.

### Fixed

- Prevented one enrichment from rendering three or four permanently expanded feed
  cards, while preserving every immutable event behind the task detail.
- Prevented `?` from opening Help while typing, made overlays mutually
  exclusive, restored opener focus, respected reduced motion during scrolling,
  and removed horizontal overflow at 320- and 1024-pixel widths.
- Made interactive affordances explicit and removed title-only dossier hints.

### Verified

- Focused Python lifecycle/music/QA tests, TypeScript checking, optimized web
  build, browser interaction checks for Help and persistent collapse, and
  browser layout checks at 320 and 1024 pixels.

## [0.5.0] — 2026-07-21

### Added

- Quality-assured Pivotglass investigation lifecycle with resumable event
  history, stable evidence drill-down, persistent Master Caution, complete TUI
  transcript navigation, accessible responsive cockpit navigation, canonical
  character contracts, signature environments, and opt-in generative music.

### Changed

- The approved eight-package QA/UX plan now forms one consolidated release:
  v0.4.2 through v0.4.9 remain tagged recovery points; v0.5.0 is the supported
  quality-assured implementation.
- Original archetypes replace direct pop-culture character names while approved
  influences survive in restrained voice, geometry, and atmosphere.

### Security

- Exact local web dependencies are locked, advisory-clean, signature-verified,
  and served without CDN code, remote fonts, analytics, or telemetry.

### Verified

- Full Python test and lint suites, optimized TypeScript/Next.js build, Python
  source and wheel packaging, isolated wheel smoke install, compact and desktop
  browser checks, npm advisories, registry signatures, and attestations.

## [0.4.9] — 2026-07-21

### Security

- Locked patched Sharp 0.35.3 across the Next.js dependency graph, clearing two
  high-severity inherited libvips advisories.
- Verified registry signatures for 31 locked npm packages and attestations for
  17 packages.

### Added

- Cross-interface QA matrix gates for complete character presentation
  contracts, structural first-wave differentiation, local opt-in audio, and
  retired-mode exclusion.
- A durable v0.4.9 QA record covering automation, browser checks, packaging,
  accessibility, supply chain, and graceful degradation.

### Changed

- Cleared the repository-wide Python lint backlog without adding exclusions.

### Verified

- Built the Python source distribution and wheel from the declared backend.
- Production npm advisory audit reports zero vulnerabilities.

## [0.4.8] — 2026-07-21

### Added

- Signature, code-native cockpit environments for M4TR1X, The Sprawl, Sensei,
  Detective, and The Computer, plus quieter geometry treatments for the rest
  of the canonical roster.
- Local procedural atmospheric music with distinct archetype palettes,
  explicit opt-in, volume control, visible mute state, and no network or
  copyrighted recording dependency.
- TUI Alt-M emergency mute and an honest unavailable state when no supported
  local audio player exists.

### Changed

- Character changes now affect geometry, motion, instruments, feedback, and
  voice rather than color alone.
- Reduced and off effects also govern signature ambient layers; all operational
  meaning remains available without motion or sound.

### Verified

- Exercised M4TR1X and The Sprawl signature layers, music enable/mute, effects
  off, menu stacking, and a 320-pixel viewport in the production browser build.

## [0.4.7] — 2026-07-21

### Added

- Canonical presentation contracts for geometry, ambient layers, motion,
  instrumentation, event flourishes, character voice, repetition limits, and
  the procedural-music palette planned for each interface.
- Deterministic one-window migration aliases for historical character names.

### Changed

- Consolidated the selectable roster into original archetypes: Strategist,
  Sensei, Detective, The Computer, The Sprawl, and M4TR1X alongside Default,
  Ninja, Full Troll, and Bureaucrat.
- Folded the approved martial-arts, detective, computer, and cyberpunk
  influences into those archetypes while retaining evidence-first voice rules.

### Removed

- Retired Drunken Master and Bobby Hill from selectable TUI and Pivotglass
  catalogues. Explicit commands receive stable local retirement guidance;
  historical display can still resolve through documented successors.

## [0.4.6] — 2026-07-21

### Added

- Persistent responsive pane switcher and searchable Command/Control-K command
  palette.
- URL-restorable pane selection and focus-trapped, focus-restoring dialogs.
- Full, reduced, and off visual-effect controls plus independent full, brief,
  and off narration controls persisted locally.
- Keyboard-accessible Flint data table alongside the visual artifact chart.
- Non-color semantic cues and a reduced-motion media policy.

### Fixed

- Removed a 350-pixel intrinsic panel minimum that caused page-level overflow
  at a 320-pixel viewport while retaining every primary control.
- Kept operator help available on compact screens.

### Verified

- Exercised the production build in a live browser at desktop and 320-pixel
  widths, including command search, dialog focus, chart semantics, control
  visibility, and document bounds.

## [0.4.5] — 2026-07-21

### Added

- Complete interactive TUI session history with no hidden 5,000-line render
  boundary.
- Local `find <text>`, `open <ev-id>`, and `back` transcript navigation with
  stable evidence anchors and exact return positioning.
- Startup loading of the canonical persisted dossier snapshot and production
  lifecycle wiring for slot-transition events.
- Viewport-derived PageUp/PageDown behavior and regression coverage for complete
  history, transcript search, dossier initialization, mouse dragging, and
  laptop-safe navigation.

### Changed

- Page navigation moves one rendered viewport minus a context row and clamps to
  real transcript bounds.
- Returning to live output clears unread telemetry without deleting history.
- TUI help and README now document evidence drill-down and transcript search.

## [0.4.4] — 2026-07-21

### Added

- Persistent attention records for discoveries, corroboration, contradictions,
  dossier transitions, source faults, and operator actions.
- Master Caution queue with unread count, highest severity, origin navigation,
  evidence detail actions, and non-destructive acknowledgement.
- TUI unread-attention telemetry while an analyst reviews older history.

### Changed

- Source faults and contradictions now receive theme-independent semantic
  styling rather than relying on character color alone.
- Returning the terminal feed to live position clears its unread indicator
  without removing any historical event.

## [0.4.3] — 2026-07-21

### Added

- Stable compact evidence references and a credential-safe detail projection
  with normalized fields, provenance, explicit unavailable values, and safe raw
  records.
- History-aware Pivotglass evidence drawers and selectable artifact cards.
- TUI `open ev-…` drill-down rendered entirely from stored workspace evidence.
- Tests for reference stability, redaction, missing provenance, web projection,
  and terminal detail rendering.

### Changed

- Web state now exposes compact evidence cards rather than raw workspace
  records.
- New terminal evidence cards show actionable detail references when tools
  store artifacts.

## [0.4.2] — 2026-07-21

### Added

- A shared, UI-neutral investigation lifecycle with stable IDs, timestamps,
  resumable cursors, per-enrichment states, cancellation acknowledgement, and
  incremental event delivery.
- Live elapsed-time feedback and incremental enrichment/evidence cards in
  Pivotglass.
- Focused lifecycle, cursor, cancellation, and truthful-instrumentation tests.
- The approved v0.4.2 through v0.5.0 QA/UX release plan.

### Changed

- Pivotglass now starts investigations asynchronously and polls an authoritative
  event stream rather than waiting on one opaque synchronous request.
- Approximate reactor, enrichment, token, and hull meters now report measured state
  or explicitly say that a measurement is unavailable or not engaged.

## [0.4.1] — 2026-07-21

### Changed
- **Character-driven Pivotglass cockpit and true TUI scrolling**: the local web
  cockpit now consumes the canonical 14-mode theme and cockpit authorities,
  adds mode-aware voice, navigation, help, operational meters, dossier cells,
  alerts, animation, and active system telemetry. The terminal intelligence
  feed now uses a real prompt-toolkit viewport with a visible draggable
  scrollbar, pointer wheel support, and PageUp/PageDown navigation.
- **Deterministic TUI mode controls**: `mode` and `mode list` now show the same
  local character catalogue every time, selected modes are acknowledged by
  their exact name, unknown modes receive one stable error with valid choices,
  and local state-changing commands are serialized to prevent rapid-input
  races. Mode catalogue completion and the in-deck help expose the command.
- **Pivotglass web cockpit is now primary**: bare `pivotglass` serves a static
  React/Next.js cockpit on loopback; `pivotglass web` is explicit, `pivotglass chat` / `pivotglass tui`
  retain the terminal cyberdeck, and `pivotglass basic` / `pivotglass repl` retain direct
  control. Microsoft Flint compiles the first evidence-distribution
  visualization. The browser layer calls existing Python authorities rather
  than duplicating investigation logic.
- **Verifiable web supply chain**: exact npm versions and SHA-512 lockfile
  integrity are committed; registry signature/provenance verification and a
  zero-moderate-vulnerability audit are release gates. Runtime assets are local
  and the server binds to `127.0.0.1` with a restrictive CSP and no telemetry.
- **Enrichment briefings teach while services respond**: every deterministic
  enrichment source now explains which artifacts it is gathering, why
  they matter, and what the analyst should watch for. Cards remain explicitly
  prospective until results arrive, preserving the boundary between analytical
  guidance and observed evidence.
- **No direct DNS from the operator host**: removed the `dns_resolve` module,
  plugin entry point, agent tool, auto-pivot subscription, and battery dispatch.
  Domain enrichment now routes through explicit intelligence-service APIs such
  as PassiveTotal, VirusTotal, URLScan, OTX, and Censys. WHOIS no longer falls
  back to `socket.getaddrinfo`. The active catalog is 14 modules / 29 tools.
- **Living, voiced cyberdeck**: mode changes now update the LLM persona as well
  as the palette. Active work has a real spinner, laptop-friendly
  keyboard-independent feed navigation, stronger persona/world identity, and
  visible enrichment/evidence/provenance
  cards. Hunt synthesis now surfaces a concise character-voiced analyst
  intuition and clearly labels evidence, inference, uncertainty, and next pivot.
- **Mode-specific cockpit HUDs**: all 14 modes now select distinct vehicle/deck
  vocabulary and perspective rails. The six-row tactical HUD reports real
  target lock, classification, active enrichment, queue depth, dossier progress,
  feed position, and active/standby state. Trackpad/wheel scrolling and
  universal `[`/`]` feed keys replace reliance on Mac-intercepted modifiers.
- **Documentation reset**: replaced the legacy feature inventory with an
  operator-facing README that documents the AI-first launch contract, cyberdeck
  layout, deterministic evidence flow, current commands, 15-module catalog,
  configuration, architecture, personas, and project governance. Historical
  roadmap language is now explicitly subordinate to the current implementation
  checkpoint.
- **AI-first launch + storyboard deck hierarchy**: bare `pivotglass` now opens the
  AI-augmented cyberdeck; the classic Metasploit-like console remains available
  as `pivotglass basic` and `pivotglass repl` (`pivotglass chat` remains compatible). The full-screen
  interface now follows the storyboard hierarchy with explicit intelligence,
  command-deck, and multi-color analyst-instrument regions.

### Fixed
- **Repository hygiene sweep**: reconciled GitHub issues with shipped code and
  retired the obsolete Claude-harness backlog (31 issues closed). Fixed the
  remaining small Slice 4/6L/7Ah2 follow-ups: current-turn-only error fallback,
  literal HTTP 400 regression coverage, escaped `show <field>` Rich markup,
  accurate error-catalog numbering and color docstrings, honest structural-label
  documentation, and restored bold classic-console prompts.
- **Cyber-deck recovery**: the full-screen TUI no longer runs LLM/network work on
  the terminal render thread. The interface remains responsive during hunts and
  `stop` / `focus` / `add` / `skip` can execute while work is active. Restored
  contextual Tab completion, persistent history suggestions, configured vi/emacs
  editing, bounded transcript rendering, PageUp/PageDown navigation, and a themed
  command prompt. Redraws are capped at 2 Hz to prevent long sessions from becoming
  progressively slower.
- **Flow-state interface pass**: tool and runner failures now appear inside the
  intelligence feed as recovery cards with a direct next action and compact
  diagnostic reference; detailed logs remain automatic and out of the normal
  workflow. Added an instant `?` overlay help deck, a framed intelligence viewport,
  and a high-contrast animated command marker so the input locus is unmistakable.
- **Trinity mode**: added a Matrix-operator persona with a White Rabbit (`🐇`)
  prompt identity and matrix-green deck theme. Replaced the generic "Intelligence
  Feed" label with live, mode-specific adversary-hunting and pursuit titles.
- **Persona preservation + world titles**: restored Drunken Master as a selectable,
  visibly deprecated classic; the earlier removal confused deprecation with deletion.
  Mode viewport names now describe each character's world (`THE MATRIX`, `THE SPRAWL`,
  `DEEP SPACE`, `THE ARENA`, and others) rather than repeating “Pursuit.”
- **Pivotglass #76**: `.gitignore` enhancement + committed 5 reckoning artifacts. Blocked ~5 days by Pivotglass #100 eval-race in the Claude Code harness; landed after Pivotglass #100 fix shipped 2026-07-01.
- **Pivotglass #97/#98/#99**: `hunt <ioc>` config initializer chain — Config dataclass bug in Phase 17R fleet dispatch, resolved by extracting a shared credential resolver (`core/module_credentials.py`).
- **Pivotglass #84**: 4 M-9 invariant tests referenced a removed worktree path; replaced with `Path(__file__).resolve().parents[1]` (Phase 17U).

### Added
- **Protected visual design context**: added persona cyberdeck studies and a
  UX-team assessment as durable local inputs to future interface work. Those
  private project artifacts are no longer published with the repository.
- **Shared operating philosophy**: added `PHILOSOPHY.md` as Pivotglass's durable
  judgment framework for evidence, human–computational collaboration,
  optionality, stewardship, and long-horizon decisions. Project guidance now
  applies it through tool-neutral `AGENTS.md` repository governance where no
  more specific instruction or accepted decision controls.
- **Reckoning operationalization** (Phase 17X): `DEC-PAUSE-001` declaring
  pauses out-of-scope, private automation for decision-index regeneration, and
  repository governance with `DEC-BACKLOG-DISCIPLINE-001` (schedule-or-close
  every issue at filing). The original Claude-specific file was superseded by
  tool-neutral `AGENTS.md` on 2026-07-18.
- **Phase 18 "Orchestrator Stability" roadmap** (umbrella issue #102): drain queue for 18 harness/runtime bugs.

### Harness (Claude Code side; not shipped with Pivotglass but affects the delivery chain)
- Pivotglass #75: Guardian completion auto-transitions in_progress work_items to `landed` — DEC-WORKITEM-AUTO-LAND-001 in `runtime/core/decision_work_registry.py`.
- Pivotglass #100 (Phase 18 Slice 1): `git stash`, `status`, `log`, and other non-mutating git subcommands no longer trigger post-bash source-mutation eval invalidation. New helper `git_subcommand_for_classify` in `hooks/context-lib.sh` delegates to canonical Python parser (DEC-CLASSIFY-001).
- 06-29 reckoning Confront #7: Pre-merge integration-test gate in `agents/reviewer.md` (`DEC-REVIEWER-INTEGRATION-GATE-001`).

## [0.4.0] — 2026-06-29

This release jumps from `0.1.0` (initial alpha) to `0.4.0` to reflect ~6 weeks of shipped
work across the M-1..M-9 dossier roadmap, C-1..C-4 character profiles, the chat-agent
hunt fleet, REPL revival, and harness stability work. Version `0.4` aligns with the
fourth major roadmap milestone completed since the initial cut.

### Added

- **Phase 17R: REPL revival** — `hunt <ioc>` fleet-dispatch primitive auto-detects IoC
  type and runs every matching enrichment module in one command. `use <short_name>`
  fuzzy-resolves to canonical module paths via `PluginManager.resolve_path()`. Rich
  tables now actually render (Phase 17R fixed a regression where output was written to a
  buried StringIO). New `core/ioc_types.py` + `detect_ioc_type()`; `accepts` tuples
  added to all 15 modules + `PluginManager.modules_accepting()`.
- **Phase 17Q: Banner redesign** — replaced the v1 radar-dish ASCII art with an ANSI
  Shadow figlet wordmark + reticle motif + dim metadata strip (version, IOC count,
  streak). Adds `pyfiglet>=1.0` dependency. Width fallback (< 60 cols) renders compact
  small-font variant.
- **Phase 17P: Workspace clear + chat workspace parity** — `workspace clear` drops the
  6 SQLite tables for a workspace with loud-fail verification (DEC-WORKSPACE-DB-007);
  `pivotglass chat` now has full workspace command parity (list/create/switch/delete/clear) plus
  enhanced `db_status` showing DB file path, humanised file size, per-table row counts,
  total score, and last-event timestamps. Both surfaces share a single
  `_render_db_status_table` helper (DEC-WORKSPACE-DB-005).
- **Phase 17O: Universal error routing** — agent tool exceptions now flow through
  `ErrorInterpreter` and render as Rich panels instead of stderr stack traces. New
  matchers for `httpx.HTTPStatusError` 401/403 (auth), 429 (rate-limit), 5xx (service),
  and 4xx fallthrough (network). LLM-facing return string prefixed `[USER_SAW_PANEL]`.
- **Phase 17T: Shared module credential resolver** — extracted to
  `core/module_credentials.py` so both chat and REPL paths build per-module init dicts
  the same way (DEC-MODULE-CREDS-SHARED-001 — single rendering authority).
- M-1 through M-9 dossier roadmap items: actor profile generation, pivot chains,
  challenge/badge/prediction framework, crowdsourced dossier merging, and STIX
  provenance. See git history (`git log v0.1.0..v0.4.0`) for individual phase entries.
- C-1 through C-4 character profile additions: `sun_tzu`, `bruce_lee`, `bureaucrat`,
  `columbo` — four new modes with distinct persona prompts and score-celebration strings.

### Fixed

- `hunt <ioc>` initializer regression (Pivotglass #97 Phase 17S → Pivotglass #98 Phase 17T): the
  fleet-dispatch path in Phase 17R passed the raw Pydantic `Config` dataclass to
  `module.initialize()` instead of the `ConfigManager`. Phase 17S extracted a shared
  `_initialize_module` helper; Phase 17T replaced it with a shared credential resolver
  (`core/module_credentials.py`) that both chat and REPL now call identically.
- Four invariant tests (`TestF59Invariant`, `TestF64Invariants`) referenced a removed
  M-9 worktree path in `cwd=` arguments; replaced with `Path(__file__).resolve()
  .parents[1]` (Pivotglass #84, Phase 17U). Full suite: 2735 passed, 0 failed, 1 skipped.
- ThreatFox 401 (and similar API failures) no longer leak stack traces to stderr;
  presented as a one-line summary panel via `ErrorInterpreter` (Pivotglass #84 + Phase 17O).

### Internal

- Phase 17U: Test fixture path hardcode fix — four test files use `_REPO_ROOT` derived
  from `Path(__file__).resolve().parents[1]` instead of a hardcoded worktree path.
- Phase 17S: Pivotglass #97 follow-up — `_initialize_module` shared helper to prevent
  chat/REPL module-init divergence (superseded by Phase 17T shared resolver).
- `scripts/regen_decisions.py` added: DECISIONS.md regeneration tooling (Pivotglass #72).
- 7 closed harness/dispatch bugs (Pivotglass #86, #91, #92, #93, #94, #95) shipped on the
  Claude Code harness side; listed for completeness because they affect the dispatch
  chain that builds this project.

## [0.1.0] — 2026-05-19

Initial stable release. Core REPL (`pivotglass`, cmd2-based), conversational AI agent
(`pivotglass chat`, litellm-driven, 21 LLM tools), 10 OSINT/CTI modules (Shodan, VirusTotal,
AbuseIPDB, HIBP, OTX, URLScan, Censys, PassiveTotal, DNS, WHOIS), STIX 2.1 data model,
per-workspace SQLite storage, gamification engine (parabolic decay scoring, challenges,
badges, hints), 6 initial character modes, graph export (GEXF + STIX bundle), and
interview-based report generation.

[Unreleased]: https://github.com/jarocki/pivotglass/compare/v0.9.7...HEAD
[0.9.7]: https://github.com/jarocki/pivotglass/compare/v0.9.6...v0.9.7
[0.9.6]: https://github.com/jarocki/pivotglass/compare/v0.9.5...v0.9.6
[0.9.5]: https://github.com/jarocki/pivotglass/compare/v0.9.4...v0.9.5
[0.9.4]: https://github.com/jarocki/pivotglass/compare/v0.9.3...v0.9.4
[0.9.3]: https://github.com/jarocki/pivotglass/compare/v0.9.2...v0.9.3
[0.9.2]: https://github.com/jarocki/pivotglass/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/jarocki/pivotglass/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/jarocki/pivotglass/compare/v0.8.5...v0.9.0
[0.8.5]: https://github.com/jarocki/pivotglass/compare/v0.8.0...v0.8.5
[0.8.0]: https://github.com/jarocki/pivotglass/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/jarocki/pivotglass/compare/v0.5.2...v0.7.0
[0.5.2]: https://github.com/jarocki/pivotglass/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/jarocki/pivotglass/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/jarocki/pivotglass/compare/v0.4.9...v0.5.0
[0.4.9]: https://github.com/jarocki/pivotglass/compare/v0.4.8...v0.4.9
[0.4.8]: https://github.com/jarocki/pivotglass/compare/v0.4.7...v0.4.8
[0.4.7]: https://github.com/jarocki/pivotglass/compare/v0.4.6...v0.4.7
[0.4.6]: https://github.com/jarocki/pivotglass/compare/v0.4.5...v0.4.6
[0.4.5]: https://github.com/jarocki/pivotglass/compare/v0.4.4...v0.4.5
[0.4.4]: https://github.com/jarocki/pivotglass/compare/v0.4.3...v0.4.4
[0.4.3]: https://github.com/jarocki/pivotglass/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/jarocki/pivotglass/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/jarocki/pivotglass/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/jarocki/pivotglass/compare/v0.1.0...v0.4.0
[0.1.0]: https://github.com/jarocki/pivotglass/releases/tag/v0.1.0
