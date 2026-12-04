"""PivotglassConsole — cmd2-based REPL for Pivotglass.

Metasploit-style interactive console wiring together ConfigManager,
PluginManager, and WorkspaceManager. Uses Rich for formatted output
rendered through cmd2's stdout channel.

@decision DEC-CONSOLE-001
@title cmd2.Cmd base with Rich Console(file=self.stdout) for formatted output
@status accepted
@rationale cmd2 does not have a native Cmd2BaseConsole (confirmed in Issue #1 spike).
           Rich output is captured by constructing Console(file=self.stdout) so that
           table/panel rendering flows through cmd2's existing stdout redirect mechanism.
           In tests, cmd2 is constructed with stdout=StringIO(), so Rich output
           flows into the same StringIO, making all output capturable from app.stdout.
           This pattern was validated in test_cmd2_rich_spike.py.

@decision DEC-CONSOLE-002
@title asyncio.run() bridge for async hunt() in sync cmd2 handlers
@status accepted
@rationale Module.hunt() is async (DEC-MODULE-001: prevents expensive refactor when
           the asyncio event bus arrives in Phase 4). cmd2 command handlers are
           synchronous. asyncio.run() is the correct one-liner bridge for this pattern
           in Python 3.12+. An event loop is not kept alive between commands because
           cmd2 does not run an async loop itself.

@decision DEC-CONSOLE-003
@title Workspace auto-initialized to 'default' on first access
@status accepted
@rationale WorkspaceManager._ensure_active() already handles auto-creation of the
           default workspace. The console calls workspace_mgr.list_workspaces() (safe
           without active workspace) and delegates lifecycle ops to WorkspaceManager.
           This means the console does not need to explicitly create 'default' at
           __init__ time — the workspace is created lazily on first data operation.

@decision DEC-CONSOLE-004
@title ModeManager consulted for score celebration; prompt is plain pivotglass> / pivotglass(<mod>)>
@status accepted
@rationale PivotglassConsole holds a single ModeManager instance. The prompt is pivotglass> in main
           context and pivotglass(<module_path>)> when a module is loaded. Mode selection
           updates the ModeManager for pivotglass chat to consume but does not inject a prefix
           into the REPL prompt (Phase 17R). Score celebration uses
           mode_mgr.active.score_celebration.format(points=total).
           run_fail and run_success persona strings are removed from _execute_hunt —
           the Rich error panel from render_interactive is sufficient.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import cmd2
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pivotglass.core.config import ConfigManager
from pivotglass.core.error_interpreter import interpret, render_interactive
from pivotglass.core.graph import RelationshipGraph
from pivotglass.core.learning_workspace import create_learning_workspace
from pivotglass.core.plugin_mgr import PluginManager
from pivotglass.core.service_endpoints import endpoint_init_config
from pivotglass.core.streak import StreakManager
from pivotglass.core.workspace import WorkspaceManager
from pivotglass.dossier.predictions import (
    _to_m2_record,
    falsify_predictions,
    load_predictions_log,
    mark_confirmed_or_falsified,
    save_predictions_log,
    validate_predictions,
)
from pivotglass.dossier.scoring import (
    emit_dossier_prediction_falsified_event,
    emit_dossier_prediction_validated_event,
    emit_dossier_slot_filled_events,
)
from pivotglass.dossier.slot_inference import infer_dossier_state_full
from pivotglass.dossier.state import (
    apply_predictions_overlay,
    default_deferred_state,
    load_dossier_state,
    save_dossier_state,
)
from pivotglass.gamification.badges import BadgeManager
from pivotglass.gamification.celebrations import (
    CelebrationEngine,
    highest_crossed_milestone_id,
)
from pivotglass.gamification.challenges import ChallengeManager
from pivotglass.gamification.hints import HintProvider, InsufficientBalanceError
from pivotglass.gamification.modes import ModeManager
from pivotglass.gamification.scoring import ScoringEngine, make_streak_continued_event
from pivotglass.models.stix import create_bundle, dict_to_stix
from pivotglass.modules.base import ModuleError

# ---------------------------------------------------------------------------
# M-3 helper: analyst notes direct-engine query (DEC-M2-MOTIVATION-001 pattern)
# ---------------------------------------------------------------------------


def _read_analyst_notes(workspace_mgr: WorkspaceManager) -> list[dict]:
    """Read analyst notes via direct SQLAlchemy engine query.

    Mirrors core/report.py:348-369 and agent/tools.py._read_analyst_notes.
    workspace.py has no get_analyst_notes() accessor (F59 invariant —
    DEC-59-STIX-PROVENANCE-001 forbids new workspace mutators/accessors in this
    slice). Returns empty list on any error (Motivation slot then renders EMPTY —
    safe default). The small duplication between console.py and tools.py is
    intentional per per-slice plan §5.3: a DRY refactor would require touching
    additional files in a tight scope and adds risk for a 1-slice gain.

    Parameters
    ----------
    workspace_mgr:
        Active WorkspaceManager instance with a live ``_engine``.

    Returns
    -------
    list[dict]
        List of ``{"content": <str>}`` dicts, one per AnalystNote row,
        ordered by id ascending.
    """
    try:
        from sqlalchemy import select
        from sqlalchemy.orm import Session

        from pivotglass.models.database import AnalystNote

        with Session(workspace_mgr._engine) as session:
            rows = session.scalars(select(AnalystNote).order_by(AnalystNote.id)).all()
            return [{"content": r.content} for r in rows]
    except Exception:  # noqa: BLE001
        return []


# ---------------------------------------------------------------------------
# Phase 17P helpers: confirmation gate, byte humaniser, shared db_status render
# (DEC-WORKSPACE-DB-001, DEC-WORKSPACE-DB-004, DEC-WORKSPACE-DB-005)
# ---------------------------------------------------------------------------


def _confirm(prompt: str) -> bool:
    """Prompt the user for y/N confirmation with default NO.

    Reads from stdin via ``input()``. Returns ``True`` only when the user
    types ``y`` or ``yes`` (case-insensitive). Any other input — including a
    bare Enter — is treated as NO (DEC-WORKSPACE-DB-006).

    Parameters
    ----------
    prompt:
        Human-readable question displayed before ``[y/N]: ``.

    Returns
    -------
    bool
        ``True`` if the user confirmed; ``False`` otherwise.
    """
    response = input(f"{prompt} [y/N]: ").strip().lower()
    return response in ("y", "yes")


def _humanise_bytes(n_bytes: int) -> str:
    """Convert a raw byte count to a human-readable string.

    Uses binary SI prefixes (KB = 1024 bytes, MB = 1024 KB).  Values below
    1 KB are shown as ``"N B"``.  Values are formatted to one decimal place
    so ``24576`` becomes ``"24.0 KB"`` and ``1572864`` becomes ``"1.5 MB"``.

    Defined in ``core/console.py`` per DEC-WORKSPACE-DB-004 — no new module.

    Parameters
    ----------
    n_bytes:
        Non-negative integer byte count.

    Returns
    -------
    str
        Human-readable size string, e.g. ``"24.0 KB"``, ``"1.5 MB"``, ``"512 B"``.
    """
    if n_bytes < 1024:
        return f"{n_bytes} B"
    kb = n_bytes / 1024
    if kb < 1024:
        return f"{kb:.1f} KB"
    mb = kb / 1024
    return f"{mb:.1f} MB"


def _render_db_status_table(workspace_mgr: WorkspaceManager, console: Console) -> None:
    """Render the enhanced db_status Rich table to *console*.

    Single authority for db_status rendering shared by both the cmd2 surface
    (``PivotglassConsole.do_db_status``) and the ``pivotglass chat`` surface (chat.py workspace
    db_status meta-command).  DEC-WORKSPACE-DB-005: one render helper, two callers.

    Rows rendered:

    - Active workspace (name or ``(none)``)
    - DB file path
    - DB file size (humanised)
    - Total workspaces
    - STIX objects / Relationships / Module runs / Score events / Analyst notes / Badge events
    - Total score
    - Last run (module_name @ target, ISO timestamp, or ``(none)``)
    - Last note (first 60 chars, ISO timestamp, or ``(none)``)
    - Last badge (badge_name, ISO timestamp, or ``(none)``)

    Parameters
    ----------
    workspace_mgr:
        ``WorkspaceManager`` instance (typically ``self.workspace_mgr`` from the
        cmd2 console, or ``runner.ctx.workspace_mgr`` from the chat surface).
    console:
        ``rich.console.Console`` instance to print the table to.
    """
    # Resolve active workspace name
    try:
        active = workspace_mgr.active
    except RuntimeError:
        active = "(none)"

    workspaces = workspace_mgr.list_workspaces()

    table = Table(title="Database Status", show_header=True)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Active workspace", active)

    # DB file path + humanised size
    if active != "(none)":
        db_path = workspace_mgr._db_path(active)
        table.add_row("DB file path", str(db_path))
        try:
            size_bytes = workspace_mgr.get_workspace_db_size()
            table.add_row("DB file size", _humanise_bytes(size_bytes))
        except Exception:  # noqa: BLE001
            table.add_row("DB file size", "(unavailable)")
    else:
        table.add_row("DB file path", "(no active workspace)")
        table.add_row("DB file size", "(no active workspace)")

    table.add_row("Total workspaces", str(len(workspaces)))

    if active != "(none)":
        # Per-table row counts
        try:
            counts = workspace_mgr.get_workspace_table_counts()
            table.add_row("STIX objects", str(counts.get("stix_objects", 0)))
            table.add_row("Relationships", str(counts.get("relationships", 0)))
            table.add_row("Module runs", str(counts.get("module_runs", 0)))
            table.add_row("Score events", str(counts.get("score_events", 0)))
            table.add_row("Analyst notes", str(counts.get("analyst_notes", 0)))
            table.add_row("Badge events", str(counts.get("badge_events", 0)))
        except Exception:  # noqa: BLE001
            table.add_row("Table counts", "(workspace not yet initialized)")

        # Total score
        try:
            total_score = workspace_mgr.get_total_score()
            table.add_row("Total score", f"{total_score} pts")
        except Exception:  # noqa: BLE001
            table.add_row("Total score", "(unavailable)")

        # Last-event rows
        try:
            ts = workspace_mgr.get_last_event_timestamps()
            # Last run
            if ts.get("last_run") is not None:
                run_ts = ts["last_run"].isoformat()
                run_label = (
                    f"{ts.get('last_run_module', '')} @ {ts.get('last_run_target', '')} ({run_ts})"
                )
            else:
                run_label = "(none)"
            table.add_row("Last run", run_label)

            # Last note
            if ts.get("last_note") is not None:
                note_ts = ts["last_note"].isoformat()
                note_content = ts.get("last_note_content") or ""
                ellipsis_ = "..." if len(note_content) >= 60 else ""
                note_label = f"{note_content}{ellipsis_} ({note_ts})"
            else:
                note_label = "(none)"
            table.add_row("Last note", note_label)

            # Last badge
            if ts.get("last_badge") is not None:
                badge_ts = ts["last_badge"].isoformat()
                badge_label = f"{ts.get('last_badge_name', '')} ({badge_ts})"
            else:
                badge_label = "(none)"
            table.add_row("Last badge", badge_label)
        except Exception:  # noqa: BLE001
            table.add_row("Last events", "(unavailable)")

    console.print(table)


class PivotglassConsole(cmd2.Cmd):
    """Pivotglass interactive console.

    Metasploit-like REPL with Rich rendering. Wires together
    ConfigManager, PluginManager, and WorkspaceManager.

    State machine:
        [main] pivotglass>  -- no module loaded
        [module] pivotglass(osint/whois_lookup)>  -- module loaded, options settable

    Usage (interactive)::

        pivotglass> use osint/whois_lookup
        pivotglass(osint/whois_lookup)> set TARGET example.com
        pivotglass(osint/whois_lookup)> run
        pivotglass(osint/whois_lookup)> back
        pivotglass>
    """

    # Suppress cmd2's intro message and default prompts
    intro = ""
    prompt = "pivotglass> "

    def __init__(
        self,
        config_dir: Path | None = None,
        workspace_dir: Path | None = None,
        streak_path: Path | None = None,
    ) -> None:
        """Initialise console with optional directory overrides for testability.

        Parameters
        ----------
        config_dir:
            Override for ConfigManager. Pass tmp_path in tests.
        workspace_dir:
            Override for WorkspaceManager. Pass tmp_path in tests.
        streak_path:
            Override for StreakManager path. Pass tmp_path / "streak.json" in
            tests to avoid touching ~/.pivotglass/streak.json (DEC-62-STREAK-001).
        """
        super().__init__()

        # Rich console — created via factory so tests can reset it easily
        self.rich_console: Console = self._make_rich_console()

        # Core subsystems
        self.config_mgr = ConfigManager(config_dir=config_dir)
        self.config = self.config_mgr.load()
        self.plugin_mgr = PluginManager()
        self.plugin_mgr.load_plugins()
        self.workspace_mgr = WorkspaceManager(workspace_dir=workspace_dir)
        self.scoring_engine = ScoringEngine()
        self.challenge_mgr = ChallengeManager(self.workspace_mgr)
        self.badge_mgr = BadgeManager()
        self.hint_provider = HintProvider()
        self.mode_mgr = ModeManager()
        self.celebration_engine = CelebrationEngine()
        # StreakManager is the sole authority for streak.json (DEC-62-STREAK-007).
        # streak_path is injectable for tests so real ~/.pivotglass/streak.json is never
        # touched during the test suite.
        self.streak_mgr = StreakManager(path=streak_path)

        # Active module state
        self._active_module: Any = None  # PursuitModule instance or None
        self._active_module_path: str = ""  # e.g. "osint/whois_lookup"
        self._active_module_options: dict[str, str] = {}

        self._last_report_path: Path | None = None

        # TUI EventBus reference (DEC-WORKSPACE-TUI-NOTIFY-001 Option B).
        # Stays None in the cmd2 console path (TUI is not launched from PivotglassConsole).
        # Set to an active EventBus by the TUI session host if PivotglassConsole is ever
        # embedded in a future TUI-aware cmd2 path. Pass to notify_target_changed()
        # at the do_set TARGET callsite; no-op when None.
        self._tui_bus: object = None

        # Override cmd2's default prompt — cmd2.Cmd.__init__ sets self.prompt =
        # Cmd.DEFAULT_PROMPT ("(Cmd) ") unconditionally, so the class-level
        # attribute is not sufficient. Set here after super().__init__() runs.
        self.prompt = "pivotglass> "

    # ------------------------------------------------------------------
    # Rich console factory (supports test reset)
    # ------------------------------------------------------------------

    def _make_rich_console(self) -> Console:
        """Create a Rich Console writing to self.stdout.

        Rich output flows through cmd2's stdout channel so all output
        (poutput and Rich tables/panels) is captured from a single stream.
        In tests, cmd2 is constructed with stdout=StringIO(), so Rich output
        flows into the same StringIO, making all output capturable from app.stdout.

        See DEC-CONSOLE-001 for the rationale.
        """
        return Console(file=self.stdout, highlight=False, markup=True, force_terminal=False)

    # ------------------------------------------------------------------
    # cmd2 lifecycle hooks
    # ------------------------------------------------------------------

    def preloop(self) -> None:
        """Display the streak banner line once at REPL startup.

        Called by cmd2 before the command loop begins. Respects PIVOTGLASS_NO_BANNER=1
        so CI environments stay clean. The streak line is rendered only when the
        current streak is > 0 (format_banner_line returns empty string otherwise).

        DEC-62-STREAK-006: shared banner line with agent/banner.render_boot_banner.
        """
        import os

        if os.environ.get("PIVOTGLASS_NO_BANNER"):
            return
        banner_line = self.streak_mgr.format_banner_line()
        if banner_line:
            self.rich_console.print(f"[bold yellow]{banner_line}[/bold yellow]")

    # ------------------------------------------------------------------
    # cmd2 framework error hook (DEC-ERROR-INTERPRETER-001)
    # ------------------------------------------------------------------

    def pexcept(self, exception: BaseException, **kwargs: object) -> None:
        """Override cmd2's framework-level exception handler.

        cmd2 calls ``pexcept(ex)`` inside ``onecmd_plus_hooks`` for any
        unhandled exception that escapes a do_* command handler.  The default
        implementation prints the exception type+message to stderr (and a full
        traceback when ``self.debug`` is True).

        We replace that with the friendly-error pipeline so the user always
        sees a Rich panel with a diagnostic ID instead of a raw traceback.
        The full traceback is still captured in ``~/.pivotglass/debug.log`` via
        ``interpret()``.

        ``**kwargs`` are accepted for forward-compatibility with the cmd2
        base-class signature.
        """
        interp = interpret(exception, context={"surface": "cmd2_pexcept"})
        render_interactive(
            interp,
            self.rich_console,
            mode=self.mode_mgr.active if hasattr(self, "mode_mgr") else None,
            interactive=False,  # cmd2 exception path is non-interactive
        )

    # ------------------------------------------------------------------
    # search
    # ------------------------------------------------------------------

    def do_search(self, args: str) -> None:
        """Search loaded modules by keyword.

        Usage: search <keyword>

        Searches module name, description, and type fields.
        """
        keyword = args.strip()
        if not keyword:
            self.poutput("Usage: search <keyword>")
            return

        results = self.plugin_mgr.search(keyword)
        if not results:
            self.poutput(f"No modules found matching '{keyword}'")
            return

        table = Table(title=f"Search results for '{keyword}'", show_header=True)
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="yellow")
        table.add_column("Description")
        for r in results:
            table.add_row(r["name"], r["type"], r["description"])
        self.rich_console.print(table)

    # ------------------------------------------------------------------
    # use
    # ------------------------------------------------------------------

    def do_use(self, args: str) -> None:
        """Load a module by path or short name.

        Usage: use <module_path_or_short_name>
        Examples:
            use osint/whois_lookup     -- full path
            use threatfox              -- short name (resolved to cti/threatfox when unambiguous)
        """
        path = args.strip()
        if not path:
            self.poutput("Usage: use <module_path>")
            return

        resolved = self.plugin_mgr.resolve_path(path)
        if resolved is None:
            cands = self.plugin_mgr.candidates(path)
            if cands:
                self.poutput(f"Ambiguous module name '{path}'. Candidates:")
                for c in cands:
                    self.poutput(f"  {c}")
            else:
                self.poutput(f"Module not found: '{path}'. Use 'search' to find available modules.")
            return

        module = self.plugin_mgr.get_module(resolved)
        if module is None:
            self.poutput(f"Module not found: '{resolved}'. Use 'search' to find available modules.")
            return

        self._active_module = module
        self._active_module_path = resolved
        self._active_module_options = {}
        self.prompt = f"pivotglass({resolved})> "
        self.poutput(f"Module '{resolved}' loaded. Type 'show options' to see parameters.")

    # ------------------------------------------------------------------
    # back
    # ------------------------------------------------------------------

    def do_back(self, _: str) -> None:
        """Return to main context, unloading the active module.

        Usage: back
        """
        self._active_module = None
        self._active_module_path = ""
        self._active_module_options = {}
        self.prompt = "pivotglass> "

    # ------------------------------------------------------------------
    # show
    # ------------------------------------------------------------------

    def do_show(self, args: str) -> None:
        """Show available modules or the active module's options.

        Usage: show modules | show options
        """
        sub = args.strip().lower()
        if sub == "options":
            self._show_options()
        elif sub == "modules":
            self._show_modules()
        else:
            self.poutput("Usage: show modules | show options")

    def _show_modules(self) -> None:
        """List every loaded module so `use <name>` has something to choose from."""
        modules = sorted(self.plugin_mgr.list_modules(), key=lambda item: (item["type"], item["name"]))
        if not modules:
            self.poutput("No modules are loaded.")
            return
        table = Table(title=f"{len(modules)} modules", show_header=True)
        table.add_column("Name", style="cyan")
        table.add_column("Type", style="yellow")
        table.add_column("Description")
        for item in modules:
            table.add_row(item["name"], item["type"], item["description"])
        self.rich_console.print(table)

    def do_exit(self, args: str) -> bool | None:
        """Exit the console (same as quit)."""
        return self.do_quit(args)

    def _show_options(self) -> None:
        """Render the active module's options as a Rich table."""
        if self._active_module is None:
            self.poutput("No module loaded. Use 'use <module_path>' first.")
            return

        options = getattr(self._active_module, "options", {})

        table = Table(
            title=f"Options for {self._active_module_path}",
            show_header=True,
        )
        table.add_column("Name", style="cyan")
        table.add_column("Current Value", style="green")
        table.add_column("Required", style="yellow")
        table.add_column("Description")

        for name, meta in options.items():
            current = self._active_module_options.get(name, meta.get("default", ""))
            required = "yes" if meta.get("required", False) else "no"
            description = meta.get("description", "")
            table.add_row(name, str(current), required, description)

        self.rich_console.print(table)

    # ------------------------------------------------------------------
    # set
    # ------------------------------------------------------------------

    def do_set(self, args: str) -> None:
        """Set a module option.

        Usage: set <OPTION> <value>
        Example: set TARGET example.com
        """
        if self._active_module is None:
            self.poutput("No module loaded. Use 'use <module_path>' first.")
            return

        parts = args.strip().split(None, 1)
        if len(parts) < 2:
            self.poutput("Usage: set <OPTION> <value>")
            return

        name, value = parts[0].upper(), parts[1]
        self._active_module_options[name] = value
        self.poutput(f"{name} => {value}")

        # Notify TUI event bus when TARGET changes (Slice 6, DEC-WORKSPACE-TUI-NOTIFY-001).
        # Uses the explicit-bus pattern (Option B): self._tui_bus is None when the
        # cmd2 console is running standalone (no TUI session active), making this
        # block a fast no-op. Swallowed entirely so TUI notification never crashes
        # the console path.
        if name == "TARGET" and self._tui_bus is not None:
            try:
                from pivotglass.core.workspace import notify_target_changed

                # Auto-detect target type from the value using the same logic
                # as the hunt pipeline so the TUI sees a consistent type label.
                try:
                    from pivotglass.modules.base import detect_ioc_type

                    target_type = detect_ioc_type(value) or "unrecognized-type"
                except Exception:  # noqa: BLE001
                    target_type = "unrecognized-type"
                notify_target_changed(self._tui_bus, value, target_type)
            except Exception:  # noqa: BLE001
                pass  # TUI notification must never crash the console path

    # ------------------------------------------------------------------
    # run / hunt
    # ------------------------------------------------------------------

    def do_run(self, _: str) -> None:
        """Execute the active module's hunt() against TARGET.

        Usage: run

        Requires a module to be loaded ('use') and TARGET to be set ('set TARGET').
        Results are stored in the active workspace and displayed as a Rich table.
        """
        self._execute_hunt()

    def do_hunt(self, args: str) -> None:
        """Execute hunt against an IoC, or run the active module if no IoC given.

        Usage:
            hunt            -- run the active module against TARGET (alias for run)
            hunt <ioc>      -- detect IoC type, dispatch to all matching modules,
                               store results, print per-module summary table.

        IoC types supported: IPv4, IPv6, domain, URL, MD5, SHA1, SHA256, email.
        Modules are selected by their 'accepts' tuple. Results are stored in the
        active workspace.
        """
        arg = args.strip()
        if not arg:
            self._execute_hunt()
            return
        self._hunt_ioc(arg)

    def do_pivot(self, args: str) -> None:
        """Run or steer a bounded multi-hop pivot (DEC-PIVOT-RUN-001).

        Usage:
            pivot <indicator> [<indicator> ...] [depth:1-3] [budget:1-200]
            pivot status | stop | skip <indicator> | focus <indicator> | unfocus | add <indicator>

        The run executes in the foreground and prints each request; Ctrl-C stops
        it after the current request. ``pivot status`` shows the last run's
        every decision. The same grammar runs in the web cockpit and the cyberdeck.
        """
        from pivotglass.modules.pivoting.commands import execute_pivot_command, format_event

        def show(event: dict) -> None:
            line = format_event(event)
            if line:
                self.poutput(line)

        try:
            result = execute_pivot_command(args, self._pivot_context(), listener=show, background=False)
        except ValueError as exc:
            self.poutput(str(exc))
            return
        if result["action"] != "start":
            self.poutput(result["text"])
        elif result["data"] is not None:
            from pivotglass.modules.pivoting.commands import render_snapshot

            self.poutput(render_snapshot(result["data"], limit=10))

    def _pivot_context(self) -> Any:
        """A ToolContext over this console's directories, on the active workspace.

        Pivot runs execute modules through ``ToolContext.run_module`` so evidence,
        provenance and scoring are stored exactly as in the cockpit and cyberdeck.
        """
        ctx = getattr(self, "_pivot_ctx", None)
        if ctx is None:
            from pivotglass.agent.tools import ToolContext

            ctx = ToolContext(
                config_dir=self.config_mgr._config_dir,
                workspace_dir=self.workspace_mgr._workspace_dir,
                streak_path=self.streak_mgr._path,
                console=self.rich_console,
            )
            self._pivot_ctx = ctx
        try:
            active = self.workspace_mgr.active
        except RuntimeError:
            active = None
        if active is not None:
            ctx.workspace_mgr.switch(active)
        return ctx

    def _execute_hunt(self) -> None:
        """Shared implementation for run and hunt commands."""
        if self._active_module is None:
            self.poutput("No module loaded. Use 'use <module_path>' first.")
            return

        target = self._active_module_options.get("TARGET", "").strip()
        if not target:
            self.poutput("TARGET not set. Use 'set TARGET <value>' first.")
            return

        try:
            self._initialize_module(self._active_module, self._active_module_path)
            results = asyncio.run(self._active_module.hunt(target, self._active_module_options))
        except ModuleError as exc:
            interp = interpret(
                exc,
                context={"surface": "cmd2_execute_hunt", "module": self._active_module_path},
            )
            render_interactive(
                interp,
                self.rich_console,
                mode=self.mode_mgr.active,
                interactive=False,
            )
            return
        except Exception as exc:  # noqa: BLE001
            interp = interpret(
                exc,
                context={"surface": "cmd2_execute_hunt", "module": self._active_module_path},
            )
            render_interactive(
                interp,
                self.rich_console,
                mode=self.mode_mgr.active,
                interactive=False,
            )
            return

        # Display results
        self._display_results(results)

        # Store in workspace and score
        # @defprog-exempt: workspace/scoring errors are user-visible warnings —
        # hunt results were already displayed; storage failure is non-fatal and
        # reported to the user via poutput so they can investigate.
        try:
            # Capture pre-run total BEFORE storing events — used for quiet-start
            # migration so we seed based on what was already in the workspace,
            # not the post-run total (which would suppress milestones earned by
            # this very run). DEC-63-MIGRATION-001.
            pre_total = self.workspace_mgr.get_total_score()

            # M-4: load persisted dossier state (replaces pre-hunt infer_dossier_state_full
            # from M-3). DEC-M4-PERSIST-001: load from sentinel-row snapshot; fall back to
            # default_deferred_state() for fresh workspaces. Capture pre-hunt SCO ids for
            # new-SCO diffing. Notes read for post-hunt inference (DEC-M2-MOTIVATION-001).
            notes_before = _read_analyst_notes(self.workspace_mgr)
            scos_before_ids: frozenset[str] = frozenset(
                s["id"] for s in self.workspace_mgr.get_stix_objects() if s.get("id")
            )
            pre_dossier = load_dossier_state(self.workspace_mgr) or default_deferred_state()
            predictions_log = load_predictions_log(self.workspace_mgr)

            # Capture type counts BEFORE storing so solve_count reflects
            # what was already in the workspace (not including these new results).
            stats = self.workspace_mgr.get_stix_type_counts()

            count = self.workspace_mgr.store_stix_objects(
                results,
                module_name=self._active_module_path,
                target=target,
                # Provenance kwargs: None until hunt() surfaces vendor metadata
                # (DEC-59-STIX-PROVENANCE-004). x_pivotglass_fetched_at is defaulted by
                # workspace; the other three require module-author API changes.
                source_url=None,
                api_version=None,
                response_sha256=None,
                fetched_at=None,
            )
            self.poutput(f"\n{count} objects stored in workspace '{self.workspace_mgr.active}'")

            # Capture post-hunt dossier state AFTER storing the new SCOs (DEC-M3-DOSSIER-002).
            # Notes unchanged during hunt (modules don't write notes) — reuse notes_before.
            # M-4: apply_predictions_overlay gives real Predictions slot status.
            scos_after = self.workspace_mgr.get_stix_objects()
            runs_after = self.workspace_mgr.get_module_runs()
            fresh_post_dossier = infer_dossier_state_full(
                scos_after, module_runs=runs_after, notes=notes_before
            )
            post_dossier = apply_predictions_overlay(fresh_post_dossier, predictions_log)

            # Score the discoveries and show point gains using active mode celebration
            scoring_events = self.scoring_engine.score_results(results, stats)
            if scoring_events:
                total_gained = self.scoring_engine.total_score(scoring_events)
                self.workspace_mgr.store_score_events(scoring_events)
                from pivotglass.gamification.phrases import pick

                celebration = pick(self.mode_mgr.active.name, "score_celebration").format(
                    points=total_gained
                )
                self.rich_console.print(celebration)
                for event in scoring_events:
                    self.rich_console.print(
                        f"  [cyan]{event['action']}[/cyan]: "
                        f"[green]+{event['points']}[/green] "
                        f"({event['indicator']})"
                    )

            # Emit dossier slot-fill events AFTER per-IOC events and BEFORE streak (M-3 NEW).
            # M-4: also validate predictions + emit dossier_prediction_validated events.
            # All dossier events persisted together. DEC-M3-DOSSIER-002 / DEC-M4-PRED-004.
            try:
                dossier_events = emit_dossier_slot_filled_events(pre_dossier, post_dossier)
                # M-4: validate predictions against new SCOs (DEC-M4-PRED-003).
                new_scos_this_hunt = [s for s in scos_after if s.get("id") not in scos_before_ids]
                validation_results = validate_predictions(
                    predictions_log, new_scos_this_hunt, notes_before
                )
                prediction_events: list[dict] = []
                for pred, vr in zip(predictions_log, validation_results):
                    if vr.confirmed:
                        prediction_events.append(
                            emit_dossier_prediction_validated_event(_to_m2_record(pred))
                        )
                # M-5: falsify predictions against current-hunt evidence (DEC-M5-FALSIFY-001..004)
                current_hunt_count = len(self.workspace_mgr.get_module_runs())
                falsification_results = falsify_predictions(
                    predictions_log,
                    new_scos_this_hunt,
                    notes_before,
                    current_hunt_count,
                )
                falsification_events: list[dict] = []
                for pred, fr in zip(predictions_log, falsification_results):
                    if fr.falsified:
                        falsification_events.append(
                            emit_dossier_prediction_falsified_event(pred, fr.reason)
                        )
                all_dossier_events = dossier_events + prediction_events + falsification_events
                if all_dossier_events:
                    self.workspace_mgr.store_score_events(all_dossier_events)
                    for event in all_dossier_events:
                        self.rich_console.print(
                            f"  [cyan]{event['action']}[/cyan]: "
                            f"[green]+{event['points']}[/green] "
                            f"({event['indicator']})"
                        )
                # M-5: persist updated state + predictions log (DEC-M5-FALSIFY-001 / DEC-M4-PERSIST-001)
                save_dossier_state(self.workspace_mgr, post_dossier)
                updated_predictions = mark_confirmed_or_falsified(
                    predictions_log, validation_results, falsification_results
                )
                save_predictions_log(self.workspace_mgr, updated_predictions)
            except Exception:  # noqa: BLE001
                pass  # dossier scoring must never interrupt the hunt flow

            # Milestone catch-up check (DEC-63-MILESTONE-CATCHUP-001).
            # Read last_announced_id AFTER storing score events so post_total
            # reflects all points awarded this run.
            # Quiet-start migration: seed from pre_total (score BEFORE this run)
            # so milestones earned by this run are not suppressed.
            # DEC-63-MIGRATION-001: on first access (last_id is None) with a
            # pre-existing score, initialise last_id from pre_total so
            # retroactive announcements for old scores are suppressed but this
            # run's newly earned milestones are still announced.
            try:
                post_total = self.workspace_mgr.get_total_score()
                last_id = self.workspace_mgr.get_last_milestone_id()
                if last_id is None and pre_total > 0:
                    # Quiet-start: suppress retroactive announcements for
                    # workspaces loaded with a pre-existing score.
                    seeded_id = highest_crossed_milestone_id(pre_total)
                    if seeded_id is not None:
                        self.workspace_mgr.set_last_milestone_id(seeded_id)
                        last_id = seeded_id
                new_milestones = self.celebration_engine.check_milestones(post_total, last_id)
                if new_milestones:
                    highest_new_id = max(ms.id for ms in new_milestones)
                    self.workspace_mgr.set_last_milestone_id(highest_new_id)
                    for ms in new_milestones:
                        self.rich_console.print(f"\n[bold yellow]{ms.message}[/bold yellow]")
            except Exception:  # noqa: BLE001
                pass  # milestone check must never interrupt the hunt flow
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Warning: could not store results in workspace: {exc}")

        # Check challenges after every run (errors are non-fatal)
        try:
            self._check_challenges_after_run(target)
        except Exception:  # noqa: BLE001
            pass  # Challenge checks must never interrupt the hunt flow

        # Check badges after every run (errors are non-fatal)
        try:
            self._check_badges_after_run()
        except Exception:  # noqa: BLE001
            pass  # Badge checks must never interrupt the hunt flow

        # Fire first_blood message at post-badge-check site (DEC-62-CELEBRATIONS-001).
        # Fires at most once per session (CelebrationEngine._first_blood_used guard).
        # The "first_blood" badge is awarded by BadgeManager on the first indicator;
        # showing the message here — after _check_badges_after_run — means the badge
        # panel and the first-blood message appear together on the winning run.
        try:
            fb_msg = self.celebration_engine.first_blood_message()
            if fb_msg:
                self.rich_console.print(fb_msg)
        except Exception:  # noqa: BLE001
            pass  # first_blood display must never interrupt the hunt flow

        # Update streak after a successful hunt (DEC-62-STREAK-007).
        # StreakManager.update() is the sole write authority for streak.json.
        # Called here (post-badge-check) so a failed hunt (exception paths above
        # return early) never advances the streak.
        # F63: consume StreakUpdate.incremented to emit streak_continued score event
        # (DEC-63-STREAK-SCORE-001). Step-decay points prevent farming.
        try:
            from datetime import date

            streak_update = self.streak_mgr.update(date.today())
            if streak_update.incremented:
                streak_event = make_streak_continued_event(streak_update.current_streak)
                try:
                    self.workspace_mgr.store_score_events([streak_event])
                    self.rich_console.print(
                        f"  [cyan]{streak_event['action']}[/cyan]: "
                        f"[green]+{streak_event['points']}[/green] "
                        f"({streak_event['indicator']})"
                    )
                except Exception:  # noqa: BLE001
                    pass  # streak score storage must never interrupt the hunt flow
        except Exception:  # noqa: BLE001
            pass  # streak errors must never interrupt the hunt flow

    # @decision DEC-HUNT-INIT-001
    # @title All module initialization in the REPL goes through _initialize_module
    # @status accepted
    # @rationale Pivotglass #97 fixed the fleet path (hunt <ioc>) which was passing
    #            self.config_mgr.config (raw Config dataclass) to module.initialize()
    #            instead of self.config_mgr. But Pivotglass #97's fix still passed the
    #            ConfigManager directly — which is still wrong, because modules'
    #            base contract is initialize(self, config: dict[str, Any]) and
    #            every module calls self._config.get("api_key", "") inside
    #            initialize(). ConfigManager.get() takes one arg and raises KeyError
    #            on miss; modules need dict.get(key, default) (Pivotglass #98).
    #
    #            Pivotglass #98 introduces resolve_module_credentials() from
    #            core/module_config.py — the same credential resolution authority
    #            the chat agent (agent/tools.py::run_module) has always used. Both
    #            call sites now consume the shared resolver (DEC-MODULE-CREDS-SHARED-001,
    #            Sacred Practice 12 — single rendering authority).
    def _initialize_module(self, module: Any, module_path: str) -> None:
        """Initialize a module with the per-module credential dict.

        Single authority for module initialization in the REPL — both
        _execute_hunt (legacy run/use path) and _hunt_ioc (fleet dispatch path)
        MUST call this method. The credential dict is built via
        resolve_module_credentials() — the same authority the chat agent uses
        (DEC-MODULE-CREDS-SHARED-001).

        Why a dict, not the ConfigManager: modules' base class declares
        initialize(self, config: dict[str, Any]) and every module calls
        self._config.get("api_key", "") inside initialize(). Passing the
        ConfigManager directly broke every API-key module (Pivotglass #97, Pivotglass #98).

        Parameters
        ----------
        module:
            PursuitModule instance to initialize.
        module_path:
            Canonical module path (e.g. "osint/shodan_ip", "cti/virustotal").
            Used to look up the per-module credential dict.
        """
        from pivotglass.core.module_config import resolve_module_credentials

        init_config = resolve_module_credentials(module_path, self.config_mgr)

        # Gateway/proxy base-URL override for this module's service (DEC-ENDPOINTS-001).

        init_config = {**init_config, **endpoint_init_config(self.config_mgr, getattr(module, "service_id", ""))}

        module.initialize(init_config)

    def _hunt_ioc(self, ioc: str) -> None:
        """Dispatch hunt <ioc>: detect type, run all matching modules, show summary table."""
        from pivotglass.core.ioc_types import detect_ioc_type

        ioc_type = detect_ioc_type(ioc)
        if ioc_type is None:
            self.poutput(
                f"Unrecognized IoC format: '{ioc}'. "
                "Supported: IPv4, IPv6, domain, URL, MD5, SHA1, SHA256, email, CVE."
            )
            return

        paths = self.plugin_mgr.modules_accepting(ioc_type)
        if not paths:
            self.poutput(f"No enrichment modules registered for type '{ioc_type}'.")
            return

        self.poutput(f"Hunting {ioc} (type: {ioc_type}) across {len(paths)} modules...")

        results_by_path: dict[str, list[dict]] = {}
        errors_by_path: dict[str, str] = {}

        for path in paths:
            module = self.plugin_mgr.get_module(path)
            if module is None:
                errors_by_path[path] = "Module unavailable"
                continue
            try:
                self._initialize_module(module, path)
                module_results = asyncio.run(module.hunt(ioc, {}))
                results_by_path[path] = module_results
            except Exception as exc:  # noqa: BLE001
                errors_by_path[path] = str(exc)

        # Persist all results
        all_results: list[dict] = []
        for path, r in results_by_path.items():
            all_results.extend(r)

        if all_results:
            try:
                count = self.workspace_mgr.store_stix_objects(
                    all_results,
                    module_name=f"hunt/{ioc_type}",
                    target=ioc,
                )
                stored_msg = (
                    f"Stored {count} new objects in workspace '{self.workspace_mgr.active}'."
                )
            except Exception as exc:  # noqa: BLE001
                stored_msg = f"Warning: could not store results: {exc}"
        else:
            stored_msg = "No results to store."

        # Summary table
        table = Table(title=f"Hunt Results: {ioc} ({ioc_type})", show_header=True)
        table.add_column("Module", style="cyan")
        table.add_column("Status", style="white", justify="center")
        table.add_column("Results", style="green")

        for path in paths:
            if path in results_by_path:
                r = results_by_path[path]
                status = "[green]OK[/green]"
                results_str = str(len(r)) if r else "0"
            else:
                status = "[red]ERR[/red]"
                results_str = errors_by_path.get(path, "unknown error")[:60]
            table.add_row(path, status, results_str)

        self.rich_console.print(table)

        n_new = len(all_results)
        try:
            active_ws = self.workspace_mgr.active
        except RuntimeError:
            active_ws = "default"
        self.poutput(stored_msg)
        self.poutput(
            f"{n_new} results stored in workspace '{active_ws}'. "
            "Pivot by running `hunt <value>` on any of them."
        )

    def _display_results(self, results: list[dict]) -> None:
        """Render hunt() results as a Rich table.

        Shows Type, Value, and any extra fields present in the result dicts.
        """
        if not results:
            self.poutput("No results returned.")
            return

        # Collect all extra field names (beyond type/value)
        extra_keys: list[str] = []
        for r in results:
            for k in r:
                if k not in ("type", "value") and k not in extra_keys:
                    extra_keys.append(k)

        table = Table(title="Results", show_header=True)
        table.add_column("Type", style="cyan")
        table.add_column("Value", style="green")
        for k in extra_keys:
            table.add_column(k.replace("x_", "").replace("_", " ").title())

        for r in results:
            row = [r.get("type", ""), r.get("value", "")]
            for k in extra_keys:
                row.append(str(r.get(k, "")))
            table.add_row(*row)

        self.rich_console.print(table)

    # ------------------------------------------------------------------
    # workspace
    # ------------------------------------------------------------------

    def do_workspace(self, args: str) -> None:
        """Workspace management.

        Usage:
            workspace              -- list workspaces
            workspace list         -- list workspaces
            workspace learn <name> -- create an offline learning investigation
            workspace create <name>
            workspace switch <name>
            workspace delete <name>
            workspace clear [<name>]
        """
        # max 3 tokens: "workspace", subcommand, optional name
        parts = args.strip().split(None, 2)
        sub = parts[0].lower() if parts else "list"
        name = parts[1].strip() if len(parts) > 1 else ""

        if sub in ("list", ""):
            self._workspace_list()
        elif sub == "learn":
            self._workspace_learn(name)
        elif sub == "create":
            self._workspace_create(name)
        elif sub == "switch":
            self._workspace_switch(name)
        elif sub == "delete":
            self._workspace_delete(name)
        elif sub == "clear":
            self._workspace_clear(name if name else None)
        else:
            self.poutput(f"Unknown workspace subcommand: '{sub}'")
            self.poutput("Usage: workspace [list|learn|create|switch|delete|clear] [name]")

    def _workspace_learn(self, name: str) -> None:
        if not name:
            self.poutput("Usage: workspace learn <name>")
            return
        try:
            receipt = create_learning_workspace(self.workspace_mgr, name)
            self.poutput(json.dumps(receipt, indent=2))
        except ValueError as exc:
            self.poutput(f"Error: {exc}")

    def _workspace_list(self) -> None:
        names = self.workspace_mgr.list_workspaces()
        if not names:
            self.poutput("No workspaces found.")
            return
        table = Table(title="Workspaces", show_header=True)
        table.add_column("Name", style="cyan")
        table.add_column("Active", style="green")
        try:
            active = self.workspace_mgr.active
        except RuntimeError:
            active = ""
        for n in names:
            marker = "*" if n == active else ""
            table.add_row(n, marker)
        self.rich_console.print(table)

    def _workspace_create(self, name: str) -> None:
        if not name:
            self.poutput("Usage: workspace create <name>")
            return
        try:
            self.workspace_mgr.create(name)
            self.poutput(f"Workspace '{name}' created.")
        except ValueError as exc:
            self.poutput(f"Error: {exc}")

    def _workspace_switch(self, name: str) -> None:
        if not name:
            self.poutput("Usage: workspace switch <name>")
            return
        try:
            self.workspace_mgr.record_pivot(name)
            self.workspace_mgr.switch(name)
            self.poutput(f"Switched to workspace '{name}'.")
        except ValueError as exc:
            self.poutput(f"Error: {exc}")

    def _workspace_delete(self, name: str) -> None:
        if not name:
            self.poutput("Usage: workspace delete <name>")
            return
        try:
            if name == self.workspace_mgr.active:
                self.poutput("Error: switch away from the active workspace before deleting it.")
                return
        except RuntimeError:
            pass
        if not _confirm(
            f"Delete workspace '{name}' and all stored investigation data, "
            "including uploaded source documents? This cannot be undone."
        ):
            self.poutput("Delete cancelled.")
            return
        try:
            deleted = self.workspace_mgr.delete(name)
            self.poutput(
                f"Workspace '{name}' deleted. {deleted['sqlite_files']} SQLite file(s) "
                f"and {deleted['raw_document_files']} raw document file(s) removed."
            )
        except (ValueError, RuntimeError) as exc:
            self.poutput(f"Error: {exc}")

    def _workspace_clear(self, name: str | None) -> None:
        """Prompt the user for confirmation then clear the named (or active) workspace.

        Confirmation uses ``[y/N]`` with default NO so a bare Enter is safe
        (DEC-WORKSPACE-DB-006). Calls ``WorkspaceManager.clear()`` which is
        unconditional — confirmation lives here at the UI surface only
        (DEC-WORKSPACE-DB-001, Sacred Practice 12).

        Parameters
        ----------
        name:
            Workspace name to clear. ``None`` clears the active workspace.
        """
        # Resolve display name for the prompt
        if name is not None:
            display_name = name
        else:
            try:
                display_name = self.workspace_mgr.active
            except RuntimeError:
                self.poutput("Error: no active workspace. Use 'workspace switch <name>' first.")
                return

        if not _confirm(
            f"Reset investigation data in workspace '{display_name}'? This permanently "
            "removes evidence, indicators, relationships, collection history, notes, "
            "analytic records, badges and challenges, saved graph layouts, uploaded "
            "documents, and their parser, extraction, proposal, and snapshot records. "
            "The empty workspace and schema remain. This cannot be undone."
        ):
            self.poutput("Clear cancelled.")
            return

        try:
            deleted = self.workspace_mgr.clear(name=name)
            raw_document_files = deleted["raw_document_files"]
            table_counts = {
                key: value for key, value in deleted.items() if key != "raw_document_files"
            }
            total = sum(table_counts.values())
            self.poutput(
                f"Workspace '{display_name}' cleared. {total} database row(s) removed "
                f"({', '.join(f'{value} {key}' for key, value in table_counts.items() if value > 0) or 'all tables were already empty'}); "
                f"{raw_document_files} raw document file(s) removed."
            )
        except (ValueError, RuntimeError) as exc:
            self.poutput(f"Error: {exc}")

    # ------------------------------------------------------------------
    # db_status
    # ------------------------------------------------------------------

    def do_db_status(self, _: str) -> None:
        """Show active workspace status and object counts.

        Usage: db_status

        Renders DB file path, humanised file size, per-table row counts for all
        6 ORM models, total score, and last-event timestamps via the shared
        ``_render_db_status_table`` helper (DEC-WORKSPACE-DB-005).
        """
        _render_db_status_table(self.workspace_mgr, self.rich_console)

    # ------------------------------------------------------------------
    # score
    # ------------------------------------------------------------------

    def do_score(self, _: str) -> None:
        """Show current pursuit score and recent scoring events.

        Usage: score

        Displays total accumulated score and the 10 most recent events
        as a Rich table. Score is per-workspace.
        """
        try:
            total = self.workspace_mgr.get_total_score()
            recent = self.workspace_mgr.get_recent_scores(limit=10)
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Score: 0  (workspace not yet initialized: {exc})")
            return

        self.rich_console.print(f"\n[bold yellow]Total Score: {total} pts[/bold yellow]\n")

        if not recent:
            self.poutput("No scoring events yet. Run a module to start earning points.")
            return

        table = Table(title="Recent Scoring Events", show_header=True)
        table.add_column("Action", style="cyan")
        table.add_column("Points", style="green", justify="right")
        table.add_column("Indicator", style="white")
        for event in recent:
            table.add_row(
                event["action"],
                f"+{event['points']}",
                event.get("indicator") or "",
            )
        self.rich_console.print(table)

    # ------------------------------------------------------------------
    # challenges
    # ------------------------------------------------------------------

    def do_challenges(self, _: str) -> None:
        """Show all challenges with current status.

        Usage: challenges

        Displays a Rich table of all challenges: name, type, points, status,
        and hints. Completed challenges show their completion time.
        """
        items = self.challenge_mgr.list_challenges()

        table = Table(title="Challenges", show_header=True)
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="bold")
        table.add_column("Type", style="yellow")
        table.add_column("Points", style="green", justify="right")
        table.add_column("Status", style="white")
        table.add_column("Description")

        for item in items:
            status = item["status"]
            if status == "completed":
                status_str = "[green]completed[/green]"
            elif status == "expired":
                status_str = "[red]expired[/red]"
            else:
                status_str = "[blue]active[/blue]"

            table.add_row(
                item["id"],
                item["name"],
                item["challenge_type"],
                str(item["points"]),
                status_str,
                item["description"],
            )

        self.rich_console.print(table)

    def _build_workspace_data(self) -> dict:
        """Assemble workspace_data dict for challenge verification.

        Collects stix_type_counts, modules_used, total_score, and
        total_indicators from WorkspaceManager. Returns an empty-data
        dict on any error so challenge checking degrades gracefully.

        Returns
        -------
        dict
            Keys: stix_type_counts, modules_used, total_score,
            total_indicators, indicators.
        """
        try:
            stix_counts = self.workspace_mgr.get_stix_type_counts()
            runs = self.workspace_mgr.get_module_runs()
            modules_used = [r["module_name"] for r in runs]
            total_score = self.workspace_mgr.get_total_score()
            total_indicators = sum(stix_counts.values())
            # Collect flat indicator list for indicator_exists checks
            indicators = [
                {"type": obj.get("type", ""), "value": obj.get("value", "")}
                for obj in self.workspace_mgr.get_stix_objects()
            ]
            return {
                "stix_type_counts": stix_counts,
                "modules_used": modules_used,
                "total_score": total_score,
                "total_indicators": total_indicators,
                "indicators": indicators,
            }
        except Exception:  # noqa: BLE001
            return {
                "stix_type_counts": {},
                "modules_used": [],
                "total_score": 0,
                "total_indicators": 0,
                "indicators": [],
            }

    def _check_challenges_after_run(self, target: str | None = None) -> None:
        """Check all active challenges after a module run and announce completions.

        Called by _execute_hunt() after results are stored. Newly completed
        challenges are displayed as Rich panels so the analyst sees the reward
        immediately after their hunt.
        """
        workspace_data = self._build_workspace_data()
        newly_completed = self.challenge_mgr.check_all(workspace_data)
        self.challenge_mgr.refresh_for_hunt(target)
        for ch in newly_completed:
            self.rich_console.print(
                Panel(
                    f"[bold yellow]{ch.name}[/bold yellow]\n"
                    f"{ch.description}\n\n"
                    f"[green]+{ch.points} bonus points![/green]",
                    title="[bold green]Challenge Completed![/bold green]",
                    style="green",
                )
            )

    # ------------------------------------------------------------------
    # badges — Issue #17 implementation
    # ------------------------------------------------------------------

    def do_badges(self, _: str) -> None:
        """Show all badges earned in the active workspace.

        Usage: badges

        Displays a Rich table of badges earned, with name, rarity, description,
        and award timestamp. Badges are permanent achievements that persist in
        the workspace database (badge_events table).
        """
        try:
            awarded = self.workspace_mgr.get_awarded_badges()
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"No badges yet (workspace not initialized: {exc})")
            return

        if not awarded:
            self.poutput(
                "No badges earned yet. Run modules to discover indicators and earn badges!"
            )
            return

        # Get badge metadata from BadgeManager for rarity display
        table = Table(title="Earned Badges", show_header=True)
        table.add_column("Badge", style="bold yellow")
        table.add_column("Rarity", style="cyan")
        table.add_column("Description")
        table.add_column("Earned At", style="dim")

        for entry in awarded:
            badge = self.badge_mgr.get_badge(entry["badge_id"])
            rarity = badge.rarity.value.upper() if badge else "UNKNOWN"
            description = badge.description if badge else ""
            earned_at = entry.get("awarded_at")
            earned_str = earned_at.strftime("%Y-%m-%d %H:%M") if earned_at else ""
            table.add_row(entry["badge_name"], rarity, description, earned_str)

        self.rich_console.print(table)

    def _check_badges_after_run(self) -> None:
        """Check all badges after a module run and persist/announce newly earned ones.

        Called by _execute_hunt() after results are stored and scored.
        Builds the already_awarded set from the workspace, evaluates all
        badge conditions via BadgeManager.check_all(), persists new awards
        to the badge_events table, and displays a Rich panel for each new badge.

        Errors are caught by the caller — this method should not raise.
        """
        # Build already_awarded set from workspace (application-layer dedup, DEC-BADGE-002)
        awarded_rows = self.workspace_mgr.get_awarded_badges()
        already_awarded = {row["badge_id"] for row in awarded_rows}

        # Get current workspace stats for evaluation
        stats = self.workspace_mgr.get_workspace_stats()

        # Evaluate all badges
        newly_earned = self.badge_mgr.check_all(stats, already_awarded=already_awarded)

        for badge in newly_earned:
            # Persist
            self.workspace_mgr.store_badge_event(
                badge.id,
                badge.name,
                badge_description=badge.description,
                badge_rarity=badge.rarity.value,
                badge_artwork=badge.artwork,
                badge_glyph=badge.glyph,
            )
            # Announce with rarity-styled panel
            rarity_colors = {
                "common": "white",
                "uncommon": "green",
                "rare": "blue",
                "epic": "magenta",
                "legendary": "bold yellow",
            }
            color = rarity_colors.get(badge.rarity.value, "white")
            self.rich_console.print(
                Panel(
                    f"[bold]{badge.name}[/bold] [{color}]({badge.rarity.value.upper()})[/{color}]\n"
                    f"{badge.description}",
                    title="[bold yellow]Badge Earned![/bold yellow]",
                    style="yellow",
                )
            )

    # ------------------------------------------------------------------
    # report
    # ------------------------------------------------------------------

    def do_org(self, args: str) -> None:
        """Organisation input: org [show] | import <path> | telemetry <path> | share-with-model on|off."""

        from pivotglass.reports.org import execute_org_command

        try:
            result = execute_org_command(args, self.workspace_mgr)
        except ValueError as exc:
            self.poutput(str(exc))
            return
        self.poutput(result["title"])
        self.poutput(json.dumps(result["data"], indent=2, default=str))

    def do_cluster(self, args: str) -> None:
        """Cluster suggestions: cluster suggest | accept <id> [name] | reject <id> | <reason>."""

        from pivotglass.core.cluster_suggestions import execute_cluster_command

        try:
            result = execute_cluster_command(args, self.workspace_mgr)
        except ValueError as exc:
            self.poutput(str(exc))
            return
        self.poutput(result["title"])
        self.poutput(json.dumps(result["data"], indent=2, default=str))

    def do_report(self, args: str) -> None:
        """Preview, save, issue and read back reports.

        Usage:
            report [generate [<type>]]  -- save a Markdown preview to the workspace directory
            report show [<type>]        -- print a Markdown preview
            report types | <type> [markdown|json|stix] | issue <type> [draft|final] [| summary]
                   | history [<type>] | open <report-id> [<version>] [format]

        Every form except ``generate`` and ``show`` is the shared ``report``
        command (reports/commands.py), identical in the web cockpit and chat.
        """
        from pivotglass.reports.commands import execute_report_command
        from pivotglass.reports.render import markdown_for_terminal

        tokens = args.strip().split()
        sub = tokens[0].lower() if tokens else "generate"
        try:
            if sub in {"generate", "show"}:
                result = execute_report_command(" ".join(tokens[1:]), self.workspace_mgr)
                if sub == "show":
                    self.poutput(markdown_for_terminal(result["text"]))
                else:
                    self._report_save(result, tokens[1] if len(tokens) > 1 else None)
                return
            result = execute_report_command(args, self.workspace_mgr)
        except ValueError as exc:
            self.poutput(str(exc))
            return
        if "text" in result:
            text = result["text"]
            self.poutput(markdown_for_terminal(text) if result.get("format") == "markdown" else text)
        else:
            self.poutput(result["title"])
            self.poutput(json.dumps(result["data"], indent=2, default=str))

    def _report_save(self, result: dict, type_id: str | None) -> None:
        """Write a Markdown preview to ``<workspace>-report.md`` (or ``<workspace>-<type>.md``)."""

        try:
            ws_name = self.workspace_mgr.active
        except RuntimeError:
            ws_name = "default"
        workspace_dir = self.workspace_mgr._workspace_dir
        workspace_dir.mkdir(parents=True, exist_ok=True)
        suffix = "report" if type_id is None else type_id.casefold()
        output_path = workspace_dir / f"{ws_name}-{suffix}.md"
        output_path.write_text(result["text"], encoding="utf-8")
        self.poutput(f"Report saved: {output_path}")
        self._last_report_path = output_path

    # ------------------------------------------------------------------
    # sessions (stub)
    # ------------------------------------------------------------------

    def do_sessions(self, _: str) -> None:
        """List active sessions (stub).

        Usage: sessions
        """
        self.poutput("No active sessions.")

    # ------------------------------------------------------------------
    # mode — Issue #16 implementation
    # ------------------------------------------------------------------

    def do_mode(self, args: str) -> None:
        """Switch the active character mode.

        Usage:
            mode <name>      -- switch to named mode
            mode             -- show current mode and list all available

        Available modes: default, ninja, full_troll, drunken_master, sun_tzu,
            chuck_norris, bureaucrat, bobby_hill, bruce_lee, columbo

        Each mode changes the prompt prefix, hunt success/failure messages,
        and score celebration style. See ModeManager and DEFAULT_MODES in
        gamification/modes.py for the full configuration.
        """
        name = args.strip()
        if not name:
            # No argument — show current mode and list all
            current = self.mode_mgr.active
            from pivotglass.gamification.modes import display_mode_name

            self.poutput(f"Current mode: {display_mode_name(current.name)} — {current.personality}")
            self.poutput("Available modes:")
            for entry in self.mode_mgr.list_modes(public_only=True):
                marker = "* " if entry["name"] == current.name else "  "
                self.poutput(f"  {marker}{entry['display_name']}: {entry['personality']}")
            return

        try:
            mode = self.mode_mgr.switch(name)
        except ValueError as exc:
            self.poutput(f"Error: {exc}")
            return

        # Mode selection updates the manager for pivotglass chat to consume.
        # The REPL prompt stays plain (pivotglass> / pivotglass(<mod>)>) — no mode prefix (Phase 17R).

        # Display the mode's greeting
        self.rich_console.print(mode.greeting)

    # ------------------------------------------------------------------
    # export
    # ------------------------------------------------------------------

    def do_export(self, args: str) -> None:
        """Export workspace objects.

        Usage:
            export                    -- export as STIX bundle (default)
            export --format stix      -- export as STIX bundle JSON
            export --format gexf      -- export as GEXF XML for Gephi
            export --format csv       -- export as CSV (not yet implemented)
            export --format json      -- export as plain JSON array
        """
        fmt = "stix"
        if "--format" in args:
            parts = args.split("--format", 1)
            fmt = parts[1].strip().lower() if len(parts) > 1 else "stix"

        try:
            raw_objects = self.workspace_mgr.get_stix_objects()
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Error reading workspace: {exc}")
            return

        if not raw_objects:
            self.poutput("No objects in workspace to export.")
            return

        if fmt in ("stix", ""):
            self._export_stix(raw_objects)
        elif fmt == "gexf":
            self._export_gexf(raw_objects)
        elif fmt == "json":
            self.poutput(json.dumps(raw_objects, indent=2))
        elif fmt == "csv":
            self.poutput("CSV export not yet implemented.")
        else:
            self.poutput(f"Unknown format '{fmt}'. Supported: stix, gexf, json")

    def _export_stix(self, raw_objects: list[dict]) -> None:
        """Construct a STIX bundle from workspace objects and print JSON."""
        stix_objects = []
        for d in raw_objects:
            obj = dict_to_stix(d)
            if not isinstance(obj, dict):
                stix_objects.append(obj)

        if not stix_objects:
            self.poutput("No recognized STIX objects to export.")
            return

        bundle = create_bundle(stix_objects)
        self.poutput(bundle.serialize(pretty=True))

    def _export_gexf(self, raw_objects: list[dict]) -> None:
        """Build a RelationshipGraph from workspace objects and export as GEXF XML."""
        g = RelationshipGraph()
        from pivotglass.core.graph import persisted_relationships

        g.build_from_workspace(raw_objects, persisted_relationships(self.workspace_mgr))
        self.poutput(g.export_gexf())

    # ------------------------------------------------------------------
    # graph
    # ------------------------------------------------------------------

    def do_graph(self, args: str) -> None:
        """Visualize the current workspace as a relationship graph.

        Usage:
            graph                       -- show Rich tree of current workspace
            graph --root <stix_id>      -- show tree rooted at a specific node
            graph --stats               -- show graph statistics only

        The graph is built from all STIX objects in the active workspace.
        Nodes are STIX observables; edges are explicit relationships stored
        via store_stix_objects. Unconnected nodes appear under an 'Unconnected'
        branch at the root.
        """
        # Parse flags
        root_id: str | None = None
        stats_only = "--stats" in args

        if "--root" in args:
            parts = args.split("--root", 1)
            if len(parts) > 1:
                root_id = parts[1].strip().split()[0] if parts[1].strip() else None

        # Load workspace objects
        try:
            raw_objects = self.workspace_mgr.get_stix_objects()
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Error reading workspace: {exc}")
            return

        # Build graph
        g = RelationshipGraph()
        from pivotglass.core.graph import persisted_relationships

        g.build_from_workspace(raw_objects, persisted_relationships(self.workspace_mgr))

        if stats_only:
            self._graph_show_stats(g)
            return

        if g.node_count == 0:
            self.poutput("No objects in workspace. Run a module first.")
            return

        tree = g.render_tree(root_id=root_id)
        self.rich_console.print(tree)

        # Show stats summary below the tree
        stats = g.get_stats()
        self.rich_console.print(
            f"\n[dim]{stats['node_count']} nodes, {stats['edge_count']} edges[/dim]"
        )

    def _graph_show_stats(self, g: RelationshipGraph) -> None:
        """Render graph statistics as a Rich table."""
        from rich.table import Table as RichTable

        stats = g.get_stats()
        table = RichTable(title="Graph Statistics", show_header=True)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green", justify="right")
        table.add_row("Nodes", str(stats["node_count"]))
        table.add_row("Edges", str(stats["edge_count"]))

        for stix_type, count in sorted(stats.get("types", {}).items()):
            table.add_row(f"  {stix_type}", str(count))

        self.rich_console.print(table)

    # ------------------------------------------------------------------
    # hint — Issue #18 implementation
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # dossier — M-9 export / compare / show (DEC-M9-CHAT-METACMD-001)
    # ------------------------------------------------------------------

    def do_dossier(self, args: str) -> None:
        """Export, compare, or show the active workspace dossier.

        Usage:
            dossier show                         -- show dossier slot panel
            dossier export [<actor>] [--publish] -- export STIX 2.1 bundle
            dossier compare <actor|path>         -- compare with peer dossier

        Subcommands (M-9, DEC-M9-CHAT-METACMD-001):
            show      -- render the dossier Rich panel (default when no subcommand given)
            export    -- serialize active workspace dossier to a STIX 2.1 bundle.
                         Optional <actor> sets the actor_identifier (defaults to
                         workspace name). --publish writes the bundle to the local
                         dossier library (requires PIVOTGLASS_DOSSIER_PUBLISH=on env var;
                         see DEC-M9-LIBRARY-OPTIN-001 and DEC-M9-PRIVACY-001).
            compare   -- compare the active workspace dossier against a peer dossier.
                         <actor|path> is either an actor_identifier resolved from
                         ~/.pivotglass/dossier_library/ or an explicit file path to a
                         STIX bundle JSON file.
        """
        tokens = args.strip().split()
        sub = tokens[0].lower() if tokens else "show"

        if sub == "show" or sub == "":
            self._dossier_show()
        elif sub == "export":
            rest_tokens = tokens[1:]
            publish = "--publish" in rest_tokens
            actor_tokens = [t for t in rest_tokens if t != "--publish"]
            actor_identifier = actor_tokens[0] if actor_tokens else None
            self._dossier_export(actor_identifier=actor_identifier, publish=publish)
        elif sub == "compare":
            if len(tokens) < 2:
                self.poutput("Usage: dossier compare <actor_identifier|path>")
                return
            source = tokens[1]
            self._dossier_compare(source=source)
        else:
            self.poutput(f"Unknown dossier subcommand: '{sub}'")
            self.poutput(
                "Usage: dossier [show | export [<actor>] [--publish] | compare <actor|path>]"
            )

    def _dossier_show(self) -> None:
        """Render the dossier slot panel for the active workspace."""
        try:
            from pivotglass.dossier.panel import render as render_dossier
            from pivotglass.dossier.slot_inference import infer_dossier_state

            raw_objects = self.workspace_mgr.get_stix_objects()
            state = infer_dossier_state(raw_objects)
            panel = render_dossier(state)
            self.rich_console.print(panel)
            if state.total_sco_count == 0:
                self.poutput("No SCOs in workspace. Run a module first to fill dossier slots.")
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Error rendering dossier panel: {exc}")

    def _dossier_export(
        self,
        actor_identifier: str | None = None,
        publish: bool = False,
    ) -> None:
        """Export the active workspace dossier as a STIX 2.1 bundle.

        Prints the bundle JSON string (publish=False) or the library file path
        (publish=True, requires PIVOTGLASS_DOSSIER_PUBLISH=on).

        Privacy note (DEC-M9-PRIVACY-001): the bundle contains raw IOCs verbatim.
        """
        try:
            from pivotglass.dossier.export import export_dossier, publish_to_library

            bundle_json = export_dossier(self.workspace_mgr, actor_identifier=actor_identifier)

            if publish:
                resolved_id = actor_identifier if actor_identifier else self.workspace_mgr.active
                dest = publish_to_library(bundle_json, resolved_id)
                self.poutput(f"Dossier bundle published to: {dest}")
                self.poutput(
                    "Note: the bundle contains raw IOCs from the workspace verbatim "
                    "(DEC-M9-PRIVACY-001)."
                )
            else:
                self.poutput(bundle_json)
        except (ValueError, RuntimeError) as exc:
            self.poutput(f"Error: {exc}")
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Error exporting dossier: {exc}")

    def _dossier_compare(self, source: str) -> None:
        """Compare the active workspace dossier against a peer dossier.

        Parameters
        ----------
        source:
            Actor identifier (resolved from library) or file path to a STIX bundle.
        """
        try:
            import os

            from pivotglass.dossier.comparison import (
                compare_dossiers,
                format_comparison_report,
            )
            from pivotglass.dossier.export import export_dossier, load_from_library
            from pivotglass.dossier.import_ import import_dossier

            # Export and import the local workspace dossier
            local_bundle_json = export_dossier(self.workspace_mgr)
            local_dossier = import_dossier(local_bundle_json)

            # Load the remote dossier (file path or library lookup)
            if os.sep in source or "/" in source:
                from pathlib import Path as _Path

                path = _Path(source)
                if not path.exists():
                    self.poutput(f"Error: file not found: {source}")
                    return
                remote_bundle_json = path.read_text(encoding="utf-8")
            else:
                remote_bundle_json = load_from_library(source)

            remote_dossier = import_dossier(remote_bundle_json)
            report = compare_dossiers(local_dossier, remote_dossier)
            self.poutput(format_comparison_report(report))
        except FileNotFoundError as exc:
            self.poutput(f"Error: {exc}")
        except (ValueError, RuntimeError) as exc:
            self.poutput(f"Error: {exc}")
        except Exception as exc:  # noqa: BLE001
            self.poutput(f"Error comparing dossiers: {exc}")

    def do_hint(self, args: str) -> None:
        """Show contextual hints for the current investigation.

        Usage:
            hint           -- show next hint (free hints first)
            hint free      -- show all free hints for the active module
            hint buy       -- reveal a paid hint (costs 10-20 points)

        Hints are contextual: when a module is loaded, module-specific hints
        are included alongside general hints. Free hints have no score cost.
        Paid hints deduct points from your workspace score (10-20 pts each).

        Module base name is derived from the active module path by stripping
        the namespace prefix (e.g. 'osint/abuseipdb' -> 'abuseipdb').
        See DEC-HINT-004 for rationale.
        """
        sub = args.strip().lower() if args.strip() else ""

        # Derive module base name from active module path (DEC-HINT-004)
        module_name: str | None = None
        if self._active_module_path:
            # "osint/abuseipdb" -> "abuseipdb"; "abuseipdb" -> "abuseipdb"
            module_name = (
                self._active_module_path.split("/")[-1] if self._active_module_path else None
            )

        if sub == "free":
            self._hint_show_free(module_name)
        elif sub == "buy":
            self._hint_buy(module_name)
        elif sub == "":
            self._hint_show_next(module_name)
        else:
            self.poutput(
                "Usage: hint | hint free | hint buy\n"
                "  hint       -- next hint (free first)\n"
                "  hint free  -- all free hints\n"
                "  hint buy   -- purchase a paid hint (10-20 pts)"
            )

    def _hint_show_next(self, module_name: str | None) -> None:
        """Show the next unrevealed hint (free hints first)."""
        result = self.hint_provider.get_next_hint(module=module_name)
        if result is None:
            self.rich_console.print(
                "[dim]All hints revealed. You're on your own now, analyst.[/dim]"
            )
            return
        cost_label = (
            "[green]FREE[/green]"
            if result.hint.cost == 0
            else f"[yellow]{result.hint.cost} pts[/yellow]"
        )
        self.rich_console.print(
            Panel(
                result.hint.text,
                title=f"[bold cyan]Hint[/bold cyan] {cost_label}",
                style="cyan",
            )
        )

    def _hint_show_free(self, module_name: str | None) -> None:
        """Show all free hints for the current module context."""
        free_hints = self.hint_provider.get_free_hints(module=module_name)
        if not free_hints:
            self.poutput("No free hints available for this context.")
            return

        context_label = f"module '{module_name}'" if module_name else "general"
        table = Table(title=f"Free Hints ({context_label})", show_header=True)
        table.add_column("#", style="dim", justify="right")
        table.add_column("Hint", style="white")
        table.add_column("Scope", style="cyan")

        for i, hint in enumerate(free_hints, start=1):
            scope = hint.module if hint.module else "general"
            table.add_row(str(i), hint.text, scope)

        self.rich_console.print(table)

    def _hint_buy(self, module_name: str | None) -> None:
        """Purchase the next paid hint, deducting cost from workspace score."""
        # Get current score — workspace may not be initialized yet
        try:
            current_score = self.workspace_mgr.get_total_score()
        except Exception:  # noqa: BLE001
            current_score = 0

        try:
            result = self.hint_provider.buy_hint(
                current_score=current_score,
                module=module_name,
            )
        except InsufficientBalanceError as exc:
            self.rich_console.print(
                Panel(
                    f"You need [bold]{exc.required}[/bold] pts but have [bold]{exc.available}[/bold] pts.\n"
                    "Run more modules to earn points, then try again.",
                    title="[bold red]Insufficient Score[/bold red]",
                    style="red",
                )
            )
            return

        if result is None:
            self.poutput("No paid hints available for this context. All hints revealed!")
            return

        # Deduct the hint cost from workspace score (DEC-HINT-001)
        try:
            self.workspace_mgr.store_score_events(
                [
                    {
                        "action": "hint_purchase",
                        "points": -result.cost_paid,
                        "indicator": result.hint.id,
                        "rule_description": f"Paid hint purchased: -{result.cost_paid} pts",
                    }
                ]
            )
        except Exception:  # noqa: BLE001
            pass  # Workspace not initialized — cost tracking skipped, hint still shown

        self.rich_console.print(
            Panel(
                result.hint.text,
                title=f"[bold yellow]Paid Hint[/bold yellow] [red]-{result.cost_paid} pts[/red]",
                style="yellow",
            )
        )
