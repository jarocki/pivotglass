"""Report figures: Mermaid drawn from an element's content, embedded after its section.

@decision DEC-REPORT-FIGURES-001
@title Report figures are Mermaid derived from element content, never a second source
@status accepted
@rationale A report read as a table alone hides the shape of an attack path, an
infrastructure graph or a timeline. Each figure here is a pure function of one
built element's content (and, for cross-references such as choke points, of
other elements in the same report), so a figure cannot show anything its
section does not state. Mermaid text travels inside the Markdown: it renders in
the cockpit (and when printed), on any Mermaid-aware Markdown viewer, and stays
readable as text everywhere else. Indicators are defanged as in the Markdown.
Values a figure cannot show truthfully (an unscored capability axis, an
unassessed control) are left out and named in the caption rather than drawn as
zero.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pivotglass.reports.contract import OutputFormat, render_indicator
from pivotglass.reports.elements import ElementResult
from pivotglass.reports.elements.common import guess_indicator_kind

Figure = Callable[[ElementResult, dict[str, ElementResult]], "tuple[str, str] | None"]
"""(result, the report's results by element id) -> (mermaid source, caption), or None when there is nothing to draw."""

_MAX_ITEMS = 40  # beyond this a figure stops being readable; the section's table stays complete

# Sequential heat (light to dark) for counts and scores; text colour chosen for contrast on each step.
_HEAT = ("#f1f3f5", "#fde2d4", "#f9b99a", "#ef8a62", "#d6532f", "#a8361b")
_HEAT_TEXT = ("#1b1f24", "#1b1f24", "#1b1f24", "#1b1f24", "#ffffff", "#ffffff")

_ENTERPRISE_TACTICS = (
    "reconnaissance", "resource-development", "initial-access", "execution", "persistence",
    "privilege-escalation", "defense-evasion", "credential-access", "discovery", "lateral-movement",
    "collection", "command-and-control", "exfiltration", "impact",
)


def _inert(text: Any) -> str:
    """Break ``%%``, which Mermaid reads as a comment or an ``%%{init: ...}%%`` directive anywhere in a diagram."""

    return str(text).replace("%%", "%\u200b%")


def label(text: Any, limit: int = 80) -> str:
    """A quoted Mermaid label: quotes, backticks and directive markers neutralised, one line, bounded length."""

    clean = " ".join(_inert(text).replace('"', "'").replace("`", "'").split())
    if len(clean) > limit:
        clean = clean[: limit - 1] + "…"
    return f'"{clean}"'


def _bare(text: Any, limit: int = 120) -> str:
    """Text for diagrams without quoting (timeline): no colons, which Mermaid reads as separators."""

    clean = " ".join(_inert(text).replace(":", "∶").replace("#", "№").replace(";", ",").replace("`", "'").split())
    return clean[: limit - 1] + "…" if len(clean) > limit else clean


def _indicator(value: str, kind: str | None) -> str:
    return render_indicator(value, kind, OutputFormat.MERMAID)


def _heat(level: int, top: int) -> int:
    if level <= 0 or top <= 0:
        return 0
    return max(1, min(len(_HEAT) - 1, round(level / top * (len(_HEAT) - 1))))


def _style(node: str, step: int) -> str:
    return f"  style {node} fill:{_HEAT[step]},color:{_HEAT_TEXT[step]},stroke:#8a939c"


def _capped(items: list[Any]) -> tuple[list[Any], str]:
    if len(items) <= _MAX_ITEMS:
        return items, ""
    return items[:_MAX_ITEMS], f" Showing the first {_MAX_ITEMS} of {len(items)}; the table lists all."


# --- graphs -------------------------------------------------------------------------------


def _attack_tree(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    from pivotglass.reports.elements.behavioral import mermaid_attack_tree

    if not result.content.get("nodes"):
        return None
    choke = results.get("choke_points")
    nodes = {c["node"] for c in (choke.content.get("choke_points", []) if choke else [])}
    source = mermaid_attack_tree(result.content, nodes)
    caption = "Attack graph. Stadium shapes are entry points, double-bordered boxes objectives; solid edges are observed, dashed assumed."
    if nodes:
        caption += " Heavy red borders mark choke points."
    return source, caption


_MIN_BUNDLE = 5  # the cockpit graph's bundle threshold (MIN_BUNDLE_SIZE in web/app/visualization-intent.ts)


def bundle_leaves(content: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """Collapse five or more same-type leaves that hang off one hub by the same relationship into one node.

    Mirrors the cockpit graph's bundles (#41) so a 30-address resolution pool reads as one box. Returns the
    reduced graph and how many nodes were folded; the section's table still lists every value.
    """

    nodes = {n["id"]: n for n in content.get("nodes", [])}
    edges = content.get("edges", [])
    degree: dict[str, int] = {}
    for e in edges:
        for end in (e["source"], e["target"]):
            degree[end] = degree.get(end, 0) + 1
    groups: dict[tuple[str, str, str, str, bool], list[dict[str, Any]]] = {}
    for e in edges:
        for leaf, hub, outward in ((e["target"], e["source"], True), (e["source"], e["target"], False)):
            if degree.get(leaf) == 1 and degree.get(hub, 0) > 1 and leaf in nodes:
                key = (hub, nodes[leaf]["type"], e["relationship"], e["truth_kind"], outward)
                groups.setdefault(key, []).append(e)
                break
    folded: dict[str, str] = {}  # folded leaf -> its bundle
    extra_nodes: list[dict[str, Any]] = []
    extra_edges: list[dict[str, Any]] = []
    for (hub, kind, relationship, truth, outward), group in sorted(groups.items(), key=lambda kv: kv[0]):
        if len(group) < _MIN_BUNDLE:
            continue
        bundle_id = f"bundle:{hub}:{kind}:{relationship}"
        for e in group:
            folded[e["target"] if outward else e["source"]] = bundle_id
        extra_nodes.append({"id": bundle_id, "type": "bundle", "value": f"{len(group)} × {kind}"})
        ends = (hub, bundle_id) if outward else (bundle_id, hub)
        extra_edges.append({"source": ends[0], "target": ends[1], "relationship": relationship, "truth_kind": truth})
    if not folded:
        return content, 0
    reduced = {
        **content,
        "nodes": [n for n in content.get("nodes", []) if n["id"] not in folded] + extra_nodes,
        "edges": [e for e in edges if e["source"] not in folded and e["target"] not in folded] + extra_edges,
        # A bundle stays in the cluster its members belonged to.
        "clusters": [
            {**c, "nodes": [n for n in c["nodes"] if n not in folded] + sorted({folded[n] for n in c["nodes"] if n in folded})}
            for c in content.get("clusters", [])
        ],
    }
    return reduced, len(folded)


def _infra_graph(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    from pivotglass.reports.elements.analytical import mermaid_infra_graph

    if not result.content.get("nodes"):
        return None
    content, folded = bundle_leaves(result.content)
    note = ""
    if folded:
        note = f" {folded} single-link nodes are drawn as counted bundles (\"N × type\"); the table above lists each one."
    return mermaid_infra_graph(content), (
        "Relationship graph (directed). Solid arrows are observed relationships, dashed are inferred; boxes group clusters." + note
    )


def _infrastructure_breakdown(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    if "infra_graph" in results:  # the full graph is already drawn
        return None
    rows = result.content.get("infrastructure", [])
    if not any(r.get("connected") for r in rows):
        return None
    ids = {r["value"]: f"i{n}" for n, r in enumerate(rows)}
    lines = ["flowchart LR"]
    for r in rows:
        text = _indicator(r["value"], r.get("type"))
        if r.get("role"):
            text += f" ({r['role']})"
        lines.append(f"  {ids[r['value']]}[{label(text)}]")
    seen: set[frozenset[str]] = set()
    for r in rows:
        for other in r.get("connected") or []:
            pair = frozenset((r["value"], other))
            if other in ids and pair not in seen:
                seen.add(pair)
                lines.append(f"  {ids[r['value']]} --- {ids[other]}")
    return "\n".join(lines) + "\n", "Infrastructure connections recorded in the table above; roles shown in parentheses."


def _diamond(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    from pivotglass.reports.elements.analytical import mermaid_diamond

    if result.element_id == "diamond_events" and "activity_threads" in results:
        return None  # drawn once, with the thread links, under Activity threads
    events = results.get("diamond_events")
    rows = events.content.get("events", []) if events else []
    if not rows:
        return None
    links = results["activity_threads"].content.get("links", []) if "activity_threads" in results else []
    return mermaid_diamond(rows, links), "Diamond events: one box per event, unknown vertices dashed, thick arrows link events that share a vertex."


def _kill_chain(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    phases = result.content.get("phases", [])
    if not any(p.get("actions") or p.get("status") for p in phases):
        return None
    colours = {
        "blocked": "#2f9e44", "prevented": "#2f9e44", "detected": "#1c7ed6", "logged": "#74c0fc",
        "missed": "#e03131", "not_observed": "#f1f3f5", "not_applicable": "#dee2e6",
    }
    lines = ["flowchart LR"]
    for n, p in enumerate(phases):
        status = p.get("status")
        text = p["phase"] + (f" · {status.replace('_', ' ')}" if status else "") + (f" · {len(p['actions'])} action(s)" if p.get("actions") else "")
        lines.append(f"  k{n}[{label(text)}]")
        if n:
            lines.append(f"  k{n - 1} --> k{n}")
        if status in colours:
            dark = status in {"blocked", "prevented", "detected", "missed"}
            lines.append(f"  style k{n} fill:{colours[status]},color:{'#ffffff' if dark else '#1b1f24'}")
        elif not p.get("actions"):
            lines.append(f"  style k{n} stroke-dasharray: 4 4")
    return "\n".join(lines) + "\n", (
        "Kill chain by control status: green blocked or prevented, blue detected, light blue logged, red missed; dashed phases have nothing recorded."
    )


# --- timelines ----------------------------------------------------------------------------


def _timeline(title: str, entries: list[tuple[str, str, str]]) -> str:
    """``entries`` are (section, period, event); consecutive equal sections and periods are merged."""

    lines = ["timeline", f"  title {_bare(title)}"]
    section = period = None
    for sec, when, event in entries:
        if sec and sec != section:
            lines.append(f"  section {_bare(sec, 40)}")
            section, period = sec, None
        if when == period:
            lines.append(f"    : {_bare(event)}")
        else:
            lines.append(f"    {_bare(when, 24)} : {_bare(event)}")
            period = when
    return "\n".join(lines) + "\n"


def _historical_timeline(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    rows = sorted((r for r in result.content.get("rows", []) if r.get("value")), key=lambda r: str(r["value"]))
    if not rows:
        return None
    rows, note = _capped(rows)
    entries = [(str(r["value"])[:4], str(r["value"]), r["statement"]) for r in rows]
    return _timeline("Historical timeline", entries), "Dated claims, oldest first, grouped by year." + note


def _campaign_timeline(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    events = [e for e in result.content.get("events", []) if e.get("date")]
    if not events:
        return None
    events, note = _capped(sorted(events, key=lambda e: str(e["date"])))
    from pivotglass.reports.elements.operational import campaign_event_text

    entries = [(str(e["date"])[:4], str(e["date"]), campaign_event_text(e, OutputFormat.MERMAID)) for e in events]
    return _timeline("Campaign timeline", entries), "Dated campaign events, oldest first, grouped by year." + note


def _forensic_timeline(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    events = [e for e in result.content.get("events", []) if e.get("timestamp")]
    if not events:
        return None
    events, note = _capped(sorted(events, key=lambda e: str(e["timestamp"])))
    entries = []
    for e in events:
        stamp = str(e["timestamp"]).replace("T", " ").rstrip("Z")
        marker = f"[{e['marker'].replace('-', ' ')}] " if e.get("marker") else ""
        technique = f" ({e['technique']})" if e.get("technique") else ""
        entries.append((stamp[:10], stamp[11:16] + " UTC", f"{marker}{e.get('host') or ''} — {e['summary']}{technique}"))
    return _timeline("Intrusion timeline", entries), "Events by day and time (UTC, colons shown as ∶); markers flag first malicious, detection and containment." + note


def _collection_timeline(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    runs = [r for r in result.content.get("runs", []) if r.get("time")]
    if not runs:
        return None
    runs, note = _capped(sorted(runs, key=lambda r: str(r["time"])))
    entries = [
        (str(r["time"])[:10], str(r["time"])[11:16], f"{r['module']} → {_indicator(str(r['target']), guess_indicator_kind(str(r['target'])))} ({r['objects']} objects)")
        for r in runs
    ]
    return _timeline("Collection timeline", entries), "When Pivotglass collected, not when the actor acted." + note


# --- heatmaps and charts ------------------------------------------------------------------


def _tactic_key(name: str) -> tuple[int, str]:
    slug = name.strip().lower().replace(" ", "-").replace("_", "-")
    return (_ENTERPRISE_TACTICS.index(slug) if slug in _ENTERPRISE_TACTICS else len(_ENTERPRISE_TACTICS), slug)


def _attack_heatmap(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    rows = result.content.get("techniques", [])
    if not rows:
        return None
    columns: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        for tactic in row.get("tactics") or ["Tactic not resolved"]:
            columns.setdefault(tactic, []).append(row)
    order = sorted(columns, key=_tactic_key)
    top = max(len(r.get("evidence", [])) for r in rows)
    height = max(len(v) for v in columns.values())
    lines = ["block-beta", f"  columns {len(order)}"]
    styles = []
    for c, tactic in enumerate(order):
        lines.append(f"  h{c}[{label(tactic.replace('-', ' ').title(), 30)}]")
        styles.append(f"  style h{c} fill:#343a40,color:#ffffff")
    for r in range(height):
        cells = []
        for c, tactic in enumerate(order):
            if r < len(columns[tactic]):
                row = columns[tactic][r]
                count = len(row.get("evidence", []))
                cells.append(f"t{c}_{r}[{label(f'{row['technique_id']} {row['name']} · {count}', 40)}]")
                styles.append(_style(f"t{c}_{r}", _heat(count, top)))
            else:
                cells.append("space")
        lines.append("  " + " ".join(cells))
    caption = "ATT&CK heatmap: techniques under their tactics, shaded by the number of supporting observations (shown after ·)."
    if "Tactic not resolved" in columns:
        caption += " Install the pinned ATT&CK content to place every technique under its tactic."
    return "\n".join(lines + styles) + "\n", caption


def _navigator_heatmap(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    if "attack_matrix" in results:
        return None
    techniques = result.content.get("layer", {}).get("techniques", [])
    if not techniques:
        return None
    techniques, note = _capped(sorted(techniques, key=lambda t: t["techniqueID"]))
    top = max(int(t.get("score") or 0) for t in techniques)
    width = min(6, len(techniques))
    lines = ["block-beta", f"  columns {width}"]
    styles = []
    for n, t in enumerate(techniques):
        lines.append(f"  n{n}[{label(f'{t['techniqueID']} · {t.get('score') or 0}', 30)}]")
        styles.append(_style(f"n{n}", _heat(int(t.get("score") or 0), top)))
    return "\n".join(lines + styles) + "\n", "Navigator layer heatmap: each technique shaded by its score (independently sourced evidence)." + note


def _ach_heatmap(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    c = result.content
    labels = [h["label"] for h in c.get("hypotheses", [])]
    rows = c.get("rows", [])
    if not rows or not labels:
        return None
    rows, note = _capped(rows)
    fill = {"C": ("#2f9e44", "#ffffff"), "I": ("#e03131", "#ffffff"), "C/I": ("#f08c00", "#1b1f24")}
    lines = ["block-beta", f"  columns {len(labels) + 1}", "  corner[\"Evidence\"]"]
    styles = ["  style corner fill:#343a40,color:#ffffff"]
    for n, h in enumerate(labels):
        lines.append(f"  h{n}[{label(h)}]")
        styles.append(f"  style h{n} fill:#343a40,color:#ffffff")
    for r, row in enumerate(rows):
        cells = [f"e{r}[{label(row['id'] + ' · ' + row['diagnosticity'], 30)}]"]
        for n, h in enumerate(labels):
            score = row["scores"].get(h) or "—"
            cells.append(f"s{r}_{n}[{label(score)}]")
            colour, text = fill.get(score, ("#f1f3f5", "#1b1f24"))
            styles.append(f"  style s{r}_{n} fill:{colour},color:{text}")
        lines.append("  " + " ".join(cells))
    return "\n".join(lines + styles) + "\n", (
        "ACH heatmap: green consistent, red inconsistent, amber both, grey not assessed. Rows are the evidence IDs in the table, with diagnosticity." + note
    )


def _control_heatmap(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    rows = result.content.get("controls", [])
    if not rows:
        return None
    rows, note = _capped(rows)
    dims = ("visibility", "alerting", "prevention")
    lines = ["block-beta", "  columns 4", '  corner["Technique · control"]']
    styles = ["  style corner fill:#343a40,color:#ffffff"]
    for n, d in enumerate(dims):
        lines.append(f"  d{n}[{label(d.title())}]")
        styles.append(f"  style d{n} fill:#343a40,color:#ffffff")
    shade = {0: ("#e03131", "#ffffff"), 1: ("#f08c00", "#1b1f24"), 2: ("#2f9e44", "#ffffff")}
    for r, row in enumerate(rows):
        cells = [f"c{r}[{label(f'{row['technique']} · {row['control']}', 40)}]"]
        for n, d in enumerate(dims):
            value = row.get(d)
            cells.append(f"v{r}_{n}[{label(value if value is not None else '—')}]")
            colour, text = shade.get(value, ("#f1f3f5", "#1b1f24"))
            styles.append(f"  style v{r}_{n} fill:{colour},color:{text}")
        lines.append("  " + " ".join(cells))
    return "\n".join(lines + styles) + "\n", "Control coverage heatmap (0–2): red 0, amber 1, green 2." + note


def _capability_radar(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    scored = [s for s in result.content.get("scores", []) if s.get("score") is not None]
    if len(scored) < 3:  # noqa: PLR2004 - a radar needs three axes to enclose an area
        return None
    subject = str(result.content.get("subject") or "Actor").removeprefix("actor:")
    axes = ", ".join(f"{s['axis']}[{label(s['title'], 30)}]" for s in scored)
    values = ", ".join(str(s["score"]) for s in scored)
    source = f"radar-beta\n  axis {axes}\n  curve actor[{label(subject, 30)}]{{{values}}}\n  max 5\n  min 0\n"
    unscored = [s["title"] for s in result.content.get("scores", []) if s.get("score") is None]
    caption = "Capability scores on the rubric's 0–5 scale."
    if unscored:
        caption += " Not drawn (unscored, not zero): " + ", ".join(unscored) + "."
    return source, caption


def _statistics_pie(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    counts = {k: v for k, v in (result.content.get("type_counts") or {}).items() if v}
    if len(counts) < 2:  # noqa: PLR2004 - one slice says nothing a number does not
        return None
    lines = ["pie showData", "  title Indicators by type"]
    lines += [f"  {label(kind)} : {count}" for kind, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    return "\n".join(lines) + "\n", "Indicators collected, by STIX type."


def _pyramid(result: ElementResult, results: dict[str, ElementResult]) -> tuple[str, str] | None:
    levels = result.content.get("levels", [])
    if not any(level.get("items") for level in levels):
        return None
    width = 2 * len(levels) - 1
    lines = ["block-beta", f"  columns {width}"]
    styles = []
    for n, level in enumerate(levels):
        span = 2 * n + 1
        pad = (width - span) // 2
        text = f"{level['label']} · {len(level.get('items') or [])} · {level['pain']}"
        row = ([f"space:{pad}"] if pad else []) + [f"p{n}[{label(text, 60)}]:{span}"] + ([f"space:{pad}"] if pad else [])
        lines.append("  " + " ".join(row))
        step = len(_HEAT) - 1 - round(n * (len(_HEAT) - 2) / max(1, len(levels) - 1))
        styles.append(_style(f"p{n}", step if level.get("items") else 0))
    return "\n".join(lines + styles) + "\n", (
        "Pyramid of Pain: indicator counts per level, hardest for the adversary to change at the top; empty levels are grey."
    )


FIGURES: dict[str, Figure] = {
    "attack_tree": _attack_tree,
    "infra_graph": _infra_graph,
    "infrastructure_breakdown": _infrastructure_breakdown,
    "diamond_events": _diamond,
    "activity_threads": _diamond,
    "kill_chain_table": _kill_chain,
    "historical_timeline": _historical_timeline,
    "campaign_timeline": _campaign_timeline,
    "forensic_timeline": _forensic_timeline,
    "collection_timeline": _collection_timeline,
    "attack_matrix": _attack_heatmap,
    "navigator_layer": _navigator_heatmap,
    "ach_matrix": _ach_heatmap,
    "control_matrix": _control_heatmap,
    "capability_radar": _capability_radar,
    "statistics": _statistics_pie,
    "pyramid_of_pain": _pyramid,
}


def figure_markdown(result: ElementResult, results: dict[str, ElementResult]) -> str | None:
    """The fenced Mermaid block and caption for one element, or None when it has no figure to draw."""

    draw = FIGURES.get(result.element_id)
    drawn = draw(result, results) if draw else None
    if drawn is None:
        return None
    source, caption = drawn
    return f"```mermaid\n{source.rstrip()}\n```\n\n_Figure: {caption}_"
