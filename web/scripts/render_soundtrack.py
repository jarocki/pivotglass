"""Render a film soundtrack through the real web music engine.

The cockpit's adaptive engine (web/app/flow-music.ts) is the only music
authority. This renders one theme for a given duration with a phase schedule,
offline in headless Chrome, through the same harness as
render_music_review.py.

Phase changes take effect at the next cycle boundary, as they do live. The
first chapter's phase opens the film; each later chapter's phase is placed on
the cycle boundary nearest its start (25-36 s cycles), so a chapter shorter
than a cycle may share its neighbour's phase. The schedule actually rendered is returned and
written beside the WAV so the edit can show what the music did.

Usage (from the repository root):
    uv run --with playwright python web/scripts/render_soundtrack.py \\
        --plan docs/media/series-v1.5.0/production-plan.json --film overview \\
        --out tmp/soundtrack/overview.wav

Without narration the chapter starts come from each scene's
`target_seconds` in the plan; scripts/render_video_series.py passes the real
chapter starts once narration timing exists.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from render_music_review import SEED, OfflineEngine, engine_sha256  # noqa: E402

ORIGIN = 0.12  # FlowMusicEngine.renderInto starts the first cycle here


def phase_schedule(chapters: list[tuple[float, str]], cycle_seconds: float, seconds: float | None = None) -> list[dict]:
    """Place each chapter's phase on a cycle boundary.

    The first chapter owns cycle 0. Each later chapter goes to the boundary
    nearest its start, never before cycle 1; when two land on one boundary
    the later chapter wins. Changes at or after `seconds` are dropped.
    """

    if not chapters:
        raise ValueError("at least one chapter is required")
    first_start, first_phase = chapters[0]
    by_cycle: dict[int, dict] = {0: {"cycle": 0, "phase": first_phase, "requested_at": round(first_start, 3)}}
    for start, phase in chapters[1:]:
        cycle = max(1, round((start - ORIGIN) / cycle_seconds))
        by_cycle[cycle] = {"cycle": cycle, "phase": phase, "requested_at": round(start, 3)}
    schedule, current = [], None
    for cycle in sorted(by_cycle):
        step = {**by_cycle[cycle], "effective_at": round(ORIGIN + cycle * cycle_seconds, 3)}
        if step["phase"] == current or (seconds is not None and cycle and step["effective_at"] >= seconds):
            continue
        current = step["phase"]
        schedule.append(step)
    return schedule


def render_soundtrack(target: Path, theme: str, seconds: float, chapters: list[tuple[float, str]],
                      seed: int = SEED) -> dict:
    """Render the WAV and return a score record (theme, seed, engine hash, schedule, levels)."""

    with OfflineEngine() as engine:
        cycle = engine.cycle_seconds(theme)
        schedule = phase_schedule(chapters, cycle, seconds)
        levels = engine.render(target, theme, seconds, [{"cycle": s["cycle"], "phase": s["phase"]} for s in schedule], seed)
    return {
        "engine": "web/app/flow-music.ts FlowMusicEngine (OfflineAudioContext)",
        "engine_sha256": engine_sha256(),
        "theme": theme,
        "seed": seed,
        "duration": round(seconds, 3),
        "cycle_seconds": round(cycle, 3),
        "requested": [{"at": round(start, 3), "phase": phase} for start, phase in chapters],
        "schedule": schedule,
        "levels": {k: v for k, v in levels.items() if k != "file"},
    }


def planned_chapters(video: dict) -> tuple[float, list[tuple[float, str]]]:
    """Chapter starts from the plan's target durations, for rendering before narration exists."""

    starts, at = [], 0.0
    for scene in video["scenes"]:
        starts.append((at, scene["music_phase"]))
        at += float(scene["target_seconds"])
    return at, starts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--film", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seconds", type=float, help="override the planned duration")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    video = next((v for v in plan["videos"] if v["id"] == args.film), None)
    if video is None:
        raise SystemExit(f"no film {args.film!r} in {args.plan}")
    duration, chapters = planned_chapters(video)
    record = render_soundtrack(args.out, video["theme"], args.seconds or duration, chapters)
    args.out.with_suffix(".json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"file": str(args.out), **record["levels"], "schedule": record["schedule"]}))


if __name__ == "__main__":
    main()
