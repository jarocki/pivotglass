# Procedural music design note

The terminal soundtrack originally rendered every character from one shared
motif, form, rhythm, and sine-wave arrangement, changing mainly the frequency
palette. It was deterministic and operationally safe, but its characters could
not carry distinct musical points of view.

The revised engine treats musical identity as inspectable score data. Each
character now has its own motif, scale, rhythm, bass motion, meter, tempo,
articulation, counterpoint behavior, pulse, and instrumental roles. A score
planner turns that identity into a four-act form—establish, disturb, pursue,
return—using motif rotation, inversion, fragmentation, imitation, phrase
breaths, harmonic motion, and an intentional release. A separate renderer then
synthesizes those events with role-specific spectra and envelopes.

This boundary matters: future changes can test composition independently from
audio encoding and playback. Character differentiation must remain audible in
the event timeline, not depend on color-like timbre swaps or hidden randomness.
The same mode, duration, volume, cycle/seed, and engine version remain
byte-deterministic.

The music remains presentation, never evidence. It may observe a bounded,
persisted-state transition solely to time an optional acknowledgement; it does
not interpret investigation events or assign them musical meaning. It starts
muted, is generated locally, carries no operational meaning, and may fail
without affecting the terminal or analytical workflow. The score uses original
high-level craft—motivic development, counterpoint, lyrical pacing, layered
tension, and theatrical timbre—without copying identifiable music.

Validation covers file format, duration, determinism, distinct character event
plans, phrase transformation, dynamic headroom, non-silence, and fallback
behavior. Automated checks establish structure and safety; listening remains
necessary for aesthetic judgment.

## Cinematic and electronic rendering

Reference recordings may refine a character through transferable properties
such as pacing, density, dramatic arc, register, and orchestral weight. They
never become source audio, melody templates, sampled fragments, or close
arrangements. The current public scores combine acoustic, electronic, and
atmospheric ensembles:

- Default (Analyst): quiet ambient EDM, floating glass notes, warm pads,
  soft electronic kick, and a steady bass pulse;
- Ironclad: martial stop-time synth calls, electronic dance drums, bamboo-flute
  replies, and syncopated taiko impacts;
- Rascal: comic accordion reeds, jaunty pizzicato bass, bassoon punchlines,
  and exaggerated phrase-ending fills;
- Deep Orbit: sparse radar pings, quiet low drones, floating choir fields, and
  an occasional original expansive organ interlude;
- Sleuth: solo violin, bassoon, quiet organ foundation, deliberately uneven
  pub-piano tuning, and woodblock;
- Nightgrid: detuned 1980s new-wave synth stabs, octave replies, warm analog
  pads, gated snare, and a rave build with sixteenth-note hats; and
- Code Rain: fast violin figures and ringing glass-harp counterlines over synth
  bass and dry electronic drums, all on one sixteenth-note timing grid.

Each source is an original performance assembled from changing motifs,
counterlines, harmonic fields, bass motion, percussion, and atmospheric
layers. Electronic voices use saw/square oscillators, filter envelopes, and
pitched kick synthesis; Deep Orbit deliberately omits a regular drum pulse.
Additive harmonic profiles, expressive attacks and releases, gentle
vibrato, stereo placement, and an algorithmic room response make those roles
read as an ensemble rather than isolated beeps.

> Correction (2026-11-30): this note previously said that variation happened
> at the whole-form level so later movements developed the material. In the
> web engine that was not true: each theme replayed one 15–36 second cycle with
> the same progression and key, varied only by random neighbour tones. The
> long-form design that now provides that development is described in
> "Long-form arrangement in the web cockpit" below. The TUI renderer
> (`core/music.py`) is unchanged.

This is still a small, deterministic local synthesizer—not a recording of a
studio orchestra or a multi-gigabyte sampled instrument library. That
constraint keeps playback private, immediate, reproducible, and network-free.
It also means listening tests remain the authority for aesthetic quality, and
the timbre model should continue to evolve when it does not convincingly serve
the character.

## Operator continuity and gain

Theme changes preserve the operator's music choice. If music is enabled, the
controller safely stops the current player, renders the newly selected theme,
and resumes playback; if music is muted, the new theme remains muted. Ordinary
commands are no-ops because the controller ignores unchanged theme names.

Rendered tracks are peak-normalized before the operator volume is applied.
Volume 100 reaches approximately 30,000 on the signed 16-bit scale, leaving
headroom below clipping while making the maximum setting genuinely loud.
Lower settings remain linear, so volume 20 renders at one fifth of that peak.

## Adaptive acknowledgements

Pivotglass may add one small musical acknowledgement when authoritative state
shows that a new badge was awarded or a Dossier facet changed to filled. A
badge transforms the active character's motif into a quiet three-note arrival;
a completed facet receives a still quieter two-note harmonic resolution. The
gesture inherits the current ensemble, layers into the existing score, and
ends in about one second. It is not a generic success sound.

Initial state hydration and workspace changes reset the comparison baseline,
so pre-existing progress does not play a false celebration. If one update
contains both milestones, the badge gesture takes precedence, and a cooldown
prevents rapid updates from stacking cues. Muted music remains silent: an
acknowledgement never starts audio or changes the saved music preference.

These gestures react only to persisted counts and facet states. They do not
interpret evidence, imply confidence, announce a verdict, or modify the
investigation. The response is presentation layered after the authoritative
state transition.


## Rhythm and character refinements — 2026-09-27

Code Rain's melodic attacks use the same eighth/sixteenth subdivisions as its
percussion. All parts share the Web Audio clock and exact bar-length returns.
When the browser wakes late, missed rhythmic attacks are skipped instead of
being bunched together or shifted off the grid. Electronic drums bypass the
melodic reverb to keep the groove clear. Analyst's output gain and percussion
are deliberately lower at the same volume setting. Rascal uses original comic
folk/pop gestures and accordion colors, without quoting an artist or song.
Deep Orbit's approved sparse score is preserved.


### Original cinematic development — 2026-09-27

Code Rain pairs its fast synchronized motor figure with a reaching high violin
line: upward yearning, a suspended peak, and falling retreat. The build gains
sixteenth-note percussion while the ending leaves tension for the next return.
Deep Orbit keeps its sparse bed and radar pings; every third movement includes
one six-note organ interlude, then returns to silence between gestures. Sleuth
adds organ weight and a struck piano with uneven beating between its strings.
Ironclad combines stop-time calls, a 1990s electronic dance foundation, breathy
flute replies, and accented low drum strikes. The film references define broad
dramatic and timbral functions; no film melody or recognizable cue is used.
Analyst, Nightgrid, and Rascal retain their approved score and event plans.

## Long-form arrangement in the web cockpit — 2026-11-30

The web planner (`web/app/flow-music.ts`) is the authority for arrangement.
`planArrangement(character, seed, cycle, phase, ctx)` is a pure function that
returns the structural plan for one cycle; `planMusic` performs exactly that
plan, and the tests measure the same plan. Theme identity fields (root, tempo,
meter, phrase length, scale, motif) are unchanged and remain parity-tested
against `core/music.py`; the long-form material lives in a web-only
`arrangement` block per theme (Deep Orbit uses a separate drone table).

**Sections and arcs.** Each cycle is one section (Rascal: two cycles, about
30 seconds). A section has a kind with an energy level: rest 0, breakdown 1,
coda 1, statement 2, bridge 2, variation 2.5, build 3, arrival 3, peak 4. The
kind chooses which roles play in each phrase (thin → full → thin), the
development operator per phrase (statement, answer, sequence, inversion,
augmentation, fragmentation, a contrasting second motif, or rest with the
theme handed to the counter-line), and the harmony pool. Eight sections make
an arc of about four minutes. Arc templates rotate by seed and arc index, so
the same template never plays twice in a row; an arc has at most one peak,
peaks never follow each other, and no more than four consecutive sections run
at energy 3 or above. Sixteenth-note hats occur only at the end of a build and
in the last phrase of a peak.

**Harmony and melody.** Chords are pitch-class sets over an explicit bass
(inversions, pedal points, secondary dominants, borrowed chords, Sleuth's
dominant and Neapolitan, deceptive cadences). Pad voices move to the nearest
chord tone and tie across the bar line instead of re-attacking. Lead notes on
strong beats are snapped to chord tones; the cadence is placed once with a
held final note; each cycle's highest lead note falls in its third phrase. The
counter-line moves against the lead's direction on strong beats instead of
shadowing it in parallel thirds. Key areas change only at arc boundaries
(for example Analyst A → D → G), prepared by a pivot chord and the theme's
approach chord; Deep Orbit instead moves its drone between the two
whole-tone collections, with silence as the pivot.

**Phases.** The engine counts cycles since the last phase change and passes
that, the previous phase, and the current key area to the planner.

- *Idle*: energy at most 2, a rest or coda in every three sections, a
  half-time kick at most, no hats or snare.
- *Investigating*: forward drive through the arc templates; when arriving
  from idle the drums enter through a build.
- *Caution*: only breakdown, bridge, variation and rest sections; a tonic pedal
  under moving chords; the lead an octave lower; no hats or snare; the key
  holds.
- *Complete*: an arrival that resolves lead and bass to the tonic (Sleuth ends
  on a major tonic), then a coda, a rest, and idle arcs.

Badge and dossier acknowledgements are transposed into the key area that is
sounding.

**Rendering.** The melodic mix uses a gentle compressor (ratio 3) and drums
bypass it, so the kick no longer pumps the whole score. The reverb tail is
darkened as it decays and its level is set per theme. Vibrato is a real
~5 Hz modulation that fades in after 250 ms. Filter sweeps on synth stabs are
capped at 5 kHz. Note velocity follows metric position and also brightens the
filter. Small timing variations (±6 ms) apply only to pads, air, and Sleuth's
and Rascal's leads; grooves stay exactly on the sixteenth-note grid. Bass sits
at E1 (MIDI 28) or above, and pads at MIDI 48 or above.

**Budgets enforced by `web/scripts/test-flow-music.test.ts`** (ten-minute
simulations, three seeds): at most 80 hats per minute; at most 300 lead and
counter notes per minute; at most 10% of lead and counter notes at or above
E5 (Deep Orbit's pings: 25%); a drumless run of at least four bars in every
180 seconds while investigating and every 90 seconds while idle; every
pitched role resting for at least a phrase every 180 seconds; no pitched role
repeating one bar more than four times; the lead using at least eight
distinct onset patterns and never more than four identical bars in a row; at
least five section kinds, two tonal centres and twelve distinct four-bar
harmony windows per ten minutes (Deep Orbit: six); a density contour of at
least 1.8× within every complete arc; at least 85% of strong-beat lead notes
on chord tones; the climax in the third phrase in at least 80% of cycles;
peak concurrency of at most 32 sounding events; and no exact structural
repeat for at least twenty minutes.

These tests establish structure, pacing and safety. They do not establish
that the music is pleasant; listening remains the authority for that.
`web/scripts/render_music_review.py` renders review WAVs through the real
engine via an `OfflineAudioContext`:
`uv run --with playwright python web/scripts/render_music_review.py`
writes to `tmp/music-review/`.
`web/scripts/render_soundtrack.py` uses the same harness to score a film: one
theme, a duration and a phase per chapter, with each phase change placed on
the nearest cycle boundary as it would land live. The v1.5.0 video series
(`docs/media/series-v1.5.0/`) is scored this way.
