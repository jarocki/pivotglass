"""Render procedural-music review WAVs through the real web engine.

Listening aid only; not part of the test suite. The engine in
web/app/flow-music.ts is type-stripped by Node, injected into headless Chrome,
and rendered into an OfflineAudioContext via FlowMusicEngine.renderInto(), so
the audio is produced by the same synthesis code the cockpit plays.

Usage (from the repository root):
    uv run --with playwright python web/scripts/render_music_review.py [--seconds 180] [--only the_matrix]

Output: tmp/music-review/<theme>-<phase>.wav (32 kHz, 16-bit stereo, engine
level at volume 100, not normalised).
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "web" / "app" / "flow-music.ts"
OUT = ROOT / "tmp" / "music-review"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SAMPLE_RATE = 32_000
SEED = 0x51C0FFEE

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

RENDER = """
async ({theme, phase, seconds, rate, seed}) => {
  const {FlowMusicEngine} = window.__flowMusic;
  const context = new OfflineAudioContext(2, Math.ceil(seconds * rate), rate);
  const engine = new FlowMusicEngine(theme, 100, seed, {context});
  engine.setPhase(phase);
  engine.renderInto(seconds);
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seconds", type=float, default=180)
    parser.add_argument("--only", help="render only this theme id")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    script = subprocess.run(["node", "-e", STRIP, str(ENGINE)], check=True, capture_output=True, text=True).stdout
    script += "\nwindow.__flowMusic={FlowMusicEngine};\n"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME, headless=True)
        page = browser.new_page()
        page.set_content("<!doctype html><title>music review</title>")
        page.add_script_tag(content=script, type="module")
        page.wait_for_function("window.__flowMusic !== undefined")
        for theme, phase in JOBS:
            if args.only and theme != args.only:
                continue
            result = page.evaluate(RENDER, {"theme": theme, "phase": phase, "seconds": args.seconds, "rate": SAMPLE_RATE, "seed": SEED})
            target = OUT / f"{theme}-{phase}.wav"
            target.write_bytes(base64.b64decode(result["wav"]))
            print(json.dumps({"file": str(target), "peak_dbfs": round(20 * math.log10(max(result["peak"], 1e-9)), 1),
                              "rms_dbfs": round(20 * math.log10(max(result["rms"], 1e-9)), 1)}))
        browser.close()


if __name__ == "__main__":
    main()
