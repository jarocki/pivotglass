# Pivotglass video series — v1.5.0

Five short films, about ten minutes in all, made from actual cockpit captures
of synthetic offline cases, with Descript narration (stock voice **Cedric — Narrator, soothing, adult, masculine**),
captions, and a score from the cockpit's own adaptive music engine
(`web/app/flow-music.ts`). Start with the Overview. To play them with captions
from a checkout, see [Watch with captions](../../QUICKSTART.md#watch-with-captions)
or open [index.html](index.html) from a loopback server.

| Film | What it shows | Length | Files |
|---|---|---:|---|
| [Through the Digital Looking Glass](pivotglass-overview-v1.5.0.html) | Overview: what v1.5 adds and where the evidence boundaries are | 1:18 | [MP4](pivotglass-overview-v1.5.0.mp4) · [captions](pivotglass-overview-v1.5.0.vtt) · [transcript](pivotglass-overview-v1.5.0-transcript.md) |
| [Analyst Walkthrough: From Question to Handoff](pivotglass-analyst-v1.5.0.html) | Requirement and verdict, focus-mode intake, evidence, a bounded pivot, competing explanations, an issued handoff | 2:02 | [MP4](pivotglass-analyst-v1.5.0.mp4) · [captions](pivotglass-analyst-v1.5.0.vtt) · [transcript](pivotglass-analyst-v1.5.0-transcript.md) |
| [PIVOT Glass: One Indicator, New Perspectives](pivotglass-pivot-v1.5.0.html) | Bounded multi-hop pivot, recorded decisions, stored relationships, graph bundling, vulnerability sources | 1:57 | [MP4](pivotglass-pivot-v1.5.0.mp4) · [captions](pivotglass-pivot-v1.5.0.vtt) · [transcript](pivotglass-pivot-v1.5.0-transcript.md) |
| [Visualize, Challenge, Report](pivotglass-visualization-v1.5.0.html) | Question-first views, coverage, attack path lanes, competing hypotheses, likelihood and confidence | 1:42 | [MP4](pivotglass-visualization-v1.5.0.mp4) · [captions](pivotglass-visualization-v1.5.0.vtt) · [transcript](pivotglass-visualization-v1.5.0-transcript.md) |
| [The Report Writer](pivotglass-report-v1.5.0.html) | Report types, markings and header, Mermaid figures, maximize, pop-out, print to PDF, issue and history, machine formats | 2:07 | [MP4](pivotglass-report-v1.5.0.mp4) · [captions](pivotglass-report-v1.5.0.vtt) · [transcript](pivotglass-report-v1.5.0-transcript.md) |

Each film also has a poster (`-poster.png`), an edit manifest (`.json`) with
chapter starts and the captures each chapter uses, and its Descript script
(`<film>-v1.5.0-script.md`). These are edited montages of stills, not
continuous screen recordings.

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

## How these films were finished

1. The five scripts were narrated in Descript with the original stock Cedric
   Narrator voice (library ID `fAlqvM1Ha8zyrp8kSYlA`), pasted unchanged from
   the script files. An earlier export used the other voice named Cedric; the
   current MP4s contain freshly generated narration from this stock voice.
2. The edit, soundtrack and mix were made with
   `scripts/render_video_series.py`, with small timing adjustments to the
   narration in the final edit. Captions and transcripts are timed to the
   finished MP4s and match the plan's narration word for word.
3. The renderer's MP4s were remuxed without re-encoding to embed chapter
   markers at the starts recorded in the edit manifests. Those starts come
   from the Descript subtitle timing aligned to the plan's paragraphs.
4. The manifests record each film's pitch-preserving playback tempo and its
   score record (seed, engine hash, phase schedule). The raw Descript narration
   exports are kept outside the repository.

Verified on import: every MP4 decodes completely (H.264/AAC, 1280×816);
caption words equal the plan narration for all five films; caption cues are
ordered and end within each film; integrated loudness is −17.6 to −18.0 LUFS;
the files carry no personal metadata; picture cuts land on the chapter starts.

To make a new series, follow the steps the renderer documents: narrate each
script in Descript, export `<film>.m4a` and `<film>.srt` into
`tmp/descript-exports/` (git-ignored), then run
`uv run --with playwright python scripts/render_video_series.py render`.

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
