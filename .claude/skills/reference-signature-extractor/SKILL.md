---
name: reference-signature-extractor
description: Reverse-engineers any reference video (a competitor ad, a viral post, a marketing showcase reel, a motion-graphics piece) into a structured, provenance-tagged "motion signature" document that can drive a from-scratch rebuild in your own brand. Use this whenever the goal is "study this video and help me make something in its style" — it enforces a measure-then-interpret-then-synthesize discipline instead of eyeballing vibes, tags every claim by how it was obtained (deterministic tool vs verified read vs interpretation vs stated rule), separates simple elements you can literally rebuild from complex ones you should only recognize-and-pace-match, and produces a fixed nine-section output (scene spine, pacing curve, caption/text system, color mood, motion language + transitions, hook/narrative structure, sound design, coverage/provenance summary, target-mapping notes) so the resulting doc is directly buildable rather than a vibe-based mood board. Do not use it for simple "what's in this video" summaries — it's specifically for extracting a REBUILDABLE style signature.
---

# Reference Signature Extractor

## What this skill produces

A single markdown document — a **reference motion signature** — that turns a reference
video into a structured, rebuildable spec. It is the opposite of "watch it and vibe-copy
it": every claim in the doc is tagged with *how confident and how obtained* it is, so the
person (or agent) doing the rebuild knows exactly what's solid ground versus interpretation
versus a rule they're choosing to impose.

Use this skill when someone hands you a reference video — a competitor's product ad, a
viral organic post, a template/showcase piece, a motion-graphics explainer — and wants to
build **their own** piece "in that style." The deliverable is the signature doc itself
(and, optionally, the raw measurement artifacts it cites). This skill does not do the
rebuild — it produces the spec the rebuild will be built from.

**Do not use this** for a plain content summary, a transcript, or "what happens in this
video" — that's a different, lighter task. This skill is specifically for the
*measure → interpret → synthesize* discipline below, and it assumes the output feeds a
real production pipeline (an ad, a reel, a template).

---

## The core discipline: measure → interpret → synthesize

Every signature doc is built in three passes, in order, and the passes are never
collapsed or skipped:

1. **Measure.** Run every deterministic tool you have access to against the raw video
   *before* forming any opinion about what it "feels like." Deterministic tools don't get
   tired, don't pattern-match to what they expect to see, and produce numbers you can
   re-check. This pass alone tells you scene boundaries, frame counts, tempo, transient
   timing, and (if you have OCR) literal on-screen text.
2. **Interpret.** Only after the measurements exist, have an agent (or a human) read the
   actual frames and assign semantic meaning — "this is a pricing-reveal beat," "this
   easing feels like a spring overshoot," "this is the brand's climax moment." Interpretation
   is necessary — a hash and a beats-per-minute number don't tell you what a scene *means*
   — but it must be built ON TOP of the measurements, never used to override them, and it
   must be labeled as interpretation.
3. **Synthesize.** Assemble both layers into the fixed nine-section format (below), with
   every single field carrying a provenance tag. Nothing goes in un-tagged. Where two
   measurements or two agent reads disagree, the doc says so explicitly in a "known
   limits" call-out rather than picking one silently.

The single biggest failure mode this discipline exists to prevent: producing a
confident-sounding style doc that is actually just one agent's impressionistic pass, with
no way for the eventual reader to know which parts are load-bearing fact and which are
plausible-sounding guesses. A good signature doc is honest about its own confidence,
section by section, field by field.

---

## The four-tier provenance system

Every factual claim in the output document carries exactly one of these four tags, placed
inline or in a per-section rollup table. Never leave a claim untagged.

### `[measured]` — read off a deterministic tool
The gold-standard tier. Only things a script or library produced, not a human or agent
impression. Typical sources:

- **Scene/shot boundary detection via perceptual hashing (pHash).** Extract frames (ideally
  every frame, not sampled — see the sampling caveat below), hash each at a fixed
  `hash_size` (16 is a good default — higher than the common default of 8, because ad
  content has a lot of near-duplicate frames during slow pans/holds that a coarser hash
  would incorrectly merge), and cluster consecutive frames whose hash distance is below
  threshold into one scene. This gives you exact scene count, exact `t-range` per scene,
  and exact frame spans — all `[measured]`.
- **Pixel-diff motion-energy.** A downscaled frame-to-frame pixel difference computed for
  every consecutive frame pair gives a continuous motion-energy curve (mean/peak per
  scene). This is what tells you a scene is a "quiet hold" versus "constantly drifting"
  even when pHash didn't cut a new scene there.
- **Consecutive-frame velocity reads.** If you have full-framerate extraction (not 1fps
  sampling), you can measure literal px/frame displacement of a tracked element between
  adjacent frames — real velocity, not an inferred "feels fast" guess. This is only
  possible at full framerate; at 1fps sampling you cannot measure velocity, only infer it
  (see `[inferred]` below and the single-frame motion archaeology section).
- **Audio analysis via a spectral/rhythm library (e.g. librosa-class tooling).** BPM,
  beat/downbeat timestamps, onset/transient timestamps with strength values, RMS energy
  curve over time, and per-band frequency energy (sub-bass through highs) are all
  extractable deterministically. Pick a strong-onset threshold (a value like 3.7–4.0 on a
  typical onset-strength scale is a reasonable starting cut for "strong transient" vs.
  background texture) and report both the raw onset count and the "strong" subset.
- **Speech transcription via a deterministic ASR model (e.g. a faster-whisper-class
  tool).** Use this to settle, as fact rather than impression, whether a reference has a
  voiceover at all, and if so what it says and when. A reference with **zero detected
  speech segments** is a `[measured]` fact ("music + SFX only, no VO") — don't leave that
  as an assumption.
- **Deterministic OCR**, when available for the content type, gives you literal on-screen
  text and timing as `[measured]` rather than agent-read.

**Choosing the right measurement layer for the content type — don't default to shot-cut
detection.** Hard-cut detection (a frame-difference threshold looking for sudden jumps)
works great on fast-cut montage content but can badly under-count a soft-transition,
continuous-motion, or kinetic-typography piece — a piece built from slow morphs, pull-backs,
and cross-fades might trip a naive cut detector only a handful of times across a full
minute, which is not the real scene rhythm. When that happens, the correct
`[measured]` backbone is **pHash-based per-frame clustering + OCR + the transient/onset
map**, not cut counting — and the pacing curve should be built from **transient density**,
not from cut density, whenever cuts are sparse or the frame sampling rate is too coarse to
resolve true cut timing (see the 1fps caveat below).

### `[agent-read]` — a verified, deterministic-tool-unavailable read
Used when the thing you need (on-screen text, a color's hex value, a UI label) has no
reliable deterministic extraction path available for this content — e.g. OCR performs
poorly on stylized display type, motion-blurred text, or gradient-filled glyphs, and no
color-sampling pass was run. The discipline that keeps this tier honest:

- **One agent reads the frame(s) and transcribes/estimates.**
- **A second, independent agent re-reads the same frame(s) and either confirms or
  corrects.** Record every correction the verifier makes, per scene, in a structured
  corrections log (a simple per-scene JSON or table is fine) — don't silently overwrite,
  keep the audit trail.
- The final doc reports the **corrected** value and is honest that it is a verified
  estimate, not a sampled/measured value — e.g. a reported hex code should be flagged as
  "plausible against the pixels," not asserted as a sampled color, unless you actually ran
  a pixel-sampling pass.

This tier is strictly a fallback for when deterministic extraction genuinely isn't
available — it is more reliable than a single unverified agent pass, but it is still
weaker evidence than `[measured]`, and the doc must say so.

### `[inferred]` — interpreted labels and felt qualities
Semantic meaning, naming, and "how it feels" judgments that a human or agent forms from
looking at the measured/read data — not directly extractable by any tool, but not
arbitrary either; it should be visibly grounded in the measurements it's built from.
Examples: "this reads as an expo-out ease," "this is the emotional climax of the piece,"
"this scene functions as a section divider." Always label these as interpretation, and
where possible say what evidence they're inferred *from* (e.g. "inferred from 3–5 velocity
samples showing decelerating displacement," not just asserted).

### `[defaulted]` — a stated design rule, not extracted from the source at all
Rules that come from the *rebuild's own* constraints, not from anything observed in the
reference. State these plainly as rules, not as observations. Canonical examples:
- "We replicate the *system* (the caption color-role logic, the casing convention, the
  reveal mechanic) — never the reference's literal on-screen copy." Your rebuild gets your
  own copy poured into the reference's structural pattern.
- "Any watermark/logo belonging to the reference's own brand or platform is
  recognize-only and is never reproduced in the rebuild."
- House copy rules (no filler stock phrases, no AI-writing tells, whatever your own
  brand's copy rules are) belong here too, tagged as defaulted, not as something the
  reference "does."

---

## The replicability tag: `card` vs `graphic` (recognize ≠ replicate)

Every scene in the shot spine gets tagged with how buildable it actually is. This is the
single most load-bearing judgment call in the whole doc, because it tells the eventual
builder where to spend real effort versus where to just match pacing and vibe.

- **`card`** — a scene built from things you can genuinely rebuild with normal design/motion
  tooling: flat UI panels, glassmorphic cards, text layers, SVG shapes, simple icon
  chips, gradient backgrounds, counters, progress arcs, checklists, calendars, chat
  bubbles, input fields. If it's fundamentally shapes + type + simple compositing, it's a
  card, even if it looks polished.
- **`graphic`** — a scene (or an element within an otherwise-`card` scene) that is a
  complex composite, a photoreal/3D render, an AI-generated image, real footage of a
  person, or anything else you cannot practically reproduce yourself. These are
  **recognize-only**: you note that they exist, note their pacing and role in the
  narrative, and move on — you do NOT attempt to recreate them pixel-for-pixel. A
  talking-head shot, a scattered set of AI-generated influencer photos, a fully rendered
  3D planet/orb, or a curved-cylinder card carousel with true 3D perspective are all
  `graphic`.
- **Mixed scenes are normal and should be tagged as such** — e.g. "card (the panel/text
  layer) with a graphic element inside it (the 3D-rendered orb in the background)." Don't
  force a whole scene into one bucket if only part of it is complex.

Roll this up into a coverage statement: out of N total scenes, how many are `card` (fully
replicable), how many are `graphic`/recognize-only, and — the useful insight — often the
*majority* of a polished-looking reference turns out to be flat, replicable design work,
with only a small handful of genuinely complex elements. Naming that ratio explicitly is
one of the most useful outputs of the whole exercise, because it tells the rebuild team
where 90% of their effort should actually go.

---

## Full-coverage rule

**Every scene the measurement pass found must appear in the shot spine — none dropped,
none silently merged away.** If two adjacent pHash "scenes" are actually a few frames of
transition smear belonging to one transition rather than independent content, say so
explicitly (tag them as e.g. "transition smear, belongs to Transition N") rather than
quietly deleting them from the table. State the final coverage count in the doc itself:
"11/11 scenes represented" or "61/61 scenes represented." A signature doc that silently
drops scenes is not trustworthy as an input to a rebuild.

---

## The nine-section output format

Produce the signature as one markdown document with exactly these nine sections, in this
order. Every section states its provenance mix (which tags dominate it) either inline per
field or in a small rollup at the top/bottom of the section.

### 1. Scene / shot spine
A table: scene number, t-range, frame span (if available), measured motion energy
(mean/peak), an `[inferred]` semantic-type label, and the `card`/`graphic` replicability
tag (with caveats for mixed scenes). Close with the coverage statement (see above).

### 2. Pacing curve
The measured cadence (scenes-per-second or seconds-per-scene), the music tempo if there is
a score, and — the more important number — the **transient/onset density curve** broken
into even time windows (e.g. every 5 seconds): onset count, a qualitative energy label,
and which narrative beat occupies that window. Explicitly check whether scene **boundaries
land on strong onsets** (a well-produced reference usually cuts on the beat; note the
onset strength at each major boundary). Call out any deliberate "silence" or "hold"
stretches where the visual carries the scene on motion alone with no discrete audio hits —
these are usually intentional breathing room, not gaps in the data. If the piece has a
single climactic moment, determine whether it's a percussive hit or a **sustained
riser/swell** (a slow-building non-transient loudness peak) — these require different
rebuild treatment (a hit wants a cut on-frame; a swell wants a slow mask/transition timed
to the loudness peak, not a single onset frame).

### 3. Caption / text system
Not the literal words — the **system**: casing convention (sentence case vs Title Case vs
ALL CAPS and where each is used), color-role logic (which color means "setup clause" vs
"payoff/emphasis clause" vs "muted sublabel," with `[agent-read]` hex estimates and
`[inferred]` role labels), the signature reveal devices (two-tone word-swap, typewriter
caret, streaming/wipe reveal, count-up number tickers synced to a drawing progress arc,
whatever the reference actually does), placement conventions (alignment, vertical
position, density — one line per card vs. paragraph blocks), and — always — the
`[defaulted]` rule that you replicate the *system*, never the literal on-screen strings.

### 4. Color mood
The palette as observed: base field color(s), accent color(s) and where they're reserved
(often a single accent color is saved exclusively for one emotional beat — name that
reservation rule explicitly if you find it), any "inverse moment" (a hard flip to the
opposite of the dominant light/dark mode, often used for the end card or CTA), and the
overall texture/atmosphere layer (grain, vignette, blur/glow, glassmorphism, gradient
mesh, whatever's actually there). All hex values are `[agent-read]` estimates unless you
ran an actual pixel-sampling pass — say so.

### 5. Motion language + transition mechanics
List the recurring motion **devices** in order of how signature/frequent they are (e.g.
"slide-up panel reveal with ease-out settle," "camera pull-back with parallax depth
mismatch," "spring-overshoot chip entrance with a long micro-drift tail," "count-up
numbers synced to a drawing progress arc"). Then a dedicated table of **every transition**
between scenes: boundary, named mechanic (cut, morph, whip, iris, mask-carry, etc.),
duration in frames, and key measured numbers (velocity peak, where it lands relative to
the boundary). Close with a one-line "headline insight" about the connective tissue of the
whole piece — is it lateral whips? Scale-and-occlusion? A single recurring brand shape
carried across multiple transitions as the transition device itself? This synthesis line
is often the single most useful sentence in the whole document for a rebuild team, because
it tells them the *grammar*, not just the inventory, of the reference's motion.

### 6. Hook / title / narrative structure
The beat-by-beat arc, `[measured]` from scene order plus `[agent-read]`/`[measured]` text,
with `[inferred]` beat labels (hook, product reveal, demo, proof/montage, climax,
sign-off, etc.). State the narrative **pattern** explicitly — is this problem-agitate-payoff
with a numeric proof spine? Is it a pure "show, don't tell" aesthetic-competence piece with
zero value-prop copy? Naming the narrative skeleton (not the literal beats) is what makes
this section reusable for a different product's story.

### 7. Sound-design signature
Tempo, character (tonal vs noisy, bass-forward vs bright, percussive ratio, spectral
centroid if you have it), transient density and where it's front-loaded or back-loaded,
any deliberate silence stretch, how cuts align to hits, and how the climax and outro are
scored. Close with a **sourcing brief** — `[inferred]` — that tells whoever is picking or
composing YOUR track what target BPM range, transient density pattern, and climax
character (hit vs. swell) to aim for, so your own track's real analysis can later be
mapped onto this same structure.

### 8. Coverage + provenance summary
Two things: (a) the scene+transition coverage statement (N/N represented, nothing
dropped), and (b) a rollup table — one row per major field/section, columns for
measured/agent-read/inferred/defaulted — showing at a glance which parts of the doc rest
on hard data and which rest on interpretation. Follow it with an explicit **known-limits**
list: sampling caveats (e.g. "text is agent-read, not tool-OCR, because OCR was
unavailable for this content" or "frame sampling was 1fps, so cut-density is not a
reliable energy signal — treat the audio transient curve as the real one"), any
unresolved micro-disputes between two reads (state both, state which is more likely
authoritative and why, don't silently pick one), and any measurement that's an
extrapolation rather than a full read (e.g. "duration includes ~3 extrapolated frames
beyond the last frame actually available").

### 9. Target-mapping notes (your own rebuild)
The one section that's explicitly forward-looking rather than descriptive of the
reference. State: what you're building, target length/format, the locked emotional target
(one sentence — what should the viewer feel/do at the end), how the reference's
proportional structure (not its absolute numbers) maps onto your own track/copy/brand once
those are locked, which `[defaulted]` design rules apply (no copying literal reference
strings, no reproducing the reference's own brand marks, your own house copy rules), and —
often the most actionable line in the whole doc — a **build-order implication**: if the
reference's climax turns out to hinge on one recurring shape/element (a logo mark that
serves as the transition device across three separate boundaries, for instance), that
element must be designed FIRST in your own build, because it isn't a decoration, it's
structural.

---

## Supplementary technique: single-frame motion archaeology

When your budget or the source only allows **sparse frame sampling** (commonly 1
frame-per-second, versus full-framerate extraction), you lose the ability to measure
literal velocities from consecutive-frame pixel diffs. You are not, however, stuck with
zero motion information — a trained frame-reader can recover strong motion *signals* from
a single still frame by looking for specific artifact classes. Treat all of the following
as `[inferred]`, never `[measured]`, but they are real, checkable, reusable signals:

- **Two-tone / partial-opacity text.** If one clause of an on-screen sentence is rendered
  at full contrast and the next clause is rendered in a washed-out, lower-contrast tone,
  that is a strong signal you've caught a staggered reveal mid-animation, not a static
  design choice — read it as "the second clause is fading/typing in."
- **Cropped or off-frame glyphs.** Text that is cut off at the left or right frame edge
  (a word missing its first few letters, for instance) tells you the whole text block is
  sliding across the frame — you caught it mid-slide, not centered by design.
  Cross-referencing this against the OCR fragment (which will show the same partial word)
  confirms the read.
- **Ghosted / duplicate content behind the primary layer.** A second, blurred or
  low-opacity copy of upcoming or departing content visible behind the sharp foreground
  layer signals a crossfade or a content-cycling carousel caught mid-transition.
- **Motion blur or rack-focus blur on specific elements.** Deliberate blur that's confined
  to one element while the rest of the frame is crisp (e.g. a background UI mockup fully
  out of focus while a headline stays sharp) signals either an incoming/outgoing
  focus-pull, or a deliberate depth cue separating a static text layer from an animating
  background layer.
- **Blinking-cursor / caret position.** A visible text-input caret positioned mid-string
  (not at the end of a finished word) confirms an in-progress typewriter animation, and its
  position relative to the visible text tells you the relative typing progress at that
  timestamp.
- **Retro/pixel cursor position relative to a target control.** A visible pointer icon
  positioned near-but-not-on a button, versus directly overlapping it, tells you whether
  you caught the frame before or during a click action.
- **Mid-word color gradients.** A single word or short phrase rendered with a visible
  left-to-right color gradient (rather than a flat single color) usually signals a
  color-wipe or shimmer reveal sweeping across the text, frozen at whatever point the
  gradient boundary sits.

None of these substitute for real measured velocity when full-framerate extraction is
available — always prefer the deterministic pixel-diff/consecutive-frame approach from the
`[measured]` tier when you can get it. But when only sparse frames exist, this checklist
turns "I can't tell what's moving" into a systematic, reusable read, and it should be
applied consistently across every scene rather than ad hoc on a few.

**A related, genuinely useful auxiliary artifact** (not one of the nine sections, but worth
producing alongside them if the underlying pass extracted dense per-frame OCR/transcript
data): a flat, deduplicated, timestamp-indexed raw-text appendix — every unique on-screen
text fragment and every transcript line, in timestamp order, one per line, with no prose
around it. This is not part of the signature doc's narrative sections, but it's cheap to
produce from the same extraction pass and makes the raw evidence trivially grep-able later
if someone needs to re-verify a specific claim without re-reading every frame.

---

## Worked micro-example (fully fictional, for illustration only)

Suppose the reference is a 20-second showcase ad for a fictional "CloudPilot" SaaS
dashboard, produced by a fictional template studio. A pass might yield:

- `[measured]`: pHash at hash_size=16 across all frames found 11 scenes; librosa found
  117 BPM, 41 strong onsets, a sustained riser (not a drum hit) at the loudness peak;
  faster-whisper found zero speech segments (music + SFX only).
- `[agent-read]`: on-screen headline "Smart Control" in an off-white/ice tone, verified by
  a second agent pass; a cyan accent color reserved for the second line of a two-line
  greeting.
- `[inferred]`: the climax transition (a four-point star aperture that closes over the UI)
  is the piece's brand mark and is reused as the literal transition device across the next
  two scene boundaries — meaning in your OWN rebuild, your equivalent brand shape needs to
  be designed before anything else, because it's structural, not decorative.
- `[defaulted]`: your rebuild never uses "CloudPilot"'s copy or logo; your own product's
  name and copy get poured into the same header-stack/two-tone system.

This is illustrative shorthand — a real signature doc fills out all nine sections at the
depth shown above, not a three-bullet summary.

---

## Checklist before calling a signature doc done

- [ ] Every deterministic tool available for this content type actually ran (scene
      detection, motion-energy, audio analysis, transcription, OCR) — not skipped in favor
      of a pure agent eyeball pass.
- [ ] Every scene the measurement layer found appears in the shot spine; coverage count is
      stated explicitly (N/N).
- [ ] Every scene has a `card`/`graphic` replicability tag, with mixed scenes noted as such.
- [ ] Every field in every section carries a provenance tag, inline or via a section rollup.
- [ ] The pacing section uses transient density (not raw cut count) as the energy curve
      whenever cuts are sparse or frame sampling is coarse.
- [ ] Any agent-read text or color went through an independent second-agent verification
      pass, with corrections logged.
- [ ] Disagreements between two reads are stated explicitly, not silently resolved.
- [ ] Section 9 (target-mapping) is filled in with YOUR actual target, not left as a
      generic placeholder, once the rebuild's own track/copy/brand are locked.
- [ ] No reference-owned literal copy, logo, or watermark is treated as reproducible —
      only as recognize-and-pace-match.
