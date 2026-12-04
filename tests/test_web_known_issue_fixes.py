"""Regression guards for the v1.5 known issues fixed in the cockpit (#62, #64, #65, #67).

The behaviour itself is checked in a browser (see the v2.0.0 qualification
record); these pin the rules that produce it.
"""

from __future__ import annotations

import re
from pathlib import Path

CSS = Path("web/app/pivotglass.css").read_text()


def test_page_body_follows_the_appearance():  # #64
    assert "body{margin:0;min-height:100vh;background:var(--page-bg)}" in CSS
    assert ':root[data-display="day"]{color-scheme:light;--page-bg:#e9f0f2}' in CSS
    assert re.search(r"body\{[^}]*background:#", CSS) is None


def test_report_cells_wrap_at_spaces_and_only_code_breaks_anywhere():  # #65
    cells = CSS.split(".report-rendered th,.report-rendered td{", 1)[1].split("}", 1)[0]
    assert "overflow-wrap:break-word" in cells and "anywhere" not in cells
    code = CSS.split(".report-rendered code{", 1)[1].split("}", 1)[0]
    assert "overflow-wrap:anywhere" in code


def test_every_indicator_type_has_its_own_hue_and_series_get_shapes():  # #67
    hues = dict(re.findall(r"--type-([a-z0-9-]+):(#[0-9a-f]{6})", CSS))
    assert len(set(hues.values())) == len(hues), hues
    for kind in ("ipv4-addr", "ipv6-addr", "domain-name", "hostname", "autonomous-system", "x509-certificate"):
        assert kind in hues
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    assert "pointStyle: SERIES_POINT_STYLES[index % SERIES_POINT_STYLES.length]" in workspace
    assert "usePointStyle: true" in workspace


def test_issue_final_of_an_incomplete_report_needs_the_acknowledgement():  # #62
    picker = Path("web/app/report-picker.tsx").read_text()
    assert 'disabled={busy || (shownIncomplete && !acknowledged)}' in picker
    assert '" incomplete-ok"' in picker
