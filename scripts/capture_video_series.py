#!/usr/bin/env python3
"""Capture the v1.5.0 video series stills from the real web cockpit.

Every still is a screenshot of the built cockpit (`web/out`) driven by
Playwright at the 1265x712 viewport the v1.0.0 series used. The cases are
synthetic and offline: the learning case (`workspace learn`), the report test
fixture (`tests/report_fixtures.build_strategic_workspace`), and a small graph
bundling fixture defined below. Every indicator is a reserved documentation
value (RFC 2606/6761, RFC 5737, RFC 3849). Nothing here enriches, and the
browser aborts any request that is not to the loopback cockpit.

One command does everything (seed, serve, capture, stop):

    uv run --with playwright --with pymupdf python scripts/capture_video_series.py

It wipes and rebuilds ``tmp/video-home/.pivotglass``, starts the cockpit on
port 8797 with that isolated HOME, writes
``docs/media/series-v1.5.0/captures/<film>/<NN>-<slug>.png`` and stops the
server. ``--only <film>`` captures one film (its shots depend on earlier
actions in the same film only).

The same steps by hand, for debugging a shot:

    HOME=$PWD/tmp/video-home uv run python scripts/capture_video_series.py seed
    HOME=$PWD/tmp/video-home HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9 \\
      NO_PROXY=127.0.0.1,localhost \\
      uv run python -c "from pivotglass.web.server import run_web; run_web(port=8797, open_browser=False)"
    uv run --with playwright --with pymupdf python scripts/capture_video_series.py capture --url http://127.0.0.1:8797

The proxy variables point every HTTP client in the server at a closed port, a
second guard against enrichment in addition to the reserved values (the pivot
policy refuses them before any request is made). Capture state is cumulative
within a run: issuing reports and the pivot run change the seeded workspaces,
so re-seed before re-capturing.
"""

from __future__ import annotations

import argparse
import base64
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERIES = ROOT / "docs" / "media" / "series-v1.5.0"
CAPTURES = SERIES / "captures"
HOME = ROOT / "tmp" / "video-home"
WORK = ROOT / "tmp" / "video-capture"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 8797
VIEWPORT = {"width": 1265, "height": 712}
MARKING = "TLP:CLEAR // SYNTHETIC TRAINING DATA"

# A synthetic source for focus mode. Known values come from the learning case;
# the others are new. All are reserved documentation values.
SYNTHETIC_BRIEF = """<!doctype html><html><head><meta charset="utf-8"><title>Synthetic training brief</title></head><body>
<h1>Synthetic training brief: invoice lure follow-up</h1>
<p><strong>TLP:CLEAR // SYNTHETIC TRAINING DATA.</strong> Every value below is reserved for documentation.</p>
<h2>Summary</h2>
<p>The invoice viewer lure contacted <code>beacon-check.example</code>, which resolved to <code>198.51.100.42</code>.
The landing page was <code>https://beacon-check.example/account/verify</code>.</p>
<h2>New observations</h2>
<ul>
<li>A second domain, <code>relay-update.example</code>, resolved to <code>203.0.113.17</code> during the same week.</li>
<li>The lure was mailed from <code>billing@invoices.example</code>.</li>
<li>A follow-up payload was hosted at <code>https://relay-update.example/dl/viewer.zip</code>.</li>
</ul>
<h2>Analyst note</h2>
<p>Shared hosting could explain the overlap. Ownership evidence has not been collected.</p>
</body></html>
"""


# --------------------------------------------------------------------------- seed


def _require_isolated_home() -> Path:
    home = Path.home().resolve()
    if not home.is_relative_to((ROOT / "tmp").resolve()):
        raise SystemExit(f"Refusing to seed: HOME must be under {ROOT / 'tmp'}, not {home}.")
    return home


def _seed_bundle_workspace(data_dir: Path) -> None:
    """Thirty addresses behind one hub, so the graph draws them as one bundle (#41)."""

    from stix2 import DomainName, IPv4Address, Relationship

    from pivotglass.core.workspace import WorkspaceManager

    manager = WorkspaceManager(workspace_dir=data_dir / "workspaces")
    manager.create("bundle-demo")
    manager.switch("bundle-demo")
    stamp = "2026-01-15T03:14:15Z"
    namespace = uuid.UUID("5d1e3c1a-0b6f-4c55-9a3e-6c0a1f7b2e11")

    def relate(source, target, kind):
        rid = f"relationship--{uuid.uuid5(namespace, f'{source.id}|{kind}|{target.id}')}"
        return Relationship(id=rid, source_ref=source.id, target_ref=target.id, relationship_type=kind,
                            created=stamp, modified=stamp)

    hub = DomainName(value="hub.example.net")
    side = DomainName(value="side.example.org")
    pool = [IPv4Address(value=f"198.51.100.{n}") for n in range(1, 31)]
    pair = [DomainName(value="a.example.net"), DomainName(value="b.example.net")]
    shared = IPv4Address(value="203.0.113.10")
    objects = [hub, side, *pool, *pair, shared]
    objects += [relate(hub, ip, "resolves-to") for ip in pool]
    objects += [relate(side, pool[0], "resolves-to"), relate(side, pool[1], "resolves-to")]
    objects += [relate(domain, shared, "resolves-to") for domain in pair]
    manager.store_stix_objects(
        objects,
        module_name="synthetic/bundle-fixture",
        target="hub.example.net",
        fetched_at=stamp,
        handling_marking=MARKING,
        source_dependence_group="synthetic-bundle",
    )


def seed() -> None:
    home = _require_isolated_home()
    data_dir = home / ".pivotglass"
    if data_dir.exists():
        shutil.rmtree(data_dir)
    sys.path.insert(0, str(ROOT))
    from pivotglass.web.server import WebCockpitService
    from tests.report_fixtures import build_strategic_workspace

    receipt = WebCockpitService().execute_command("workspace learn release-tour")
    if receipt.get("error"):
        raise SystemExit(receipt["error"])
    build_strategic_workspace(data_dir, "report-studio")
    _seed_bundle_workspace(data_dir)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "synthetic-brief.html").write_text(SYNTHETIC_BRIEF, encoding="utf-8")
    print(f"Seeded release-tour, report-studio and bundle-demo under {data_dir}")


# ------------------------------------------------------------------------ cockpit


class Cockpit:
    """Small helpers over one Playwright page; each shot names what it shows."""

    def __init__(self, page, url: str):
        self.page = page
        self.url = url
        self.blocked: list[str] = []
        page.route("**/*", self._only_loopback)

    def _only_loopback(self, route):
        target = route.request.url
        if target.startswith((self.url, "data:", "blob:", "about:")):
            route.continue_()
        else:
            self.blocked.append(target)
            route.abort()

    # navigation -----------------------------------------------------------
    def open(self, workspace: str):
        self.workspace = workspace
        self.page.goto(self.url + "/")
        self.page.wait_for_selector('[aria-label="Investigation target"]')
        self.page.wait_for_timeout(1200)
        self.command(f"workspace switch {workspace}", 1500)
        self.close_result()
        self.top()

    def command(self, text: str, wait: int = 1800, enter: bool = True):
        field = self.page.get_by_label("Investigation target")
        field.fill(text)
        if enter:
            field.press("Enter")
            self.page.wait_for_timeout(wait)

    def close_result(self):
        if self.page.locator(".command-result-backdrop").count():
            self.page.get_by_role("button", name="Close command result").click()
            self.page.wait_for_timeout(400)

    def escape(self, times: int = 1):
        for _ in range(times):
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(300)

    def top(self):
        self.page.evaluate("window.scrollTo(0, 0)")
        self.page.wait_for_timeout(200)

    def tab(self, name: str):
        self.page.get_by_role("button", name=name, exact=True).first.click()
        self.page.wait_for_timeout(1200)
        self.top()

    def maximize(self, pane: str):
        self.page.get_by_role("button", name=f"Maximize {pane}").click()
        self.page.wait_for_timeout(900)

    def view(self, view_id: str, wait: int = 1800):
        chooser = self.page.locator("select").filter(has=self.page.locator(f'option[value="{view_id}"]'))
        chooser.select_option(view_id)
        self.page.wait_for_timeout(wait)

    def scroll_to(self, selector: str, block: str = "center", nth: int = 0):
        self.page.evaluate(
            "([s, b, n]) => document.querySelectorAll(s)[n].scrollIntoView({block: b})", [selector, block, nth]
        )
        self.page.wait_for_timeout(500)

    # reports --------------------------------------------------------------
    def report(self, type_id: str):
        self.close_result()
        self.command(f"report {type_id}", 2000)
        self.settle_figures()

    def settle_figures(self):
        """Wait until the drawn figure count stops changing, then require no failed figure."""
        last = -1
        for _ in range(60):
            count = self.page.evaluate("document.querySelectorAll('.report-figure svg').length")
            if count == last:
                break
            last = count
            self.page.wait_for_timeout(900)
        expected = self.page.locator(".report-figure").count()
        if self.page.locator(".report-figure-error-note").count():
            raise RuntimeError("A report figure failed to draw.")
        if last != expected:
            raise RuntimeError(f"{last} of {expected} report figures drew.")

    def figure(self, nth: int = 0, block: str = "center"):
        self.scroll_to(".report-figure", block, nth)

    # output -----------------------------------------------------------------
    def shot(self, film: str, name: str, page=None):
        page = page or self.page
        page.evaluate("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
        page.mouse.move(VIEWPORT["width"] - 2, VIEWPORT["height"] - 2)
        page.wait_for_timeout(350)
        target = CAPTURES / film / f"{name}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(target))
        print(f"  {target.relative_to(ROOT)}", flush=True)


# --------------------------------------------------------------------- shot lists


def focus_brief(c: Cockpit):
    c.page.get_by_label("Choose a source to review").set_input_files(str(WORK / "synthetic-brief.html"))
    c.page.wait_for_selector('[aria-label="Close focus mode"]')
    c.page.wait_for_timeout(1500)


def pivot_status(c: Cockpit):
    c.command("pivot beacon-check.example depth:2 budget:10", 4000)
    c.close_result()
    c.command("pivot status", 2000)


def menu_with_music(c: Cockpit):
    open_menu(c)
    sound = c.page.locator("#main-menu details", has_text="Characters, sound, and badges")
    if not sound.evaluate("d => d.open"):
        sound.locator("summary").click()
        c.page.wait_for_timeout(400)
    music = c.page.locator("#main-menu button", has_text="Enable generative music")
    music.scroll_into_view_if_needed()
    music.click()
    c.page.wait_for_timeout(500)
    c.page.locator("#main-menu button", has_text="Mute music").evaluate("b => b.scrollIntoView({block: 'start'})")
    c.page.wait_for_timeout(800)


def open_menu(c: Cockpit, item: str | None = None):
    c.page.get_by_role("button", name="Menu").first.click()
    c.page.wait_for_selector("#main-menu")
    c.page.wait_for_timeout(400)
    if item:
        c.page.locator("#main-menu button", has_text=item).click()
        c.page.wait_for_timeout(1500)


def pir_panel(c: Cockpit):
    c.command("analysis pir threat_actor_campaign operational", 1800)
    # Reload so the panel mounts with the recorded requirement (verdict view, not the editor).
    c.open(c.workspace)
    open_menu(c, "Workbench: questions and hypotheses")
    c.scroll_to(".pir-panel", "center")


def drawer(c: Cockpit, value: str):
    c.page.get_by_role("button", name=value, exact=True).first.click()
    c.page.wait_for_timeout(1800)


def graph(c: Cockpit):
    c.tab("Visualize")
    c.view("relationship-graph", 2500)
    c.maximize("Visualize")
    c.page.wait_for_timeout(1500)


def overview(c: Cockpit):
    f = "overview"
    c.open("release-tour")
    c.shot(f, "01-cockpit")
    focus_brief(c)
    c.page.keyboard.press("j")
    c.page.keyboard.press("j")
    c.page.wait_for_timeout(500)
    c.shot(f, "02-focus-mode")
    c.open("release-tour")
    pivot_status(c)
    c.shot(f, "03-pivot-status")
    c.open("bundle-demo")
    graph(c)
    c.shot(f, "04-graph-bundled")
    c.open("report-studio")
    c.tab("Visualize")
    c.view("attack-path-lanes")
    c.maximize("Visualize")
    c.shot(f, "05-attack-path-lanes")
    c.open("release-tour")
    pir_panel(c)
    c.shot(f, "06-pir-verdict")
    c.open("report-studio")
    c.report("attack-graph-tree")
    c.maximize("result")
    c.figure(0)
    c.shot(f, "07-report-attack-graph")
    c.open("release-tour")
    menu_with_music(c)
    c.shot(f, "08-menu-theme-music")


def analyst(c: Cockpit):
    f = "analyst"
    c.open("release-tour")
    c.shot(f, "01-next-step")
    pir_panel(c)
    c.shot(f, "02-pir-panel")
    c.open("release-tour")
    focus_brief(c)
    c.shot(f, "03-focus-mode")
    c.page.get_by_label("Filter indicators").fill("is:new")
    c.page.wait_for_timeout(800)
    c.shot(f, "04-focus-new-only")
    c.open("release-tour")
    drawer(c, "beacon-check.example")
    c.shot(f, "05-evidence-drawer")
    c.open("release-tour")
    pivot_status(c)
    c.shot(f, "06-pivot-status")
    c.open("release-tour")
    c.tab("Visualize")
    c.view("competing-hypotheses-matrix")
    c.maximize("Visualize")
    c.shot(f, "07-ach-matrix")
    c.view("recorded-uncertainty")
    c.shot(f, "08-likelihood-confidence")
    c.open("release-tour")
    c.report("investigation-report")
    c.scroll_to(".command-result h2", "start", 1)
    c.shot(f, "09-report-pir")
    c.page.get_by_label("Change summary").fill("Handoff to the next shift")
    c.page.get_by_role("button", name="Issue draft").click()
    c.page.wait_for_timeout(2500)
    c.shot(f, "10-issued-draft")


def pivot(c: Cockpit):
    f = "pivot"
    c.open("release-tour")
    drawer(c, "beacon-check.example")
    c.shot(f, "01-one-indicator")
    c.open("release-tour")
    c.command("pivot beacon-check.example depth:2 budget:10", enter=False)
    c.page.wait_for_timeout(600)
    c.shot(f, "02-pivot-command")
    pivot_status(c)
    c.shot(f, "03-pivot-decisions")
    c.open("release-tour")
    graph(c)
    c.shot(f, "04-graph-learning-case")
    c.open("bundle-demo")
    graph(c)
    c.shot(f, "05-graph-bundled")
    # The force layout keeps settling, so the bundle node never counts as "stable" for a pointer click.
    c.page.locator("svg [aria-label*='bundled; press to expand']").first.dispatch_event("click")
    c.page.wait_for_timeout(1800)
    c.shot(f, "06-graph-bundle-expanded")
    c.open("report-studio")
    open_menu(c, "Models and API keys")
    c.page.wait_for_timeout(1000)
    c.page.evaluate(
        "() => [...document.querySelectorAll('.service-catalog article')]"
        ".find(a => a.textContent.includes('FIRST EPSS')).scrollIntoView({block: 'center'})"
    )
    c.page.wait_for_timeout(600)
    c.shot(f, "07-vulnerability-sources")
    c.open("release-tour")
    c.scroll_to(".indicator-table, [aria-label='Indicators']", "center")
    c.shot(f, "08-ach-line")


def visualization(c: Cockpit):
    f = "visualization"
    c.open("report-studio")
    graph(c)
    c.shot(f, "01-relationship-graph")
    c.open("bundle-demo")
    graph(c)
    c.shot(f, "02-graph-bundled")
    c.open("release-tour")
    c.tab("Visualize")
    c.page.get_by_role("button", name="Coverage 4").click()
    c.page.wait_for_timeout(1500)
    c.maximize("Visualize")
    c.shot(f, "03-coverage")
    c.open("report-studio")
    c.tab("Visualize")
    c.view("attack-path-lanes")
    c.maximize("Visualize")
    c.shot(f, "04-attack-path-lanes")
    c.view("competing-hypotheses-matrix")
    c.shot(f, "05-ach-matrix")
    c.view("recorded-uncertainty")
    c.shot(f, "06-likelihood-confidence")
    c.page.get_by_text("View exact data and caveats").click()
    c.page.wait_for_timeout(800)
    c.scroll_to("details[open]", "start")
    c.shot(f, "07-exact-data")
    c.open("report-studio")
    c.report("kill-chain-mapping")
    c.maximize("result")
    c.figure(0)
    c.shot(f, "08-report-kill-chain")


def report(c: Cockpit):
    f = "report"
    c.open("report-studio")
    c.report("investigation-report")
    c.shot(f, "01-report-dialog")
    c.report("threat-activity-alert")
    c.shot(f, "02-markings-header")
    c.report("attack-graph-tree")
    c.maximize("result")
    c.figure(0)
    c.shot(f, "03-figure-attack-graph")
    c.report("infrastructure-clustering-graph")
    c.maximize("result")
    c.figure(0, "start")
    c.shot(f, "04-figure-relationship-graph")
    c.report("forensic-intrusion-timeline")
    c.maximize("result")
    c.figure(0, "start")
    c.shot(f, "05-figure-intrusion-timeline")
    c.report("ach-attribution-matrix")
    c.maximize("result")
    c.figure(0)
    c.shot(f, "06-figure-ach-heatmap")
    c.report("actor-capability-radar")
    c.maximize("result")
    c.figure(0)
    c.shot(f, "07-figure-capability-radar")
    c.report("investigation-report")
    c.maximize("result")
    c.figure(1)
    c.shot(f, "08-figure-indicators-pie")
    c.report("detection-signature-bundle")
    c.maximize("result")
    c.figure(0)
    c.shot(f, "09-figure-pyramid-of-pain")
    c.report("attack-graph-tree")
    c.maximize("result")
    c.shot(f, "10-maximized")
    with c.page.context.expect_page() as opened:
        c.page.get_by_role("button", name="Pop out result").click()
    popped = opened.value
    popped.set_viewport_size(VIEWPORT)
    popped.wait_for_timeout(3500)
    popped.evaluate("document.querySelector('.report-figure').scrollIntoView({block: 'center'})")
    popped.wait_for_timeout(500)
    c.shot(f, "11-popped-out", page=popped)
    popped.close()
    print_pdf(c, f, "12-print-pdf")
    c.report("threat-activity-alert")
    c.page.get_by_label("Change summary").fill("First draft for the SOC lead")
    c.page.get_by_role("button", name="Issue draft").click()
    c.page.wait_for_timeout(2500)
    c.page.get_by_label("Change summary").fill("Severity confirmed; recommendations owned")
    c.page.get_by_role("button", name="Issue final").click()
    c.page.wait_for_timeout(2500)
    c.shot(f, "13-issued-final")
    c.page.get_by_role("button", name="Issued reports").click()
    c.page.wait_for_timeout(2000)
    c.shot(f, "14-issued-history")
    c.report("detection-signature-bundle")
    formats = c.page.locator("select").filter(has=c.page.locator('option[value="sigma"]'))
    formats.select_option("sigma")
    c.page.wait_for_timeout(400)
    c.scroll_to(".command-result h2", "start", 4)
    c.shot(f, "15-format-sigma")
    c.report("attack-navigator-layer")
    formats = c.page.locator("select").filter(has=c.page.locator('option[value="navigator"]'))
    formats.select_option("navigator")
    c.page.wait_for_timeout(400)
    c.shot(f, "16-format-navigator")


def print_pdf(c: Cockpit, film: str, name: str):
    """Press Print / save PDF, then print the same page to PDF and show two pages of it."""

    import pymupdf

    c.report("attack-graph-tree")
    c.page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; }; }")
    c.page.get_by_role("button", name="Print / save PDF").click()
    if c.page.evaluate("window.__printed") != 1:
        raise RuntimeError("Print / save PDF did not call window.print().")
    pdf = WORK / "report-print.pdf"
    c.page.pdf(path=str(pdf), format="A4", print_background=True)
    document = pymupdf.open(pdf)
    pages = [0, next((i for i in range(1, document.page_count) if "Figure:" in document[i].get_text()), 1)]
    images = [base64.b64encode(document[i].get_pixmap(dpi=110).tobytes("png")).decode() for i in pages]
    count = document.page_count
    sheet = c.page.context.new_page()
    sheet.set_viewport_size(VIEWPORT)
    sheet.set_content(
        "<body style='margin:0;background:#10171b;display:flex;gap:28px;justify-content:center;align-items:center;"
        "height:100vh;font:15px system-ui;color:#d8edf0'>"
        + "".join(
            f"<figure style='margin:0;text-align:center'><img style='height:640px;box-shadow:0 0 0 1px #2a4b52' "
            f"src='data:image/png;base64,{image}'><figcaption>Printed page {page + 1} of {count}</figcaption></figure>"
            for image, page in zip(images, pages, strict=True)
        )
        + "</body>"
    )
    sheet.wait_for_timeout(500)
    c.shot(film, name, page=sheet)
    sheet.close()


FILMS = {
    "overview": overview,
    "analyst": analyst,
    "pivot": pivot,
    "visualization": visualization,
    "report": report,
}


def capture(url: str, only: str | None) -> None:
    from playwright.sync_api import sync_playwright

    WORK.mkdir(parents=True, exist_ok=True)
    if not (WORK / "synthetic-brief.html").is_file():
        (WORK / "synthetic-brief.html").write_text(SYNTHETIC_BRIEF, encoding="utf-8")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=CHROME, headless=True)
        context = browser.new_context(viewport=VIEWPORT, accept_downloads=True)
        page = context.new_page()
        cockpit = Cockpit(page, url.rstrip("/"))
        context.on("page", lambda popup: popup.route("**/*", cockpit._only_loopback))
        for film, shots in FILMS.items():
            if only and film != only:
                continue
            print(f"{film}:", flush=True)
            shots(cockpit)
        browser.close()
    if cockpit.blocked:
        raise SystemExit("Blocked non-loopback requests:\n" + "\n".join(sorted(set(cockpit.blocked))))


# ------------------------------------------------------------------------- driver


def _isolated_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update(HOME=str(HOME), HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9",
               NO_PROXY="127.0.0.1,localhost")
    env.pop("ALL_PROXY", None)
    return env


def run_all(only: str | None) -> None:
    HOME.mkdir(parents=True, exist_ok=True)
    env = _isolated_env()
    subprocess.run(["uv", "run", "python", __file__, "seed"], check=True, env=env, cwd=ROOT)
    server = subprocess.Popen(
        ["uv", "run", "python", "-c",
         f"from pivotglass.web.server import run_web; run_web(port={PORT}, open_browser=False)"],
        env=env, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{PORT}"
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(url + "/", timeout=1)  # noqa: S310 - loopback only
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit("The cockpit did not start.")
        capture(url, only)
    finally:
        server.terminate()
        server.wait(timeout=10)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("step", nargs="?", choices=["all", "seed", "capture"], default="all")
    parser.add_argument("--url", default=f"http://127.0.0.1:{PORT}")
    parser.add_argument("--only", choices=sorted(FILMS))
    args = parser.parse_args()
    if args.step == "seed":
        seed()
    elif args.step == "capture":
        capture(args.url, args.only)
    else:
        run_all(args.only)


if __name__ == "__main__":
    main()
