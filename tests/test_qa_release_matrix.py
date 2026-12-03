"""Cross-interface gates for the v0.4.9 quality-assurance release."""

import re
from pathlib import Path

from pivotglass.agent.tui.themes import (
    COCKPIT_PROFILES,
    DEFAULT_THEMES,
    PRESENTATION_CONTRACTS,
)
from pivotglass.gamification.modes import DEFAULT_MODES


def test_every_selectable_mode_has_one_complete_presentation_contract():
    names = set(DEFAULT_MODES)
    assert set(DEFAULT_THEMES) == names
    assert set(COCKPIT_PROFILES) == names
    assert set(PRESENTATION_CONTRACTS) == names
    for contract in PRESENTATION_CONTRACTS.values():
        assert contract.geometry_family
        assert contract.motion_language
        assert len(contract.instrument_vocabulary) >= 3
        assert contract.event_flourish
        assert contract.voice_policy
        assert contract.repetition_budget > 0
        assert contract.music_palette


def test_first_wave_signature_worlds_are_structurally_distinct():
    first_wave = {"m4tr1x", "the_sprawl", "sensei", "detective", "the_computer"}
    contracts = [PRESENTATION_CONTRACTS[name] for name in first_wave]
    assert len({item.geometry_family for item in contracts}) == len(first_wave)
    assert len({item.ambient_layer for item in contracts}) == len(first_wave)
    assert len({item.event_flourish for item in contracts}) == len(first_wave)
    assert len({item.music_palette for item in contracts}) == len(first_wave)


def test_web_music_is_local_opt_in_and_effects_have_off_path():
    page = Path("web/app/page.tsx").read_text()
    engine = Path("web/app/flow-music.ts").read_text()
    css = Path("web/app/pivotglass.css").read_text()
    assert "new AudioContext()" in engine
    assert "schedule()" in engine
    assert 'MusicPhase = "idle" | "investigating" | "caution" | "complete"' in engine
    # Music and voice start off; motion starts reduced (#27).
    assert "const [music, setMusic] = useState(false);" in page
    assert "const [voiceAudio, setVoiceAudio] = useState(false);" in page
    assert 'else setEffects("reduced");' in page
    assert "fetch(" not in engine
    assert ".effects-off .ambient-environment{display:none}" in css


def test_web_music_schedules_ahead_and_reuses_expensive_audio_material():
    engine = Path("web/app/flow-music.ts").read_text()

    assert "horizon=now+1.4" in engine
    assert "setInterval(()=>this.schedule(),100)" in engine
    assert "private waves=new Map<Instrument,PeriodicWave>()" in engine
    assert "private noiseBuffers=new Map<Instrument,AudioBuffer>()" in engine
    assert "this.periodicWave(spec.instrument)" in engine
    assert "this.noiseBuffer(spec.instrument)" in engine
    assert "exponentialRampToValueAtTime(floor" in engine
    assert "linearRampToValueAtTime(0,now+.5)" in engine


def test_web_music_acknowledges_only_new_authoritative_milestones():
    page = Path("web/app/page.tsx").read_text()
    engine = Path("web/app/flow-music.ts").read_text()

    assert "scoreMilestones.current = current" in page
    assert "previous.workspace !== current.workspace" in page
    assert "current.badges > previous.badges" in page
    assert 'audioRef.current?.accent("badge")' in page
    assert "current.dossierFilled > previous.dossierFilled" in page
    assert 'audioRef.current?.accent("dossier")' in page
    assert 'if(this.stopped||!this.timer||this.context.state!=="running")return' in engine
    assert "now-this.lastAccentAt<1.4" in engine
    # Accents are transposed into the key area currently sounding.
    assert "planMusicalAccent(this.id,kind,this.plan?.accentShift??0)" in engine


def test_analyst_advisor_waits_for_extended_inactivity_and_resets_on_work():
    page = Path("web/app/page.tsx").read_text()
    idle = Path("web/app/advisor-idle.ts").read_text()

    assert "full: 5 * 60_000" in idle
    assert "brief: 8 * 60_000" in idle
    assert "ADVISOR_COOLDOWN_MS = 15 * 60_000" in idle
    assert '"keydown", "pointerdown", "wheel", "touchstart"' in page
    assert "current.feed !== previous.feed" in page
    assert "current.objects !== previous.objects" in page
    assert "current.active !== previous.active" in page
    assert "setTimeout(present, 16_000)" not in page
    assert "setInterval(present, 120_000)" not in page


def test_web_overlay_focus_restoration_waits_for_modal_teardown():
    page = Path("web/app/page.tsx").read_text()

    assert "function restoreOverlayFocus()" in page
    assert "window.setTimeout(() => {" in page
    assert "origin.focus({ preventScroll: true })" in page
    assert "cockpitRef.current?.focus({ preventScroll: true })" in page


def test_scientific_workbench_exposes_conflicts_without_auto_promoting_them():
    workbench = Path("web/app/scientific-workbench.tsx").read_text()
    rigor = Path("src/pivotglass/core/analytic_rigor.py").read_text()

    assert "Confidence &amp; contradiction review" in workbench
    assert "Record contradiction" in workbench
    assert "METHOD-DERIVED · NOT YET RECORDED" in workbench
    assert "dependence_group_count" in workbench
    assert '"content_class": "method_derived_suggestion"' in rigor
    assert "duplicate reporting is not corroboration" in rigor


def test_public_characters_have_distinct_interactive_diversions():
    page = Path("web/app/page.tsx").read_text()
    arcade = Path("web/app/arcade-games.tsx").read_text()
    for component, title in {
        "SherlockChessGame": "CHESS · THE FORCED CONCLUSION",
        "HalShutdownGame": "DISABLE THE COMPUTER",
        "NeuromancerJackInGame": "JACK IN / AVOID ICE",
        "MatrixPowerGridGame": "HACK THE POWER GRID",
    }.items():
        assert f"function {component}" in arcade
        assert title in arcade
    assert "Diversion · no analytical meaning" in arcade
    assert "publicModeLabel={publicModeLabel}" in page


def test_web_arcade_replayability_is_seeded_and_presentation_only():
    arcade = Path("web/app/arcade-games.tsx").read_text()
    engine = Path("web/app/arcade-engine.ts").read_text()
    assert "buildJackInRun" in engine
    assert "seededShuffle" in engine
    assert len(engine.split("TRIAGE_CARDS", 1)[1].split("] as const", 1)[0].split("prompt:")) >= 11
    assert "NEXT LEVEL" in arcade
    assert "RETRY SAME MAP" in arcade
    assert "BURN ID / NEW RUN" in arcade
    assert "never affect evidence, confidence, dossier, command, or investigation state" in arcade
    assert "window.addEventListener" not in arcade


def test_character_palettes_encode_identity_without_old_chuck_pink():
    page = Path("web/app/page.tsx").read_text()
    night_chuck = page.split("chuck_norris:", 1)[1].splitlines()[0]
    assert "#c86b32" in night_chuck
    assert "#e7b54a" in night_chuck
    assert "#ff5fff" not in night_chuck
    assert 'neuromancer: { border_color: "#7a86a8"' in page


def test_retired_characters_never_reenter_selectable_catalogue():
    assert "drunken_master" not in DEFAULT_MODES
    assert "bobby_hill" not in DEFAULT_MODES


def test_command_completion_has_an_explicit_top_level_stacking_contract():
    css = Path("web/app/pivotglass.css").read_text()

    focused = css.split("main>.command-rail.has-focus{", 1)[1].split("}", 1)[0]
    completion = css.split(".command-completions{", 1)[1].split("}", 1)[0]

    assert "z-index:12000!important" in focused
    assert "overflow:visible!important" in focused
    assert "isolation:isolate" in focused
    assert "z-index:12001!important" in completion
    assert "background:var(--elevated)" in completion
    assert "z-index:20000!important" in css


def test_constellation_defaults_to_persistent_indicator_dimension_status():
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    authority = Path("src/pivotglass/core/visualization.py").read_text()

    assert 'intent.intent_id === "indicator-constellation"' in workspace
    assert 'useState("last_desc")' in workspace
    for label in (
        "IoC type",
        "Completeness",
        "Directly related to",
        "First seen on/after",
        "Last seen on/before",
    ):
        assert label in workspace
    assert "for dimension in DossierSlotName" in authority
    assert "infer_dossier_state(connected_evidence)" in authority
    assert "indicator_constellation_intent(workspace, objects, graph)" in authority


def test_enrichment_and_constellation_share_literal_rgb_led_status_blocks():
    page = Path("web/app/page.tsx").read_text()
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    led = Path("web/app/rgb-led.tsx").read_text()

    assert "<TaskMatrix intent={enrichmentActivity}" in page
    assert "liveRows={liveEnrichmentRows}" in page
    assert "newest first" in page
    assert "<RGBLed status={status}" in workspace
    assert "rgbLabelForStatus(status)" in workspace
    for mapping in ("empty: [0, 0, 0]", "succeeded: [0, 255, 0]", "partial: [128, 128, 128]"):
        assert mapping in led


def test_dense_visualization_hover_does_not_mutate_matrix_layout():
    page = Path("web/app/page.tsx").read_text()
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()

    assert "const activeCell = selected;" in workspace
    assert "setPreviewed" not in workspace
    assert "activeTooltipElement === element" in page
    assert "from.contains(to)" in page
    hover_rule = styles.split(
        ".constellation-matrix .lite-brite-cell:hover .lite-brite-peg{", 1
    )[1].split("}", 1)[0]
    assert "transform" not in hover_rule


def test_constellation_uses_compact_shape_redundant_lite_brite_pegs():
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    peg = Path("web/app/lite-brite-peg.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()

    assert 'className={`task-matrix ${isConstellation ? "constellation-matrix" : ""}`}' in workspace
    assert "<LiteBritePeg" in workspace
    assert "CONSTELLATION_COLUMN_LABELS" in workspace
    assert "CONSTELLATION_DIMENSION_HELP" in workspace
    assert "onPointerEnter={(event) => showHoverTip(event, cellHelp)}" in workspace
    assert 'className="matrix-hover-tooltip"' in workspace
    assert ".matrix-hover-tooltip{position:fixed" in styles
    assert "pointer-events:none" in styles
    assert "constellationStatusHelp(status)" in workspace
    assert "coverage is not confidence or truth" in workspace
    assert "<LiteBritePeg\n                                compact" in workspace
    assert 'className="constellation-dimension-help"' in workspace
    assert "? cellHelp" in workspace
    assert ".matrix-cell>span:last-child:not(.lite-brite-peg)" in styles
    assert "table-layout:fixed" in styles
    assert "hoverTip?.anchor.id ===" in workspace
    assert "onPointerLeave={scheduleHideHoverTip}" in workspace
    assert "grid-template-columns:1fr;gap:0;place-items:center" in styles
    assert "data-grid-row={rowIndex}" in workspace
    assert "data-grid-column={columnIndex}" in workspace
    assert 'event.key === "ArrowDown"' in workspace
    assert 'event.key === "Home"' in workspace
    assert "aria-pressed={isConstellation ? isSelected : undefined}" in workspace
    for motif in ('"filled"', '"partial"', '"deferred"', '"empty"'):
        assert motif in peg
    for selector in (
        ".lite-brite-peg.motif-filled",
        ".lite-brite-peg.motif-partial",
        ".lite-brite-peg.motif-deferred",
        ".lite-brite-peg.motif-empty",
    ):
        assert selector in styles
    assert ".constellation-matrix .lite-brite-cell" in styles
    assert ".constellation-matrix .lite-brite-cell.selected" in styles
    assert ".lite-brite-peg.compact" in styles
    assert ".constellation-matrix-wrap" in styles


def test_visualization_question_picker_keeps_the_analyst_question_primary():
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()

    # One header row: primary-view tabs plus a single select for every view. The analyst
    # question is the headline, and the duplicated "Question" eyebrows are gone.
    assert 'className="viz-bar"' in workspace
    assert '<select value={selected.intent_id}' in workspace
    assert workspace.count("<select value={selected.intent_id}") == 1
    assert "<h3>{selected.question_text}</h3>" in workspace
    assert "<span>Question</span>" not in workspace
    assert 'className="visualization-picker"' not in workspace
    assert ".viz-question h3" in styles


def test_visualization_fills_the_window_instead_of_a_fixed_box():
    workspace = Path("web/app/visualization-workspace.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()

    assert "function useFillHeight" in workspace
    assert "data-viz-fill" in workspace
    assert "const width = 760" not in workspace
    assert "max-height:430px" not in styles
    assert "max-height:min(54dvh,480px)" not in styles


def test_graph_inspector_shows_saved_node_notes():
    workspace = Path("web/app/visualization-workspace.tsx").read_text()

    assert "/api/graph-annotations?node_ref=" in workspace
    assert 'className="graph-node-notes"' in workspace
    assert "SAVE NODE NOTE" not in workspace
    # Presentation-only nodes (analyst groups) are not evidence: no Open evidence, no notes.
    assert "selectedNode.evidence !== false" in workspace
    assert "evidence?: boolean" in Path("web/app/visualization-intent.ts").read_text()


def test_every_selected_visualization_explains_choice_and_reading():
    authority = Path("src/pivotglass/core/visualization.py").read_text()
    intent = Path("web/app/visualization-intent.ts").read_text()
    workspace = Path("web/app/visualization-workspace.tsx").read_text()

    assert "reading_guide: str" in authority
    assert "reading_guide: string" in intent
    assert "Why this fits" in workspace
    assert "How to read it" in workspace
    assert "VISUALIZATION_VIEW_LABELS[selected.view]" in workspace


def test_visualize_route_wins_over_default_focus_view_hiding_rule():
    styles = Path("web/app/pivotglass.css").read_text()

    assert ".focus-view .right-stack.inspector-open.active-artifact-field>.instruments{display:none}" in styles
    assert ".focus-view .right-stack.inspector-open.active-artifact-field>.chart-panel{display:block}" in styles
    assert ".focus-view .cockpit-grid:has(.right-stack.inspector-open.active-artifact-field)>.feed-panel{display:none}" in styles
    assert ".focus-view .right-stack.inspector-open.active-artifact-field{width:100%;min-width:0}" in styles


def test_field_guidance_is_idle_gated_character_voiced_and_not_evidence():
    page = Path("web/app/page.tsx").read_text()
    guidance = Path("web/app/character-guidance.ts").read_text()

    assert "advisorCanInterrupt" in page
    assert "lastAnalystActivityAt" in page
    assert "lastAdvisorPresentedAt" in page
    assert "NARRATION, NOT EVIDENCE" in page
    assert 'contentClass: "narration"' in guidance
    assert "evidence: false" in guidance
    assert "ANALYST ADVISOR · NARRATION, NOT EVIDENCE" in page
    assert "CharacterAdvisorArtwork" in page
    assert "Read aloud" in page
    assert "pivotglass.narration.audio" in page
    for character in (
        "chuck_norris",
        "hal9000",
        "troll",
        "sherlock_holmes",
        "neuromancer",
        "the_matrix",
    ):
        assert f"{character}:" in guidance


def test_advisor_is_viewport_top_character_art_and_opt_in_device_speech():
    page = Path("web/app/page.tsx").read_text()
    artwork = Path("web/app/character-advisor.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()

    advisor = styles.split("\n.configuration-advisory{", 1)[1].split("}", 1)[0]
    assert "position:fixed" in advisor
    assert "top:max(" in advisor
    assert "left:50%" in advisor
    assert "bottom:" not in advisor
    assert "z-index:20001" in advisor
    assert "SpeechSynthesisUtterance" in artwork
    assert "localService !== false" in artwork
    assert "createPortal" in artwork
    assert "AdvisorPortal" in page
    assert "No actor or character voice is cloned." in page
    for identity in (
        "chuck_norris",
        "hal9000",
        "troll",
        "sherlock_holmes",
        "neuromancer",
        "the_matrix",
    ):
        assert f'identity === "{identity}"' in artwork


def test_product_uses_enrichment_and_reserves_connection_for_graph_relations():
    product_files = (
        Path("README.md"),
        Path("docs/USER_GUIDE.md"),
        Path("src/pivotglass/web/server.py"),
        Path("src/pivotglass/agent/tui/application.py"),
        Path("src/pivotglass/core/visualization.py"),
        Path("web/app/page.tsx"),
        Path("web/app/visualization-workspace.tsx"),
    )
    combined = "\n".join(path.read_text().lower() for path in product_files)
    retired_active_contact_term = "".join(("pro", "be"))

    assert retired_active_contact_term not in combined
    assert "enrichment" in combined
    assert "a connection is an evidence-backed relationship between graph nodes" in combined


def test_investigate_owns_source_intake_and_selected_entity_admission():
    page = Path("web/app/page.tsx").read_text()
    intake = Path("web/app/document-intake.tsx").read_text()
    focus = Path("web/app/indicator-focus.tsx").read_text()

    intake_position = page.index('id="sources"')
    activity_position = page.index('className="cockpit-grid"')
    visualize_position = page.index('id="artifact-field"')
    assert intake_position < activity_position < visualize_position
    # Sources belongs to Investigate; Evidence and Visualize own the body.
    assert '(activePane === "dossier" || activePane === "artifact-field") && maximized !== "sources"' in page
    assert 'key={state.workspace}' in page
    # Admission sends exactly the analyst's chosen keys, bound to the case and hash.
    assert "candidate_keys: keys" in intake
    assert "expected_workspace: workspace" in intake
    assert "expected_sha256: pending.preview.content_sha256" in intake
    assert ">Retry</button>" in intake
    assert 'data-action="use-admitted-indicator"' in intake
    # A failed admission after storage is retried against the stored occurrence.
    assert "candidate_admission_error" in intake
    assert "the source will not be stored twice" in intake
    # Intake never runs enrichment; investigation is only prepared.
    assert "/api/investigate" not in intake and "/api/investigate" not in focus
    # Rendered sources can never run script.
    sandboxes = re.findall(r'sandbox="([^"]*)"', focus)
    assert sandboxes == ["allow-same-origin"]


def test_guidance_is_persisted_graduated_and_presentation_only():
    page = Path("web/app/page.tsx").read_text()
    profile = Path("web/app/guidance-profile.ts").read_text()
    guidance = Path("web/app/graduated-help.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()

    assert 'pivotglass.guidance.v1' in page
    assert 'completedWorkflows >= 3' in profile
    assert 'completedWorkflows >= 12' in profile
    assert 'type GuidanceLevel = "novice" | "adept" | "expert"' in profile
    assert "Workflow guidance is presentation, not evidence." in guidance
    assert "Reset walkthrough" in page
    assert 'data-tutorial-focus' in page
    # Guidance never blurs or dims the analyst's work, and never opens unasked (#27).
    assert '.guided-focus-active [data-focus-context]' not in styles
    assert 'filter:blur(1.4px)' not in styles
    assert 'level: "expert"' in profile
    assert page.count("setWorkflowHelpVisible(true)") == 1
    assert 'placeGuidance(' in page
    # A tutorial reveals only the destination's ancestors, not every panel.
    assert 'intakeTargetFor(action)' in page
    assert 'querySelectorAll<HTMLDetailsElement>("details")' not in page
    navigation = Path("web/app/guidance-navigation.ts").read_text()
    assert "data-action='choose-source'" in navigation
    assert "data-action='reopen-focus'" in navigation
    assert 'data-action=\'use-admitted-indicator\'' in navigation
    assert 'aria-live="polite"' in guidance
    assert 'main>.guided-help-layer{position:fixed' in styles
    assert ':not(.guided-help-layer){position:relative' in styles
    assert 'max-height:calc(100vh - 24px)' in styles
    assert '.guided-help-layer{top:auto' not in styles
    assert 'border:3px solid var(--focus-ring)' in styles
    assert 'Guided next step' in guidance
    assert '.guide-kicker{' in styles
    assert '@media(prefers-reduced-motion:reduce)' in styles


def test_help_workflow_routes_do_not_schedule_competing_opener_restoration():
    page = Path("web/app/page.tsx").read_text()
    help_markup = page.split('{help && <div', 1)[1].split('{palette &&', 1)[0]
    assert 'setHelp(false); followGuidedAction("focus_command")' in help_markup
    assert 'setHelp(false); followGuidedAction("focus_intake")' in help_markup
    assert 'closeOverlays(); openOverlay("palette")' not in help_markup
    assert 'closeOverlays(); document.querySelector' not in help_markup


def test_viewport_dialogs_are_not_nested_under_a_filter_containing_block():
    styles = Path("web/app/pivotglass.css").read_text()
    assert "main.contrast-soft{filter:" not in styles
    assert ".modal-backdrop{position:fixed" in styles
    assert ".utility-backdrop{position:fixed" in styles
    assert ".detail-backdrop{position:fixed" in styles


def test_quiet_workspace_suppresses_nonessential_motion_without_hiding_status():
    page = Path("web/app/page.tsx").read_text()
    styles = Path("web/app/pivotglass.css").read_text()
    quiet = page.split('function quietWorkspace()', 1)[1].split('function stopMusic', 1)[0]
    for choice in ('spotlight: false', 'setEffectsPreference("off")',
                   'setNarrationPreference("off")', 'setVoiceAudioPreference(false)',
                   'stopMusic()'):
        assert choice in quiet
    override = '.effects-off :is(.system-state.pulse,.rgb-led,.graduated-help)'
    assert override in styles
    rule = styles.split(override, 1)[1].split('}', 1)[0]
    assert 'animation:none!important' in rule
    assert 'display:none' not in rule
