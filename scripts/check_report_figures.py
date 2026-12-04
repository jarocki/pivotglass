"""Check that the cockpit's figure sanitiser keeps every report figure and strips hostile SVG.

The cockpit draws report figures with Mermaid's prebuilt bundle, which carries
its own copy of DOMPurify, then sanitises Mermaid's SVG again with its own
pinned DOMPurify before the SVG enters the page (``web/app/report-view.tsx``,
config ``web/app/figure-sanitize.json``). This check runs both in a real
browser:

1. Every Mermaid figure in ``docs/reports/examples`` is drawn, and the
   re-sanitised SVG must equal Mermaid's SVG exactly. A config that is too
   strict fails here (labels or accessibility roles silently disappear).
2. Hostile SVG -- scripts, event handlers, ``javascript:`` links, HTML smuggled
   through ``foreignObject`` -- must come out with none of them left.

Run after ``npm --prefix web ci``::

    uv run --with playwright python scripts/check_report_figures.py

Pass ``--chromium PATH`` to use an already-installed Chromium build.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
MERMAID = WEB / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"
PURIFY = WEB / "node_modules" / "dompurify" / "dist" / "purify.min.js"
CONFIG = WEB / "app" / "figure-sanitize.json"
EXAMPLES = ROOT / "docs" / "reports" / "examples"

HOSTILE = [
    '<svg xmlns="http://www.w3.org/2000/svg"><script>window.PWNED=1</script><g></g></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><g onload="window.PWNED=1"><rect onclick="window.PWNED=1"/></g></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><a href="javascript:window.PWNED=1"><text>x</text></a></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><div xmlns="http://www.w3.org/1999/xhtml">'
    '<img src="x" onerror="window.PWNED=1"><iframe src="javascript:1"></iframe>'
    "<script>window.PWNED=1</script></div></foreignObject></svg>",
    '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject><form action="https://example.invalid">'
    '<input name="q"><button>go</button></form><textarea></textarea><select><option>1</option></select><object data="x"></object><embed src="x"></foreignObject></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><animate attributeName="href" to="javascript:1"/>'
    '<set attributeName="onmouseover" to="window.PWNED=1"/></svg>',
]
FORBIDDEN = re.compile(
    r"<script|<iframe|<object|<embed|<form|<input|<button|<textarea|<select|\son[a-z]+=|javascript:",
    re.I,
)

PAGE_SCRIPT = """
async ({figures, config, hostile}) => {
  mermaid.initialize({startOnLoad: false, securityLevel: "strict", theme: "neutral", flowchart: {htmlLabels: false}});
  const normal = (markup) => { const d = document.createElement("div"); d.innerHTML = markup; return d.innerHTML; };
  const drawn = [];
  for (const [index, figure] of figures.entries()) {
    try {
      const {svg} = await mermaid.render(`check-figure-${index}`, figure.source);
      const clean = DOMPurify.sanitize(svg, config);
      drawn.push({name: figure.name, same: normal(svg) === normal(clean),
                  removed: DOMPurify.removed.map(r => r.element ? r.element.nodeName : `@${r.attribute.name}`)
                                            .filter(name => name !== "BODY")});
    } catch (error) { drawn.push({name: figure.name, error: String(error)}); }
  }
  const stripped = hostile.map(markup => {
    const host = document.createElement("div");
    host.innerHTML = DOMPurify.sanitize(markup, config);
    document.body.append(host);
    return host.innerHTML;
  });
  return {drawn, stripped, pwned: Boolean(window.PWNED), version: DOMPurify.version};
}
"""


def example_figures() -> list[dict[str, str]]:
    figures = []
    for path in sorted(EXAMPLES.glob("*.md")):
        for index, source in enumerate(re.findall(r"```mermaid\n(.*?)```", path.read_text(), re.S)):
            figures.append({"name": f"{path.stem}#{index + 1}", "source": source})
    return figures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--chromium", help="path to a Chromium executable")
    args = parser.parse_args()

    for required in (MERMAID, PURIFY, CONFIG):
        if not required.exists():
            print(
                f"missing {required.relative_to(ROOT)}; run `npm --prefix web ci` first",
                file=sys.stderr,
            )
            return 2
    figures = example_figures()
    if not figures:
        print(f"no Mermaid figures found in {EXAMPLES.relative_to(ROOT)}", file=sys.stderr)
        return 2

    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = (
            playwright.chromium.launch(executable_path=args.chromium)
            if args.chromium
            else playwright.chromium.launch()
        )
        page = browser.new_page()
        page.set_content(
            "<!doctype html><html><head><meta charset='utf-8'></head><body></body></html>"
        )
        page.add_script_tag(path=str(MERMAID))
        page.add_script_tag(path=str(PURIFY))
        result = page.evaluate(
            PAGE_SCRIPT,
            {"figures": figures, "config": json.loads(CONFIG.read_text()), "hostile": HOSTILE},
        )
        browser.close()

    failures = []
    for figure in result["drawn"]:
        if "error" in figure:
            failures.append(f"{figure['name']}: Mermaid could not draw it: {figure['error']}")
        elif not figure["same"]:
            failures.append(
                f"{figure['name']}: sanitiser changed the figure (removed {sorted(set(figure['removed']))})"
            )
    for markup, clean in zip(HOSTILE, result["stripped"], strict=True):
        if FORBIDDEN.search(clean):
            failures.append(f"hostile input survived: {markup[:70]}... -> {clean[:120]}")
    if result["pwned"]:
        failures.append("a hostile payload executed")

    print(
        f"DOMPurify {result['version']}; {len(result['drawn'])} example figures, {len(HOSTILE)} hostile inputs"
    )
    if failures:
        print("\n".join(f"FAIL {failure}" for failure in failures))
        return 1
    print("every figure unchanged; every hostile input stripped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
