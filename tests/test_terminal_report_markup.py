"""Terminal report output shows citations and provenance as plain text, without <sub> tags (#66)."""

from __future__ import annotations

import io
import json

from pivotglass.agent.repl_verbs import dispatch_repl_verb, parse_repl_verb
from pivotglass.core.console import PivotglassConsole
from pivotglass.reports.commands import execute_report_command
from pivotglass.reports.render import markdown_for_terminal
from tests.report_fixtures import build_analytical_workspace


def test_markdown_for_terminal_keeps_the_marker_text_and_drops_only_the_tags():
    text = "Claim <sub>[obs:1, obs:2]</sub>\n\n<sub>Provenance: Evidence · complete</sub>"
    assert markdown_for_terminal(text) == "Claim [obs:1, obs:2]\n\nProvenance: Evidence · complete"


def _console(tmp_path):
    build_analytical_workspace(tmp_path)
    app = PivotglassConsole(config_dir=tmp_path / "config", workspace_dir=tmp_path / "workspaces")
    app.workspace_mgr.switch("case")
    app.stdout = io.StringIO()
    return app


def test_classic_console_report_has_no_sub_tags_but_the_markdown_file_keeps_them(tmp_path):
    app = _console(tmp_path)
    markdown = execute_report_command("investigation-report", app.workspace_mgr)["text"]
    assert "<sub>" in markdown  # the file format is unchanged

    for command in ("report show investigation-report", "report investigation-report"):
        app.stdout = io.StringIO()
        app.onecmd_plus_hooks(command)
        shown = app.stdout.getvalue()
        assert "Provenance:" in shown
        assert "<sub>" not in shown and "</sub>" not in shown

    app.stdout = io.StringIO()
    app.onecmd_plus_hooks("report generate investigation-report")
    saved = (tmp_path / "workspaces" / "case-investigation-report.md").read_text()
    assert "<sub>" in saved


def test_repl_report_verb_has_no_sub_tags_and_json_is_untouched(tmp_path):
    manager = build_analytical_workspace(tmp_path)
    shown = dispatch_repl_verb(parse_repl_verb("report investigation-report"), None, None, manager)
    assert "Provenance:" in shown and "<sub>" not in shown
    raw = dispatch_repl_verb(parse_repl_verb("report investigation-report json"), None, None, manager)
    assert json.loads(raw)["type_id"] == "investigation-report"  # other formats pass through as-is
