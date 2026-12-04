"""The last-used workspace is reopened after a restart, with a fallback to default (#63)."""

from __future__ import annotations

from pivotglass.core.workspace import WorkspaceManager


def test_a_restart_reopens_the_workspace_used_last(tmp_path):
    first = WorkspaceManager(workspace_dir=tmp_path)
    first.create("apt-case")
    first.switch("apt-case")

    restarted = WorkspaceManager(workspace_dir=tmp_path)
    assert restarted.open_last_used() is None
    assert restarted.active == "apt-case"


def test_lazy_data_access_also_reopens_the_last_workspace(tmp_path):
    first = WorkspaceManager(workspace_dir=tmp_path)
    first.create("apt-case")
    first.switch("apt-case")

    restarted = WorkspaceManager(workspace_dir=tmp_path)
    restarted.get_stix_objects()  # _ensure_active
    assert restarted.active == "apt-case"


def test_a_deleted_workspace_falls_back_to_default_with_a_notice(tmp_path):
    first = WorkspaceManager(workspace_dir=tmp_path)
    first.create("gone")
    first.switch("gone")
    first._engine.dispose()
    (tmp_path / "gone.db").unlink()

    restarted = WorkspaceManager(workspace_dir=tmp_path)
    notice = restarted.open_last_used()
    assert restarted.active == "default"
    assert notice == "Last workspace 'gone' could not be reopened (it no longer exists); opened 'default'."
    # The fallback is remembered, so the next start is quiet.
    assert WorkspaceManager(workspace_dir=tmp_path).open_last_used() is None


def test_a_fresh_directory_opens_default_quietly(tmp_path):
    manager = WorkspaceManager(workspace_dir=tmp_path / "new")
    assert manager.open_last_used() is None
    assert manager.active == "default"


def test_an_unusable_remembered_name_falls_back_to_default(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    (tmp_path / ".last-workspace").write_text("../../etc/passwd\n", encoding="utf-8")
    manager = WorkspaceManager(workspace_dir=tmp_path)
    notice = manager.open_last_used()
    assert manager.active == "default"
    assert notice is not None and "../../etc/passwd" in notice
