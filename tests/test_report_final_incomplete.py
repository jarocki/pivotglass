"""FINAL of an Incomplete report needs an explicit, recorded acknowledgement (#62)."""

from __future__ import annotations

import pytest

from pivotglass.core.workspace import WorkspaceManager
from pivotglass.reports.commands import execute_report_command
from pivotglass.reports.engine import build_report


@pytest.fixture
def empty_case(tmp_path):
    manager = WorkspaceManager(workspace_dir=tmp_path / "workspaces")
    manager.create("case")
    manager.switch("case")
    return manager


def test_final_of_an_incomplete_report_is_refused_and_names_the_gap(empty_case):
    preview = build_report(empty_case, "investigation-report")
    assert not preview.complete and preview.missing_required
    with pytest.raises(ValueError, match=r"Incomplete \(no content for .+\).*incomplete-ok"):
        execute_report_command("issue investigation-report final", empty_case)
    assert execute_report_command("history", empty_case)["data"] == []  # nothing was issued


def test_acknowledged_final_is_issued_and_the_gap_is_recorded(empty_case):
    result = execute_report_command(
        "issue investigation-report final incomplete-ok | Leadership needs it today", empty_case
    )
    assert result["status"] == "FINAL"
    issued = execute_report_command(f"open {result['report_id']} json", empty_case)["text"]
    assert "Leadership needs it today Issued FINAL while Incomplete (no content for " in issued
    assert "acknowledged by the analyst." in issued


def test_incomplete_ok_only_confirms_final(empty_case):
    with pytest.raises(ValueError, match="incomplete-ok"):
        execute_report_command("issue investigation-report draft incomplete-ok", empty_case)
    draft = execute_report_command("issue investigation-report draft", empty_case)
    assert draft["status"] == "DRAFT"  # a draft may always be Incomplete


def test_a_complete_report_issues_final_without_acknowledgement(tmp_path):
    from tests.report_fixtures import build_rich_workspace

    manager = build_rich_workspace(tmp_path)
    if not build_report(manager, "investigation-report").complete:
        pytest.skip("fixture report is not complete")
    result = execute_report_command("issue investigation-report final", manager)
    assert result["status"] == "FINAL"
    assert "Incomplete" not in execute_report_command(f"open {result['report_id']} json", manager)["text"]
