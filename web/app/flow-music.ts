export type MusicPhase = "idle" | "investigating" | "caution" | "complete";
export type MusicalAccent = "badge" | "dossier";
type Role = "pad" | "bass" | "lead" | "counter" | "pulse" | "air";
type Instrument =
  | "strings" | "cello" | "piano" | "french-horn" | "low-brass"
  | "solo-violin" | "bassoon" | "clarinet" | "choir" | "glass-harmonica"
  | "harp" | "electric-cello" | "timpani" | "taiko" | "frame-drum"
  | "woodblock" | "bowed-cymbal" | "air" | "baritone-guitar"
  | "pizzicato-strings" | "analog-strings" | "synth-bass" | "gated-snare"
  | "string-ostinato" | "synth-pluck" | "synth-arpeggio" | "electronic-kick" | "radar-ping" | "space-drone" | "accordion" | "glass-harp" | "rave-stab" | "organ" | "pub-piano" | "bamboo-flute";
type Voice = {
  instrument: Instrument; wave: OscillatorType; attack: number; release: number;
  decay: number; sustain: number; filter: number; gain: number; pan: number;
  vibrato: number;
};
/** `pump` asks the renderer for the beat-synchronous bed duck; only full, drummed phrases set it. */
export type MusicEvent = { at: number; duration: number; midi: number; gain: number; role: Role; instrument?: Instrument; noise?: boolean; drum?: "snare" | "hat"; pump?: boolean };
/**
 * Where the performance stands inside the current phase. All fields are plain
 * inputs, so planning stays a pure function of (character, seed, cycle, phase, ctx).
 * - phaseCycles: whole cycles since the phase began (defaults to `cycle`).
 * - previous: the phase that was playing before this one, if any.
 * - keyArea: the key area the music was in when the phase began.
 */
export type MusicContext = { phaseCycles?: number; previous?: MusicPhase; keyArea?: number };
export type SectionKind = "rest" | "breakdown" | "coda" | "statement" | "bridge" | "variation" | "build" | "arrival" | "peak";
type Op = "state" | "answer" | "seq" | "inv" | "aug" | "frag" | "motifB" | "rest";
type PoolName = "home" | "away" | "pedal" | "drive";
/** [bassPc, ...chordPcs] in semitones above the current tonic; chordPcs[0] is the root, [1] the third. */
type Chord = readonly number[];
type Arrangement = {
  harmony: readonly Chord[];
  /** Four phrases per pool, one harmony index per bar. */
  pools: Readonly<Record<PoolName, readonly (readonly number[])[]>>;
  motifB: readonly number[]; rhythmB: readonly number[];
  /** Semitone offsets of the key areas visited arc by arc; the first is home. */
  keys: readonly number[];
  approach: "V7" | "bVII" | "bVI-bVII" | "bII";
  leadOct: number; pad: readonly [number, number]; counter: readonly [number, number];
  punchlines?: readonly (readonly number[])[];
};
type ThemeScore = {
  identity: string; mixGain?: number; reverb?: number; sectionSpan?: number; root: number; bpm: number; meter: number; phraseBars: number;
  scale: readonly number[]; motif: readonly number[]; answer: readonly number[];
  cadence: readonly number[]; rhythm: readonly number[]; chords: readonly (readonly number[])[];
  progression: readonly number[]; pulse: readonly number[]; form: readonly number[];
  strategy: "martial" | "ambient" | "measured" | "stop-time" | "crooked" | "orbital" | "chamber" | "signals" | "pursuit";
  voices: Readonly<Record<Role, Voice>>;
  arrangement?: Arrangement;
};

const instrumentWave = (instrument: Instrument): OscillatorType =>
  ["piano", "harp", "timpani", "taiko", "frame-drum", "woodblock", "baritone-guitar", "pizzicato-strings", "gated-snare", "string-ostinato"].includes(instrument) ? "triangle" : "sine";
const voice = (
  lead: Instrument, bass: Instrument, pad: Instrument, pulse: Instrument,
  color = 1, overrides:Partial<Record<Role,Partial<Voice>>> = {},
): Record<Role, Voice> => {
  const base:Record<Role,Voice>=({
  pad:{instrument:pad,wave:instrumentWave(pad),attack:.42,release:1.5,decay:1.2,sustain:.82,filter:2200*color,gain:.052,pan:-.18,vibrato:.0018},
  bass:{instrument:bass,wave:instrumentWave(bass),attack:.055,release:.5,decay:.55,sustain:.72,filter:1200*color,gain:.12,pan:0,vibrato:.001},
  lead:{instrument:lead,wave:instrumentWave(lead),attack:.07,release:.65,decay:.8,sustain:.7,filter:4200*color,gain:.07,pan:.16,vibrato:.003},
  counter:{instrument:lead,wave:instrumentWave(lead),attack:.12,release:.8,decay:.75,sustain:.65,filter:3000*color,gain:.028,pan:-.34,vibrato:.0025},
  pulse:{instrument:pulse,wave:instrumentWave(pulse),attack:.004,release:.3,decay:.12,sustain:.08,filter:1700*color,gain:.04,pan:.1,vibrato:0},
  air:{instrument:"air",wave:"sine",attack:.8,release:2.2,decay:1.8,sustain:.75,filter:1200*color,gain:.012,pan:.38,vibrato:.0008},
  });
  for(const role of Object.keys(overrides) as Role[])base[role]={...base[role],...overrides[role]};
  return base;
};

// Paired identity fields are parity-tested against core/music.py. Musical
// material is original; no melody or cue is transcribed from another score.
// `arrangement` is web-only: the long-form plan (harmony pools, second motif,
// key areas, registers) that the section/arc planner below develops.
export const SCORE_BIBLES: Record<string, ThemeScore> = {
  default:{identity:"Default (Analyst)",mixGain:.6,reverb:.2,root:45,bpm:108,meter:4,phraseBars:4,scale:[0,2,4,5,7,9,10],motif:[0,1,3,2,4],answer:[4,2,3,1,0],cadence:[4,2,0],rhythm:[.5,.5,1,.5,.5,1],chords:[[0,2,4,6],[3,5,0,2],[4,6,1,3],[0,2,4,6]],progression:[0,1,2,0],pulse:[1,0,1,0,1,0,1,0],form:[.38,.52,.64,.42],strategy:"ambient",voices:voice("glass-harp","synth-bass","analog-strings","electronic-kick",.75,{lead:{attack:.012,decay:.3,sustain:.1,release:1.1,gain:.035,filter:4200},pad:{attack:1.1,release:2.5,gain:.035,filter:1400},bass:{attack:.02,decay:.18,sustain:.35,release:.22,gain:.08,filter:550},counter:{instrument:"harp",gain:.018,pan:-.4},pulse:{gain:.025}}),
    arrangement:{
      // A mixolydian: Iadd9, bVII/I, IV/I, v7, IVmaj7, bVII6, vi7, I6, ii7, bVImaj7 (borrowed), Isus4
      harmony:[[0,0,4,7,2],[0,10,2,5],[0,5,9,0],[7,7,10,2,5],[5,5,9,0,4],[10,10,2,5,7],[9,9,0,4,7],[4,0,4,7],[2,2,5,9,0],[8,8,0,3,7],[0,0,5,7]],
      pools:{home:[[0,1,2,0],[0,3,4,5],[6,4,7,4],[4,5,10,0]],away:[[8,3,6,4],[4,9,5,10],[6,4,7,9],[5,4,10,0]],pedal:[[0,0,1,1],[2,2,0,0],[4,9,5,5],[4,5,10,0]],drive:[[0,3,4,5],[6,4,7,4],[8,9,5,10],[4,5,10,0]]},
      motifB:[4,5,4,2,1],rhythmB:[1,.5,.5,1.5,.5],keys:[0,5,-2],approach:"bVII",leadOct:1,pad:[48,62],counter:[55,69]}},
  chuck_norris:{identity:"Ironclad",mixGain:.34,reverb:.12,root:38,bpm:132,meter:4,phraseBars:4,scale:[0,2,4,5,7,9,10],motif:[0,4,3,5,2],answer:[5,2,4,1,0],cadence:[5,2,0],rhythm:[.5,.5,.25,.25,.5,1,1],chords:[[0,2,4],[3,5,1],[4,6,2],[0,2,4]],progression:[0,2,1,0],pulse:[1,0,1,0,1,0,1,0],form:[.58,.78,1,.52],strategy:"martial",voices:voice("rave-stab","synth-bass","strings","electronic-kick",1,{lead:{attack:.006,decay:.1,sustain:.18,release:.14,pan:.25,gain:.075},bass:{attack:.004,decay:.12,sustain:.22,release:.18,filter:900,gain:.16},counter:{instrument:"bamboo-flute",attack:.03,decay:.2,sustain:.6,release:.3,pan:-.4,gain:.045},pulse:{gain:.075,pan:0},pad:{gain:.035}}),
    arrangement:{
      // D mixolydian: I5, bVII/I, IV/I, I, v, bVII, IV, vi, IV/6, V6, bVI, Isus4, V
      harmony:[[0,0,7],[0,10,2,5],[0,5,9,0],[0,0,4,7],[7,7,10,2],[10,10,2,5],[5,5,9,0],[9,9,0,4],[9,5,9,0],[11,7,11,2],[8,8,0,3],[0,0,5,7],[7,7,11,2]],
      pools:{home:[[0,1,2,0],[3,4,5,6],[7,8,9,3],[6,5,11,3]],away:[[3,3,5,5],[6,6,12,12],[10,5,11,3],[7,12,10,5]],pedal:[[0,1,0,1],[0,2,0,1],[2,2,10,5],[11,11,3,3]],drive:[[7,8,9,3],[10,5,11,3],[6,12,7,10],[5,11,12,3]]},
      motifB:[4,4,5,7,4,2],rhythmB:[.5,.25,.25,1,1,1],keys:[0,5,2],approach:"bVI-bVII",leadOct:2,pad:[50,66],counter:[57,69]}},
  full_troll:{identity:"Rascal",mixGain:.34,reverb:.16,sectionSpan:2,root:43,bpm:126,meter:4,phraseBars:2,scale:[0,2,4,6,7,9,10],motif:[0,3,1,4,2,1],answer:[5,2,4,1,0],cadence:[6,1,0],rhythm:[.5,.5,1,.5,.5,1],chords:[[0,2,4],[3,5,1],[1,4,0],[0,2,4]],progression:[0,2,1,0],pulse:[1,0,1,0,1,0,1,0],form:[.52,.84,.66,.56],strategy:"crooked",voices:voice("accordion","pizzicato-strings","strings","woodblock",1.05,{bass:{attack:.004,decay:.12,sustain:.12,release:.22,pan:-.12},lead:{attack:.025,decay:.12,sustain:.65,release:.14,gain:.08,pan:.2},counter:{instrument:"bassoon",attack:.025,release:.18,pan:.5},pulse:{pan:-.5},air:{instrument:"bowed-cymbal",gain:.009}}),
    arrangement:{
      // G lydian-dominant: I, II/I, I6, bVII, V7, VI7, II7, #i°7, ii7, IV (borrowed), #iv°7, I64, bVI
      harmony:[[0,0,4,7],[0,2,6,9],[4,0,4,7],[10,10,2,5],[7,7,11,2,5],[9,9,1,4,7],[2,2,6,9,0],[1,1,4,7,10],[2,2,5,9,0],[5,5,9,0],[6,6,9,0,3],[7,0,4,7],[8,8,0,3]],
      pools:{home:[[0,1],[2,3],[0,1],[4,0]],away:[[5,6],[4,0],[7,8],[4,0]],pedal:[[0,1],[0,3],[9,10],[11,4]],drive:[[9,10],[11,4],[12,3],[4,0]]},
      motifB:[2,1,0,-1,0,4],rhythmB:[.5,.5,.5,.5,1,1],keys:[0,5,2],approach:"V7",leadOct:1,pad:[48,62],counter:[45,57],
      punchlines:[[4,3,1,0],[0,2,4,7],[5,4,5,0]]}},
  hal9000:{identity:"Deep Orbit",mixGain:.52,reverb:.32,root:36,bpm:78,meter:4,phraseBars:2,scale:[0,2,4,6,8,10],motif:[0,3,2,4,1],answer:[1,4,2,3,0],cadence:[3,1,0],rhythm:[1.5,.5,.5,1,1.5],chords:[[0,2,4],[1,3,5],[4,0,2],[2,4,1]],progression:[0,1,2,3],pulse:[1,0,1,0],form:[.68,.72,.8,.64],strategy:"orbital",voices:voice("radar-ping","space-drone","choir","frame-drum",.7,{lead:{attack:.004,decay:.08,sustain:.05,release:1.4,gain:.045,pan:.35,vibrato:0},bass:{attack:1.2,release:3,gain:.065,filter:380},counter:{instrument:"organ",attack:.4,decay:.6,sustain:.85,release:2.2,filter:2800,gain:.042,pan:-.3},pulse:{gain:.028,release:.9},air:{instrument:"bowed-cymbal",gain:.022,pan:.62}})},
  sherlock_holmes:{identity:"Sleuth",reverb:.22,root:38,bpm:104,meter:6,phraseBars:2,scale:[0,2,3,5,7,8,11],motif:[0,5,4,2,3,1],answer:[5,3,4,1,2,0],cadence:[4,2,1],rhythm:[.75,.25,1,.5,.5,2],chords:[[0,2,4],[3,5,1],[4,0,2],[0,2,4]],progression:[0,2,1,3],pulse:[1,0,0,1,0,0],form:[.4,.68,.94,.7],strategy:"chamber",voices:voice("solo-violin","bassoon","organ","woodblock",1.12,{lead:{pan:.4,attack:.065,vibrato:.0045},pad:{gain:.033,filter:2100},counter:{instrument:"pub-piano",attack:.005,decay:.22,sustain:.13,release:.38,pan:-.4,gain:.055},pulse:{filter:2600,gain:.022,pan:0}}),
    arrangement:{
      // D harmonic minor: i, V6/5, iv6, bII6 (Neapolitan), V7, i4/2, IV6, bVI, ii°6, III, V7/III, V7/iv, i64, vii°7
      harmony:[[0,0,3,7],[11,7,11,2,5],[8,5,8,0],[5,1,5,8],[7,7,11,2,5],[10,0,3,7],[9,5,9,0],[8,8,0,3],[5,2,5,8],[3,3,7,10],[2,10,2,5,8],[4,0,4,7,10],[7,0,3,7],[11,11,2,5,8]],
      pools:{home:[[0,1],[0,2],[3,12],[4,0]],away:[[0,5],[6,7],[8,4],[7,4]],pedal:[[0,5],[0,2],[3,4],[12,4]],drive:[[9,10],[9,11],[2,13],[4,7]]},
      motifB:[2,4,6,7,5,4],rhythmB:[1,.5,.5,1.5,.5,2],keys:[0,5,7],approach:"V7",leadOct:2,pad:[50,64],counter:[50,62]}},
  neuromancer:{identity:"Nightgrid",mixGain:.34,reverb:.12,root:31,bpm:132,meter:4,phraseBars:4,scale:[0,2,3,5,7,8,10],motif:[0,0,4,3,6,5,3,2],answer:[6,3,5,2,4,1,2,0],cadence:[5,2,0],rhythm:[.5,.5,.25,.25,.5,.5,.5,1],chords:[[0,2,4],[5,0,2],[3,5,1],[4,1,3]],progression:[0,1,2,0,3,2],pulse:[1,0,1,0,1,0,1,0],form:[.5,.74,1,.78],strategy:"signals",voices:voice("rave-stab","synth-bass","analog-strings","electronic-kick",.9,{pad:{attack:.72,release:2.4,pan:-.45,filter:1650,gain:.047},bass:{attack:.008,decay:.2,sustain:.44,release:.28,gain:.15,filter:720},lead:{attack:.008,decay:.12,sustain:.18,release:.16,gain:.075,filter:4800},counter:{instrument:"synth-arpeggio",pan:.6,filter:2600,gain:.034},pulse:{attack:.003,decay:.09,sustain:.04,release:.46,pan:-.25,gain:.062,filter:3600},air:{instrument:"bowed-cymbal",gain:.014,pan:.68}}),
    arrangement:{
      // G aeolian: i, bVImaj7, bIII, bVII, iv7, V7 (borrowed), i6, bVII/i, bVI/i, v7, Vsus4
      harmony:[[0,0,3,7],[8,8,0,3,7],[3,3,7,10],[10,10,2,5],[5,5,8,0,3],[7,7,11,2,5],[3,0,3,7],[0,10,2,5],[0,8,0,3],[7,7,10,2,5],[7,7,0,2]],
      pools:{home:[[0,1,2,3],[0,1,2,3],[4,1,6,3],[4,1,10,5]],away:[[2,3,0,1],[4,9,1,5],[1,3,6,4],[1,3,10,5]],pedal:[[0,7,8,7],[0,7,8,0],[0,7,8,10],[4,9,10,5]],drive:[[0,1,2,3],[4,1,6,3],[0,7,8,10],[4,9,10,5]]},
      motifB:[4,4,6,7,9,7,6,4],rhythmB:[.75,.25,.5,.5,.75,.25,.5,.5],keys:[0,5,-2],approach:"V7",leadOct:2,pad:[48,60],counter:[55,67]}},
  the_matrix:{identity:"Code Rain",mixGain:.34,reverb:.12,root:36,bpm:134,meter:4,phraseBars:4,scale:[0,1,3,5,7,8,10],motif:[0,0,4,2,0,5,4,2],answer:[6,3,1,4,2,0],cadence:[4,1,0],rhythm:[.5,.5,.25,.25,.5,.5,.5,1],chords:[[0,2,4],[4,1,3],[3,5,1],[0,2,4]],progression:[0,1,2,1],pulse:[1,0,1,0,1,0,1,0],form:[.55,.82,1,.72],strategy:"pursuit",voices:voice("solo-violin","synth-bass","strings","electronic-kick",1.05,{lead:{attack:.028,decay:.12,sustain:.72,release:.22,pan:.22,gain:.075,vibrato:.0035,filter:6500},bass:{attack:.004,decay:.12,sustain:.28,release:.2,gain:.2,filter:1200},counter:{instrument:"glass-harp",attack:.008,decay:.16,sustain:.08,release:.65,pan:-.45,gain:.04,filter:7000},pulse:{gain:.09,pan:0},pad:{pan:-.32,attack:.22,release:.9}}),
    arrangement:{
      // C phrygian: i, bII, bvii, bVI, V (borrowed), bII/i, bVII/i, iv, V7, bIImaj7/3
      harmony:[[0,0,3,7],[1,1,5,8],[10,10,1,5],[8,8,0,3],[7,7,11,2],[0,1,5,8],[0,10,2,5],[5,5,8,0],[7,7,11,2,5],[5,1,5,8,0]],
      pools:{home:[[0,1,0,2],[0,1,3,4],[7,9,3,8],[0,1,3,4]],away:[[3,4,0,1],[7,1,3,4],[7,8,3,1],[9,1,8,0]],pedal:[[0,5,6,5],[0,5,6,0],[7,1,8,8],[3,1,4,4]],drive:[[0,1,0,2],[3,4,0,1],[7,8,3,1],[9,1,8,0]]},
      motifB:[0,1,0,-1,0,4,3,1],rhythmB:[.25,.25,.5,.5,.5,.75,.25,1],keys:[0,5,-2],approach:"bII",leadOct:2,pad:[48,62],counter:[62,74]}},
};
/** Deep Orbit's long-form material: drones over the two whole-tone collections. */
const ORBIT={
  drones:[[0,0],[7,0],[2,0],[1,1],[6,1],[0,0]] as const, // [drone pc above C, whole-tone set 0|1]; G under WT0 adds warm gravity
  cyclesPerDrone:3,
  dyads:[4,2,6,8] as const,                               // pad interval per phrase: M3 warm, M2 shimmer, tritone cold, aug5 open
  pings:[[0,3,2,4],[4,2,3,0],[1,4,0,5],[5,1,2,3]] as const,
  interlude:[{notes:[0,2,5,4,1,3],lengths:[1.5,.5,2,1,1,2]},{notes:[2,0,-3,-2,1,-1],lengths:[1.5,.5,2,1,1,2]},{notes:[3,1,4,5,2,0],lengths:[2,1,1,2,.5,1.5]}] as const,
};
const ALIASES:Record<string,string>={analyst:"default",sensei:"chuck_norris",troll:"full_troll",the_computer:"hal9000",detective:"sherlock_holmes",sherlock:"sherlock_holmes",the_sprawl:"neuromancer",m4tr1x:"the_matrix",matrix:"the_matrix",trinity:"the_matrix",ninja:"default",bureaucrat:"default",strategist:"default",deep_orbit:"hal9000",baker_street:"sherlock_holmes",code_rain:"the_matrix"};
const scoreId=(name:string)=>ALIASES[name]??(SCORE_BIBLES[name]?name:"default");
const clamp=(n:number,a:number,b:number)=>Math.min(b,Math.max(a,n));
const hz=(m:number)=>440*Math.pow(2,(m-69)/12);
const mod12=(n:number)=>((n%12)+12)%12;

class Random {
  private state:number;
  constructor(state:number){this.state=state||0x9e3779b9}
  next(){let x=this.state|0;x^=x<<13;x^=x>>>17;x^=x<<5;this.state=x;return(x>>>0)/4294967296}
  chance(p:number){return this.next()<p}
  pick<T>(xs:readonly T[]){return xs[Math.floor(this.next()*xs.length)]!}
}
const seedFor=(base:number,text:string,cycle:number)=>{let h=(base^cycle*0x9e3779b9)>>>0;for(const c of text)h=Math.imul(h^c.charCodeAt(0),16777619)>>>0;return h};
const midi=(s:ThemeScore,d:number,oct=0)=>{const n=s.scale.length,w=((d%n)+n)%n;return s.root+oct*12+s.scale[w]!+Math.floor(d/n)*12};

// ---------------------------------------------------------------------------
// Long form: sections, arcs, phases and key areas.
// One section lasts one cycle (Rascal: sectionSpan cycles). About eight
// sections make an arc (~4 minutes); key areas change only at arc boundaries.
// ---------------------------------------------------------------------------
export const SECTION_ENERGY:Readonly<Record<SectionKind,number>>={rest:0,breakdown:1,coda:1,statement:2,bridge:2,variation:2.5,build:3,arrival:3,peak:4};
/** Per kind: role mask per phrase slot (P pad, B bass, L lead, C counter, D drums, A air), development operator, harmony pool. */
const KIND_PLAN:Readonly<Record<SectionKind,{masks:readonly string[];ops:readonly Op[];pool:PoolName}>>={
  rest:{masks:["A","PA","P","PA"],ops:["rest","rest","rest","rest"],pool:"pedal"},
  breakdown:{masks:["PA","PC","PBC","PBL"],ops:["rest","aug","seq","aug"],pool:"pedal"},
  coda:{masks:["PBL","PBL","PBC","PA"],ops:["answer","aug","aug","rest"],pool:"home"},
  statement:{masks:["BLD","PBLDA","PBLDC","PBLD"],ops:["state","answer","seq","answer"],pool:"home"},
  bridge:{masks:["CA","PBLC","PBLD","PBLD"],ops:["motifB","frag","seq","answer"],pool:"away"},
  variation:{masks:["PBLD","PBLDC","PBLDC","PBLD"],ops:["inv","motifB","seq","answer"],pool:"away"},
  build:{masks:["BD","PBDL","PBDLC","PBDLCA"],ops:["frag","frag","seq","seq"],pool:"drive"},
  arrival:{masks:["PBDLC","PBDL","PBDLCA","PBDL"],ops:["state","answer","seq","answer"],pool:"home"},
  peak:{masks:["PBDLCA","PBDLC","PBDLCA","PBDLC"],ops:["motifB","state","seq","answer"],pool:"drive"},
};
/**
 * Arc templates per phase. Drumless sections (bridge/breakdown/rest/coda) sit
 * at slots 1 and 5 while investigating, so a drumless run recurs every few
 * sections; idle has a rest or coda in every three sections; caution never
 * builds. The template for arc a is (seed + a) mod n, so consecutive arcs differ.
 */
const ARCS:Readonly<Record<"idle"|"investigating"|"caution",readonly (readonly SectionKind[])[]>>={
  investigating:[
    ["statement","bridge","build","peak","variation","breakdown","build","arrival"],
    ["statement","breakdown","variation","build","arrival","bridge","variation","peak"],
    ["variation","bridge","build","arrival","statement","breakdown","build","peak"],
  ],
  idle:[
    ["statement","rest","bridge","breakdown","coda","statement","bridge","rest"],
    ["breakdown","coda","statement","bridge","rest","statement","breakdown","coda"],
  ],
  caution:[
    ["breakdown","bridge","variation","rest","bridge","variation","breakdown","rest"],
    ["bridge","breakdown","rest","variation","bridge","rest","breakdown","variation"],
  ],
};
const ARC_LENGTH=8;
const COMPLETE_OPENING:readonly SectionKind[]=["arrival","coda","rest"];

/** Section kinds 0..upto inside the current phase, with the pacing rules applied in order. */
function sectionKinds(seed:number,phase:MusicPhase,upto:number,previous?:MusicPhase):SectionKind[]{
  const kinds:SectionKind[]=[];
  for(let k=0;k<=upto;k++){
    let base:"idle"|"investigating"|"caution"=phase==="complete"?"idle":phase,local=k;
    if(phase==="complete"){if(k<COMPLETE_OPENING.length){kinds.push(COMPLETE_OPENING[k]!);continue}local=k-COMPLETE_OPENING.length}
    const arc=Math.floor(local/ARC_LENGTH),slot=local%ARC_LENGTH,templates=ARCS[base];
    let kind=templates[((seed>>>0)+arc)%templates.length]![slot]!;
    if(local===0&&phase!=="complete"&&base!=="caution")kind=base==="investigating"&&previous==="idle"?"build":"statement";
    if(base==="investigating"){
      const arcStart=k-slot;
      if(kind==="peak"&&(kinds[k-1]==="peak"||kinds.slice(arcStart,k).includes("peak")))kind="variation";
      if(SECTION_ENERGY[kind]>=3&&k>=4&&kinds.slice(k-4,k).every(x=>SECTION_ENERGY[x]>=3))kind="bridge";
    }else{
      if(base==="caution"&&!["breakdown","bridge","variation","rest"].includes(kind))kind="bridge";
      if(base==="idle"&&SECTION_ENERGY[kind]>2)kind="bridge";
      if(base==="idle"&&k>=2&&![kind,kinds[k-1],kinds[k-2]].some(x=>x==="rest"||x==="coda"))kind="rest";
    }
    kinds.push(kind);
  }
  return kinds;
}
const keyShiftFor=(keys:readonly number[],area:number)=>{
  const n=keys.length;if(n<2)return 0;const tour=Math.floor(area/n),j=((area%n)+n)%n;if(j===0)return 0;
  const rest=keys.slice(1);return (tour%2?[...rest].reverse():rest)[j-1]!;
};

export type PlannedBar={chord:Chord;pivot?:boolean};
export type PlannedPhrase={mask:string;op:Op;bars:PlannedBar[];drums:"none"|"half"|"drive";hats16:number;final:boolean};
/** The structural plan for one cycle; planMusic performs exactly this plan. */
export type ArrangementPlan={
  id:string;kind:SectionKind;energy:number;phase:MusicPhase;section:number;part:number;arc:number;slot:number;
  keyArea:number;keyShift:number;exitKeyArea:number;tonicPc:number;phrases:PlannedPhrase[];
  /** Transposition for acknowledgements: the key area, or Deep Orbit's whole-tone collection. */
  accentShift:number;
};

const APPROACH:Readonly<Record<Arrangement["approach"],readonly Chord[]>>={
  V7:[[7,7,11,2,5]],bVII:[[10,10,2,5]],"bVI-bVII":[[8,8,0,3],[10,10,2,5]],bII:[[1,1,5,8]],
};
const transposeChord=(c:Chord,by:number):Chord=>c.map(pc=>mod12(pc+by));

/** Pure structural planner shared by planMusic and the variety tests. */
export function planArrangement(character:string,seed=1,cycle=0,phase:MusicPhase="idle",ctx:MusicContext={}):ArrangementPlan{
  const id=scoreId(character),s=SCORE_BIBLES[id]!,span=s.sectionSpan??1;
  const pc=Math.max(0,ctx.phaseCycles??cycle),section=Math.floor(pc/span),part=pc%span;
  const kinds=sectionKinds(seed,phase,section,ctx.previous),kind=kinds[section]!;
  const local=phase==="complete"?section-COMPLETE_OPENING.length:section;
  const arc=local<0?0:Math.floor(local/ARC_LENGTH),slot=local<0?-1:local%ARC_LENGTH;
  const effective:MusicPhase=phase==="complete"&&section>=COMPLETE_OPENING.length?"idle":phase;
  // Caution holds its key: tension stays put rather than travelling.
  const entry=ctx.keyArea??0,keyArea=entry+(effective==="caution"?0:arc);
  if(s.strategy==="orbital"){
    const area=phase==="complete"&&section===0?0:entry+Math.floor(pc/ORBIT.cyclesPerDrone);
    const [drone,set]=ORBIT.drones[((area%ORBIT.drones.length)+ORBIT.drones.length)%ORBIT.drones.length]!;
    const exitArea=phase==="complete"&&section===0?0:entry+Math.floor((pc+1)/ORBIT.cyclesPerDrone);
    const phrases=s.form.map((_,k)=>{
      const interval=ORBIT.dyads[(k+cycle)%ORBIT.dyads.length]!,safe=phase==="caution"&&interval>=6?interval-4:interval;
      const lower=mod12(4+set+2*((drone>>1)%3)),chord:Chord=[drone,lower,mod12(lower+safe)];
      // Quiet sections thin Orbit further: fewer pings, a later pad.
      const e=SECTION_ENERGY[kind],pad=KIND_PLAN[kind].masks[k]!.includes("P")&&!(k===1&&e<3)&&!(e<=1&&k<2);
      const mask=(pad?"P":"")+"B"+(e<=1&&k%2===1?"":"L");
      return {mask,op:"state" as Op,bars:Array.from({length:s.phraseBars},()=>({chord})),drums:"none" as const,hats16:0,final:k===s.form.length-1};
    });
    return {id,kind,energy:SECTION_ENERGY[kind],phase:effective,section,part,arc,slot,keyArea:area,keyShift:drone,exitKeyArea:exitArea,tonicPc:mod12(s.root+drone),phrases,accentShift:set};
  }
  const A=s.arrangement!,keyShift=keyShiftFor(A.keys,keyArea),plan=KIND_PLAN[kind];
  const lastOfSection=part===span-1;
  const nextShift=keyShiftFor(A.keys,keyArea+1);
  const pivoting=effective!=="caution"&&slot===ARC_LENGTH-1&&lastOfSection&&nextShift!==keyShift;
  const scaleSet=(shift:number)=>new Set(s.scale.map(d=>mod12(d+shift-keyShift)));
  const phrases:PlannedPhrase[]=s.form.map((_,k)=>{
    const pool=effective==="caution"?(k%2?A.pools.pedal:A.pools.away):A.pools[plan.pool];
    let bars:PlannedBar[]=pool[k%pool.length]!.map(h=>({chord:A.harmony[h]!}));
    if(effective==="caution")bars=bars.map(b=>({chord:[0,...b.chord.slice(1)]})); // tonic pedal under moving chords
    const final=k===s.form.length-1&&lastOfSection;
    if(final&&pivoting){
      // Prepare the next key: a chord common to both keys, then the theme's approach chord.
      const by=nextShift-keyShift,next=scaleSet(nextShift),approach=APPROACH[A.approach].map(c=>transposeChord(c,by));
      const pivot=A.harmony.find(c=>c.slice(1).every(p=>next.has(p))&&[5,2,9].includes(mod12(c[1]!-by)));
      const tail=[...(approach.length<2&&pivot?[pivot]:[]),...approach];
      const from=Math.max(0,bars.length-tail.length);
      bars=bars.map((b,i)=>i>=from?{chord:tail[i-from]!,pivot:true}:b);
    }
    if(phase==="complete"&&section===0&&final){
      bars=bars.map((b,i)=>i===bars.length-1?{chord:id==="sherlock_holmes"?[0,0,4,7]:A.harmony[0]!}:b); // Picardy third for Sleuth
    }
    const mask=plan.masks[k]!;
    const drums=!mask.includes("D")?"none":effective==="investigating"||(phase==="complete"&&section===0)?"drive":"half";
    const hats16=drums!=="drive"||effective!=="investigating"?0:kind==="peak"?(k===s.form.length-1?bars.length:0):kind==="build"&&k===s.form.length-1&&lastOfSection?Math.min(2,bars.length):0;
    const op:Op=phase==="complete"&&section===0&&k>=2?"aug":plan.ops[k]!;
    return {mask,op,bars,drums,hats16,final:k===s.form.length-1&&lastOfSection};
  });
  return {id,kind,energy:SECTION_ENERGY[kind],phase:effective,section,part,arc,slot,keyArea,keyShift,exitKeyArea:pivoting?keyArea+1:keyArea,tonicPc:mod12(s.root+keyShift),phrases,accentShift:keyShift};
}

// ---------------------------------------------------------------------------
// Voice leading and melody helpers
// ---------------------------------------------------------------------------
/** Move each pad voice to the nearest chord tone, keep common tones, no crossings. */
function voiceLead(prev:readonly number[],pcs:readonly number[],lo:number,hi:number,count:number):number[]{
  const want=Math.min(count,Math.max(2,pcs.length));
  const options=(target:number)=>{const out:number[]=[];for(let m=lo;m<=hi;m++)if(pcs.includes(mod12(m))&&Math.abs(m-target)<=7)out.push(m);return out};
  let seedVoices=[...prev].sort((a,b)=>a-b);
  if(seedVoices.length===0){const start=lo+Math.round((hi-lo)*.3);seedVoices=Array.from({length:want},(_,i)=>start+i*4)}
  while(seedVoices.length<want)seedVoices.push(Math.min(hi,seedVoices.at(-1)!+4));
  seedVoices=seedVoices.slice(0,want);
  let best:number[]|null=null,bestCost=Infinity;
  const walk=(i:number,acc:number[],cost:number)=>{
    if(cost>=bestCost)return;
    if(i===seedVoices.length){
      const used=new Set(acc.map(mod12));let penalty=0;
      if(used.size<acc.length)penalty+=3;
      if(pcs.length>1&&!used.has(pcs[1]!))penalty+=2.5;
      if(cost+penalty<bestCost){bestCost=cost+penalty;best=[...acc]}
      return;
    }
    for(const m of options(seedVoices[i]!))if(!acc.length||m>acc.at(-1)!)walk(i+1,[...acc,m],cost+Math.abs(m-seedVoices[i]!));
  };
  walk(0,[],0);
  return best??seedVoices.map(v=>{let m=clamp(v,lo,hi);for(let d=0;d<12;d++){if(pcs.includes(mod12(m+d))&&m+d<=hi)return m+d;if(pcs.includes(mod12(m-d))&&m-d>=lo)return m-d}return m});
}
const nearestPc=(target:number,pc:number,lo:number,hi:number)=>{let best=lo,dist=Infinity;for(let m=lo;m<=hi;m++)if(mod12(m)===pc&&Math.abs(m-target)<dist){dist=Math.abs(m-target);best=m}return best};
/** Strong beats land on chord tones; weak beats borrow a chromatic chord tone a semitone away. */
function fitToChord(p:number,chordPcs:readonly number[],strong:boolean,prev:number|null,scalePcs:ReadonlySet<number>):number{
  if(chordPcs.includes(mod12(p)))return p;
  if(strong){
    const dir=prev===null?-1:Math.sign(p-prev)||-1;
    for(let d=1;d<=6;d++){const a=p+d*dir,b=p-d*dir;if(chordPcs.includes(mod12(a)))return a;if(chordPcs.includes(mod12(b)))return b}
    return p;
  }
  for(const d of [1,-1])if(chordPcs.includes(mod12(p+d))&&!scalePcs.has(mod12(p+d)))return p+d;
  return p;
}
const isStrong=(pos:number,meter:number)=>Math.abs(pos-Math.round(pos))<1e-6&&Math.round(pos)%(meter===6?3:2)===0;
const accentFor=(pos:number,meter:number)=>{const q=Math.round(pos*4)/4;if(q%meter===0)return 1;if(isStrong(q,meter))return .9;return Number.isInteger(q)?.82:.72};

type LeadNote={at:number;duration:number;midi:number;strong:boolean;chordPcs:readonly number[];phrase:number;pos:number};

/** Pure deterministic planner; synthesis never changes compositional choices. */
export function planMusic(character:string,seed=1,cycle=0,phase:MusicPhase="idle",ctx:MusicContext={}):MusicEvent[]{
  const plan=planArrangement(character,seed,cycle,phase,ctx);
  const id=plan.id,s=SCORE_BIBLES[id]!,r=new Random(seedFor(seed,id,cycle));
  if(s.strategy==="orbital")return planOrbit(s,plan,r,seed,cycle);
  const A=s.arrangement!,beat=60/s.bpm,barDuration=s.meter*beat,events:MusicEvent[]=[];
  const electronic=s.strategy==="signals"||s.strategy==="pursuit"||s.strategy==="ambient"||s.strategy==="martial";
  const key=plan.keyShift,scalePcs=new Set(s.scale.map(d=>mod12(s.root+key+d)));
  const pitch=(degree:number,oct:number)=>midi(s,degree,oct)+key;
  const caution=plan.phase==="caution",leadOct=A.leadOct-(caution?1:0);
  let bassHome=s.root-12;while(bassHome<28)bassHome+=12;
  let prevBass=bassHome+key,prevPad:number[]=[],padOpen:(MusicEvent|null)[]=[],prevLead:number|null=null,prevCounter:number|null=null;
  const lead:LeadNote[]=[];
  const punchline=A.punchlines?.[((plan.section+(seed>>>0))%A.punchlines.length)];
  let at=0;
  for(let k=0;k<plan.phrases.length;k++){
    const phrase=plan.phrases[k]!,bars=phrase.bars.length,level=s.form[k]!*(.84+.06*plan.energy),mask=phrase.mask;
    const antecedent=k%2===0&&!phrase.final;
    for(let pb=0;pb<bars;pb++){
      const bar=phrase.bars[pb]!,chordPcs=bar.chord.slice(1).map(p=>mod12(p+s.root+key)),bassPc=mod12(bar.chord[0]!+s.root+key);
      const drive=phrase.drums==="drive",pump=drive&&(id==="neuromancer"||id==="the_matrix");
      // Pad: voice-led, held tones tie across the bar line instead of re-attacking.
      if(mask.includes("P")){
        const voices=voiceLead(prevPad,chordPcs,A.pad[0],A.pad[1],plan.energy>=3?3:2);
        const open:(MusicEvent|null)[]=[];
        voices.forEach((m,i)=>{
          const held=padOpen.find(e=>e&&e.midi===m);
          if(held){held.duration=at+barDuration*.96-held.at;open.push(held)}
          else{const e:MusicEvent={at,duration:barDuration*.96,midi:m,gain:level,role:"pad",...(pump?{pump}:{})};events.push(e);open.push(e)}
        });
        padOpen=open;prevPad=voices;
      }else{padOpen=[];}
      // Bass: nearest octave to the previous bass note; caution holds the tonic.
      if(mask.includes("B")){
        const root=nearestPc(prevBass,caution?mod12(s.root+key):bassPc,Math.max(28,bassHome-5),bassHome+9);prevBass=root;
        const floor=Math.max(28,root-6);
        const third=root+mod12((chordPcs[1]??chordPcs[0]!)-root),closing=pb===bars-1&&phrase.final;
        const nextBar=phrase.bars[pb+1]??plan.phrases[k+1]?.bars[0];
        // Walk into the next bass note from a semitone below; the very end lands on the root.
        const approach=nextBar&&pb===bars-1?(caution?root+7:nearestPc(root,mod12(nextBar.chord[0]!+s.root+key-1),floor,floor+11)):root;
        const note=(beatPos:number,len:number,m:number,g=1)=>events.push({at:at+beatPos*beat,duration:beat*len,midi:m,gain:level*g*accentFor(beatPos,s.meter),role:"bass",...(pump?{pump}:{})});
        if(phrase.drums==="none"||plan.energy<=1){
          const walk=pb===bars-1&&!closing;
          if(s.strategy==="crooked")for(let step=0;step<s.meter;step+=2)note(step,.9,walk&&step>0?approach:root,.9);
          else if(walk){note(0,s.meter-1.1,root,.9);note(s.meter-1,.9,approach,.75)}
          else note(0,s.meter*.92,root,.9);
        }else if(phrase.drums==="half"||s.strategy==="ambient"){
          if(s.meter===6){note(0,2.6,root);note(3,2.6,pb===bars-1?approach:root,.85)}
          else{note(0,1.4,root);note(2.5,.9,root,.85);if(drive)note(3.5,.4,pb===bars-1?approach:third,.7)}
        }else if(s.strategy==="signals"||s.strategy==="pursuit"){
          for(let step=0;step<8;step++)note((step+.5)/2,.32,step===7&&pb===bars-1?approach:step%4===3?third:step%4===2?root+12:root);
        }else if(s.strategy==="martial"){
          for(const step of [0,1,2,4,5,6,7])note(step/2,.4,step===7?(pb===bars-1?approach:root+12):root);
        }else if(s.strategy==="crooked"){
          for(let step=0;step<s.meter;step++)note(step,.32,step%2&&!closing?third:root,step%2?.8:1);
        }else{
          note(0,1.6,root);if(level>.65)note(s.meter/2,.8,pb===bars-1?approach:third,.78);
        }
      }
      // Lead (or the counter, when the theme is handed to it).
      const leadOn=mask.includes("L")&&phrase.op!=="rest",handoff=!mask.includes("L")&&mask.includes("C")&&phrase.op!=="rest";
      if(leadOn||handoff){
        const op=phrase.op,cadenceBar=pb===bars-1,answerBar=!cadenceBar&&pb>=Math.ceil(bars/2);
        let motif:readonly number[]=op==="motifB"?A.motifB:op==="answer"&&!answerBar?s.answer:answerBar?s.answer:s.motif;
        let rhythm:readonly number[]=op==="motifB"&&!answerBar?A.rhythmB:s.rhythm;
        if(op==="inv"){const m0=motif[0]!;motif=motif.map(d=>2*m0-d)}
        if(op==="seq")motif=motif.map(d=>d+Math.min(pb,2));
        if(op==="aug")rhythm=rhythm.map(x=>x*2);
        if(answerBar)rhythm=[...rhythm.slice(1),rhythm[0]!];
        const limit=op==="frag"?3:Infinity;
        const notes:{pos:number;len:number;degree:number}[]=[];
        let cadStart=s.meter;
        if(cadenceBar){
          const lens=s.meter===6?[1,1,3]:[.5,.5,2],total=lens.reduce((a,b)=>a+b,0);cadStart=s.meter-total;
          const cad=[...s.cadence];cad[cad.length-1]=antecedent?4:0;
          let p=cadStart;cad.forEach((d,i)=>{notes.push({pos:p,len:lens[i]!,degree:d});p+=lens[i]!});
        }
        let pos=k===1&&(op==="state"||op==="answer")&&!cadenceBar?.5:0,i=0;
        const fill:typeof notes=[];
        while(pos<cadStart-.2&&i<limit){const len=rhythm[i%rhythm.length]!;fill.push({pos,len:Math.min(len,cadStart-pos),degree:motif[i%motif.length]!});pos+=len;i++}
        for(const n of [...fill,...notes]){
          let degree=n.degree;
          const isCadence=cadenceBar&&n.pos>=cadStart;
          if(cycle>0&&!isCadence&&r.chance(.18))degree+=r.pick([-1,1]);
          const stopTime=(s.strategy==="martial"&&pb%2===1&&n.pos>s.meter-1&&!isCadence)||(s.strategy==="crooked"&&cadenceBar&&n.pos>=s.meter-.5);
          if(stopTime)continue;
          if(s.strategy==="ambient"&&!isCadence&&fill.indexOf(n)%2===1)continue;
          if(!electronic&&!isCadence&&!r.chance(caution?.55:plan.phase==="investigating"?.9:.76))continue;
          let m=pitch(degree,leadOct);if(m>=76&&k!==2)m-=12;
          if(handoff){const [lo,hi]=A.counter;while(m>hi)m-=12;while(m<lo)m+=12}
          const strong=isStrong(n.pos,s.meter);
          m=fitToChord(m,chordPcs,strong,prevLead,scalePcs);prevLead=m;
          if(!handoff)lead.push({at:at+n.pos*beat,duration:beat*n.len*.82,midi:m,strong,chordPcs,phrase:k,pos:n.pos});
          else events.push({at:at+n.pos*beat,duration:beat*n.len*.82,midi:m,gain:level*.7*accentFor(n.pos,s.meter),role:"counter"});
        }
        // Ironclad fill and Rascal punchline: once per section, on its final bar.
        if(cadenceBar&&phrase.final&&mask.includes("D")&&s.strategy==="martial")
          for(let step=0;step<4;step++)events.push({at:at+beat*(3+step/4),duration:beat*.12,midi:fitToChord(pitch(step%2?0:4,leadOct),chordPcs,false,null,scalePcs),gain:level*.6,role:"lead"});
      }
      if(s.strategy==="crooked"&&pb===bars-1&&phrase.final&&punchline)
        for(let step=0;step<4;step++)events.push({at:at+beat*(3+step/4),duration:beat*.18,midi:pitch(punchline[step]!,1),gain:level*.72,role:"counter"});
      // Counter: contrary motion against the lead, chord tones on strong beats.
      const pursuitArc=s.strategy==="pursuit"&&pb%2===0&&mask.includes("C");
      if(pursuitArc){
        const degrees=k===2?[2,4,3,1]:[0,2,1,-1];
        for(let i=0;i<degrees.length;i++){
          const m=fitToChord(pitch(degrees[i]!,2)+12,chordPcs,i%2===0,null,scalePcs);
          events.push({at:at+i*beat,duration:beat*(i===1?1.8:.9),midi:m,gain:level*.5,role:"counter",instrument:"solo-violin"});
        }
      }else if(mask.includes("C")&&mask.includes("L")){
        const [lo,hi]=A.counter,half=s.meter/2;
        for(let q=0;q<s.meter;q+=half){
          const now=lead.filter(l=>l.at>=at+q*beat-1e-9&&l.at<at+(q+half)*beat-1e-9);
          const before=lead.filter(l=>l.at<at+q*beat-1e-9);
          const dir=now.length&&before.length?-Math.sign(now[0]!.midi-before.at(-1)!.midi)||(q?1:-1):(q?1:-1);
          let m:number;
          if(prevCounter===null)m=nearestPc((lo+hi)/2,chordPcs[1]??chordPcs[0]!,lo,hi);
          else{m=prevCounter;let moved=false;for(let d=1;d<=5;d++){const c=prevCounter+d*dir;if(c>=lo&&c<=hi&&chordPcs.includes(mod12(c))){m=c;moved=true;break}}
            if(!moved)for(let d=1;d<=5;d++){const c=prevCounter-d*dir;if(c>=lo&&c<=hi&&chordPcs.includes(mod12(c))){m=c;break}}}
          prevCounter=m;
          events.push({at:at+q*beat,duration:beat*half*.9,midi:m,gain:level*.55*accentFor(q,s.meter),role:"counter"});
        }
      }
      // Drums
      if(phrase.drums!=="none"){
        const half=phrase.drums==="half",hats16=pb>=bars-phrase.hats16;
        for(let p=0;p<s.meter*2;p++)if(s.pulse[p%s.pulse.length]&&(half?p%(s.meter===6?6:4)===0:!(id==="default"&&p%4!==0)))
          events.push({at:at+p*beat/2,duration:beat*(id==="neuromancer"?.2:.12),midi:pitch(0,-2),gain:level*accentFor(p/2,s.meter),role:"pulse",noise:true});
        if(electronic&&!half){
          if(id!=="default")for(const p of [2,6])events.push({at:at+p*beat/2,duration:beat*.22,midi:38,gain:level*.95,role:"pulse",noise:true,drum:"snare"});
          if(hats16)for(let step=1;step<16;step+=2)events.push({at:at+step*beat/4,duration:beat*.07,midi:60,gain:level*(step%4===3?.5:.32),role:"pulse",noise:true,drum:"hat"});
          else for(let p=1;p<8;p+=2)if(p===7||(mask.includes("C")&&(p===3||(plan.energy>=3&&id!=="default"))))events.push({at:at+p*beat/2,duration:beat*.08,midi:60,gain:level*(id==="default"?.45:.6)*(p%4===3?1:.8),role:"pulse",noise:true,drum:"hat"});
        }
        if(s.strategy==="martial"&&!half&&plan.energy>=2)for(const offset of [0,1.5,3])events.push({at:at+offset*beat,duration:beat*.23,midi:pitch(0,-1),gain:level,role:"pulse",noise:true,instrument:"taiko"});
      }
      // Nightgrid's stabs answer the bar when the groove is driving.
      if(s.strategy==="signals"&&drive&&mask.includes("L")&&plan.energy>=2.5&&!(phrase.final&&pb===bars-1))for(const offset of plan.energy>=3&&mask.includes("C")?[.5,2.5]:[2.5])for(const pcx of chordPcs.slice(0,2))
        events.push({at:at+offset*beat,duration:beat*.24,midi:nearestPc(60,pcx,55,67),gain:level*.6,role:"lead"});
      if(mask.includes("A")&&pb===0)events.push({at,duration:barDuration*.9,midi:nearestPc(57,chordPcs[2]??chordPcs[0]!,50,64),gain:level,role:"air",noise:id==="neuromancer"});
      at+=barDuration;
    }
  }
  // Climax: the highest lead note of the cycle belongs to the third phrase.
  const third=lead.filter(l=>l.phrase===2);
  if(third.length){
    const peak=Math.max(...third.map(l=>l.midi));
    const closing=lead.at(-1);
    for(const l of lead)if(l.phrase!==2&&l.midi>=peak&&l!==closing){
      let m=l.midi-1;while(m>peak-13&&!(l.strong?l.chordPcs.includes(mod12(m)):scalePcs.has(mod12(m))||l.chordPcs.includes(mod12(m))))m--;
      l.midi=m;
    }
  }
  for(const l of lead)events.push({at:l.at,duration:l.duration,midi:l.midi,gain:s.form[l.phrase]!*(.84+.06*plan.energy)*accentFor(l.pos,s.meter),role:"lead"});
  return events.sort((a,b)=>a.at-b.at||a.role.localeCompare(b.role)||a.midi-b.midi);
}

/** Deep Orbit breathes across phrases: no regular percussion or continuous melody. */
function planOrbit(s:ThemeScore,plan:ArrangementPlan,r:Random,seed:number,cycle:number):MusicEvent[]{
  const beat=60/s.bpm,phraseLen=s.meter*s.phraseBars*beat,events:MusicEvent[]=[],caution=plan.phase==="caution";
  const tour=Math.floor(cycle/(ORBIT.drones.length*ORBIT.cyclesPerDrone));
  const row=ORBIT.pings[((seed>>>0)+cycle+tour)%ORBIT.pings.length]!;
  const set=ORBIT.drones[((plan.keyArea%ORBIT.drones.length)+ORBIT.drones.length)%ORBIT.drones.length]![1];
  const wt=(degree:number,oct:number)=>s.root+oct*12+set+2*(((degree%6)+6)%6)+12*Math.floor(degree/6);
  const complete=plan.phase==="complete"&&plan.section===0;
  plan.phrases.forEach((phrase,k)=>{
    const start=k*phraseLen,[drone,lo,hi]=phrase.bars[0]!.chord as [number,number,number];
    events.push({at:start,duration:phraseLen*.86,midi:s.root+drone,gain:.35,role:"bass"});
    if(phrase.mask.includes("P")){const low=nearestPc(52,lo,48,59);events.push({at:start+beat,duration:phraseLen*.72,midi:low,gain:.3,role:"pad"},{at:start+beat,duration:phraseLen*.72,midi:low+mod12(hi-lo),gain:.3,role:"pad"})}
    const degree=complete&&k===plan.phrases.length-1?0:row[k]!;
    const oct=(degree<=1?3:2)-(caution?1:0);
    const when=start+beat*(Math.round((2+r.next()*3)*2)/2);
    if(phrase.mask.includes("L")){
      events.push({at:when,duration:.16,midi:wt(degree,oct),gain:.6,role:"lead"});
      if(plan.phase==="investigating"&&plan.energy>=2&&(k%2===0||plan.energy>=3))events.push({at:when+beat,duration:.16,midi:wt(degree,oct),gain:.28,role:"lead"});
    }
    if((cycle%3===0||complete)&&k===2&&!caution&&plan.energy>1){
      const motif=ORBIT.interlude[Math.floor(cycle/3)%ORBIT.interlude.length]!;let cursor=start;
      for(let i=0;i<motif.notes.length;i++){events.push({at:cursor,duration:beat*motif.lengths[i]!*.95,midi:wt(motif.notes[i]!,2),gain:.62,role:"counter"});cursor+=beat*motif.lengths[i]!}
    }
    if(k%2===1&&plan.energy>1)events.push({at:start+beat*5.5,duration:beat*1.8,midi:nearestPc(52,lo,48,60),gain:.25,role:"air"});
  });
  return events.sort((a,b)=>a.at-b.at||a.role.localeCompare(b.role)||a.midi-b.midi);
}

/**
 * A compact, theme-derived acknowledgement layered over the running score.
 * These events carry no analytical meaning and never start audio on their own.
 * `keyShift` keeps the gesture in the key area currently sounding.
 */
export function planMusicalAccent(character:string,accent:MusicalAccent,keyShift=0):MusicEvent[]{
  const s=SCORE_BIBLES[scoreId(character)]!,m=(d:number)=>midi(s,d,1)+keyShift;
  if(accent==="badge"){
    const opening=s.motif[0]??0,middle=s.motif[1]??2;
    return [
      {at:0,duration:.34,midi:m(opening),gain:.28,role:"counter"},
      {at:.2,duration:.42,midi:m(Math.max(opening+1,middle)),gain:.32,role:"lead"},
      {at:.48,duration:.78,midi:m(s.scale.length),gain:.38,role:"lead"},
    ];
  }
  const approach=s.cadence.at(-2)??2;
  return [
    {at:0,duration:.48,midi:m(approach),gain:.22,role:"counter"},
    {at:.3,duration:.72,midi:m(s.scale.length),gain:.3,role:"lead"},
  ];
}

/** Preserve the shared transport grid even when a browser callback arrives late. */
export function musicEventTiming(event:MusicEvent,origin:number,now:number):{at:number;duration:number}|null{
  const at=origin+event.at;
  if(at>=now+.008)return {at,duration:event.duration};
  if((event.role==="pad"||event.role==="air")&&at+event.duration>now+.05)
    return {at:now+.01,duration:at+event.duration-now-.01};
  return null;
}
export function musicCycleDuration(character:string):number{
  const score=SCORE_BIBLES[scoreId(character)]!;
  return 60/score.bpm*score.meter*score.phraseBars*score.form.length;
}
/** Release tail per role, used by renderer and by the concurrency budget test. */
export function musicVoiceRelease(character:string,role:Role):number{return SCORE_BIBLES[scoreId(character)]!.voices[role].release}

export type FlowMusicOptions={context?:BaseAudioContext};
export class FlowMusicEngine {
  private context:BaseAudioContext; private drums:GainNode; private master:GainNode; private mix:GainNode; private wet:GainNode;
  private timer=0; private cursor=0; private cycle=0; private generation=0; private phase:MusicPhase="idle";
  private phaseStartCycle=0; private previousPhase:MusicPhase|undefined; private entryKeyArea=0; private plan:ArrangementPlan|null=null;
  private active=new Map<AudioScheduledSourceNode,AudioNode[]>(); private waves=new Map<Instrument,PeriodicWave>(); private noiseBuffers=new Map<Instrument,AudioBuffer>();
  private stopped=false; private starting=false; private baseSeed:number; private lastAccentAt=-Infinity;
  private id:string; private requestedId:string; private timeline:MusicEvent[]=[]; private timelineDuration=0; private origin=0; private volume:number;
  constructor(character:string,volume:number,seed?:number,options:FlowMusicOptions={}){
    this.context=options.context??new AudioContext();
    this.drums=this.context.createGain();this.master=this.context.createGain();this.mix=this.context.createGain();this.wet=this.context.createGain();
    this.id=scoreId(character);this.requestedId=this.id;this.volume=volume;this.baseSeed=seed??globalThis.crypto.getRandomValues(new Uint32Array(1))[0]!;
    // Gentle glue on the melodic mix only; drums bypass it so the kick cannot pump the whole score.
    const comp=this.context.createDynamicsCompressor();comp.threshold.value=-18;comp.knee.value=12;comp.ratio.value=3;comp.attack.value=.01;comp.release.value=.25;
    const reverb=this.context.createConvolver(),dry=this.context.createGain();
    const frames=Math.floor(this.context.sampleRate*2.4),impulse=this.context.createBuffer(2,frames,this.context.sampleRate),random=new Random(0x51a7cafe);
    for(let channel=0;channel<2;channel++){
      // Noise tail darkened by a one-pole lowpass that closes as the tail decays.
      const data=impulse.getChannelData(channel);let y=0;
      for(let i=0;i<frames;i++){const t=i/frames,c=.85-.75*t,decay=Math.pow(1-t,2.8);y+=c*((random.next()*2-1)-y);data[i]=y*decay*(1+1.2*t)*(i<90?i/90:1)}
    }
    reverb.buffer=impulse;this.wet.gain.value=this.reverbWet();dry.gain.value=.92;
    this.mix.connect(dry);dry.connect(comp);this.mix.connect(reverb);reverb.connect(this.wet);this.wet.connect(comp);comp.connect(this.master);this.drums.connect(this.master);this.master.connect(this.context.destination);this.master.gain.value=0;
  }
  start(){
    if(this.timer||this.stopped||this.starting)return;this.starting=true;
    void (this.context as AudioContext).resume().then(()=>{
      if(this.stopped)return;const now=this.context.currentTime;this.origin=now+.12;this.replan();
      this.master.gain.cancelScheduledValues(now);this.master.gain.setValueAtTime(0,now);this.master.gain.linearRampToValueAtTime(this.target(),this.origin+.7);
      this.timer=window.setInterval(()=>this.schedule(),100);this.starting=false;this.schedule();
    }).catch(()=>{this.starting=false});
  }
  /** Listening review only: schedule a whole performance into an OfflineAudioContext. */
  renderInto(seconds:number){
    this.origin=.12;this.replan();this.master.gain.setValueAtTime(0,0);this.master.gain.linearRampToValueAtTime(this.target(),.82);this.pump(0,seconds);
  }
  setVolume(v:number){this.volume=v;this.hold(this.context.currentTime);this.master.gain.setTargetAtTime(this.target(),this.context.currentTime,.12)}
  /** Phase changes take effect at the next cycle; the long form restarts its arc from there. */
  setPhase(p:MusicPhase){
    if(p===this.phase)return;
    const playing=this.timeline.length>0;
    this.previousPhase=playing?this.phase:undefined;this.phase=p;
    this.phaseStartCycle=playing?this.cycle+1:this.cycle;this.entryKeyArea=playing?this.plan?.exitKeyArea??0:0;
  }
  accent(kind:MusicalAccent){
    if(this.stopped||!this.timer||this.context.state!=="running")return;
    const now=this.context.currentTime;if(now-this.lastAccentAt<1.4)return;this.lastAccentAt=now;
    for(const event of planMusicalAccent(this.id,kind,this.plan?.accentShift??0))this.render(event,now+.045+event.at);
  }
  setCharacter(character:string){
    const next=scoreId(character);this.requestedId=next;const token=++this.generation;if(this.stopped)return;const now=this.context.currentTime;
    if(next===this.id){this.hold(now);this.master.gain.linearRampToValueAtTime(this.target(),now+.3);return}
    this.hold(now);this.master.gain.linearRampToValueAtTime(0,now+.5);
    window.setTimeout(()=>{if(this.stopped||token!==this.generation||next!==this.requestedId)return;this.disposeActive();this.id=next;this.cycle=0;this.phaseStartCycle=0;this.previousPhase=undefined;this.entryKeyArea=0;this.wet.gain.value=this.reverbWet();this.origin=this.context.currentTime+.12;this.replan();this.master.gain.setValueAtTime(0,this.context.currentTime);this.master.gain.linearRampToValueAtTime(this.target(),this.context.currentTime+.75);this.schedule()},540);
  }
  async stop(){if(this.stopped)return;this.stopped=true;++this.generation;window.clearInterval(this.timer);this.timer=0;this.hold(this.context.currentTime);this.master.gain.linearRampToValueAtTime(0,this.context.currentTime+.5);await new Promise(r=>window.setTimeout(r,560));this.disposeActive();await (this.context as AudioContext).close()}
  private target(){return clamp(this.volume,0,100)/100*(SCORE_BIBLES[this.id]!.mixGain??.42)}
  private reverbWet(){return SCORE_BIBLES[this.id]!.reverb??.18}
  private hold(at:number){if(this.master.gain.cancelAndHoldAtTime)this.master.gain.cancelAndHoldAtTime(at);else{const v=this.master.gain.value;this.master.gain.cancelScheduledValues(at);this.master.gain.setValueAtTime(v,at)}}
  private replan(){
    const ctx:MusicContext={phaseCycles:this.cycle-this.phaseStartCycle,previous:this.previousPhase,keyArea:this.entryKeyArea};
    this.plan=planArrangement(this.id,this.baseSeed,this.cycle,this.phase,ctx);
    this.timeline=planMusic(this.id,this.baseSeed,this.cycle,this.phase,ctx);this.timelineDuration=musicCycleDuration(this.id);this.cursor=0;
  }
  private schedule(){const now=this.context.currentTime,horizon=now+1.4;this.pump(now,horizon)}
  private pump(now:number,horizon:number){
    while(!this.stopped){
      if(this.cursor>=this.timeline.length){if(this.origin+this.timelineDuration>horizon)return;this.origin+=this.timelineDuration;++this.cycle;this.replan();continue}
      const event=this.timeline[this.cursor]!,plannedAt=this.origin+event.at;if(plannedAt>horizon)return;
      this.cursor++;
      const timing=musicEventTiming(event,this.origin,now);
      if(timing)this.render(event,timing.at,timing.duration);
    }
  }
  private render(e:MusicEvent,at:number,duration=e.duration){
    const base=SCORE_BIBLES[this.id]!.voices[e.role];
    const spec=e.instrument?{...base,instrument:e.instrument,...(e.instrument==="solo-violin"?{attack:.08,decay:.4,sustain:.8,release:.8,vibrato:.0045}:{} )}:base,level=spec.gain*e.gain;
    if(e.noise&&e.role==="pulse"){
      const drumSpec=e.drum==="snare"?{...spec,instrument:"gated-snare" as const,filter:4000,pan:.18}:e.drum==="hat"?{...spec,instrument:"woodblock" as const,filter:5200,pan:-.2}:spec;
      this.renderPercussion(e,drumSpec,at,level);return}
    // Humanise only sustained beds and the acoustic soloists; grooves stay on the grid.
    if(e.role==="pad"||e.role==="air"||(e.role==="lead"&&(this.id==="sherlock_holmes"||this.id==="full_troll"))){
      const jitter=(new Random(seedFor(this.baseSeed,this.id+e.role+e.midi,Math.floor(e.at*1000)+this.cycle)).next()-.5)*.012;
      at=Math.max(this.context.currentTime+.002,at+jitter);
    }
    const bright=.6+.4*Math.min(1,e.gain);
    if(spec.instrument==="glass-harp"){
      for(const [ratio,gain] of [[1,1],[2.756,.2],[5.404,.06]]){
        const glass=this.context.createOscillator();glass.type="sine";glass.frequency.setValueAtTime(hz(e.midi)*ratio!,at);
        this.wire(glass,spec,at,duration,level*gain!,bright,e.pump);
      }return;
    }
    const osc=this.context.createOscillator();
    if(["synth-pluck","synth-arpeggio","synth-bass","analog-strings","rave-stab"].includes(spec.instrument))osc.type=spec.instrument==="synth-arpeggio"?"square":"sawtooth";
    else if(spec.instrument==="radar-ping")osc.type="sine";
    else osc.setPeriodicWave(this.periodicWave(spec.instrument));
    const frequency=hz(e.midi);osc.frequency.setValueAtTime(frequency,at);
    if(spec.vibrato>0&&duration>.35)osc.detune.setValueCurveAtTime(this.vibratoCurve(spec.vibrato,duration),at,duration);
    this.wire(osc,spec,at,duration,level,bright,e.pump);
    if(["accordion","rave-stab","analog-strings","pub-piano"].includes(spec.instrument)){
      const twin=this.context.createOscillator();
      if(spec.instrument==="accordion"||spec.instrument==="pub-piano")twin.setPeriodicWave(this.periodicWave(spec.instrument));else twin.type="sawtooth";
      twin.frequency.setValueAtTime(frequency,at);
      const detune=spec.instrument==="pub-piano"?12+(e.midi%5)*2:spec.instrument==="accordion"?6:-9;
      twin.detune.setValueAtTime(detune,at);twin.detune.linearRampToValueAtTime(detune*1.3,at+Math.max(.05,duration));
      this.wire(twin,{...spec,pan:-spec.pan},at,duration,level*.32,bright,e.pump);
    }
  }
  /** A real vibrato: ~5.2 Hz, fading in after 250 ms, written to detune in cents. */
  private vibratoCurve(depth:number,duration:number){
    const cents=1200*Math.log2(1+depth),n=Math.min(2048,Math.max(8,Math.ceil(duration*60))),curve=new Float32Array(n);
    for(let i=0;i<n;i++){const t=i/(n-1)*duration,fade=clamp((t-.25)/.35,0,1);curve[i]=cents*fade*Math.sin(2*Math.PI*5.2*t)}
    return curve;
  }
  private periodicWave(instrument:Instrument){
    const cached=this.waves.get(instrument);if(cached)return cached;const partials=this.partials(instrument),real=new Float32Array(partials.length),imag=new Float32Array(partials.length);
    for(let i=1;i<partials.length;i++)imag[i]=partials[i]!;const wave=this.context.createPeriodicWave(real,imag,{disableNormalization:false});this.waves.set(instrument,wave);return wave;
  }
  private partials(instrument:Instrument):readonly number[]{
    const profiles:Record<Instrument,readonly number[]>={
      strings:[0,1,.48,.3,.19,.12,.08,.05],cello:[0,1,.55,.3,.16,.1,.06],piano:[0,1,.62,.34,.2,.11,.07,.04],
      "french-horn":[0,1,.28,.46,.24,.14,.07],"low-brass":[0,1,.38,.52,.25,.12,.06],"solo-violin":[0,1,.58,.37,.24,.16,.1,.06],
      bassoon:[0,1,.2,.55,.16,.32,.08],clarinet:[0,1,.03,.62,.02,.34,.01,.18],choir:[0,1,.35,.18,.3,.12,.16,.07],
      "glass-harmonica":[0,1,.08,.42,.05,.24,.04,.16],harp:[0,1,.5,.26,.14,.08,.04],"electric-cello":[0,1,.52,.28,.2,.13,.08],
      "baritone-guitar":[0,1,.68,.38,.24,.15,.09,.05],"pizzicato-strings":[0,1,.42,.24,.13,.07,.04],"analog-strings":[0,1,.36,.31,.2,.14,.09,.06],
      "synth-bass":[0,1,.74,.24,.12,.06,.03],"gated-snare":[0,1,.5,.32,.2,.13,.08],"string-ostinato":[0,1,.62,.4,.27,.17,.1,.06],
      "organ":[0,1,.6,.32,.24,.14,.08],"pub-piano":[0,1,.7,.32,.24,.13,.06],"bamboo-flute":[0,1,.12,.04,.02],
      "accordion":[0,1,.3,.7,.18,.38,.12,.2],"glass-harp":[0,1,.02,.08],"rave-stab":[0,1,.5,.33,.25],
      "synth-pluck":[0,1,.5,.33,.25],"synth-arpeggio":[0,1,0,.33,0,.2],"electronic-kick":[0,1],"radar-ping":[0,1],"space-drone":[0,1,.08,.3,.02,.12],
      timpani:[0,1,.12,.05],taiko:[0,1,.2,.08],"frame-drum":[0,1,.1,.04],woodblock:[0,1,.35,.16],"bowed-cymbal":[0,1,.18,.31,.12,.24,.1],air:[0,1,.12,.04],
    };return profiles[instrument];
  }
  private renderPercussion(e:MusicEvent,spec:Voice,at:number,level:number){
    if(spec.instrument==="electronic-kick"&&!e.drum){
      const kick=this.context.createOscillator();kick.type="sine";
      kick.frequency.setValueAtTime(155,at);kick.frequency.exponentialRampToValueAtTime(46,at+.11);
      this.wire(kick,{...spec,attack:.003,decay:.08,sustain:.002,release:.1,filter:1800,pan:0},at,.2,(this.id==="default"?.2:.38)*e.gain);return;
    }
    const duration=Math.min(e.duration,spec.instrument==="gated-snare"?.46:spec.instrument==="timpani"||spec.instrument==="taiko"?.32:.12),src=this.context.createBufferSource();src.buffer=this.noiseBuffer(spec.instrument);src.playbackRate.value=.96+new Random(seedFor(this.baseSeed,this.id+e.role,Math.floor(e.at*1000)+this.cycle)).next()*.08;this.wire(src,spec,at,duration,e.drum==="snare"?(this.id==="default"?.08:.17)*e.gain:e.drum==="hat"?(this.id==="default"?.07:.13)*e.gain:level*.2);
    if(["timpani","taiko","frame-drum"].includes(spec.instrument)){const body=this.context.createOscillator();body.type="sine";const base=hz(e.midi);body.frequency.setValueAtTime(base*1.35,at);body.frequency.exponentialRampToValueAtTime(Math.max(35,base*.72),at+duration);this.wire(body,{...spec,attack:.003,decay:.08,sustain:.04,release:.18},at,duration,level*.8)}
  }
  private noiseBuffer(instrument:Instrument){
    const cached=this.noiseBuffers.get(instrument);if(cached)return cached;const frames=Math.ceil(this.context.sampleRate*.6),buffer=this.context.createBuffer(1,frames,this.context.sampleRate),data=buffer.getChannelData(0),r=new Random(seedFor(0x7069766f,instrument,1));
    for(let i=0;i<frames;i++){const t=i/this.context.sampleRate,decay=Math.exp(-t*(instrument==="gated-snare"?7:instrument==="taiko"?12:24));const gate=instrument==="gated-snare"&&t>.34?Math.max(0,1-(t-.34)*30):1;data[i]=(r.next()*2-1)*decay*gate*(instrument==="woodblock"?.18:.42)}this.noiseBuffers.set(instrument,buffer);return buffer;
  }
  private wire(source:AudioScheduledSourceNode,spec:Voice,at:number,duration:number,level:number,bright=1,pump=false){
    const filter=this.context.createBiquadFilter(),env=this.context.createGain(),pan=this.context.createStereoPanner();filter.type=spec.instrument==="woodblock"&&spec.filter>5000?"highpass":"lowpass";filter.frequency.value=spec.filter*bright;pan.pan.value=spec.pan;
    if(["synth-pluck","synth-arpeggio","synth-bass","rave-stab"].includes(spec.instrument)){
      // Capped sweep: bright enough to articulate, never a 10 kHz click on every note.
      filter.Q.value=spec.instrument==="synth-bass"?2:.9;
      filter.frequency.setValueAtTime(Math.min(spec.filter*2.5,5000)*bright,at);
      filter.frequency.exponentialRampToValueAtTime(Math.max(180,spec.filter*.3),at+Math.min(.22,duration));
    }else if(spec.instrument==="analog-strings"){
      filter.frequency.setValueAtTime(spec.filter*.6*bright,at);filter.frequency.linearRampToValueAtTime(spec.filter*1.1*bright,at+Math.max(.3,spec.attack));
    }
    const releaseStart=at+Math.max(.025,duration),peak=Math.min(releaseStart-.012,at+Math.max(.006,Math.min(spec.attack,duration*.3))),decayEnd=Math.min(releaseStart-.006,peak+spec.decay),floor=.0001,sustain=Math.max(.0002,level*spec.sustain);
    env.gain.setValueAtTime(floor,at);env.gain.exponentialRampToValueAtTime(Math.max(.0002,level),peak);env.gain.exponentialRampToValueAtTime(sustain,Math.max(peak+.002,decayEnd));env.gain.setValueAtTime(sustain,releaseStart);
    if(pump){
      // Duck the sustained bed between kick beats in full, drummed phrases only.
      const beat=60/SCORE_BIBLES[this.id]!.bpm;
      for(let t=at+beat;t<releaseStart-.03;t+=beat){env.gain.setValueAtTime(Math.max(.0002,sustain*.55),t);env.gain.exponentialRampToValueAtTime(sustain,t+Math.min(.14,releaseStart-t-.01));}
    }env.gain.exponentialRampToValueAtTime(floor,releaseStart+Math.max(.04,spec.release));
    source.connect(filter);filter.connect(env);env.connect(pan);pan.connect(["electronic-kick","gated-snare","woodblock","timpani","taiko","frame-drum"].includes(spec.instrument)?this.drums:this.mix);const nodes:AudioNode[]=[filter,env,pan];this.active.set(source,nodes);source.addEventListener("ended",()=>{this.active.delete(source);for(const node of nodes)try{node.disconnect()}catch{}},{once:true});source.start(at);source.stop(releaseStart+Math.max(.04,spec.release)+.06);
  }
  private disposeActive(){for(const [source,nodes] of this.active){try{source.stop()}catch{}for(const node of nodes)try{node.disconnect()}catch{}}this.active.clear()}
}
