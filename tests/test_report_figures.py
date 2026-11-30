"""Report figures (DEC-REPORT-FIGURES-001): Mermaid derived from element content, embedded in Markdown, rendered to HTML."""

from __future__ import annotations

import re

import pytest

from pivotglass.core.workspace import WorkspaceManager
from pivotglass.reports.elements import ElementStatus, load_builtin_elements
from pivotglass.reports.engine import build_report
from pivotglass.reports.figures import FIGURES, label
from pivotglass.reports.render import markdown_to_html, render, render_markdown
from tests.report_fixtures import build_analytical_workspace, build_behavioral_workspace

FENCE = re.compile(r"```mermaid\n(.*?)```\n\n_Figure: ([^\n]+)_", re.S)


@pytest.fixture(scope="module")
def analytical(tmp_path_factory) -> WorkspaceManager:
    return build_analytical_workspace(tmp_path_factory.mktemp("figures-analytical"))


@pytest.fixture(scope="module")
def behavioral(tmp_path_factory) -> WorkspaceManager:
    return build_behavioral_workspace(tmp_path_factory.mktemp("figures-behavioral"))


def _figures(wm: WorkspaceManager, type_id: str) -> list[tuple[str, str]]:
    return FENCE.findall(render_markdown(build_report(wm, type_id)))


def test_every_figure_is_keyed_to_a_registered_element():
    assert set(FIGURES) <= set(load_builtin_elements())


@pytest.mark.parametrize(
    ("type_id", "kind", "expected"),
    [
        ("infrastructure-clustering-graph", "flowchart LR", "->|"),  # directed, labelled edges
        ("diamond-model-analysis", "flowchart TB", "subgraph E1"),
        ("ach-attribution-matrix", "block-beta", "style s0_0 fill:"),
        ("actor-capability-radar", "radar-beta", "max 5"),
        ("threat-actor-profile", "timeline", "title Historical timeline"),
    ],
)
def test_analytical_types_embed_their_figure(analytical, type_id, kind, expected):
    sources = [source for source, _ in _figures(analytical, type_id)]
    drawn = [s for s in sources if s.startswith(kind)]
    assert drawn, f"{type_id} has no {kind} figure in {[s.splitlines()[0] for s in sources]}"
    assert expected in drawn[0]


@pytest.mark.parametrize(
    ("type_id", "kind", "expected"),
    [
        ("attack-graph-tree", "flowchart LR", "class "),  # choke points highlighted
        ("kill-chain-mapping", "flowchart LR", "style k"),
        ("forensic-intrusion-timeline", "timeline", "section "),
        ("defensive-coverage-assessment", "block-beta", "Visibility"),
        ("detection-signature-bundle", "block-beta", "TTPs"),
        ("investigation-report", "pie showData", "Indicators by type"),
    ],
)
def test_behavioral_and_detection_types_embed_their_figure(behavioral, type_id, kind, expected):
    sources = [source for source, _ in _figures(behavioral, type_id)]
    drawn = [s for s in sources if s.startswith(kind)]
    assert drawn, f"{type_id} has no {kind} figure in {[s.splitlines()[0] for s in sources]}"
    assert expected in drawn[0]


def test_figures_defang_indicators_like_their_sections(analytical):
    markdown = render_markdown(build_report(analytical, "infrastructure-clustering-graph"))
    for source, _ in FENCE.findall(markdown):
        for value in re.findall(r'"([^"]+)"', source):
            assert not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", value), f"undefanged address in figure: {value}"
    assert "[.]" in "".join(source for source, _ in FENCE.findall(markdown))


def test_the_diamond_is_drawn_once_with_its_threads(analytical):
    sources = [s for s, _ in _figures(analytical, "diamond-model-analysis") if "subgraph E" in s]
    assert len(sources) == 1


def test_unscored_capability_axes_are_named_not_drawn_as_zero(analytical):
    report = build_report(analytical, "actor-capability-radar")
    radar = report.element("capability_radar")
    unscored = [s["title"] for s in radar.content["scores"] if s.get("score") is None]
    (source, caption), *_ = [f for f in _figures(analytical, "actor-capability-radar") if f[0].startswith("radar-beta")]
    for title in unscored:
        assert title not in source
        assert title in caption


def test_an_empty_element_draws_nothing(tmp_path):
    wm = WorkspaceManager(workspace_dir=tmp_path / "ws")
    wm.create("blank")
    wm.switch("blank")
    report = build_report(wm, "infrastructure-clustering-graph")
    assert report.element("infra_graph").status is ElementStatus.EMPTY
    assert "```mermaid" not in render_markdown(report)


def test_standalone_mermaid_output_is_the_embedded_figure(analytical):
    report = build_report(analytical, "infrastructure-clustering-graph")
    embedded = [s for s, _ in FENCE.findall(render_markdown(report)) if s.startswith("flowchart LR")][0]
    assert render(report, "mermaid").strip() == embedded.strip()


def test_labels_cannot_break_out_of_their_quotes_or_the_fence():
    assert label('a "quoted" `tick` value\nnext') == "\"a 'quoted' 'tick' value next\""
    assert len(label("x" * 500)) <= 82  # noqa: PLR2004
    assert "%%" not in label('x %%{init: {"themeCSS": "*{}"}}%% y')


def test_timeline_text_cannot_carry_a_mermaid_directive():
    from pivotglass.reports.figures import _timeline

    source = _timeline("T", [("2026", "2026-01", '%%{init: {"theme": "dark"}}%% event')])
    assert "%%" not in source


def test_markdown_to_html_escapes_raw_html_and_keeps_figures_for_the_page():
    html = markdown_to_html(
        "## S\n\nText <sub>[obs:1]</sub> <script>alert(1)</script> <sub onclick=x>y</sub>\n\n"
        "<sub>Provenance: Evidence</sub>\n\n```mermaid\nflowchart LR\n  a --> b\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
    )
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "<sub onclick" not in html
    assert "Text <sub>[obs:1]</sub>" in html
    assert '<p class="provenance"><sub>Provenance: Evidence</sub></p>' in html
    assert '<code class="language-mermaid">flowchart LR\n  a --&gt; b\n</code>' in html
    assert "<table>" in html
    assert "<img" not in markdown_to_html("![beacon](https://tracker.example/p.gif)")


def test_withheld_organisation_sections_carry_no_figure(behavioral):
    report = build_report(behavioral, "defensive-coverage-assessment")
    withheld = render_markdown(report, withhold_org_input=True)
    assert "Control coverage heatmap" in render_markdown(report)
    assert "Control coverage heatmap" not in withheld


def test_relationship_figure_bundles_single_link_leaves_like_the_cockpit_graph():
    from pivotglass.reports.figures import bundle_leaves

    nodes = [{"id": "hub", "type": "domain-name", "value": "hub.example.net"}]
    edges = []
    for i in range(6):
        nodes.append({"id": f"ip{i}", "type": "ipv4-addr", "value": f"198.51.100.{i}"})
        edges.append({"source": "hub", "target": f"ip{i}", "relationship": "resolves-to", "truth_kind": "observed"})
    for i in range(4):  # below the threshold: drawn one by one
        nodes.append({"id": f"ns{i}", "type": "domain-name", "value": f"ns{i}.example.org"})
        edges.append({"source": "hub", "target": f"ns{i}", "relationship": "uses-nameserver", "truth_kind": "observed"})
    content = {"nodes": nodes, "edges": edges, "clusters": [{"nodes": [n["id"] for n in nodes]}]}

    reduced, folded = bundle_leaves(content)

    assert folded == 6  # noqa: PLR2004
    values = {n["value"] for n in reduced["nodes"]}
    assert "6 × ipv4-addr" in values and "ns0.example.org" in values
    assert not any(v.startswith("198.51.100.") for v in values)
    assert {"source": "hub", "target": "bundle:hub:ipv4-addr:resolves-to", "relationship": "resolves-to", "truth_kind": "observed"} in reduced["edges"]
    assert all(not n.startswith("ip") for c in reduced["clusters"] for n in c["nodes"])
    assert "bundle:hub:ipv4-addr:resolves-to" in reduced["clusters"][0]["nodes"]  # stays in its members' cluster
