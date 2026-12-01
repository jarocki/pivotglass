# Pivotglass Quick Start

This guide takes you from installation to a printed report in about ten
minutes, using an offline synthetic case: no API key, model, account, or
network request. Configuration, updates, and troubleshooting follow the quick
path.

Type shell commands in your terminal. Type everything shown in `text` blocks
into the Pivotglass command field at the top of the cockpit.

## 1. Install

You need Python 3.12 or newer, Git, and [uv](https://docs.astral.sh/uv/).

```bash
git clone --branch v1.5.0 --depth 1 https://github.com/jarocki/pivotglass.git
cd pivotglass
uv sync --extra agent --frozen
uv run pivotglass --version
```

You should see:

```text
pivotglass 1.5.0
```

The tagged source with its committed lockfile is the supported, reproducible
installation. The release includes the built web interface; Node.js 20.9 or
newer is needed only to rebuild it. A standalone wheel install may resolve
newer dependencies than the release lock; see [release trust](RELEASE_TRUST.md).

## 2. Launch

```bash
uv run pivotglass
```

The cockpit opens in your browser. If it does not, visit
`http://127.0.0.1:8765`. It listens only on this computer.

You should see the command field across the top, **Investigate**,
**Evidence**, and **Visualize** beside it, and the **Sources**, **Next step**,
and **Activity** panes below. Press `?` (with the command field empty) for
Help.

## 3. Open the learning case

```text
workspace learn quickstart
```

If `quickstart` exists, choose another name such as `quickstart-2`.

You should see **Offline learning investigation ready** with
`"network_requests": 0` and `"model_requests": 0`. The case is real and
persistent, built from reserved example values: four indicators, three stored
relationships, eight observations from two synthetic sources, one question,
two competing hypotheses, and an unresolved contradiction. The **Next step**
pane now names the question and proposes one action.

## 4. Inspect one indicator

Under **Investigate**, the **Indicators** table lists the four synthetic
indicators. Select `beacon-check.example`.

You should see its evidence drawer: source `learning/source-a`, the retrieval
time, a response SHA-256, and three relationships (`resolves-to`
198.51.100.42, `hosts` the `/account/verify` URL, and `communicates-with`
from `invoice-viewer.bin`). Each fact keeps the source that reported it.

Now read the open question:

```text
analysis contradictions
```

You should see one **high**-materiality, **unresolved** contradiction: common
control and shared infrastructure both fit the same topology. It asks for
ownership and tenancy evidence rather than more reputation lookups. This is
intended; a connection is not control.

Do not enrich the fixture's indicators; they are reserved example values. To
investigate a real indicator, see [step 7](#7-next-investigate-something-real).

## 5. See the graph and visualizations

Choose **Visualize**. Three tabs open the most-used views: **Graph**,
**Coverage**, and **Provenance**, each with its record count. The list beside
them holds every other view.

- **Graph:** four nodes and three edges. Select a node to open its
  inspector; drag or zoom to rearrange. Layout never changes evidence.
- **Coverage:** one row per indicator, one column per Dossier dimension. A
  green check is coverage met; an open circle is no evidence. Coverage is not
  confidence.
- **Provenance:** how each record entered the case.
- In the list, try **Competing hypotheses matrix** and **Likelihood and
  confidence**.

Under each view, open **View exact data and caveats** for the table behind the
picture; **Export** downloads it.

## 6. Preview, maximize, and print a report

Open **Menu → Printable report** (or type `report`).

You should see the **Investigation Report** in a dialog: a picker for report
type, format, TLP and PAP at the top, then the rendered report with its
TLP:AMBER · PAP:AMBER header, **Preview, not issued**, and **Complete**. It
includes two figures: a collection timeline and an indicators-by-type pie.

1. Press `z` (or the maximize icon) to fill the window. Press `Shift`+`Z` to
   open the report in its own window instead.
2. Choose **Print / save PDF** to print the rendered report, figures included,
   or save it as a PDF. **Save markdown** downloads the Markdown source.
3. In the **Report** picker, choose **Infrastructure Clustering Graph** and
   **Preview** to see a relationship graph drawn as a figure.
4. Choose **Issue draft** to record version 1 with an ID such as
   `PG-INV-2026-0001` and a content hash. **Issued reports** lists it.

Some types read **Incomplete** on this case because they need sections you
write or organisation input; each names what is missing.

## 7. Next: investigate something real

Create a separate workspace and enter an indicator you are authorized to send
to external services:

```text
workspace create my-first-case
```

Then type a domain, IP, URL, email address, file hash, or CVE and choose
**Investigate**. Keyless sources such as RDAP, DNS over HTTPS, Shodan
InternetDB, and CISA KEV are enabled on a fresh install, so the indicator is
sent to them; keyed sources are skipped as **not configured** until you add a
key. **Activity** shows each
job as queued, running, then succeeded, empty, failed, skipped, or canceled.
These describe the job, not whether the indicator is malicious.

Where to go from here:

- Frame a real question first: [question walkthrough](USER_GUIDE.md#walkthrough-from-reported-context-to-a-question)
  and [PIR](USER_GUIDE.md#state-the-requirement-pir-category-and-tier).
- Bring in a report: [indicator focus mode](USER_GUIDE.md#review-a-source-in-indicator-focus-mode).
- Pivot further: [multi-hop pivoting](USER_GUIDE.md#multi-hop-pivoting).
- Practise reasoning: the [offline learning case](LEARNING_WORKSPACE.md) in
  full, then the [worked example](analysis/WORKED_EXAMPLE.md).
- Choose a report type: [report reference](reports/README.md).

## Configure intelligence and AI services

Open **Menu → Models and API keys**.

- **Intelligence APIs:** enter a key and choose **Save, then test**. The key is
  kept even if the test fails; read the result. Each card shows **SAVED IN
  PIVOTGLASS**, **SET IN ENVIRONMENT**, or **No value saved**, never the key.
  One free abuse.ch Auth-Key serves ThreatFox, URLhaus, and MalwareBazaar.
- **Geolocation data:** a one-time download (about 65 MB) of the local DB-IP
  databases for country, city, and ASN. No case IP is sent anywhere.
- **Models (optional):** choose a provider, **Save + test**, **View available
  models**, then **Select**. A passing test proves the credential and catalog,
  not quality or quota.

From a terminal, without the browser:

```bash
uv run pivotglass config show
uv run pivotglass config set greynoise   # prompts; the key never appears in shell history
uv run pivotglass config check greynoise
```

Never put a secret in the command field, notes, or exports. Details, base-URL
overrides, and every provider: [configuration and models](USER_GUIDE.md#configuration-and-models).
Synapse and SCOT4: [external integrations](EXTERNAL_INTEGRATIONS.md).

## Update or remove Pivotglass

From a clean checkout:

```bash
git fetch --tags origin
git checkout v1.5.0
uv sync --extra agent --frozen
uv run pivotglass --version
```

If the checkout has local changes, install the release in a new directory
instead. Back up valuable workspaces and follow
[workspace migration and recovery](WORKSPACE_MIGRATIONS.md) before upgrading;
a passing version check does not prove a workspace migrated.

To remove the application: `uv pip uninstall pivotglass`. Configuration and
workspaces in `~/.pivotglass/` are not removed; back up or delete them
deliberately.

### Preserve data from an earlier installation

Releases before v0.9.8 used a different data directory, which Pivotglass does
not pick up automatically. Stop every process using it, back it up, then copy
it into a new, absent destination:

```bash
uv run pivotglass migrate-home --from /absolute/path/to/previous-data --confirm-stopped
```

The copy goes to `~/.pivotglass/` (or `--to /absolute/path`), preserves the
source, and refuses an existing destination or symbolic links. Then validate
with the [workspace recovery procedure](WORKSPACE_MIGRATIONS.md) and rename
old scripts and variables to `pivotglass` and `PIVOTGLASS_*`.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| The wrong version starts | `command -v pivotglass`; `uv run pivotglass --version` bypasses an older global install. |
| Interface missing or stale after changing `web/app/` | `npm --prefix web ci && npm --prefix web run build`, then `uv run pivotglass`. |
| A source is skipped as not configured | Add its key under **Menu → Models and API keys**; skipped is a setup state, not a failure. |
| A model or service fails | `model show`, `model repair`, `config show`, `config repair` explain non-destructive next steps. |
| WHOIS is unavailable | It uses the system `whois` command; install it or leave WHOIS disabled. |
| The browser blocked a pop-out | Allow pop-ups for `127.0.0.1`, or maximize with `z` instead. |
| Terminal music is silent | Install `afplay` (macOS) or `aplay`/`paplay` (Linux). |
| The graph has nodes but no edges | No stored relationship exists yet. Pivotglass does not draw unsupported edges. |

More: [failure and recovery](FAILURE_RECOVERY.md) and [support](../SUPPORT.md).

## Watch with captions

The [narrated tour](media/pivotglass-guided-demo-v1.0.0.mp4) has
[captions](media/pivotglass-guided-demo-v1.0.0.vtt) and a
[transcript](media/pivotglass-guided-demo-transcript-v1.0.0.md); the
[video series](media/series-v1.0.0/README.md) has its own. The videos predate
v1.5 and are being remade; the steps above are current. To use the
caption-enabled players from a checkout, serve the media folder on loopback and
open `http://127.0.0.1:8877/series-v1.0.0/index.html` or
`http://127.0.0.1:8877/pivotglass-guided-demo-v1.0.0.html`:

```bash
uv run python -m http.server 8877 --bind 127.0.0.1 --directory docs/media
```

## Other interfaces

```text
pivotglass tui     Full-screen terminal cyberdeck (alias: chat)
pivotglass basic   Classic use/set/run console (alias: repl)
```

Both use the same workspaces and evidence as the web cockpit. See the
[User Guide](USER_GUIDE.md#choose-an-interface).
