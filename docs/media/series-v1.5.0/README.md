# Pivotglass video series — v1.5.0

**Status: pending narration.** The plan, scripts, captures and soundtrack
renderer are ready. No film is rendered yet: each one needs the owner's
Descript narration first (see [Owner steps](#owner-steps)). This page is
updated with links to the films once they exist.

Five edits, made the same way as the [v1.0.0 series](../series-v1.0.0/README.md):
actual cockpit captures from synthetic offline cases, Descript stock-voice
narration, captions, and original music. What changes is the music source:
v1.5.0 films are scored by the cockpit's own adaptive engine
(`web/app/flow-music.ts`), the only music authority since v1.5.0.

| Film | Purpose | Target | Script | Captures | Status |
|---|---|---:|---|---|---|
| Through the Digital Looking Glass | Overview: what v1.5 adds and where the evidence boundaries are | 1:18 | [overview](overview-v1.5.0-script.md) | [8](captures/overview) | Pending narration |
| Analyst Walkthrough: From Question to Handoff | Requirement and verdict, focus-mode intake, evidence, a bounded pivot, competing explanations, an issued handoff | 2:02 | [analyst](analyst-v1.5.0-script.md) | [10](captures/analyst) | Pending narration |
| PIVOT Glass: One Indicator, New Perspectives | Bounded multi-hop pivot, recorded decisions, stored relationships, graph bundling, vulnerability sources | 1:57 | [pivot](pivot-v1.5.0-script.md) | [8](captures/pivot) | Pending narration |
| Visualize, Challenge, Report | Question-first views, coverage, attack path lanes, competing hypotheses, likelihood and confidence | 1:42 | [visualization](visualization-v1.5.0-script.md) | [8](captures/visualization) | Pending narration |
| The Report Writer | Report types, markings and header, Mermaid figures, maximize, pop-out, print to PDF, issue and history, machine formats | 2:07 | [report](report-v1.5.0-script.md) | [16](captures/report) | Pending narration |

Targets are word counts at 150 words per minute. The real length is set by
Descript's delivery and each film's playback `pace` in the plan (1.2–1.25, as
in v1.0.0).

## What each film shows

- **Overview** (Nightgrid theme): focus mode, a pivot run's recorded refusals,
  graph bundling, attack path lanes, a PIR verdict, a report figure, and the
  theme-music menu.
- **Analyst** (Default theme): the learning case from the Next step pane to an
  issued draft report, with the PIR verdict, focus mode filtered to new values,
  the evidence drawer, a two-hop pivot, the competing hypotheses matrix, and
  separate likelihood and confidence.
- **PIVOT Glass** (Code Rain theme): the `pivot` command with depth and budget,
  the run's per-module decisions, the graph before and after a bundle is
  expanded, and the CISA KEV, FIRST EPSS and NVD sources in Configuration.
- **Visualization** (Deep Orbit theme): the relationship graph, coverage
  matrix, attack path lanes, competing hypotheses, likelihood and confidence
  with its exact data, and the kill-chain figure a report draws from the same
  records.
- **Report Writer** (Sleuth theme): the type, format and marking picker; the
  header contract; the attack graph flowchart, infrastructure relationship
  graph, intrusion timeline, ACH heatmap, capability radar, indicator pie and
  Pyramid of Pain figures; maximize, pop-out and the printed PDF; a draft then
  final issue with its revision table and history; Sigma and Navigator formats.

## Production method

- **Plan.** [production-plan.json](production-plan.json) is the authority for
  every film: title, purpose, theme, pace, and per chapter the narration
  paragraph, captures, intended music phase and target length. It follows the
  v1.0.0 schema (`videos[].scenes[]`) with these additions: `purpose`,
  `target_seconds` per film and chapter, `music_phase` per chapter, and
  top-level `voice`, `music_engine` and `words_per_minute_estimate`.
- **Scripts.** The five `*-v1.5.0-script.md` files are generated from the plan
  (`uv run python scripts/render_video_series.py scripts`): one paragraph per
  chapter and nothing else, so they can be pasted into Descript as they are. A
  test fails if a script drifts from the plan; edit the plan, then regenerate.
- **Captures.** [`scripts/capture_video_series.py`](../../../scripts/capture_video_series.py)
  seeds an isolated home under `tmp/video-home`, starts the built cockpit on
  loopback port 8797, drives it with Playwright and headless Google Chrome at
  the v1.0.0 viewport (1265×712), and saves each still as
  `captures/<film>/<NN>-<slug>.png`. Report captures wait until every Mermaid
  figure has drawn and fail if any figure reports an error. The printed-PDF
  still is the page printed by Chrome after pressing **Print / save PDF**,
  rasterised with PyMuPDF.
- **Music.** [`web/scripts/render_soundtrack.py`](../../../web/scripts/render_soundtrack.py)
  renders the real engine offline to WAV in headless Chrome (the same harness
  as `render_music_review.py`) for one theme, a duration and a phase schedule.
  The phases are the cockpit's four (idle, investigating, caution, complete);
  in the cockpit they follow hunt state, and in a film they are an editorial
  choice per chapter. As live, a phase change lands on a cycle boundary (cycles
  are 25–36 s depending on theme), so the renderer places each chapter's phase
  on the boundary nearest its start and records the schedule it actually used.
- **Edit.** [`scripts/render_video_series.py`](../../../scripts/render_video_series.py)
  aligns the Descript SRT to the plan's paragraphs to find each chapter's
  start, renders the soundtrack for those starts, cuts the captures to the
  chapters, and mixes speech (−16 LUFS, pitch-preserving tempo) over the score
  (−28 LUFS, sidechain-ducked under speech), as the v1.0.0 renderer did. It
  writes the MP4, WebVTT captions, Markdown transcript, edit manifest, score
  record, poster, and caption-enabled HTML players.

## Analytical boundaries

- Every case is synthetic and offline: the `workspace learn` learning case, the
  report test fixture (`tests/report_fixtures.py`), and a 34-indicator graph
  bundling fixture defined in the capture script. Every indicator is a reserved
  documentation value (RFC 2606/6761, RFC 5737, RFC 3849). The report fixture's
  organisation, actor and telemetry are invented for tests.
- No enrichment ran. The capture browser aborts any request that is not to the
  loopback cockpit, and the cockpit runs with its HTTP proxy pointed at a
  closed port. The pivot run shown requested nothing: the pivot policy refused
  each reserved value before a request, and keyed services were skipped as not
  configured. The films say so.
- The vulnerability sources are shown as Configuration entries only. No CVE
  record from CISA KEV, FIRST EPSS or NVD appears, because none can be
  collected offline without replaying recorded real-world data.
- The ATT&CK heatmap in this case shows techniques under "Tactic Not Resolved"
  because the pinned ATT&CK content is not installed in the capture home; the
  report says so in its caption. The Report Writer film uses the ACH heatmap.
- Coverage, graph position, bundling and attack path placement are not actor
  attribution or danger scores. Attack path placements from role tags are
  marked as inferred. Likelihood and confidence remain separate.
- Report timestamps, report IDs and content hashes in the captures are from
  the capture run, not a real issue.
- Descript stock voices expose no emotion control; tone comes from the writing,
  pace, edit rhythm and music. Captions follow Descript's exported cues, not
  exact word timestamps.

## Owner steps

1. **Voice.** In Descript, use the stock AI voice **Jesse**, as in v1.0.0. One
   Descript project (or composition) per film.
2. **Paste.** Paste the whole script file for the film, unchanged. Each
   paragraph is one chapter; keep the blank lines between paragraphs.

   | Film | Paste this file |
   |---|---|
   | Overview | [`overview-v1.5.0-script.md`](overview-v1.5.0-script.md) |
   | Analyst | [`analyst-v1.5.0-script.md`](analyst-v1.5.0-script.md) |
   | PIVOT Glass | [`pivot-v1.5.0-script.md`](pivot-v1.5.0-script.md) |
   | Visualization | [`visualization-v1.5.0-script.md`](visualization-v1.5.0-script.md) |
   | Report Writer | [`report-v1.5.0-script.md`](report-v1.5.0-script.md) |

3. **Listen for these words** and fix pronunciation in Descript if needed
   (spelling the word differently in the plan changes the captions too):
   TLP and PAP (letters), STIX ("sticks"), YARA, Sigma, Suricata, EPSS (letters),
   NVD, CVE, CISA, ATT&CK ("attack"), PIR, Mermaid, "j and k", "Shift Z",
   "github dot com slash jarocki slash pivotglass".
4. **Do not speed up** the voice in Descript and do not add music. The renderer
   applies each film's `pace` and adds the score.
5. **Export two files per film** into `tmp/descript-exports/` (inside the
   repository, git-ignored with the rest of `tmp/`, private, never committed):
   the narration as **M4A** audio, and the transcript as **SRT** subtitles.

   | Film | Audio | Subtitles |
   |---|---|---|
   | Overview | `overview.m4a` | `overview.srt` |
   | Analyst | `analyst.m4a` | `analyst.srt` |
   | PIVOT Glass | `pivot.m4a` | `pivot.srt` |
   | Visualization | `visualization.m4a` | `visualization.srt` |
   | Report Writer | `report.m4a` | `report.srt` |

   The SRT is how the renderer finds where each chapter starts. If the
   narration is edited in Descript after export, export both files again.
6. **Render** (requires FFmpeg and Google Chrome):

   ```bash
   uv run --with playwright python scripts/render_video_series.py render
   ```

   Add `--only <film>` to render one film. Output lands in this folder:
   `pivotglass-<film>-v1.5.0.{mp4,vtt,json,html}`, `-transcript.md`,
   `-poster.png`, `<film>-score.json`, `narration-timing.json` and
   `index.html`. Intermediate clips go to `tmp/video-render/`.
7. **Review and publish the table.** Watch each film, then update the table
   above (film links, real durations, status) and run
   `uv run pytest -q tests/test_demo_media.py tests/test_documentation.py`.
   The media test checks every rendered film's manifest, chapters and captions.

## Reproduce

```bash
# Captures: seed the isolated home, start the cockpit on :8797, capture, stop.
uv run --with playwright --with pymupdf python scripts/capture_video_series.py
# Scripts from the plan.
uv run python scripts/render_video_series.py scripts
# Soundtrack check before narration exists (planned chapter lengths).
uv run --with playwright python scripts/render_video_series.py soundtrack --only overview
```

Captures are cumulative within a run (the pivot run and issued reports change
the seeded cases), so the capture script re-seeds every time. The v1.0.0 films
were rendered by the earlier version of `scripts/render_video_series.py` and
the Python music planner (see the v1.0.0 tag); they are preserved as published.

[Logo and brand concept](../../brand/README.md) · [User Guide](../../USER_GUIDE.md)
