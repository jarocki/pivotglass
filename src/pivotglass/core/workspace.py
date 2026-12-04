"""Workspace/investigation isolation manager.

Each workspace is an independent SQLite database file. Switching workspaces
means switching which database file the session connects to. This mirrors
Metasploit's workspace model — investigations are fully isolated at the
storage layer.

@decision DEC-WS-001
@title One SQLite file per workspace, no shared database
@status accepted
@rationale Isolation by file makes workspaces trivially portable (copy the .db
           file), deletable (rm the file), and independently queryable. A shared
           database with a workspace_id discriminator column would require more
           complex queries and risks cross-workspace data leaks from missing WHERE
           clauses. SQLite's file-per-database model is the right fit.

@decision DEC-WS-002
@title Active workspace tracked in memory only (no persistence file)
@status accepted
@rationale The active workspace is a session concept, not a persistent preference.
           Persisting it to a file adds complexity without user value -- the console
           always starts in the configured default_workspace (from ConfigManager).
           A future "pivotglass workspace switch" command updates ConfigManager, not a
           separate state file.

@decision DEC-WS-003
@title store_stix_objects accepts both plain dicts and python-stix2 objects
@status accepted
@rationale The production call chain sends plain dicts from module.hunt(). But
           helper functions (create_ipv4 etc.) return python-stix2 objects. Both
           forms must be accepted so callers don't need to pre-convert. Detection
           logic: if the object has a .serialize() method, it's a stix2 object;
           otherwise treat it as a dict and pass through dict_to_stix.

@decision DEC-WS-004
@title Deduplication by STIX ID using ORM session.get() before insert
@status accepted
@rationale STIX SCO IDs are deterministic (content-based). The same observable
           stored twice has the same ID. Using session.get(Model, pk) before
           inserting leverages the SQLAlchemy identity map (O(1) for already-seen
           objects in the same session) and fires Python-side column defaults
           (created_at). Raw SQL INSERT OR IGNORE was attempted but silently dropped
           rows because the NOT NULL created_at column has no SQLite-level DEFAULT.

@decision DEC-WS-005
@title get_workspace_stats uses multiple scalar queries, not a single aggregation join
@status accepted
@rationale Each stat (total_indicators, domain_count, ip_count, module_run_count,
           total_score, note_count) requires a different query against different tables
           or filtered subsets. A single UNION or CTE would be harder to read, debug,
           and extend. SQLite is fast for small workspace databases (< 100k rows), so
           6 small scalar queries run in negligible time. Clarity over micro-optimization.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import uuid
import warnings
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from pivotglass.core.workspace_migrations import (
    ensure_workspace_schema,
    initialize_workspace_schema,
    plan_workspace_migration,
    sanitize_endpoint,
    source_identity,
    validate_workspace_schema,
)
from pivotglass.models.database import (
    AnalystNote,
    AnalyticAssertion,
    AnalyticConfidenceAssessment,
    AnalyticContradiction,
    AnalyticEvidenceLink,
    AnalyticHypothesis,
    AnalyticInvestigation,
    AnalyticLifecycleItem,
    AnalyticMethodRun,
    BadgeEvent,
    DocumentAnalysisProposal,
    DocumentContent,
    DocumentEntityCandidate,
    DocumentExtractionReceipt,
    DocumentOccurrence,
    DocumentParserReceipt,
    DocumentProposalDisposition,
    EvidenceClusterSnapshot,
    EvidenceObservation,
    EvidenceObservationDisposition,
    EvidenceSource,
    GraphPresentationLayout,
    HuntChallengeRecord,
    InvestigationQuestion,
    LikelihoodAssessment,
    ModuleRun,
    PivotTrailEvent,
    ScoreEvent,
    StixObject,
)
from pivotglass.models.database import (
    Relationship as RelationshipModel,
)
from pivotglass.models.stix import NEIGHBOUR_FIELDS, dict_to_stix, neighbour_relationship_id

# One authority for the tables managed by the workspace-clear lifecycle.
# Child/derived records come before the records they reference so clear remains
# valid if SQLite foreign-key enforcement is enabled in a future schema. Schema
# receipts are deliberately absent: resetting a workspace preserves an empty,
# openable database. Framework-mapping and external-integration execution
# receipts retain their pre-existing lifecycle pending a separate owner decision.
_WORKSPACE_DATA_MODELS: tuple[tuple[str, type], ...] = (
    ("pivot_trail_events", PivotTrailEvent),
    ("document_proposal_dispositions", DocumentProposalDisposition),
    ("document_analysis_proposals", DocumentAnalysisProposal),
    ("document_entity_candidates", DocumentEntityCandidate),
    ("document_extraction_receipts", DocumentExtractionReceipt),
    ("document_parser_receipts", DocumentParserReceipt),
    ("document_occurrences", DocumentOccurrence),
    ("document_contents", DocumentContent),
    ("evidence_cluster_snapshots", EvidenceClusterSnapshot),
    ("analytic_lifecycle_items", AnalyticLifecycleItem),
    ("analytic_evidence_links", AnalyticEvidenceLink),
    ("analytic_method_runs", AnalyticMethodRun),
    ("analytic_contradictions", AnalyticContradiction),
    ("analytic_confidence_assessments", AnalyticConfidenceAssessment),
    ("likelihood_assessments", LikelihoodAssessment),
    ("analytic_hypotheses", AnalyticHypothesis),
    ("analytic_assertions", AnalyticAssertion),
    ("investigation_questions", InvestigationQuestion),
    ("analytic_investigations", AnalyticInvestigation),
    ("evidence_observation_dispositions", EvidenceObservationDisposition),
    ("evidence_observations", EvidenceObservation),
    ("evidence_sources", EvidenceSource),
    ("stix_objects", StixObject),
    ("relationships", RelationshipModel),
    ("module_runs", ModuleRun),
    ("score_events", ScoreEvent),
    ("analyst_notes", AnalystNote),
    ("badge_events", BadgeEvent),
    ("hunt_challenges", HuntChallengeRecord),
    ("graph_presentation_layouts", GraphPresentationLayout),
)

# @decision DEC-WORKSPACE-DB-001
# @title Confirmation lives at UI surface only — WorkspaceManager.clear() is unconditional
# @status accepted
# @rationale The manager is a data-layer authority (Sacred Practice 12: single authority per
#            state domain). Embedding a confirm_token parameter on clear() would create a
#            second policy gate inside the data layer, duplicating the UI-surface gate and
#            violating the single-responsibility contract. The cmd2 and chat surfaces own
#            user interaction; the manager owns data mutation.

# @decision DEC-WORKSPACE-DB-002
# @title Workspace clear covers operational and epistemic data; schema receipt survives
# @status superseded
# @rationale v0.8 adds sources, observations, questions, assertions, hypotheses,
#            evidence links, confidence, likelihood, and contradictions. Clear removes
#            all investigation content but preserves workspace_schema_version so an empty
#            workspace remains safely openable without repeating a migration.

# @decision DEC-WORKSPACE-DB-007
# @title Post-clear loud verification — RuntimeError if any table still has rows
# @status accepted
# @rationale Sacred Practice 5 (fail loudly and early, never silently). After committing
#            the bulk DELETE for all 6 tables, the manager re-queries each table and raises
#            RuntimeError if any count != 0. This catches partial-clear bugs (e.g., ORM
#            session not flushing, FK constraints preventing deletion) before the caller
#            reports success to the user.

_LOG = logging.getLogger(__name__)

# Default workspace directory
_DEFAULT_WORKSPACE_DIR = Path.home() / ".pivotglass" / "workspaces"

# ---------------------------------------------------------------------------
# TUI TargetChanged notification helper (Slice 6, Concern 2 Option B)
# ---------------------------------------------------------------------------

# @decision DEC-WORKSPACE-TUI-NOTIFY-001
# @title notify_target_changed takes bus explicitly — no module-level singleton
# @status accepted
# @rationale Concern 2 (reviewer round 2): the previous _EVENT_BUS module-level
#   global created hidden state that persisted across tests and required an
#   explicit wire_event_bus(None) teardown call in every test that touched it.
#   Option B (reviewer recommendation): pass the bus explicitly as the first
#   parameter of notify_target_changed(). Callers that hold no bus reference
#   (e.g. PivotglassConsole._tui_bus = None before TUI activation) pass None and the
#   call is a no-op. This eliminates hidden state, makes test isolation automatic
#   (no module-level teardown required), and is self-documenting at the callsite.
#   Sacred Practice 12 (single authority per state domain): the bus reference is
#   owned by the TUI session (TuiApplication / _run_tui_chat), not by this module.


def notify_target_changed(bus: object, target: str, target_type: str) -> None:
    """Publish a TargetChanged event to *bus*, if any.

    No-op when *bus* is None (Slice 5 / non-TUI behavior). Swallows all
    exceptions so TUI notification never crashes the console or chat path
    (Sacred Practice 5 applies to the data layer, not the UI notification layer).

    Parameters
    ----------
    bus:
        An EventBus instance (from pivotglass.agent.tui.events), or
        None to disable notification (no-op). Callers that have no active
        TUI session must pass None explicitly.
    target:
        The raw target string (e.g. "evil.example.com").
    target_type:
        STIX SCO type string or "unrecognized-type" when detection fails.
    """
    if bus is None:
        return
    try:
        from pivotglass.agent.tui.events import TargetChanged

        bus.publish(TargetChanged(target=target, target_type=target_type))  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        _LOG.debug("notify_target_changed: failed to publish TargetChanged (suppressed)")


class WorkspaceManager:
    """Manages investigation workspaces.

    Each workspace is a SQLite file at <workspace_dir>/<name>.db.
    The default workspace directory is ~/.pivotglass/workspaces/.

    Usage
    -----
    wm = WorkspaceManager()           # uses ~/.pivotglass/workspaces/
    wm.create("apt41")                # creates apt41.db with full schema
    wm.switch("apt41")                # point active session at apt41
    wm.store_stix_objects(            # store module output
        module_output,
        module_name="osint/whois_lookup",
        target="198.51.100.1",
    )
    objects = wm.get_stix_objects(type_filter="ipv4-addr")
    """

    def __init__(self, workspace_dir: Path | None = None) -> None:
        """Initialise with optional workspace directory override.

        Parameters
        ----------
        workspace_dir:
            Directory where .db files are stored. Defaults to ~/.pivotglass/workspaces/.
            Pass ``tmp_path`` in tests to avoid touching the real user directory.
        """
        self._workspace_dir = (
            Path(workspace_dir) if workspace_dir is not None else _DEFAULT_WORKSPACE_DIR
        )
        self._active: str | None = None
        self._engine = None
        # @decision DEC-WORKSPACE-PIVOTS-001
        # @title Session timing and pivot count are in-memory session metrics
        # @status accepted
        # @rationale elapsed_seconds and pivot_count are session-level metrics —
        #            they reset on each WorkspaceManager instantiation (i.e., each
        #            pivotglass-chat session). Persisting them to SQLite would require a
        #            new table or sentinel row, adding schema complexity with minimal
        #            user value. In-memory tracking is sufficient for the StatusBar
        #            display use case. _session_started_at is set on first switch()
        #            call (not at __init__) so elapsed reflects active investigation
        #            time, not process startup time. record_pivot() must be called
        #            BEFORE switch() so it can compare new_target against the current
        #            _active value.
        self._session_started_at: float = 0.0
        self._pivot_count: int = 0

    # ------------------------------------------------------------------
    # Workspace lifecycle
    # ------------------------------------------------------------------

    def create(self, name: str) -> None:
        """Create a new workspace (creates SQLite DB with full schema).

        Parameters
        ----------
        name:
            Workspace name. Must be unique within this workspace directory.

        Raises
        ------
        ValueError
            If a workspace with this name already exists.
        """
        db_path = self._db_path(name)
        if db_path.exists():
            raise ValueError(f"Workspace '{name}' already exists at {db_path}")
        self._workspace_dir.mkdir(parents=True, exist_ok=True)
        engine = create_engine(f"sqlite:///{db_path}")
        initialize_workspace_schema(engine)
        engine.dispose()

    def delete(self, name: str) -> dict[str, int]:
        """Delete a workspace database and its raw-document content store.

        Parameters
        ----------
        name:
            Workspace name to delete.

        Raises
        ------
        ValueError
            If the workspace does not exist.
        """
        db_path = self._db_path(name)
        if not db_path.exists():
            raise ValueError(f"Workspace '{name}' does not exist")
        # Dispose engine if we're deleting the active workspace
        if self._active == name and self._engine is not None:
            self._engine.dispose()
            self._engine = None
            self._active = None
        raw_document_files = self._remove_content_store(name)
        sqlite_files = 0
        try:
            for path in (db_path, Path(f"{db_path}-wal"), Path(f"{db_path}-shm")):
                if path.exists() or path.is_symlink():
                    path.unlink()
                    sqlite_files += 1
        except OSError as exc:
            raise RuntimeError(
                f"Workspace deletion is incomplete: failed to remove '{path}'. "
                "No success receipt was issued."
            ) from exc

        remaining = [
            str(path)
            for path in (
                db_path,
                Path(f"{db_path}-wal"),
                Path(f"{db_path}-shm"),
                self._content_store_path(name),
            )
            if path.exists() or path.is_symlink()
        ]
        if remaining:
            raise RuntimeError(
                "Workspace deletion verification failed; paths remain: "
                f"{remaining}. No success receipt was issued."
            )
        return {
            "sqlite_files": sqlite_files,
            "raw_document_files": raw_document_files,
        }

    def list_workspaces(self) -> list[str]:
        """List all workspace names in the workspace directory.

        Returns
        -------
        list[str]
            Sorted list of workspace names (without the .db extension).
        """
        if not self._workspace_dir.exists():
            return []
        return sorted(p.stem for p in self._workspace_dir.glob("*.db"))

    def switch(self, name: str) -> None:
        """Switch the active workspace.

        Parameters
        ----------
        name:
            Workspace name to switch to.

        Raises
        ------
        ValueError
            If the workspace does not exist.
        """
        import time

        db_path = self._db_path(name)
        if not db_path.exists():
            raise ValueError(f"Workspace '{name}' does not exist")
        # Validate and migrate a candidate engine before replacing the active
        # connection. A failed migration must not strand the session with a
        # half-selected workspace or discard access to the previous case.
        candidate_engine = create_engine(f"sqlite:///{db_path}")
        try:
            ensure_workspace_schema(candidate_engine, db_path)
        except Exception:
            candidate_engine.dispose()
            raise
        if self._engine is not None:
            self._engine.dispose()
        self._engine = candidate_engine
        self._active = name
        self._remember_last_used(name)
        # Start session timer on first switch (DEC-WORKSPACE-PIVOTS-001)
        if self._session_started_at == 0.0:
            self._session_started_at = time.time()

    def record_pivot(self, new_target: str) -> None:
        """Record a workspace pivot when the active target changes.

        Must be called BEFORE switch() so the comparison is made against the
        current _active value (DEC-WORKSPACE-PIVOTS-001).

        A pivot is counted only when there is already an active workspace AND
        new_target differs from the current active workspace name. The first
        target selection (when _active is None) is not counted as a pivot.

        Parameters
        ----------
        new_target:
            The workspace name being switched to.
        """
        if self._active is not None and new_target != self._active:
            self._pivot_count += 1

    @property
    def active(self) -> str:
        """Current active workspace name.

        Raises
        ------
        RuntimeError
            If no workspace is active and no default exists.
        """
        if self._active is None:
            raise RuntimeError("No active workspace. Call switch() or get_session() first.")
        return self._active

    # ------------------------------------------------------------------
    # Session management
    # ------------------------------------------------------------------

    @contextmanager
    def get_session(self) -> Generator[Session, None, None]:
        """Context manager yielding a SQLAlchemy Session for the active workspace.

        If no workspace is active, auto-creates and switches to "default".
        Callers commit mutations explicitly. Uncommitted work is rolled back when
        the session closes.

        Yields
        ------
        Session
            A SQLAlchemy 2.0 Session bound to the active workspace database.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            yield session

    # ------------------------------------------------------------------
    # Data operations
    # ------------------------------------------------------------------

    def store_stix_objects(
        self,
        objects: list,
        module_name: str,
        target: str,
        *,
        source_url: str | None = None,
        api_version: str | None = None,
        response_sha256: str | None = None,
        fetched_at: str | None = None,
        collector_version: str | None = None,
        response_media_type: str | None = None,
        handling_marking: str | None = None,
        transformation_id: str | None = None,
        raw_artifact_ref: str | None = None,
        retained_until: datetime | None = None,
        source_dependence_group: str | None = None,
    ) -> int:
        """Store STIX objects from a module run.

        Accepts both plain dicts (from module.hunt()) and python-stix2 objects.
        Plain dicts are converted via dict_to_stix(). Unrecognized types are
        skipped. Relationships are stored in the relationships table; SCOs go
        to stix_objects. Deduplication is by STIX ID (INSERT OR IGNORE).

        Provenance fields (x_pivotglass_*) are written exclusively by this method —
        callers MUST NOT pre-set x_pivotglass_* keys on their SCO dicts. Any x_pivotglass_*
        key found on an incoming dict is stripped and a warning is emitted.
        See DEC-59-STIX-PROVENANCE-001.

        Parameters
        ----------
        objects:
            List of plain dicts or python-stix2 objects to persist.
        module_name:
            Canonical module name for the audit log (e.g. "osint/whois_lookup").
        target:
            The hunt() target string for the audit log.
        source_url:
            URL of the vendor API endpoint that produced these objects. User
            information, query parameters, and fragments are removed before
            persistence. Pass None for legacy call sites.
        api_version:
            Vendor API version string (e.g. "v2"). Stored verbatim as
            x_pivotglass_api_version. Pass None for legacy call sites.
        response_sha256:
            SHA-256 hex digest of the raw vendor response bytes, computed by the
            caller. Stored verbatim as x_pivotglass_response_sha256.
            See DEC-59-STIX-PROVENANCE-003.
        fetched_at:
            RFC 3339 / ISO 8601 timestamp string (Z-suffixed) indicating when
            the data was fetched. Defaults to the current UTC wall-clock time
            when not supplied. See DEC-59-STIX-PROVENANCE-004.

        Returns
        -------
        int
            Count of objects stored (after conversion; excludes skipped dicts).

        @decision DEC-59-STIX-PROVENANCE-001
        @title workspace.store_stix_objects() is the sole authority for the x_pivotglass_* namespace
        @status accepted
        @rationale Single-source-of-truth (CLAUDE.md §12). If modules could also emit
                   x_pivotglass_*, two authorities would silently diverge. Caller-supplied dicts
                   that already contain x_pivotglass_* keys are stripped with a warning so the
                   invariant is enforced at the storage boundary, not by convention.

        @decision DEC-59-STIX-PROVENANCE-002
        @title Provenance fields added to json_blob AFTER obj.serialize()
        @status accepted
        @rationale obj.serialize() feeds the python-stix2 deterministic-id derivation.
                   Adding provenance before serialization would make the same observable
                   fetched at two different times produce two different STIX IDs, breaking
                   deduplication (DEC-WS-004). Post-serialization augmentation keeps the
                   ID stable: same SCO content → same ID, regardless of provenance.

        @decision DEC-59-STIX-PROVENANCE-004
        @title Legacy SCOs (no provenance kwargs) get x_pivotglass_fetched_at defaulted to storage-time UTC
        @status accepted
        @rationale x_pivotglass_fetched_at is the only provenance field that the workspace can
                   populate without module cooperation. The other three require the caller
                   to supply them. Defaulting fetched_at here ensures every SCO has at
                   least a storage timestamp, making the minimum provenance record non-null.
        """
        # @decision DEC-WS-006
        # @title _ensure_active() called at top of every public data method
        # @status accepted
        # @rationale Without this call, any public data method opens Session(self._engine)
        #            when self._engine is None (no workspace switched yet), causing
        #            SQLAlchemy UnboundExecutionError on session.get() / session.add().
        #            _ensure_active() auto-creates and switches to the 'default' workspace,
        #            guaranteeing self._engine is bound before the Session is opened.
        #            store_stix_objects, get_stix_objects, and get_module_runs all carry
        #            this call. Previously get_stix_objects and get_module_runs were missing
        #            it — latent because nothing called them before store_stix_objects
        #            (which auto-creates the workspace). M-3's pre-hunt SCO id capture
        #            (tools.py:443-445) and M-2's Timing extractor (get_module_runs) both
        #            run BEFORE store_stix_objects on fresh sessions, triggering the crash.
        self._ensure_active()
        stored_count = 0
        if raw_artifact_ref is not None and not raw_artifact_ref.startswith(
            ("artifact://", "sha256:")
        ):
            raise ValueError(
                "raw_artifact_ref must be an opaque artifact:// or sha256: identifier, not a path."
            )

        # Resolve fetched_at default once for the entire batch (DEC-59-STIX-PROVENANCE-004)
        effective_fetched_at = fetched_at or datetime.now(timezone.utc).isoformat().replace(
            "+00:00", "Z"
        )

        # Build provenance overlay — only x_pivotglass_fetched_at is always non-null;
        # the other three are omitted from the overlay when None so that the
        # json_blob contains null (absent) rather than the key with a null value.
        # DEC-WORKSPACE-SOURCE-PROVENANCE-001: persist the collecting module
        # at the evidence boundary. ModuleRun
        # records have no object-level foreign key, so reconstructing this
        # association later would be inference rather than provenance.
        provenance: dict = {
            "x_pivotglass_fetched_at": effective_fetched_at,
            "x_pivotglass_source_module": module_name,
        }
        sanitized_source_url = sanitize_endpoint(source_url)
        if sanitized_source_url is not None:
            provenance["x_pivotglass_source_url"] = sanitized_source_url
        if api_version is not None:
            provenance["x_pivotglass_api_version"] = api_version
        if response_sha256 is not None:
            provenance["x_pivotglass_response_sha256"] = response_sha256

        with Session(self._engine) as session:
            # Create the authoritative execution record first so each immutable
            # observation can point to the run that collected it.
            run = ModuleRun(
                module_name=module_name,
                target=target,
                result_count=0,
            )
            session.add(run)
            session.flush()

            endpoint = sanitized_source_url
            source_id = source_identity(
                module_name,
                endpoint,
                api_version,
                collector_version,
                source_dependence_group,
            )
            source = session.get(EvidenceSource, source_id)
            if source is None:
                session.add(
                    EvidenceSource(
                        id=source_id,
                        name=module_name,
                        source_type="provider",
                        endpoint=endpoint,
                        api_version=api_version,
                        collector_version=collector_version,
                        dependence_group=source_dependence_group,
                    )
                )

            neighbour_links: list[tuple[str, str, str]] = []
            for obj in objects:
                # Strip caller-supplied x_pivotglass_* fields from dicts before conversion
                # (DEC-59-STIX-PROVENANCE-001: workspace is the sole x_pivotglass_* authority)
                if isinstance(obj, dict):
                    from pivotglass.core.legacy_migration import normalize_extensions

                    obj = normalize_extensions(obj)
                    x_pivotglass_keys = [k for k in obj if k.startswith("x_pivotglass_")]
                    if x_pivotglass_keys:
                        warnings.warn(
                            f"store_stix_objects: caller-supplied x_pivotglass_* keys stripped "
                            f"({', '.join(sorted(x_pivotglass_keys))}); only the workspace layer "
                            "may set x_pivotglass_* provenance fields (DEC-59-STIX-PROVENANCE-001).",
                            stacklevel=2,
                        )
                        obj = {k: v for k, v in obj.items() if not k.startswith("x_pivotglass_")}

                # Convert plain dicts to stix2 objects
                if isinstance(obj, dict):
                    obj = dict_to_stix(obj)
                    if isinstance(obj, dict):
                        # dict_to_stix returned the original dict — unrecognized type
                        continue

                # Dispatch on STIX object type
                obj_type = getattr(obj, "type", None)
                serialized = json.loads(obj.serialize())
                if obj_type == "relationship":
                    self._store_relationship(session, obj)
                else:
                    self._store_sco(session, obj, provenance)
                session.add(
                    EvidenceObservation(
                        id=f"observation-{uuid.uuid4()}",
                        entity_ref=obj.id,
                        entity_type=obj_type or "unknown",
                        entity_value=(
                            # A vulnerability SDO is named by its CVE, not valued.
                            serialized.get("value")
                            or (serialized.get("name") if obj_type == "vulnerability" else None)
                            if obj_type != "relationship"
                            else serialized.get("relationship_type")
                        ),
                        source_id=source_id,
                        module_run_id=run.id,
                        fetched_at=effective_fetched_at,
                        response_sha256=response_sha256,
                        response_media_type=response_media_type,
                        handling_marking=handling_marking,
                        transformation_id=transformation_id,
                        raw_artifact_ref=raw_artifact_ref,
                        retained_until=retained_until,
                        observed_blob=serialized,
                    )
                )
                stored_count += 1
                if obj_type != "relationship":
                    neighbour_links.extend(
                        (obj.id, verb, str(serialized[field]))
                        for field, verb in NEIGHBOUR_FIELDS.items()
                        if isinstance(serialized.get(field), str) and serialized[field].strip()
                    )

            self._store_neighbour_relationships(session, neighbour_links)
            run.result_count = stored_count
            session.commit()

        return stored_count

    def get_stix_objects(self, type_filter: str | None = None) -> list[dict]:
        """Retrieve STIX objects from the active workspace.

        Parameters
        ----------
        type_filter:
            If provided, return only objects of this STIX type
            (e.g. "ipv4-addr", "domain-name"). Returns all objects if None.

        Returns
        -------
        list[dict]
            List of plain dicts (the json_blob column contents) for each object.
        """
        self._ensure_active()  # DEC-WS-006: must bind engine before opening Session
        with Session(self._engine) as session:
            stmt = select(StixObject)
            if type_filter is not None:
                stmt = stmt.where(StixObject.type == type_filter)
            rows = session.execute(stmt).scalars().all()
            from pivotglass.core.legacy_migration import normalize_extensions

            return [normalize_extensions(row.json_blob) for row in rows]

    def get_module_runs(self) -> list[dict]:
        """Get module execution history for the active workspace.

        Returns
        -------
        list[dict]
            List of dicts with keys: module_name, target, timestamp, result_count.
            Ordered by insertion order (id ascending).
        """
        self._ensure_active()  # DEC-WS-006: must bind engine before opening Session
        with Session(self._engine) as session:
            rows = session.execute(select(ModuleRun).order_by(ModuleRun.id)).scalars().all()
            return [
                {
                    "module_name": row.module_name,
                    "target": row.target,
                    "timestamp": row.timestamp,
                    "result_count": row.result_count,
                }
                for row in rows
            ]

    def get_observations(
        self,
        *,
        entity_ref: str | None = None,
        source_module: str | None = None,
    ) -> list[dict]:
        """Return immutable observation records in collection order."""

        self._ensure_active()
        with Session(self._engine) as session:
            stmt = select(EvidenceObservation, EvidenceSource).join(
                EvidenceSource,
                EvidenceObservation.source_id == EvidenceSource.id,
            )
            if entity_ref is not None:
                stmt = stmt.where(EvidenceObservation.entity_ref == entity_ref)
            if source_module is not None:
                stmt = stmt.where(EvidenceSource.name == source_module)
            rows = session.execute(stmt.order_by(EvidenceObservation.created_at)).all()
            return [
                {
                    "id": observation.id,
                    "entity_ref": observation.entity_ref,
                    "entity_type": observation.entity_type,
                    "entity_value": observation.entity_value,
                    "source_id": source.id,
                    "source_module": source.name,
                    "source_type": source.source_type,
                    "source_endpoint": source.endpoint,
                    "api_version": source.api_version,
                    "collector_version": source.collector_version,
                    "source_dependence_group": source.dependence_group,
                    "module_run_id": observation.module_run_id,
                    "fetched_at": observation.fetched_at,
                    "response_sha256": observation.response_sha256,
                    "response_media_type": observation.response_media_type,
                    "handling_marking": observation.handling_marking,
                    "transformation_id": observation.transformation_id,
                    "raw_artifact_ref": observation.raw_artifact_ref,
                    "retained_until": observation.retained_until,
                    "observed_blob": observation.observed_blob,
                    "created_at": observation.created_at,
                }
                for observation, source in rows
            ]

    def record_observation_disposition(
        self,
        observation_id: str,
        *,
        action: str,
        reason: str,
        replacement_observation_id: str | None = None,
        recorded_by: str = "human",
    ) -> str:
        """Append a correction, retraction, or supersession without editing evidence."""

        normalized_action = action.casefold()
        if normalized_action not in {"corrected", "retracted", "superseded"}:
            raise ValueError("Observation action must be corrected, retracted, or superseded.")
        if not reason.strip():
            raise ValueError("Observation disposition requires a reason.")
        if normalized_action in {"corrected", "superseded"} and not replacement_observation_id:
            raise ValueError(f"{normalized_action.title()} observations require a replacement.")
        self._ensure_active()
        disposition_id = f"observation-disposition-{uuid.uuid4()}"
        with Session(self._engine) as session:
            if session.get(EvidenceObservation, observation_id) is None:
                raise ValueError(f"Unknown observation: {observation_id}")
            if replacement_observation_id is not None:
                if replacement_observation_id == observation_id:
                    raise ValueError("An observation cannot replace itself.")
                if session.get(EvidenceObservation, replacement_observation_id) is None:
                    raise ValueError(
                        f"Unknown replacement observation: {replacement_observation_id}"
                    )
            session.add(
                EvidenceObservationDisposition(
                    id=disposition_id,
                    observation_id=observation_id,
                    action=normalized_action,
                    replacement_observation_id=replacement_observation_id,
                    reason=reason.strip(),
                    recorded_by=recorded_by,
                )
            )
            session.commit()
        return disposition_id

    def get_observation_dispositions(
        self,
        observation_id: str | None = None,
    ) -> list[dict]:
        """Return append-only observation correction and retraction events."""

        self._ensure_active()
        with Session(self._engine) as session:
            statement = select(EvidenceObservationDisposition)
            if observation_id is not None:
                statement = statement.where(
                    EvidenceObservationDisposition.observation_id == observation_id
                )
            rows = session.execute(
                statement.order_by(EvidenceObservationDisposition.created_at)
            ).scalars()
            return [
                {column.name: getattr(row, column.name) for column in row.__table__.columns}
                for row in rows
            ]

    def get_stix_type_counts(self) -> dict[str, int]:
        """Get count of STIX objects by type in the active workspace.

        Auto-creates the default workspace if none is active (same lazy-init
        semantics as get_session / store_stix_objects).

        Returns
        -------
        dict[str, int]
            Maps STIX type strings to their object count.
            e.g., {"ipv4-addr": 5, "domain-name": 3}. Only types with at
            least one object are included.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            rows = session.execute(
                select(StixObject.type, func.count(StixObject.id).label("cnt")).group_by(
                    StixObject.type
                )
            ).all()
            return {row.type: row.cnt for row in rows}

    def store_score_events(
        self,
        events: list[dict],
        module_run_id: int | None = None,
    ) -> int:
        """Persist scoring events and return total points awarded.

        Parameters
        ----------
        events:
            List of scoring event dicts as returned by ScoringEngine.score_results().
            Each dict must have "action" and "points" keys. "indicator" is optional.
        module_run_id:
            Optional ID of the ModuleRun that produced these events.
            Stored for attribution; no FK constraint is enforced (DEC-DB-002).

        Returns
        -------
        int
            Sum of all points in the provided events.
        """
        self._ensure_active()
        total = 0
        with Session(self._engine) as session:
            for event in events:
                row = ScoreEvent(
                    action=event.get("action", ""),
                    points=event.get("points", 0),
                    indicator=event.get("indicator"),
                    module_run_id=module_run_id,
                )
                session.add(row)
                total += event.get("points", 0)
            session.commit()
        return total

    def get_total_score(self) -> int:
        """Get the total accumulated score for the active workspace.

        Auto-creates the default workspace if none is active.

        Returns
        -------
        int
            Sum of points from all score events in this workspace, or 0 if none.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            result = session.execute(select(func.sum(ScoreEvent.points))).scalar()
            return result if result is not None else 0

    def get_recent_scores(self, limit: int = 10) -> list[dict]:
        """Get the most recent scoring events, newest first.

        Auto-creates the default workspace if none is active.

        Parameters
        ----------
        limit:
            Maximum number of events to return (default: 10).

        Returns
        -------
        list[dict]
            List of event dicts with keys: action, points, indicator, timestamp.
            Ordered by insertion order descending (most recent first).
        """
        self._ensure_active()
        with Session(self._engine) as session:
            rows = (
                session.execute(
                    select(ScoreEvent)
                    .where(ScoreEvent.action.notin_(self._RESERVED_ACTIONS))
                    .order_by(ScoreEvent.id.desc())
                    .limit(limit)
                )
                .scalars()
                .all()
            )
            return [
                {
                    "action": row.action,
                    "points": row.points,
                    "indicator": row.indicator,
                    "timestamp": row.timestamp,
                }
                for row in rows
            ]

    # ------------------------------------------------------------------
    # Reserved sentinel actions — DEC-63-MILESTONE-CATCHUP-001 + DEC-M4-PERSIST-002
    # ------------------------------------------------------------------

    # Sentinel action name used to persist the last announced milestone ID.
    # A single row with this action is maintained in score_events.
    # Using score_events avoids any schema change (DEC-63-MILESTONE-CATCHUP-001).
    _MILESTONE_SENTINEL_ACTION: str = "_milestone_sentinel"

    # @decision DEC-M4-PERSIST-002
    # @title _RESERVED_ACTIONS frozenset enumerates all sentinel actions; get_recent_scores widened
    # @status accepted
    # @rationale DEC-M4-PERSIST-001 picked the F63 sentinel-row pattern for DossierState and
    #     Predictions Log persistence. That mechanically requires hiding the two new sentinel rows
    #     from get_recent_scores() the same way F63 hides _milestone_sentinel. Widening the
    #     existing single-action filter to a frozenset is the smallest honest workspace.py change.
    #     This constant is the SINGLE authority for all reserved score_events actions.
    #     Future reserved actions MUST be added here and require a planner re-stage.
    _RESERVED_ACTIONS: frozenset[str] = frozenset(
        {
            "_milestone_sentinel",  # F63 — last_milestone_id
            "_dossier_state_snapshot",  # M-4 — persistent DossierState
            "_predictions_log",  # M-4 — Predictions Log entries
        }
    )

    def get_last_milestone_id(self) -> int | None:
        """Return the last announced milestone ID for the active workspace.

        Returns None when no milestone has been announced yet (fresh workspace
        or workspace that has never crossed a milestone threshold).

        Uses a sentinel row in score_events with action="_milestone_sentinel"
        to avoid a schema change (DEC-63-MILESTONE-CATCHUP-001).

        Returns
        -------
        int | None
            Last announced milestone ID, or None.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            row = session.execute(
                select(ScoreEvent)
                .where(ScoreEvent.action == self._MILESTONE_SENTINEL_ACTION)
                .order_by(ScoreEvent.id.desc())
                .limit(1)
            ).scalar_one_or_none()
            if row is None or row.indicator is None:
                return None
            try:
                return int(row.indicator)
            except (ValueError, TypeError):
                return None

    def set_last_milestone_id(self, milestone_id: int) -> None:
        """Persist the last announced milestone ID.

        Upserts a sentinel row in score_events: deletes any existing sentinel
        rows, then inserts a fresh one with the new milestone_id.
        This keeps exactly one sentinel row per workspace (idempotent).

        Parameters
        ----------
        milestone_id:
            The highest MilestoneSpec.id announced in this workspace.
            Callers must pass the highest ID when multiple milestones fired
            in a single run (catch-up scenario).

        @decision DEC-63-MILESTONE-CATCHUP-001 (persistence site)
        @title score_events sentinel row for last_announced milestone ID
        @status accepted
        @rationale Using score_events with a reserved action name avoids
                   any schema migration. The sentinel has points=0 so it
                   does not affect get_total_score(). get_recent_scores()
                   may include it but callers only display it as an audit
                   trail entry — the UI ignores unknown action names.
                   A separate workspace_metadata table would be cleaner but
                   requires a migration; the sentinel approach ships in one
                   PR with zero schema changes (F63 constraint).
        """
        self._ensure_active()
        with Session(self._engine) as session:
            # Delete existing sentinel rows (should be 0 or 1)
            existing = (
                session.execute(
                    select(ScoreEvent).where(ScoreEvent.action == self._MILESTONE_SENTINEL_ACTION)
                )
                .scalars()
                .all()
            )
            for row in existing:
                session.delete(row)
            # Insert the fresh sentinel
            sentinel = ScoreEvent(
                action=self._MILESTONE_SENTINEL_ACTION,
                points=0,
                indicator=str(milestone_id),
                module_run_id=None,
            )
            session.add(sentinel)
            session.commit()

    def add_note(self, content: str, stix_object_id: str | None = None) -> None:
        """Add an analyst note to the active workspace.

        Parameters
        ----------
        content:
            Free-text note content.
        stix_object_id:
            Optional STIX ID to link this note to a specific observable.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            note = AnalystNote(content=content, stix_object_id=stix_object_id)
            session.add(note)
            session.commit()

    def store_badge_event(
        self,
        badge_id: str,
        badge_name: str,
        *,
        badge_description: str | None = None,
        badge_rarity: str | None = None,
        badge_artwork: str | None = None,
        badge_glyph: str | None = None,
        challenge_id: str | None = None,
    ) -> bool:
        """Persist a badge award to the active workspace.

        The operation is idempotent by badge ID.  Dynamic hunt badges snapshot
        their visible metadata so a later catalog change cannot rewrite an
        analyst's earned history.

        Parameters
        ----------
        badge_id:
            Stable badge slug (e.g. "badge-first-blood").
        badge_name:
            Display name snapshot at award time (e.g. "First Blood").
        """
        self._ensure_active()
        with Session(self._engine) as session:
            existing = (
                session.execute(select(BadgeEvent).where(BadgeEvent.badge_id == badge_id))
                .scalars()
                .first()
            )
            if existing is not None:
                metadata = {
                    "badge_description": badge_description,
                    "badge_rarity": badge_rarity,
                    "badge_artwork": badge_artwork,
                    "badge_glyph": badge_glyph,
                    "challenge_id": challenge_id,
                }
                changed = False
                for key, value in metadata.items():
                    if getattr(existing, key) is None and value is not None:
                        setattr(existing, key, value)
                        changed = True
                if changed:
                    session.commit()
                return False
            event = BadgeEvent(
                badge_id=badge_id,
                badge_name=badge_name,
                badge_description=badge_description,
                badge_rarity=badge_rarity,
                badge_artwork=badge_artwork,
                badge_glyph=badge_glyph,
                challenge_id=challenge_id,
            )
            session.add(event)
            session.commit()
            return True

    def get_awarded_badges(self) -> list[dict]:
        """Return all badges earned in the active workspace.

        Returns
        -------
        list[dict]
            Each dict has: badge_id (str), badge_name (str), awarded_at (datetime).
            Ordered by awarded_at ascending (oldest first).
        """
        self._ensure_active()
        with Session(self._engine) as session:
            rows = (
                session.execute(select(BadgeEvent).order_by(BadgeEvent.awarded_at)).scalars().all()
            )
            # Legacy milestone rows predate presentation metadata. Hydrate only
            # missing display fields from the current deterministic catalog;
            # the persisted name, award time, and challenge provenance remain
            # authoritative and are never rewritten here.
            try:
                from pivotglass.gamification.badges import BadgeManager

                badge_catalog = BadgeManager()
            except Exception:  # pragma: no cover - display fallback only
                badge_catalog = None
            result = []
            seen: set[str] = set()
            for row in rows:
                if row.badge_id in seen:
                    continue
                seen.add(row.badge_id)
                definition = badge_catalog.get_badge(row.badge_id) if badge_catalog else None
                result.append(
                    {
                        "badge_id": row.badge_id,
                        "badge_name": row.badge_name,
                        "badge_description": row.badge_description
                        or (definition.description if definition else None),
                        "badge_rarity": row.badge_rarity
                        or (definition.rarity.value if definition else None),
                        "badge_artwork": row.badge_artwork
                        or (definition.artwork if definition else None),
                        "badge_glyph": row.badge_glyph
                        or (definition.glyph if definition else None),
                        "challenge_id": row.challenge_id,
                        "awarded_at": row.awarded_at,
                    }
                )
            return result

    def upsert_hunt_challenges(self, records: list[dict]) -> None:
        """Persist new deterministic hunt challenges without rewriting history."""
        self._ensure_active()
        with Session(self._engine) as session:
            now = datetime.now(timezone.utc)
            for record in records:
                row = session.get(HuntChallengeRecord, record["id"])
                if row is None:
                    session.add(HuntChallengeRecord(**record, updated_at=now))
                    continue
                if row.status == "active":
                    for key in (
                        "name",
                        "description",
                        "verification",
                        "hints",
                        "evidence_basis",
                        "progress_current",
                        "progress_target",
                        "progress_label",
                    ):
                        if key in record:
                            setattr(row, key, record[key])
                    row.updated_at = now
            session.commit()

    def list_hunt_challenges(self) -> list[dict]:
        """Return persisted challenges, newest first, with reward contracts."""
        self._ensure_active()
        with Session(self._engine) as session:
            rows = (
                session.execute(
                    select(HuntChallengeRecord).order_by(HuntChallengeRecord.created_at.desc())
                )
                .scalars()
                .all()
            )
            return [
                {
                    column.name: getattr(row, column.name)
                    for column in HuntChallengeRecord.__table__.columns
                }
                for row in rows
            ]

    def update_hunt_challenge_progress(
        self, challenge_id: str, current: int, target: int, label: str
    ) -> None:
        """Update a challenge's deterministic completion meter."""
        self._ensure_active()
        with Session(self._engine) as session:
            row = session.get(HuntChallengeRecord, challenge_id)
            if row is None or row.status != "active":
                return
            row.progress_current = max(0, current)
            row.progress_target = max(1, target)
            row.progress_label = label
            row.updated_at = datetime.now(timezone.utc)
            session.commit()

    def complete_hunt_challenge(self, challenge_id: str) -> bool:
        """Atomically complete one challenge and award its badge once."""
        self._ensure_active()
        with Session(self._engine) as session:
            row = session.get(HuntChallengeRecord, challenge_id)
            if row is None or row.status == "completed":
                return False
            now = datetime.now(timezone.utc)
            row.status = "completed"
            row.completed_at = now
            row.updated_at = now
            row.progress_current = max(row.progress_current, row.progress_target)
            awarded = (
                session.execute(select(BadgeEvent).where(BadgeEvent.badge_id == row.badge_id))
                .scalars()
                .first()
            )
            if awarded is None:
                session.add(
                    BadgeEvent(
                        badge_id=row.badge_id,
                        badge_name=row.badge_name,
                        badge_description=row.badge_description,
                        badge_rarity=row.badge_rarity,
                        badge_artwork=row.badge_artwork,
                        badge_glyph=row.badge_glyph,
                        challenge_id=row.id,
                        awarded_at=now,
                    )
                )
            session.commit()
            return True

    def get_workspace_stats(self) -> dict:
        """Return aggregated stats for badge/achievement evaluation.

        Collects all metrics needed by BadgeManager.check_all() in a single
        method to keep PivotglassConsole wiring simple. Stats are computed from live
        workspace data (not cached).

        Returns
        -------
        dict
            Keys and sources:
            - total_indicators (int): count of all stix_objects rows
            - domain_count (int): count of stix_objects where type = "domain-name"
            - ip_count (int): count of stix_objects where type IN ("ipv4-addr", "ipv6-addr")
            - module_run_count (int): count of module_runs rows
            - total_score (int): sum of score_events.points (0 if none)
            - note_count (int): count of notes rows
        """
        self._ensure_active()
        with Session(self._engine) as session:
            total_indicators = session.execute(select(func.count(StixObject.id))).scalar() or 0

            domain_count = (
                session.execute(
                    select(func.count(StixObject.id)).where(StixObject.type == "domain-name")
                ).scalar()
                or 0
            )

            ip_count = (
                session.execute(
                    select(func.count(StixObject.id)).where(
                        StixObject.type.in_(["ipv4-addr", "ipv6-addr"])
                    )
                ).scalar()
                or 0
            )

            module_run_count = session.execute(select(func.count(ModuleRun.id))).scalar() or 0

            total_score = session.execute(select(func.sum(ScoreEvent.points))).scalar() or 0

            note_count = session.execute(select(func.count(AnalystNote.id))).scalar() or 0

        import time

        return {
            "total_indicators": total_indicators,
            "domain_count": domain_count,
            "ip_count": ip_count,
            "module_run_count": module_run_count,
            "total_score": total_score,
            "note_count": note_count,
            "elapsed_seconds": int(time.time() - self._session_started_at)
            if self._session_started_at > 0.0
            else 0,
            "pivot_count": self._pivot_count,
        }

    # ------------------------------------------------------------------
    # Workspace clear (DEC-WORKSPACE-DB-001, DEC-WORKSPACE-DB-002, DEC-WORKSPACE-DB-007)
    # ------------------------------------------------------------------

    def clear(self, name: str | None = None) -> dict[str, int]:
        """Clear all data tables in the named workspace (or active if None).

        Deletes the clear-managed operational, epistemic, document, proposal,
        and snapshot records plus the workspace's raw-document content store.
        The SQLite file, schema, schema-version receipt, framework-mapping
        records, and external-integration execution receipts are preserved.

        Sentinel rows stored in ``score_events`` (``_milestone_sentinel``,
        ``_dossier_state_snapshot``, ``_predictions_log``) are cleared by
        intentional side effect — "clear workspace data" is a dossier-state
        clear (DEC-WORKSPACE-DB-002).

        The ``clear()`` method is unconditional — confirmation gates live at
        the UI surface only (cmd2 ``_workspace_clear`` / chat workspace handler).
        There is no ``confirm_token`` parameter (DEC-WORKSPACE-DB-001).

        After committing the bulk DELETEs, every clear-managed table and the
        raw-document content path are verified absent or empty. Any incomplete
        cleanup raises ``RuntimeError`` without issuing a success receipt
        (DEC-WORKSPACE-DB-007, Sacred Practice 5 — loud failure over silent
        fallback).

        Parameters
        ----------
        name:
            Workspace name to clear. If ``None``, the active workspace is used.

        Returns
        -------
        dict[str, int]
            Counts of rows deleted per clear-managed table plus the number of
            raw document files removed under ``raw_document_files``.

        Raises
        ------
        RuntimeError
            If ``name`` is ``None`` and no workspace is active.
        ValueError
            If ``name`` is given but does not exist.
        RuntimeError
            If post-clear verification finds any data table still non-empty.
        """
        owns_engine = name is not None
        if owns_engine:
            # Named workspace — validate existence without switching active session
            db_path = self._db_path(name)
            if not db_path.exists():
                raise ValueError(f"Workspace '{name}' does not exist")
            from sqlalchemy import create_engine as _ce

            target_engine = _ce(f"sqlite:///{db_path}")
            resolved_name = name
        else:
            # Active workspace — use the `active` property which raises RuntimeError
            # when no workspace has been switched to (DEC-WORKSPACE-DB-001: clear is an
            # intentional destructive operation; auto-creating 'default' and immediately
            # clearing it would silently wipe a workspace the user may not have intended
            # to target — different semantics from read methods that auto-init).
            resolved_name = self.active  # raises RuntimeError if no active workspace
            target_engine = self._engine

        try:
            with Session(target_engine) as session:
                deleted = {
                    table_name: session.query(model).delete()
                    for table_name, model in _WORKSPACE_DATA_MODELS
                }
                session.commit()

                remaining = self._table_counts(session)
                non_empty = {table: count for table, count in remaining.items() if count}
                if non_empty:
                    raise RuntimeError(
                        "Workspace clear verification failed — tables still non-empty: "
                        f"{non_empty}. No success receipt was issued."
                    )

            deleted["raw_document_files"] = self._remove_content_store(resolved_name)
            return deleted
        finally:
            if owns_engine:
                target_engine.dispose()

    # ------------------------------------------------------------------
    # Status helpers (DEC-WORKSPACE-DB-004, DEC-WORKSPACE-DB-005)
    # ------------------------------------------------------------------

    def get_workspace_db_size(self, name: str | None = None) -> int:
        """Return the SQLite file size in bytes for the named (or active) workspace.

        Uses ``pathlib.Path.stat().st_size`` — no SQLite connection needed.
        Returns 0 if the workspace file does not exist yet (e.g., the default
        workspace has not been created yet).

        Parameters
        ----------
        name:
            Workspace name. If ``None``, uses the active workspace name; raises
            ``RuntimeError`` if no workspace is active.

        Returns
        -------
        int
            File size in bytes, or 0 if the file does not exist.
        """
        if name is None:
            # Will raise RuntimeError when no active workspace (DEC-WS-006 semantics)
            resolved_name = self.active
        else:
            resolved_name = name
        db_path = self._db_path(resolved_name)
        if not db_path.exists():
            return 0
        return db_path.stat().st_size

    def get_workspace_schema_status(self, name: str | None = None) -> dict:
        """Return a read-only migration plan and integrity validation."""

        resolved_name = name or self.active
        db_path = self._db_path(resolved_name)
        if not db_path.exists():
            raise ValueError(f"Workspace '{resolved_name}' does not exist")
        owns_engine = name is not None and name != self._active
        engine = create_engine(f"sqlite:///{db_path}") if owns_engine else self._engine
        try:
            plan = plan_workspace_migration(engine, db_path)
            validation = validate_workspace_schema(engine)
            return {
                "workspace": resolved_name,
                "from_version": plan.from_version,
                "to_version": plan.to_version,
                "requires_migration": plan.requires_migration,
                "supported": plan.supported,
                "backup_path": str(plan.backup_path) if plan.backup_path else None,
                "steps": list(plan.steps),
                "valid": validation.valid,
                "sqlite_integrity": validation.sqlite_integrity,
                "missing_tables": list(validation.missing_tables),
            }
        finally:
            if owns_engine:
                engine.dispose()

    def get_workspace_table_counts(self) -> dict[str, int]:
        """Return row counts for every investigation-data table.

        Calls ``_ensure_active()`` so a default workspace is auto-created when
        none is active (same lazy-init semantics as all other data methods).

        Returns
        -------
        dict[str, int]
            One non-negative count for every model managed by workspace clear.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            return self._table_counts(session)

    def get_last_event_timestamps(self) -> dict:
        """Return the most recent event data for key activity categories.

        Calls ``_ensure_active()`` for auto-initialization (DEC-WS-006).

        Returns
        -------
        dict
            Keys and their sources:

            - ``last_run``: ``datetime | None`` — timestamp of the most recent
              ``ModuleRun`` row.
            - ``last_run_module``: ``str | None`` — module_name of the most recent run.
            - ``last_run_target``: ``str | None`` — target of the most recent run.
            - ``last_note``: ``datetime | None`` — ``created_at`` of the most recent
              ``AnalystNote`` row.
            - ``last_note_content``: ``str | None`` — content of the most recent note
              (first 60 chars).
            - ``last_badge``: ``datetime | None`` — ``awarded_at`` of the most recent
              ``BadgeEvent`` row.
            - ``last_badge_name``: ``str | None`` — badge_name of the most recent badge.
            - ``last_score``: ``datetime | None`` — ``timestamp`` of the most recent
              non-sentinel ``ScoreEvent`` row.

            All datetime values are ``None`` when no rows exist for that category.
        """
        self._ensure_active()
        with Session(self._engine) as session:
            # last_run: most recent ModuleRun by id descending
            last_run_row = session.execute(
                select(ModuleRun).order_by(ModuleRun.id.desc()).limit(1)
            ).scalar_one_or_none()
            last_run: datetime | None = last_run_row.timestamp if last_run_row is not None else None
            last_run_module: str | None = (
                last_run_row.module_name if last_run_row is not None else None
            )
            last_run_target: str | None = last_run_row.target if last_run_row is not None else None

            # last_note: most recent AnalystNote by id descending
            last_note_row = session.execute(
                select(AnalystNote).order_by(AnalystNote.id.desc()).limit(1)
            ).scalar_one_or_none()
            last_note: datetime | None = (
                last_note_row.created_at if last_note_row is not None else None
            )
            last_note_content: str | None = (
                last_note_row.content[:60] if last_note_row is not None else None
            )

            # last_badge: most recent BadgeEvent by id descending
            last_badge_row = session.execute(
                select(BadgeEvent).order_by(BadgeEvent.id.desc()).limit(1)
            ).scalar_one_or_none()
            last_badge: datetime | None = (
                last_badge_row.awarded_at if last_badge_row is not None else None
            )
            last_badge_name: str | None = (
                last_badge_row.badge_name if last_badge_row is not None else None
            )

            # last_score: most recent non-sentinel ScoreEvent by id descending
            last_score_row = session.execute(
                select(ScoreEvent)
                .where(ScoreEvent.action.notin_(self._RESERVED_ACTIONS))
                .order_by(ScoreEvent.id.desc())
                .limit(1)
            ).scalar_one_or_none()
            last_score: datetime | None = (
                last_score_row.timestamp if last_score_row is not None else None
            )

        return {
            "last_run": last_run,
            "last_run_module": last_run_module,
            "last_run_target": last_run_target,
            "last_note": last_note,
            "last_note_content": last_note_content,
            "last_badge": last_badge,
            "last_badge_name": last_badge_name,
            "last_score": last_score,
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _db_path(self, name: str) -> Path:
        """Return a contained database path for a validated workspace name."""
        if not isinstance(name, str) or not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}",
            name,
        ):
            raise ValueError(
                "Workspace names must be 1-128 letters, numbers, dots, dashes, or "
                "underscores and must start with a letter or number."
            )
        if name in {".", ".."}:
            raise ValueError("Workspace name must not be a path segment.")
        return self._workspace_dir / f"{name}.db"

    def _content_store_path(self, name: str) -> Path:
        """Return the exact sibling content-store path for a workspace."""

        return self._db_path(name).with_suffix(".content")

    def _remove_content_store(self, name: str) -> int:
        """Remove one workspace's raw-document store and verify its absence."""

        store_root = self._content_store_path(name)
        if not store_root.exists() and not store_root.is_symlink():
            return 0
        if store_root.is_symlink() or store_root.is_file():
            raw_document_files = 1
            try:
                store_root.unlink()
            except OSError as exc:
                raise RuntimeError(
                    f"Raw-document cleanup failed at '{store_root}'. "
                    "No success receipt was issued."
                ) from exc
        else:
            raw_document_files = sum(
                1 for path in store_root.rglob("*") if path.is_file() or path.is_symlink()
            )
            try:
                shutil.rmtree(store_root)
            except OSError as exc:
                raise RuntimeError(
                    f"Raw-document cleanup failed at '{store_root}'. "
                    "No success receipt was issued."
                ) from exc
        if store_root.exists() or store_root.is_symlink():
            raise RuntimeError(
                f"Raw-document cleanup verification failed at '{store_root}'. "
                "No success receipt was issued."
            )
        return raw_document_files

    @staticmethod
    def _table_counts(session: Session) -> dict[str, int]:
        """Count every table managed by the workspace-clear authority."""

        return {
            name: session.execute(select(func.count()).select_from(model)).scalar_one()
            for name, model in _WORKSPACE_DATA_MODELS
        }

    # @decision DEC-WORKSPACE-LAST-USED-001
    # @title The last switched-to workspace is reopened on the next start (#63)
    # @status accepted
    # @rationale Restarting Pivotglass silently dropped analysts back into
    #            'default'. switch() is the one place a workspace becomes active,
    #            so it records the name in <workspace_dir>/.last-workspace, and
    #            open_last_used() (cockpit start, and _ensure_active for every
    #            other front end) reopens it. A missing or unopenable workspace
    #            falls back to 'default' and returns a notice instead of failing.
    _LAST_USED_FILE = ".last-workspace"

    def _remember_last_used(self, name: str) -> None:
        marker = self._workspace_dir / self._LAST_USED_FILE
        try:
            self._workspace_dir.mkdir(parents=True, exist_ok=True)
            temporary = marker.with_suffix(".tmp")
            temporary.write_text(name + "\n", encoding="utf-8")
            temporary.replace(marker)  # atomic: a concurrent reader never sees a partial name
        except OSError:
            pass  # remembering is a convenience; never block the switch itself

    def open_last_used(self) -> str | None:
        """Switch to the workspace used last, or to 'default'.

        Returns a notice when the remembered workspace could not be reopened,
        otherwise None.
        """
        marker = self._workspace_dir / self._LAST_USED_FILE
        try:
            remembered = marker.read_text(encoding="utf-8").strip()
        except OSError:
            remembered = ""
        notice = None
        if remembered and remembered != "default":
            try:
                self.switch(remembered)
                return None
            except Exception as exc:  # noqa: BLE001 - any failure falls back to default
                reason = "it no longer exists" if str(exc).endswith("does not exist") else str(exc)
                notice = f"Last workspace '{remembered}' could not be reopened ({reason}); opened 'default'."
        self._workspace_dir.mkdir(parents=True, exist_ok=True)
        if not self._db_path("default").exists():
            self.create("default")
        self.switch("default")
        return notice

    def _ensure_active(self) -> None:
        """Reopen the last-used workspace (or 'default') if none is active."""
        if self._active is None:
            self.open_last_used()

    def _store_sco(self, session: Session, obj, provenance: dict | None = None) -> None:
        """Insert a STIX SCO into stix_objects, ignoring duplicate IDs.

        Uses ORM session.get() for deduplication: if a row with this STIX ID
        already exists, skip the insert. STIX SCO IDs are deterministic, so the
        same observable always has the same ID (DEC-WS-004). Using the ORM
        (not raw SQL) ensures the Python-side created_at default fires correctly.

        Provenance fields (x_pivotglass_*) are merged into json_blob AFTER obj.serialize()
        so they do not feed back into the deterministic-id derivation.
        See DEC-59-STIX-PROVENANCE-002.
        """
        existing = session.get(StixObject, obj.id)
        if existing is not None:
            if obj.type == "vulnerability":
                self._merge_vulnerability(existing, json.loads(obj.serialize()), provenance)
            return  # already stored — deduplicated
        # Serialize first so deterministic-id derivation is already complete,
        # then augment the dict with provenance fields (DEC-59-STIX-PROVENANCE-002).
        json_dict = json.loads(obj.serialize())
        if provenance:
            json_dict.update(provenance)
        if obj.type == "vulnerability" and provenance:
            json_dict["x_pivotglass_source_modules"] = [provenance["x_pivotglass_source_module"]]
        row = StixObject(
            id=obj.id,
            type=obj.type,
            value=(
                json_dict.get("value")
                or json_dict.get("x_indicator_value")
                or json_dict.get("name")
            ),
            json_blob=json_dict,
        )
        session.add(row)

    # @decision DEC-WORKSPACE-VULNERABILITY-001
    # @title One vulnerability object per CVE; each module's fields merge into it, observations keep the blobs
    # @status accepted
    # @rationale Three modules (cti/cisa_kev, cti/first_epss, cti/nvd_cve) and the host
    #            scanners' CVE stubs all report the same CVE, and create_vulnerability gives
    #            them one id. SCO dedup keeps the first writer and drops later fields, which
    #            would leave a CVE showing only whichever module ran first. For
    #            vulnerabilities only, a later report is merged into the stored object: keys
    #            the report states overwrite (a module owns its x_<prefix>_* fields and
    #            re-running it refreshes them), other keys stay, and
    #            x_pivotglass_source_modules lists every contributor. The authoritative
    #            per-module record is unchanged: every report still writes its own
    #            EvidenceObservation with the full observed_blob, filterable by source_module.
    @staticmethod
    def _merge_vulnerability(existing: StixObject, incoming: dict, provenance: dict | None) -> None:
        immutable = {"id", "type", "spec_version", "created"}
        blob = dict(existing.json_blob or {})
        for key, value in incoming.items():
            if key not in immutable and not key.startswith("x_pivotglass_"):
                blob[key] = value
        if provenance:
            module = provenance["x_pivotglass_source_module"]
            modules = list(blob.get("x_pivotglass_source_modules") or [blob.get("x_pivotglass_source_module")])
            if module not in modules:
                modules.append(module)
            blob["x_pivotglass_source_modules"] = [m for m in modules if m]
        existing.json_blob = blob

    def _store_neighbour_relationships(
        self, session: Session, links: list[tuple[str, str, str]]
    ) -> None:
        """Store each reported neighbour link as a relationship (DEC-NEIGHBOUR-RELATIONSHIP-001)."""

        if not links:
            return
        import stix2

        session.flush()
        for source_ref, verb, value in links:
            candidates = session.execute(
                select(StixObject).where(StixObject.value == value.strip().lower().rstrip("."))
            ).scalars().all() or session.execute(
                select(StixObject).where(StixObject.value == value.strip())
            ).scalars().all()
            target = next((row for row in candidates if row.id != source_ref), None)
            if target is None:
                continue
            relationship_id = neighbour_relationship_id(source_ref, verb, target.id)
            if session.get(RelationshipModel, relationship_id) is not None:
                continue
            self._store_relationship(
                session,
                stix2.Relationship(
                    id=relationship_id, source_ref=source_ref, target_ref=target.id,
                    relationship_type=verb, allow_custom=True,
                ),
            )

    def _store_relationship(self, session: Session, obj) -> None:
        """Insert a STIX Relationship SRO into relationships, ignoring duplicates."""
        existing = session.get(RelationshipModel, obj.id)
        if existing is not None:
            return  # already stored
        json_dict = json.loads(obj.serialize())
        row = RelationshipModel(
            id=obj.id,
            source_ref=obj.source_ref,
            target_ref=obj.target_ref,
            relationship_type=obj.relationship_type,
            json_blob=json_dict,
        )
        session.add(row)
