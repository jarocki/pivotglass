import assert from "node:assert/strict";
import test from "node:test";
import {
  planMusic, planArrangement, planMusicalAccent, SCORE_BIBLES, musicEventTiming, musicCycleDuration, musicVoiceRelease,
  type MusicEvent, type MusicPhase, type ArrangementPlan,
} from "../app/flow-music.ts";

const MODES = ["default", "chuck_norris", "full_troll", "hal9000", "sherlock_holmes", "neuromancer", "the_matrix"] as const;
const SEEDS = [1, 0x51c0ffee, 977];
const PHASES: MusicPhase[] = ["idle", "investigating", "caution", "complete"];
const PITCHED = ["pad", "bass", "lead", "counter"] as const;
const mod12 = (n: number) => ((n % 12) + 12) % 12;
const signature = (events: MusicEvent[]) => JSON.stringify(events.map(({ at, duration, midi, role, noise }) => [at, duration, midi, role, !!noise]));

type Cycle = { plan: ArrangementPlan; events: MusicEvent[]; start: number };
type Run = { cycles: Cycle[]; events: MusicEvent[]; bar: number; beat: number; bars: number; seconds: number };
const memo = new Map<string, Run>();
/** Simulate a continuous session in one phase: phase age advances with every cycle. */
function simulate(mode: string, seed: number, phase: MusicPhase, seconds = 600): Run {
  const key = `${mode}|${seed}|${phase}|${seconds}`;
  const hit = memo.get(key); if (hit) return hit;
  const s = SCORE_BIBLES[mode]!, beat = 60 / s.bpm, bar = beat * s.meter, length = musicCycleDuration(mode);
  const cycles: Cycle[] = [], events: MusicEvent[] = [];
  for (let c = 0; c * length < seconds; c++) {
    const plan = planArrangement(mode, seed, c, phase), timeline = planMusic(mode, seed, c, phase);
    cycles.push({ plan, events: timeline, start: c * length });
    for (const e of timeline) events.push({ ...e, at: e.at + c * length });
  }
  const run = { cycles, events, bar, beat, bars: Math.round(cycles.length * length / bar), seconds: cycles.length * length };
  memo.set(key, run); return run;
}
const barOf = (run: Run, e: MusicEvent) => Math.floor(e.at / run.bar + 1e-9);
/** Absolute chords per bar, from the shared plan. */
function plannedBars(run: Run, mode: string) {
  const s = SCORE_BIBLES[mode]!;
  return run.cycles.flatMap(({ plan }) => plan.phrases.flatMap((phrase, k) => phrase.bars.map((b) => ({
    plan, phrase: k, mask: phrase.mask,
    bass: mod12(b.chord[0]! + s.root + plan.keyShift), pcs: b.chord.slice(1).map((p) => mod12(p + s.root + plan.keyShift)),
  }))));
}
/** True when every `window`-second span contains `need` consecutive bars that satisfy `ok`. */
function everyWindowHas(flags: boolean[], bar: number, window: number, need: number) {
  const ends: number[] = []; let streak = 0;
  flags.forEach((f, i) => { streak = f ? streak + 1 : 0; if (streak >= need) ends.push(i + 1); });
  const span = Math.floor(window / bar);
  for (let start = 0; start + span <= flags.length; start++) if (!ends.some((end) => end - need >= start && end <= start + span)) return false;
  return true;
}

// ---------------------------------------------------------------------------
// Identity, determinism and compatibility (ported from the retired .mjs check)
// ---------------------------------------------------------------------------
test("every public theme is deterministic, distinct, and keeps its ensemble", () => {
  const timelines = MODES.map((mode) => planMusic(mode, 0x51c0ffee, 0));
  assert.equal(new Set(timelines.map(signature)).size, MODES.length, "all public modes need distinct timelines");
  assert.equal(new Set(MODES.map((mode) => SCORE_BIBLES[mode]!.strategy)).size, MODES.length, "orchestration strategies must be unique");
  assert.equal(new Set(MODES.map((mode) => JSON.stringify(SCORE_BIBLES[mode]!.voices))).size, MODES.length, "role articulation must be unique");
  const ensembles: Record<string, string[]> = {
    default: ["glass-harp", "synth-bass", "analog-strings", "electronic-kick"],
    chuck_norris: ["rave-stab", "synth-bass", "strings", "electronic-kick"],
    full_troll: ["accordion", "pizzicato-strings", "strings", "woodblock"],
    hal9000: ["radar-ping", "space-drone", "choir", "frame-drum"],
    sherlock_holmes: ["solo-violin", "bassoon", "organ", "woodblock"],
    neuromancer: ["rave-stab", "synth-bass", "analog-strings", "electronic-kick"],
    the_matrix: ["solo-violin", "synth-bass", "strings", "electronic-kick"],
  };
  MODES.forEach((mode, index) => {
    const v = SCORE_BIBLES[mode]!.voices;
    assert.deepEqual([v.lead.instrument, v.bass.instrument, v.pad.instrument, v.pulse.instrument], ensembles[mode], `${mode} ensemble drift`);
    assert.equal(signature(timelines[index]!), signature(planMusic(mode, 0x51c0ffee, 0)), `${mode} must reproduce`);
    assert.notEqual(signature(timelines[index]!), signature(planMusic(mode, 0x51c0ffee, 1)), `${mode} needs macro variation`);
    const leads = timelines[index]!.filter((e) => e.role === "lead");
    assert.ok(new Set(leads.slice(1).map((e, i) => Number((e.at - leads[i]!.at).toFixed(4)))).size > 2, `${mode} must perform a rhythm`);
    for (const phase of PHASES) {
      const events = planMusic(mode, 0x51c0ffee, 2, phase);
      const peak = events.reduce((max, e) => Math.max(max, events.filter((c) => c.at <= e.at && c.at + c.duration >= e.at)
        .reduce((sum, c) => sum + SCORE_BIBLES[mode]!.voices[c.role].gain * c.gain, 0)), 0);
      assert.ok(peak < 0.9, `${mode} ${phase} dry mix needs headroom (${peak})`);
    }
  });
  const aliases = { sensei: "chuck_norris", the_computer: "hal9000", detective: "sherlock_holmes", the_sprawl: "neuromancer", m4tr1x: "the_matrix" };
  for (const [alias, mode] of Object.entries(aliases)) {
    assert.equal(signature(planMusic(alias, 77, 0)), signature(planMusic(mode, 77, 0)), `${alias} compatibility drift`);
    for (const accent of ["badge", "dossier"] as const) assert.equal(signature(planMusicalAccent(alias, accent)), signature(planMusicalAccent(mode, accent)));
  }
});

test("accents stay compact, beneath the score, and in the sounding key", () => {
  for (const mode of MODES) {
    const badge = planMusicalAccent(mode, "badge"), dossier = planMusicalAccent(mode, "dossier");
    assert.equal(badge.length, 3); assert.equal(dossier.length, 2);
    for (const event of [...badge, ...dossier]) {
      assert.ok(["lead", "counter"].includes(event.role)); assert.equal(event.noise, undefined);
      assert.ok(event.gain <= 0.38); assert.ok(event.at + event.duration <= 1.3);
    }
    assert.deepEqual(planMusicalAccent(mode, "badge", 5).map((e) => e.midi), badge.map((e) => e.midi + 5), `${mode} accent follows key area`);
  }
  for (let cycle = 0; cycle < 18; cycle++) {
    assert.ok([0, 1].includes(planArrangement("hal9000", 1, cycle, "investigating").accentShift), "Orbit accents stay in a whole-tone collection");
    const plan = planArrangement("default", 1, cycle * 8, "investigating");
    assert.equal(plan.accentShift, plan.keyShift);
  }
  assert.equal(new Set(MODES.map((mode) => signature(planMusicalAccent(mode, "badge")))).size, MODES.length);
  assert.equal(new Set(MODES.map((mode) => signature(planMusicalAccent(mode, "dossier")))).size, MODES.length);
});

// ---------------------------------------------------------------------------
// Grooves and grids (updated deliberately for phase-aware density; see notes)
// ---------------------------------------------------------------------------
test("Code Rain's investigating statement keeps its dance kit; idle drops to a half-time kick", () => {
  const beat = 60 / SCORE_BIBLES.the_matrix!.bpm;
  const firstBar = planMusic("m4tr1x", 1, 0, "investigating").filter((e) => e.at < beat * 4);
  assert.deepEqual(firstBar.filter((e) => e.role === "pulse" && !e.drum).map((e) => Math.round(e.at / beat)), [0, 1, 2, 3]);
  assert.deepEqual(firstBar.filter((e) => e.drum === "snare").map((e) => e.at / beat), [1, 3]);
  // Hats are rationed to <=80/min; the opening phrase keeps a single lift into each bar.
  assert.deepEqual(firstBar.filter((e) => e.drum === "hat").map((e) => e.at / beat), [3.5]);
  const idleBar = planMusic("m4tr1x", 1, 0, "idle").filter((e) => e.at < beat * 4 && e.role === "pulse");
  assert.deepEqual(idleBar.map((e) => e.at / beat), [0, 2]);
  const signatures = MODES.map((mode) => planMusic(mode).filter((e) => e.role === "lead").slice(0, 8).map((e) => [e.at, e.midi]));
  assert.equal(new Set(signatures.map((value) => JSON.stringify(value))).size, signatures.length);
});

test("Nightgrid's dance kit, Ironclad's taiko and Orbit's sparse pings survive", () => {
  const night = planMusic("the_sprawl", 1, 0, "investigating");
  assert.ok(night.some((e) => e.drum === "snare")); assert.ok(night.some((e) => e.drum === "hat"));
  assert.equal(SCORE_BIBLES.neuromancer!.voices.pulse.instrument, "electronic-kick");
  assert.ok(planMusic("sensei", 1, 0, "investigating").some((e) => e.instrument === "taiko"));
  const orbit = planMusic("the_computer");
  assert.equal(orbit.filter((e) => e.role === "lead").length, 4);
  assert.equal(orbit.filter((e) => e.role === "pulse").length, 0);
  assert.deepEqual(orbit, planMusic("the_computer"));
  assert.equal(planMusic("the_computer", 1, 0).filter((e) => e.role === "counter").length, 6);
  assert.equal(planMusic("the_computer", 1, 1).filter((e) => e.role === "counter").length, 0);
  for (const phase of PHASES) assert.equal(simulate("hal9000", 1, phase).events.filter((e) => e.role === "pulse").length, 0, `Orbit ${phase} has no drums`);
  const rain = planMusic("m4tr1x");
  assert.ok(rain.some((e) => e.instrument === "solo-violin" && e.duration > 60 / 134 * 1.5));
  assert.equal(SCORE_BIBLES.the_matrix!.voices.counter.instrument, "glass-harp");
  // The calm themes are sparse, so a higher trim keeps them about 3 dB under the energetic ones
  // (measured on the review renders: about -39 vs -36 LUFS) rather than 12 dB under, which read as silence.
  assert.ok(SCORE_BIBLES.default!.mixGain! > .34 && SCORE_BIBLES.default!.mixGain! < .7);
  assert.ok(SCORE_BIBLES.hal9000!.mixGain! > .34 && SCORE_BIBLES.hal9000!.mixGain! < .7);
  for (const mode of ["chuck_norris", "neuromancer", "the_matrix"]) assert.ok(Math.abs(SCORE_BIBLES[mode]!.mixGain! - .34) < 1e-9);
});

test("every theme stays on its sixteenth-note grid in every phase", () => {
  for (const mode of MODES) {
    const tick = 60 / SCORE_BIBLES[mode]!.bpm / 4;
    for (const phase of PHASES) for (const cycle of [0, 1, 3, 9]) for (const e of planMusic(mode, 17, cycle, phase))
      assert.ok(Math.abs(e.at / tick - Math.round(e.at / tick)) < 1e-6, `${mode} ${phase} ${e.role} at ${e.at}`);
  }
  // Code Rain's lead keeps its register and its statement keeps the motor figure busy.
  const statement = planMusic("m4tr1x", 17, 0, "investigating");
  assert.ok(statement.filter((e) => e.role === "lead").every((e) => e.midi >= 55));
  assert.ok(statement.filter((e) => e.role === "lead").length > 70);
});

test("a delayed scheduler never shifts or bunches rhythmic attacks, including the loop seam", () => {
  const beat = 60 / SCORE_BIBLES.the_matrix!.bpm;
  const hit = { at: beat, duration: .1, midi: 38, gain: 1, role: "pulse" as const };
  assert.equal(musicEventTiming(hit, 10, 10 + beat + .03), null);
  assert.deepEqual(musicEventTiming(hit, 10, 10), { at: 10 + beat, duration: .1 });
  const duration = musicCycleDuration("m4tr1x");
  assert.ok(Math.abs(duration / beat - 64) < 1e-8);
  const first = planMusic("m4tr1x").find((e) => e.role === "pulse")!;
  assert.equal(musicEventTiming(first, 10 + duration, 10 + duration - .05)?.at, 10 + duration);
});

// ---------------------------------------------------------------------------
// Long form: sections, arcs, phases
// ---------------------------------------------------------------------------
test("all four phases are audibly different for every theme", () => {
  for (const mode of MODES) {
    const timelines = PHASES.map((phase) => signature(planMusic(mode, 1, 0, phase)));
    assert.equal(new Set(timelines).size, 4, `${mode} phases must differ`);
  }
});

test("caution never builds, never hats or snares, and holds a tonic pedal", () => {
  for (const mode of MODES) for (const seed of SEEDS) {
    const run = simulate(mode, seed, "caution");
    for (const { plan } of run.cycles) assert.ok(["breakdown", "bridge", "variation", "rest"].includes(plan.kind), `${mode} caution ${plan.kind}`);
    assert.equal(run.events.filter((e) => e.drum).length, 0, `${mode} caution has no hats or snare`);
    if (mode !== "hal9000") for (const { plan } of run.cycles) for (const phrase of plan.phrases) for (const bar of phrase.bars) assert.equal(bar.chord[0], 0);
  }
});

test("complete arrives on the tonic, then coda, rest, and idle arcs", () => {
  for (const mode of MODES) for (const seed of SEEDS) {
    const span = SCORE_BIBLES[mode]!.sectionSpan ?? 1, close = span - 1; // Rascal's arrival spans two cycles
    const plan = planArrangement(mode, seed, close, "complete"), events = planMusic(mode, seed, close, "complete");
    assert.equal(plan.kind, "arrival");
    const last = (role: string) => events.filter((e) => e.role === role).sort((a, b) => a.at - b.at || a.midi - b.midi).at(-1)!;
    assert.equal(mod12(last("lead").midi), plan.tonicPc, `${mode} lead resolves to tonic`);
    assert.equal(mod12(last("bass").midi), plan.tonicPc, `${mode} bass resolves to tonic`);
    assert.deepEqual([1, 2, 3].map((n) => planArrangement(mode, seed, n * span, "complete").kind), ["coda", "rest", planArrangement(mode, seed, 3 * span, "complete").kind]);
    assert.equal(planArrangement(mode, seed, 3 * span, "complete").phase, "idle");
  }
  assert.deepEqual(planArrangement("sherlock_holmes", 1, 0, "complete").phrases.at(-1)!.bars.at(-1)!.chord, [0, 0, 4, 7], "Sleuth ends with a Picardy third");
});

test("investigating arcs pace energy: one peak per arc, bounded intensity, entry via a build from idle", () => {
  for (const mode of MODES) for (const seed of SEEDS) {
    const span = SCORE_BIBLES[mode]!.sectionSpan ?? 1;
    const kinds = Array.from({ length: 48 }, (_, k) => planArrangement(mode, seed, k * span, "investigating").kind);
    for (let a = 0; a < 6; a++) assert.ok(kinds.slice(a * 8, a * 8 + 8).filter((k) => k === "peak").length <= 1, `${mode} one peak per arc`);
    kinds.forEach((k, i) => { if (i) assert.ok(!(k === "peak" && kinds[i - 1] === "peak")); });
    let streak = 0; for (const k of kinds) { streak = ["build", "arrival", "peak"].includes(k) ? streak + 1 : 0; assert.ok(streak <= 4); }
    assert.equal(kinds[0], "statement", "a fresh start opens with the theme's statement");
    assert.equal(planArrangement(mode, seed, 0, "investigating", { phaseCycles: 0, previous: "idle" }).kind, "build");
    const idle = Array.from({ length: 48 }, (_, k) => planArrangement(mode, seed, k * span, "idle").kind);
    idle.forEach((_, i) => { if (i >= 2) assert.ok(idle.slice(i - 2, i + 1).some((k) => k === "rest" || k === "coda"), `${mode} idle rests every 3 sections`); });
    assert.ok(idle.every((k) => ["rest", "breakdown", "coda", "statement", "bridge"].includes(k)), `${mode} idle energy <= 2`);
  }
});

test("idle uses a half-time kick at most and no hats", () => {
  for (const mode of MODES) {
    const run = simulate(mode, 1, "idle");
    assert.equal(run.events.filter((e) => e.drum).length, 0, `${mode} idle has no hats or snare`);
    const beat = run.beat, meter = SCORE_BIBLES[mode]!.meter;
    for (const e of run.events.filter((x) => x.role === "pulse")) assert.equal(Math.round((e.at % run.bar) / beat) % (meter === 6 ? 3 : 2), 0, `${mode} idle kick is half-time`);
  }
});

// ---------------------------------------------------------------------------
// Variety and comfort budgets over 10 minutes, three seeds
// ---------------------------------------------------------------------------
test("density budgets: hats, note rate, high register, concurrency", () => {
  for (const mode of MODES) for (const seed of SEEDS) for (const phase of ["investigating", "idle"] as MusicPhase[]) {
    const run = simulate(mode, seed, phase), minutes = run.seconds / 60;
    const hats = run.events.filter((e) => e.drum === "hat").length / minutes;
    assert.ok(hats <= 80, `${mode} ${phase} hats ${hats.toFixed(0)}/min`);
    const melodic = run.events.filter((e) => e.role === "lead" || e.role === "counter");
    assert.ok(melodic.length / minutes <= 300, `${mode} ${phase} lead+counter ${(melodic.length / minutes).toFixed(0)}/min`);
    const high = mode === "hal9000" ? run.events.filter((e) => e.role === "lead") : melodic;
    const share = high.filter((e) => e.midi >= 76).length / Math.max(1, high.length);
    assert.ok(share <= (mode === "hal9000" ? .25 : .10), `${mode} ${phase} at/above E5 ${(share * 100).toFixed(1)}%`);
    const edges = run.events.flatMap((e) => [[e.at, 1], [e.at + e.duration + musicVoiceRelease(mode, e.role), -1]] as const).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    let live = 0, peak = 0; for (const [, d] of edges) { live += d; peak = Math.max(peak, live); }
    assert.ok(peak <= 32, `${mode} ${phase} peak concurrency ${peak}`);
  }
});

test("drumless breathing room and role rests recur", () => {
  for (const mode of MODES) for (const seed of SEEDS) for (const [phase, window] of [["investigating", 180], ["idle", 90]] as const) {
    const run = simulate(mode, seed, phase), drummed = new Set(run.events.filter((e) => e.role === "pulse").map((e) => barOf(run, e)));
    const flags = Array.from({ length: run.bars }, (_, b) => !drummed.has(b));
    assert.ok(everyWindowHas(flags, run.bar, window, 4), `${mode} ${phase} needs a 4-bar drumless run every ${window}s`);
    if (phase !== "investigating") continue;
    const roles = mode === "hal9000" ? ["pad"] as const : PITCHED;
    const bars = plannedBars(run, mode), letter = { pad: "P", bass: "B", lead: "L", counter: "C" } as const;
    for (const role of roles) assert.ok(everyWindowHas(bars.map((b) => !b.mask.includes(letter[role])), run.bar, 180, SCORE_BIBLES[mode]!.phraseBars), `${mode} ${role} must rest for a phrase every 180s`);
  }
});

test("no role loops a bar, and the lead keeps changing its rhythm", () => {
  for (const mode of MODES) for (const seed of SEEDS) {
    const run = simulate(mode, seed, "investigating");
    for (const role of [...PITCHED, "pulse"] as const) {
      const perBar = Array.from({ length: run.bars }, () => [] as string[]);
      for (const e of run.events.filter((x) => x.role === role)) perBar[barOf(run, e)]?.push(`${((e.at % run.bar) / run.beat).toFixed(3)}:${e.midi}:${e.drum ?? ""}`);
      let streak = 0, prev = "";
      for (const bar of perBar.map((x) => x.join(","))) {
        streak = bar && bar === prev ? streak + 1 : 1; prev = bar;
        if (role !== "pulse" && bar) assert.ok(streak <= 4, `${mode} ${role} repeats one bar ${streak} times`);
      }
    }
    const onsets = Array.from({ length: run.bars }, () => [] as number[]);
    for (const e of run.events.filter((x) => x.role === "lead")) onsets[barOf(run, e)]?.push(Number(((e.at % run.bar) / run.beat).toFixed(3)));
    const patterns = onsets.map((o) => JSON.stringify([...new Set(o)].sort((a, b) => a - b)));
    let streak = 0, prev = "";
    for (const p of patterns) { streak = p !== "[]" && p === prev ? streak + 1 : 1; prev = p; assert.ok(streak <= 4, `${mode} same lead onsets ${streak} bars`); }
    assert.ok(new Set(patterns.filter((p) => p !== "[]")).size >= 8, `${mode} needs >=8 lead onset patterns`);
  }
});

test("harmony, key areas and section kinds keep moving across a session", () => {
  for (const mode of MODES) for (const seed of SEEDS) {
    const run = simulate(mode, seed, "investigating"), bars = plannedBars(run, mode);
    const windows = new Set(bars.slice(3).map((_, i) => JSON.stringify(bars.slice(i, i + 4).map((b) => [b.bass, b.pcs]))));
    assert.ok(windows.size >= (mode === "hal9000" ? 6 : 12), `${mode} harmony windows ${windows.size}`);
    assert.ok(new Set(run.cycles.map((c) => c.plan.kind)).size >= 5, `${mode} needs >=5 section kinds per 10 min`);
    assert.ok(new Set(run.cycles.map((c) => c.plan.keyShift)).size >= 2, `${mode} needs >=2 tonal centres per 10 min`);
    // Density contour: each arc moves between thin and full sections.
    const density = new Map<string, number[]>();
    for (const { plan, events } of run.cycles) {
      const k = `${plan.arc}`, n = events.filter((e) => e.role !== "pulse").length;
      density.set(k, [...(density.get(k) ?? []), n]);
    }
    const full = 8 * (SCORE_BIBLES[mode]!.sectionSpan ?? 1); // judge complete arcs only
    for (const [arc, counts] of density) if (counts.length === full) assert.ok(Math.max(...counts) >= 1.8 * Math.max(1, Math.min(...counts)), `${mode} arc ${arc} density contour ${counts}`);
  }
});

test("structure does not repeat exactly for at least twenty minutes", () => {
  for (const mode of MODES) for (const seed of SEEDS) {
    const length = musicCycleDuration(mode), n = Math.ceil(4200 / length);
    const sigs = Array.from({ length: n }, (_, c) => { const p = planArrangement(mode, seed, c, "investigating"); return JSON.stringify([p.kind, p.part, p.keyShift, p.phrases, mode === "hal9000" ? c % 4 : 0]); });
    let period = Infinity;
    for (let p = 1; p < n - 16 && period === Infinity; p++) if (sigs.slice(p).every((s, i) => s === sigs[i])) period = p;
    assert.ok(period * length >= 1200, `${mode} structure repeats after ${(period * length / 60).toFixed(1)} min`);
  }
});

test("melody serves the harmony: strong-beat chord tones and a third-phrase climax", () => {
  for (const mode of MODES) {
    if (mode === "hal9000") continue; // pings over a drone are colour, not functional melody
    let tones = 0, strong = 0, climaxes = 0, eligible = 0;
    for (const seed of SEEDS) {
      const run = simulate(mode, seed, "investigating"), bars = plannedBars(run, mode), meter = SCORE_BIBLES[mode]!.meter;
      for (const e of run.events.filter((x) => x.role === "lead")) {
        const pos = (e.at % run.bar) / run.beat;
        if (Math.abs(pos - Math.round(pos)) < 1e-6 && Math.round(pos) % (meter === 6 ? 3 : 2) === 0) { strong++; if (bars[barOf(run, e)]!.pcs.includes(mod12(e.midi))) tones++; }
      }
      for (const { events, plan } of run.cycles) {
        const phraseLength = musicCycleDuration(mode) / plan.phrases.length, lead = events.filter((e) => e.role === "lead");
        const inThird = lead.filter((e) => Math.floor(e.at / phraseLength + 1e-9) === 2);
        if (!inThird.length || lead.length === inThird.length) continue;
        eligible++; if (Math.max(...inThird.map((e) => e.midi)) >= Math.max(...lead.map((e) => e.midi))) climaxes++;
      }
    }
    assert.ok(tones / strong >= .85, `${mode} strong-beat chord tones ${(tones / strong * 100).toFixed(0)}%`);
    assert.ok(climaxes / eligible >= .8, `${mode} climax in phrase 3 ${(climaxes / eligible * 100).toFixed(0)}%`);
  }
});

test("registers stay audible and uncrowded", () => {
  for (const mode of MODES) {
    const run = simulate(mode, 1, "investigating"), by = (role: string) => run.events.filter((e) => e.role === role && !e.noise).map((e) => e.midi);
    assert.ok(Math.min(...by("bass")) >= 28, `${mode} bass floor`);
    assert.ok(Math.min(...by("pad")) >= 48, `${mode} pad floor`);
    const lead = by("lead").sort((a, b) => a - b), median = lead[Math.floor(lead.length / 2)]!;
    assert.ok(median >= Math.max(...by("pad")) - 2, `${mode} lead median ${median} sits above the pad`);
  }
});
