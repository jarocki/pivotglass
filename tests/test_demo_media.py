"""Portable publication gates for the current synthetic guided demonstration."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "docs" / "media"
STEM = "pivotglass-guided-demo-v1.0.0"


def test_current_public_navigation_links_current_video_and_assets_exist():
    current = "pivotglass-overview-v1.5.0"
    for relative in ("README.md", "docs/README.md", "docs/USER_GUIDE.md", "docs/QUICKSTART.md"):
        text = (ROOT / relative).read_text()
        assert f"series-v1.5.0/{current}.mp4" in text, relative
        assert "series-v1.0.0" not in text and "being remade" not in text, relative
    video = MEDIA / "series-v1.5.0" / f"{current}.mp4"
    assert video.stat().st_size > 1024
    with video.open("rb") as handle:
        assert b"ftyp" in handle.read(64), "Expected an ISO media container."
    for suffix in (".vtt", ".html", "-poster.png"):
        assert (MEDIA / "series-v1.5.0" / f"{current}{suffix}").stat().st_size > 0


def test_v1_0_guided_demo_remains_published_history():
    manifest = json.loads((MEDIA / "pivotglass-guided-demo-manifest-v1.0.0.json").read_text())
    assert manifest["version"] == "1.0.0"
    assert manifest["synthetic"] is True
    assert manifest["network_enrichment"] is False
    duration = manifest["duration"]
    assert duration > 0
    assert manifest["chapters"]
    previous_end = 0.0
    for chapter in manifest["chapters"]:
        assert chapter["chapter"] and chapter["capture"] and chapter["narration"]
        assert chapter["duration"] > 0
        assert abs(chapter["start"] - previous_end) < 0.005
        previous_end = chapter["start"] + chapter["duration"]
    assert abs(previous_end - duration) < 0.005
    captions = (MEDIA / f"{STEM}.vtt").read_text()
    assert captions.startswith("WEBVTT")
    stamps = re.findall(r"(\d\d):(\d\d):(\d\d)\.(\d\d\d)", captions)
    assert len(stamps) >= 2
    seconds = [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in stamps]
    assert seconds == sorted(seconds)
    assert max(seconds) <= duration + 0.005


# --------------------------------------------------------------- video series

SERIES_V1 = MEDIA / "series-v1.0.0"
SERIES_V15 = MEDIA / "series-v1.5.0"
PHASES = {"idle", "investigating", "caution", "complete"}


def _engine_themes() -> set[str]:
    """Theme ids of the cockpit's music engine, the only music authority for v1.5 films."""
    source = (ROOT / "web" / "app" / "flow-music.ts").read_text()
    block = source.split("export const SCORE_BIBLES", 1)[1]
    return set(re.findall(r"^  (\w+):\{identity:", block, re.MULTILINE))


def test_v1_0_series_remains_published_history():
    plan = json.loads((SERIES_V1 / "production-plan.json").read_text())
    assert plan["version"] == "1.0.0"
    for video in plan["videos"]:
        stem = f"pivotglass-{video['id']}-v1.0.0"
        for suffix in (".mp4", ".vtt", "-transcript.md", ".json", "-poster.png", ".html"):
            assert (SERIES_V1 / f"{stem}{suffix}").stat().st_size > 0, f"{stem}{suffix}"
        assert json.loads((SERIES_V1 / f"{stem}.json").read_text())["version"] == "1.0.0"
        for scene in video["scenes"]:
            for capture in scene["captures"]:
                assert (SERIES_V1 / capture).is_file(), capture


def test_v1_5_plan_names_five_films_with_real_captures_and_engine_music():
    plan = json.loads((SERIES_V15 / "production-plan.json").read_text())
    assert plan["version"] == "1.5.0"
    assert plan["synthetic"] is True and plan["network_enrichment"] is False
    assert [v["id"] for v in plan["videos"]] == ["overview", "analyst", "pivot", "visualization", "report"]
    themes = _engine_themes()
    for video in plan["videos"]:
        assert video["theme"] in themes, video["theme"]
        assert video["title"] and video["purpose"] and video["pace"] > 0
        low, high = (60, 90) if video["id"] == "overview" else (90, 130)
        assert low <= video["target_seconds"] <= high, (video["id"], video["target_seconds"])
        assert abs(sum(s["target_seconds"] for s in video["scenes"]) - video["target_seconds"]) < 0.5
        for scene in video["scenes"]:
            assert scene["chapter"] and scene["captures"]
            assert scene["narration"].strip() and "\n" not in scene["narration"].strip()
            assert scene["music_phase"] in PHASES
            assert scene["target_seconds"] > 0
            for capture in scene["captures"]:
                assert (SERIES_V15 / capture).is_file(), capture
                if capture.startswith("captures/"):
                    assert capture.startswith(f"captures/{video['id']}/"), capture


def test_v1_5_descript_scripts_are_generated_from_the_plan():
    from scripts.render_video_series import load_plan, script_name, script_text

    plan = load_plan(SERIES_V15 / "production-plan.json")
    for video in plan["videos"]:
        script = SERIES_V15 / script_name(video, plan)
        assert script.read_text() == script_text(video), f"{script.name} drifted; run render_video_series.py scripts"
        assert len(script.read_text().strip().split("\n\n")) == len(video["scenes"])


def test_v1_5_rendered_films_are_consistent_once_present():
    """Every film of a published series is present; each present film is internally consistent."""
    plan = json.loads((SERIES_V15 / "production-plan.json").read_text())
    for video in plan["videos"]:
        stem = f"pivotglass-{video['id']}-v1.5.0"
        if not (SERIES_V15 / f"{stem}.mp4").is_file():
            assert plan["status"] != "published", f"{stem}.mp4 is missing from a published series"
            continue
        manifest = json.loads((SERIES_V15 / f"{stem}.json").read_text())
        assert manifest["version"] == "1.5.0"
        assert manifest["synthetic"] is True and manifest["network_enrichment"] is False
        assert "flow-music.ts" in manifest["music"]["engine"]
        assert len(manifest["chapters"]) == len(video["scenes"])
        previous_end = 0.0
        for chapter in manifest["chapters"]:
            assert abs(chapter["start"] - previous_end) < 0.005
            previous_end = chapter["start"] + chapter["duration"]
        assert abs(previous_end - manifest["duration"]) < 0.005
        captions = (SERIES_V15 / f"{stem}.vtt").read_text()
        assert captions.startswith("WEBVTT")
        stamps = re.findall(r"(\d\d):(\d\d):(\d\d)\.(\d\d\d)", captions)
        seconds = [int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000 for h, m, s, ms in stamps]
        assert seconds == sorted(seconds) and max(seconds) <= manifest["duration"] + 0.005
        for suffix in ("-transcript.md", "-poster.png", ".html"):
            assert (SERIES_V15 / f"{stem}{suffix}").stat().st_size > 0


def test_narration_alignment_finds_each_chapter_start_in_the_srt():
    from scripts.render_video_series import align_paragraphs

    srt = (
        "1\n00:00:00,000 --> 00:00:02,000\nOne indicator can open\n\n"
        "2\n00:00:02,000 --> 00:00:04,000\na whole investigation.\n\n"
        "3\n00:00:04,500 --> 00:00:06,500\nOpen a report and\n\n"
        "4\n00:00:06,500 --> 00:00:08,000\nit fills the screen.\n"
    )
    timing = align_paragraphs(srt, ["One indicator can open a whole investigation.", "Open a report and it fills the screen."], 9.0)
    assert [(p["start"], p["end"]) for p in timing["paragraphs"]] == [(0.0, 4.5), (4.5, 9.0)]
    try:
        align_paragraphs(srt, ["One indicator can open a whole investigation.", "Something never said aloud."], 9.0)
    except ValueError as error:
        assert "paragraph(s) [2]" in str(error)
    else:
        raise AssertionError("a paragraph absent from the SRT must fail loudly")


def test_soundtrack_phase_changes_land_on_the_nearest_cycle_boundary():
    import sys

    sys.path.insert(0, str(ROOT / "web" / "scripts"))
    from render_soundtrack import phase_schedule

    schedule = phase_schedule([(0, "idle"), (10, "investigating"), (25, "investigating"), (50, "complete")], 30.0)
    assert [(s["cycle"], s["phase"]) for s in schedule] == [(0, "idle"), (1, "investigating"), (2, "complete")]
    assert phase_schedule([(0, "idle"), (40, "complete")], 30.0, seconds=45.0)[-1]["phase"] == "complete"
    assert [s["phase"] for s in phase_schedule([(0, "idle"), (80, "complete")], 30.0, seconds=75.0)] == ["idle"]
    schedule = phase_schedule([(0, "idle"), (20, "investigating"), (70, "caution")], 30.0)
    assert [(s["cycle"], s["phase"], s["effective_at"]) for s in schedule] == [
        (0, "idle", 0.12), (1, "investigating", 30.12), (2, "caution", 60.12)
    ]
