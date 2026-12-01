"""Render procedural-music review WAVs through the real web engine.

Listening aid only; not part of the test suite. The engine in
web/app/flow-music.ts is type-stripped by Node, injected into headless Chrome,
and rendered into an OfflineAudioContext via FlowMusicEngine, so the audio is
produced by the same synthesis code the cockpit plays.

Usage (from the repository root):
    uv run --with playwright python web/scripts/render_music_review.py [--seconds 180] [--only the_matrix]

Output: tmp/music-review/<theme>-<phase>.wav (32 kHz, 16-bit stereo, engine
level at volume 100, not normalised).

`OfflineEngine` is also the harness behind web/scripts/render_soundtrack.py,
which renders a film soundtrack with phase changes at chosen cycles.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "web" / "app" / "flow-music.ts"
OUT = ROOT / "tmp" / "music-review"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SAMPLE_RATE = 32_000
SEED = 0x51C0FFEE
PHASES = ("idle", "investigating", "caution", "complete")

JOBS = [
    *[(theme, "investigating") for theme in
      ("default", "chuck_norris", "full_troll", "hal9000", "sherlock_holmes", "neuromancer", "the_matrix")],
    ("default", "idle"),
    ("sherlock_holmes", "idle"),
    ("neuromancer", "complete"),
    ("the_matrix", "caution"),
]

STRIP = (
    "const {stripTypeScriptTypes}=require('node:module');"
    "process.stdout.write(stripTypeScriptTypes(require('node:fs').readFileSync(process.argv[1],'utf8')))"
)

# One render path for review clips and soundtracks. `schedule` is a list of
# {cycle, phase}; the first entry must be cycle 0. A single entry is exactly
# setPhase + renderInto, as in the original review renderer. Later entries
# drive the engine's own scheduler (`pump`, the method the cockpit's 100 ms
# timer calls) up to just before each cycle boundary and then call setPhase,
# so the change lands on that boundary exactly as it would live.
RENDER = """
async ({theme, seconds, rate, seed, schedule}) => {
  const {FlowMusicEngine, musicCycleDuration} = window.__flowMusic;
  const context = new OfflineAudioContext(2, Math.ceil(seconds * rate), rate);
  const engine = new FlowMusicEngine(theme, 100, seed, {context});
  const origin = 0.12, cycle = musicCycleDuration(theme), lead = 0.05;
  if (!schedule.length || schedule[0].cycle !== 0) throw new Error("schedule must start at cycle 0");
  engine.setPhase(schedule[0].phase);
  const later = schedule.slice(1);
  if (!later.length) engine.renderInto(seconds);
  else {
    if (typeof engine.pump !== "function") throw new Error("FlowMusicEngine scheduler (pump) not found");
    const boundary = (k) => Math.min(seconds, origin + k * cycle - lead);
    engine.renderInto(boundary(later[0].cycle));
    later.forEach((step, i) => {
      engine.setPhase(step.phase);
      engine.pump(0, i + 1 < later.length ? boundary(later[i + 1].cycle) : seconds);
    });
  }
  const buffer = await context.startRendering();
  const left = buffer.getChannelData(0), right = buffer.getChannelData(1), frames = buffer.length;
  const bytes = new ArrayBuffer(44 + frames * 4), view = new DataView(bytes);
  const text = (offset, value) => { for (let i = 0; i < value.length; i++) view.setUint8(offset + i, value.charCodeAt(i)); };
  text(0, "RIFF"); view.setUint32(4, 36 + frames * 4, true); text(8, "WAVE"); text(12, "fmt ");
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 2, true);
  view.setUint32(24, rate, true); view.setUint32(28, rate * 4, true); view.setUint16(32, 4, true); view.setUint16(34, 16, true);
  text(36, "data"); view.setUint32(40, frames * 4, true);
  let peak = 0, sum = 0;
  for (let i = 0; i < frames; i++) for (const [channel, data] of [[0, left], [1, right]]) {
    const v = Math.max(-1, Math.min(1, data[i])); peak = Math.max(peak, Math.abs(v)); sum += v * v;
    view.setInt16(44 + i * 4 + channel * 2, v < 0 ? v * 0x8000 : v * 0x7fff, true);
  }
  const raw = new Uint8Array(bytes); let binary = "";
  for (let i = 0; i < raw.length; i += 0x8000) binary += String.fromCharCode.apply(null, raw.subarray(i, i + 0x8000));
  return {wav: btoa(binary), peak, rms: Math.sqrt(sum / (frames * 2))};
}
"""


def engine_source() -> str:
    return ENGINE.read_text(encoding="utf-8")


def engine_sha256() -> str:
    return hashlib.sha256(ENGINE.read_bytes()).hexdigest()


class OfflineEngine:
    """Headless Chrome with the type-stripped engine loaded; use as a context manager."""

    def __enter__(self):
        from playwright.sync_api import sync_playwright

        script = subprocess.run(["node", "-e", STRIP, str(ENGINE)], check=True, capture_output=True, text=True).stdout
        script += "\nwindow.__flowMusic={FlowMusicEngine, musicCycleDuration, planArrangement};\n"
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(executable_path=CHROME, headless=True)
        self.page = self._browser.new_page()
        self.page.set_content("<!doctype html><title>music render</title>")
        self.page.add_script_tag(content=script, type="module")
        self.page.wait_for_function("window.__flowMusic !== undefined")
        return self

    def __exit__(self, *exc):
        self._browser.close()
        self._playwright.stop()

    def cycle_seconds(self, theme: str) -> float:
        return float(self.page.evaluate("t => window.__flowMusic.musicCycleDuration(t)", theme))

    def render(self, target: Path, theme: str, seconds: float, schedule: list[dict], seed: int = SEED) -> dict:
        for step in schedule:
            if step["phase"] not in PHASES:
                raise ValueError(f"unknown phase {step['phase']!r}")
        result = self.page.evaluate(
            RENDER, {"theme": theme, "seconds": seconds, "rate": SAMPLE_RATE, "seed": seed, "schedule": schedule}
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(base64.b64decode(result["wav"]))
        return {
            "file": str(target),
            "peak_dbfs": round(20 * math.log10(max(result["peak"], 1e-9)), 1),
            "rms_dbfs": round(20 * math.log10(max(result["rms"], 1e-9)), 1),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seconds", type=float, default=180)
    parser.add_argument("--only", help="render only this theme id")
    args = parser.parse_args()
    with OfflineEngine() as engine:
        for theme, phase in JOBS:
            if args.only and theme != args.only:
                continue
            print(json.dumps(engine.render(OUT / f"{theme}-{phase}.wav", theme, args.seconds, [{"cycle": 0, "phase": phase}])))


if __name__ == "__main__":
    main()
