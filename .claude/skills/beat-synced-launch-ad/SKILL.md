---
name: beat-synced-launch-ad
description: Guides building a music-driven, beat-synced launch or promo video (a quick-cut product reveal, hype reel, or brand film) whose motion and sound design are locked to a track's REAL extracted timing rather than a rounded BPM grid. Covers librosa-based beat/downbeat/onset/vocal-phrase extraction, why real tracks drift from a uniform grid, anticipation/pre-roll timing, layer-mapping rules (vocal→text, kick/bass→scale-punch, snare→card accents, hi-hat→micro-motion, melody→drift/color), hold-duration rules, easing/overshoot curves, sound-design rationing principles, footage-variety discipline, a max-quality render pipeline (PNG frames, ProRes 10-bit master, optional grade pass, AI upscale), a fast verify loop, and the common pitfalls that make beat-synced motion read as a robotic "animated PowerPoint" instead of something that feels alive. Use this skill whenever asked to build, edit, or polish a beat-synced advertisement, launch video, product reveal, hype montage, or any short-form video where motion and SFX need to feel genuinely locked to a music track.
---

# Beat-Synced Launch Ad Playbook

## When to use this skill

Use this whenever the task is a **music-driven, beat-synced promotional video** — a product
launch film, a quick-cut product-reveal ad, a hype montage, a feature-recap video — where the brief
is "cut to the music" and the sound design + beat-locked motion need to carry the energy (often
with no voiceover at all). This applies whether you're building in Remotion, After Effects,
Premiere, or any other timeline tool; the method is timeline-agnostic even though the reference
implementation below uses Remotion/React + librosa + ffmpeg.

**The core insight this skill exists to encode:** real music is not metronomic. A track's tempo
drifts by fractions of a beat across a section, vocals sit off the metronomic grid, and a
uniform "every N frames" animation grid falls audibly/visibly off the music by the end of a
section. The fix is to extract **ground-truth timing from the actual audio** and drive every
animation off those real event frames — never off a rounded BPM calculation alone.

---

## 0. The shape that works

Steal a reference's **format, motion language, and pacing** — tell your own real story/product on
top of it. If the brief calls for music + SFX only (no VO), the **sound design + beat-locked
motion IS the dopamine engine**, so it has to carry 100% of the energy. If you're reverse-
engineering a reference video, do it with discipline: measure → interpret → synthesize, tag the
provenance of every timing/design decision, cover every scene, and distinguish "recognize this
technique" from "replicate this technique" so you don't cargo-cult details that don't serve your
piece.

The classic envelope that reads as a satisfying arc: **build → payoff → HOLD → re-build → climax
→ hard-cut.** Front-load rising energy, let the middle breathe (this is usually where a montage
rides the music alone with no extra hits), then land one clean payoff moment, rebuild tension a
second time, hit a bigger climax, and cut hard on the button — don't fade.

---

## 1. Music-driven timing — the core system

This is the thing that makes a beat-synced edit feel alive instead of templated.

### 1.1 Extract ground truth from the real audio

Don't guess the tempo and build a grid from it. Extract real timing data:

- Run **librosa** (or an equivalent audio-analysis library) on the actual track to produce a
  timing map with, at minimum:
  - `beat_times_s` — every detected beat (not just the downbeats)
  - `downbeat_times_s` — the bar-starting beat
  - `onset_times_s` — every transient/percussive hit, including ones that aren't on the beat grid
  - `tempo_bpm` — the estimated tempo (useful for the math below, not as the source of truth for
    animation timing)
  - loudest/quietest points (a rough energy envelope) so intensity can scale with the track
- If there's a vocal or lyric line, get **word/syllable-level vocal-onset timing** — a
  synced-lyrics/lyrics-timing API (e.g. an LRC-format synced-lyrics source) or manual waveform
  reading both work. Store this as a separate `VOCAL_F` (vocal-onset frames) list — text
  animation should be driven by this, not by the drum grid.
- Convert every one of these second-based timestamps to **frame numbers** at your project's fps
  and store them as named constants (e.g. `DOWNBEATS_F`, `BEAT_TIMES_F`, `VOCAL_F`, `ONSETS_F`).
  This becomes the single source of truth every animation keys off.

### 1.2 Never drive off a rounded grid

**The failure mode:** compute `frames_per_beat = fps * 60 / bpm`, round it to a whole number, and
animate on `downbeat_frame + n * rounded_period`. This drifts. Example from a real 132.5 BPM
track at 30fps: `frames_per_beat = 30*60/132.5 = 13.58`, i.e. **not a whole number**. Rounding to
14 accumulates ~0.4 frames of error per beat (~1.7 frames per bar), and a real track additionally
stretches/compresses slightly bar to bar (one analyzed section drifted its downbeat by up to
~0.2s across three bars) — a fixed-period grid can land **up to 3 frames off the real beat**
inside a single section.

**The fix:** always anchor keyframes to the *detected* per-beat/onset/vocal timestamps from step
1.1, never to `start + round(period) * n`. Build a weighted "pulse" list from the real beat
frames if you want musical emphasis — e.g. downbeat weight 1.0, beat 3 weight 0.75, beats 2 & 4
weight 0.55 — resetting the weighting at every real detected downbeat (not at a computed one).

### 1.3 The "everything dances" layer

Build one low-level function that makes every on-screen element bounce/tilt/scale on every real
pulse, so nothing on screen is ever perfectly static:

- On every pulse: a small pre-lift **just before** the beat, the "drop" **peaks exactly on the
  beat frame** (not one frame after), then a rebound and settle. Pair a scale-pop with an
  alternating small tilt/rotation so consecutive pulses don't look identical.
- Scale the amplitude of this by (a) the track's energy envelope at that timestamp and (b) the
  pulse's weight from 1.2, so quiet sections dance gently and hooks dance hard.
- Sum this pulse-response across all currently-relevant pulses **plus** a continuous slow "idle
  bed" (see 1.4) so the frame is never frozen even between hits.
- Apply relative to each element's local timeline (e.g. inside a `<Sequence>` with its own
  `from`/`localFrame` offset) so the dance stays locked to the real global grid regardless of
  when an element enters.

### 1.4 The two-tier motion system

- **Continuous idle bed** — every visible element gets a low-amplitude, always-running motion:
  a 1–2px parallax bob, a breathing ±1.5% scale, a ±0.4° rotation, driven by a sine wave at the
  beat period. This runs for the element's entire on-screen lifetime.
- **Discrete events** — pops, whips, punches, entrances, exits — ride on top of the idle bed and
  are keyed to real event frames from 1.1.

Motion is continuous; events are punctuation on top of it. An element that only moves during its
"big" hit and sits dead the rest of the time reads as templated.

### 1.5 Layer mapping — map to musical LAYERS, not "the beat"

A track is several simultaneous signals. Assign each visual channel to a *different* musical
channel so something is always responding, but never everything at once:

| Musical layer | Visual response |
|---|---|
| **Vocal phrase / syllable** | Headline / caption TEXT. Primary channel, carries meaning — moves least often but most decisively. New line pops on the first syllable; within a held line, individual words/letters get ±2px jitter or ±2% scale on accented syllables. **Land hit words on the vocal onset frame, never the nearest drum beat.** |
| **Vocal pause / breath / dropped beat** | CLEAR & HOLD. Silence is the exit cue — see 1.7. Never pop a new element during a genuine pause (except a deliberate one-off stinger). |
| **Kick / bass (low-freq, downbeats)** | Weight & scale-punch: global scale-punch on the hero element/comp (dip → hit → settle, ~7 frames, easeOutBack), a shadow/glow bloom, a 1–3px whole-frame shake, or a brightness pulse. If the track is bass-forward, this is where the "money" hits go — reserve for 1–3 per bar, not every beat. |
| **Snare / backbeat (beats 2 & 4)** | UI card entrances & accents — cards enter/switch/swap on the backbeat so they don't fight the bass punches; existing cards get a quick nudge, edge-highlight flash, or underline sweep. Snare carries texture, not the main entrance. |
| **Hi-hat / 16th subdivision** | Continuous micro-motion & parallax only — never an entrance. Perpetual parallax (foreground/background drifting at different rates), 1–2px card bob, subtle rotation, shimmer/opacity flicker, incrementing ticker numbers. This is the layer that delivers "moving the whole way" between big hits. |
| **Melody / sustained notes / vocal runs** | Path, drift & color — slow continuous moves riding the sustain: a lazy pan, a gradient/hue shift, a glow pulse, a slow rotation. Melodic contour maps to direction (rising melody → opening/upward motion, falling → settle). |
| **Reverb tails / risers / FX** | Follow-through & pre-roll — let a fly-away's motion-trail and a card's residual drift decay across a reverb tail so transitions dissolve musically; use risers as anticipation fuel (build scale/blur creep across the riser, release on the drop). |

**The fluidity rule, operationalized:** on any given beat, pick exactly one (max two) lead layers
to hit hard — whichever musical element is loudest right then — plus the ever-present idle bed.
Never fire a headline-pop + card-enter + bass-punch + color-flash all on the same frame; that
flattens the accent and reads robotic. Rotate which layer "answers" from phrase to phrase; let
density rise into hooks and thin into pauses/verses.

### 1.6 Anticipation / pre-roll — Rule #1

Begin the wind-up **2–4 frames before** the target transient so the strike frame lands exactly
on the sound. A move that *starts* on the beat reads late, because the eye registers arrival, not
departure. Canonical scale-punch recipe: scale 1.0 at (beat − 3f), dip to 0.94 at (beat − 1f), hit
1.08 at (beat + 0f), settle to 1.0 by (beat + 7f). The pre-dip is what anchors the motion to the
music.

### 1.7 The exit-into-silence mechanic

Silence is an event you animate to — it's the EXIT cue, not dead air:

- The moment before a rest/pause: whip the current content OUT (ease-in, 4–6 frames) so it's
  mid-flight-away *during* the silence and fully gone by the time the next phrase's downbeat
  hits.
- Hold the empty frame for 4–8 frames — don't fill it. The empty beat is the release; cramming a
  transition into it kills the exact effect a pause is there to create.
- Time the next line's/element's arrival to the first syllable or transient *after* the rest, not
  to a bar-line or round number.
- This exit(silence)/entrance(next onset) alternation is a "duet" between audio and visual — the
  two take turns rather than moving simultaneously.

### 1.8 Structural cadence rules

- **One structural move per bar.** Exactly one full entrance, exit, or replacement per bar (~54
  frames at 132.5 BPM/30fps); everything else that bar is micro-motion. Major changes land on the
  downbeat (beat 1 / kick); smaller texture changes land on the backbeat (beats 2 & 4 / snare).
  More than one full replacement per bar reads as strobing.
- **Don't hit every beat; skip the predictable ones.** Put the big hit on the downbeat and roughly
  every other strong beat, leaving gaps carried only by micro-motion. Rotate which layer answers
  each beat across a phrase (e.g. beat 1 = bass punch, beat 2 = card accent, beat 3 = next text
  line, beat 4 = breath). Occasional syncopation — an off-beat or vocal-push-pull hit — is what
  reads as musical rather than mechanical.
- **Stagger multi-element entrances** by ~2–3 frames per element (a "cascade"), never
  simultaneously — e.g. a 4-word line "types" onto the beat across ~6–8 frames of stagger plus
  each word's own 5–8 frame pop. Keep the whole cascade inside that element's musical slot so the
  last piece still lands before the next beat.
- **Entrance vs. exit asymmetry:** entrances ~5–8 frames, ease-OUT, snappy. Exits ~4–6 frames,
  ease-IN, and *faster* than the entrance — it's leaving a stage, not being read. Overlap
  consecutive elements by 1–3 frames for a "baton pass" flow on fast phrases; reserve a clean,
  full-clear 2–4 frame gap only for a deliberate pause (see 1.7). Overlap = flow, gap =
  punctuation.

### 1.9 Hold-duration rules

Readability gates speed — you can enter and exit fast, but the hold in the middle is
non-negotiable, and holds should be musical multiples of the beat, never arbitrary numbers:

- **1–3 word punch:** 15–21 frames (0.5–0.7s at 30fps) legible hold; can turn over every 1–2
  beats.
- **Headline / product name / CTA:** ~1 bar minimum (~54 frames at 132.5 BPM/30fps) so it survives
  a read *and* lands a punctuation move at its end.
- Snap to musical units: 1 beat (~14f), 2 beats (~27f), or a bar (~54f) — never a round number
  picked independent of tempo.
- If the beat is faster than the text needs to be read, **hold the word** and animate a secondary
  layer (underline, card accent, color shift) on the intervening beats instead of cutting early.
- Run the continuous idle bed (1.4) through the entire hold so nothing goes dead while it's
  on-screen.

### 1.10 Energy-matching, not just time-matching

The *amount* of motion should track the track's dynamics, not just its timing: a hard kick gets a
hard scale-punch with big overshoot; a soft vocal word gets a soft slide with a tiny overshoot.
Density should rise into the hook/climax and thin into pauses/verses. Uniform intensity
everywhere is the flatline that reads as a template regardless of how tight the sync is.

### 1.11 Snap the hit, ease the settle

Musical accents are near-instant transients. The move should arrive fast (a few frames) and then
settle/overshoot *after* the beat. What the eye actually perceives is velocity, not position — so
line up the fastest instant of travel (the steepest part of the motion curve) with the transient,
not just a keyframe's position.

---

## 2. Easing, overshoot, and speed-ramp craft

- **Whip-in / pop-in** (fast start, settle) — `cubic-bezier(0.16, 1, 0.3, 1)` (easeOutExpo): the
  snappiest natural settle for text/elements arriving on a beat. Softer alt: easeOutQuint
  `(0.22, 1, 0.36, 1)`. Gentle UI cards: easeOutCubic `(0.33, 1, 0.68, 1)`. Duration 5–8 frames.
- **Whip-out / fly-away** (gentle start, accelerates out) — `cubic-bezier(0.7, 0, 0.84, 0)`
  (easeInExpo): reads as a launch/escape. Alt: easeInCubic `(0.32, 0, 0.67, 0)`. Use an ease-IN
  family for *all* exits — the acceleration is what makes it read as flying away. Duration 4–6
  frames (shorter than the matching entrance).
- **Overshoot / "click into place"** — easeOutBack `cubic-bezier(0.34, 1.56, 0.64, 1)` (the
  1.56 > 1 is the overshoot past target). The Back-curve overshoot constant is tunable: ~1.0 for
  subtle UI, ~1.7 for a default punchy click, ~2.5–3.0 for a cartoony bass-hit snap.
- **Spring physics** (if your tool has a physically-simulated spring, e.g. Remotion's `spring()`):
  - Snappy pop: stiffness 180–260, damping 12–18, mass 0.6–0.8 — small tasteful overshoot, quick
    settle.
  - Heavy bass thud: mass 1.5–2, moderate damping — lands with weight, one slow recovery.
  - Clean UI with no bounce: `overshootClamping: true` or damping ≥ ~26.
  - Rule of thumb: lower damping = more bounce, higher stiffness = faster, higher mass = heavier
    and more overshoot. Keep spring durations tied to the beat grid from section 1, since springs
    are typically fps-aware.
- **Manual overshoot decay** (if hand-keying instead of using a spring): 120% → 90% → 105% →
  97.5% → 101.25% → 100%, halving the overshoot each bounce, keyframes ~5 frames apart, with an
  "easy ease" at roughly 50% influence for an energetic snap. For a more physically grounded feel,
  scale the wobble by the incoming velocity of the move (bigger velocity in = bigger overshoot
  out = harder-hitting beat reads as a harder-hitting bounce).
- **Scale overshoot to energy:** big overshoot (15–20%) on loud downbeat/bass hits, tiny overshoot
  (2–5%) on soft vocal words. Uniform overshoot on everything is the #1 giveaway that motion was
  automated rather than hand-tuned.
- **Speed-ramp / time-remap S-curve** for a whip between two states over ~10 frames: frames 0–3
  cover ~10% of the distance (slow-in), frames 3–7 cover ~80% (the blast), frames 7–10 cover the
  last ~10% (settle) — this mirrors easeInOutExpo `(0.87, 0, 0.13, 1)`. The velocity graph should
  be a tall, narrow spike centered on the beat. Use this shape for section-change whip-pans or
  zoom-throughs: ramp fast into the transition, slam to normal speed on the downbeat, and pair it
  with a whoosh SFX.
- **Motion blur is mandatory on any fast whip.** If your tool has no native motion blur, fake it:
  (a) stack 2–4 semi-transparent offset copies along the motion vector during the 4–6 fast frames
  (a trail/echo), or (b) apply a directional/box blur whose radius ≈ pixels-moved-this-frame × 0.5,
  ramped on only during the whip frames and off during the hold. Fast + blurred + short reads as
  a "snap"; fast + unblurred reads as a glitch/teleport.
- **Refine velocity, not just position.** If a move feels "off the beat" even though a keyframe
  sits on the beat frame, the *velocity peak* isn't landing there. For an ease-out pop, peak
  velocity is at frame 0 (put frame 0 on the beat). For an overshoot snap, peak velocity is early
  and it recovers past the beat. Pulling an outgoing curve handle long on a final keyframe lets a
  move "linger" musically instead of clipping off abruptly.

---

## 3. Common timing/motion pitfalls (check against these before calling it done)

- **Everything on the downbeat** — firing every layer on beat 1 of every bar (the
  strobe/"animated PowerPoint"/robot look). Fix: one structural move per bar (1.8); distribute the
  rest across layers and off-beats.
- **Fixed frame-grid drift** — hardcoding "every N frames" on a track whose real frames-per-beat
  isn't a whole number accumulates sub-frame error and visibly slips sync by the end of a section.
  Fix: always anchor to detected timestamps (1.1–1.2).
- **Starting the move on the beat** instead of arriving on it — without 2–4 frames of
  anticipation, motion peaks after the sound and feels behind even when it's technically
  frame-accurate.
- **Linear/uniform easing** — the #1 "robot" tell. The same ease on entrance and exit makes them
  feel identical; they need to be asymmetric (ease-out in, ease-in out) and the amount should vary
  with the music's dynamics.
- **Static holds** — freezing an element while it's on-screen kills the "moving with the music"
  feel. Every visible element needs the continuous idle bed (1.4) running underneath it.
- **Filling the pause** — cramming a transition into a deliberate silence kills the release the
  pause exists to create. Treat silence as an exit cue, hold the empty frame, give the next
  element a clean entrance (1.7).
- **Out-reading the viewer** — cutting text faster than it can be read just to hit a fast beat is
  noise, not motion. Enter fast, hold readable (1.9), exit fast, and animate a secondary layer on
  intervening beats if the music demands more turnover than the text can survive.
- **No motion blur on whips** — reads as a teleport/glitch/dropped frame rather than a physical
  move.
- **Overshoot on everything** — delicious in moderation, nauseating everywhere. Reserve big
  overshoot for hero hits; clamp or use no overshoot on supporting UI elements.
- **Mono-layer / raw-amplitude sync** — driving every property off one overall-loudness signal
  makes everything pulse identically and muddy; raw per-frame audio keys jitter mechanically. Fix:
  isolate frequency bands (low → weight, high → shimmer) and smooth/thin the *sustained*
  micro-motion drivers while keeping transient *triggers* sharp.
- **Ignoring song structure** — identical motion energy in a verse and in the hook flatlines the
  piece. Thin/slow in verses and pauses; dense/punchy on the hook or climax; ramp density into
  drops.

---

## 4. Sound design principles

- **One distinct real SFX per cue — never a recurring signature sound.** Every accent in the
  piece should be its own sample; reusing the same "whoosh" or "ding" everywhere reads as a
  template. Pull from a curated, real (not synthesized) SFX library.
- **SFX carry the hook and any recap/checklist moments; a montage section should usually run on
  the music bed alone.** A common winning shape leaves a deliberate multi-second stretch of
  transient silence across a montage — that build-then-payoff shape is itself a retention device.
  Don't fill a montage with extra hits; let the music riser carry it and resolve the tension on
  the peak.
- **Quantize every SFX to the real grid or the mapped vocal frame — never a rounded integer
  interval.** Text pops sit on the voice-onset frame from section 1.1, not the nearest bar
  downbeat.
- **Ration the big accents.** Reserve your biggest impact sounds for the true reveal moment and
  the true peak/payoff moment — usually just two "hero hits" in an entire piece. Everything else
  should be smaller supporting texture.
- **Layer hero hits** — sub (low-end thump) + transient (the click/snap you actually hear as the
  "hit") + tail (a short decay or riser resolution) stacked together reads as a much bigger,
  more produced hit than a single sample.
- **Pre-roll big accents** — a reverse riser or building whir should wind up several beats before
  the hit so the strike lands exactly on the beat/reveal frame, mirroring the anticipation rule
  from section 1.6.
- **Silence is a cue, not an accident.** The rest that follows a key lyric pause or a structural
  breath should get a fly-away "swish" as content exits into it, then *nothing* — do not stack a
  hit into the silence; the empty beat is the point.
- **Vary pitch/tone across a repeated cue type.** If you have a run of similar cues (e.g. a
  sequence of caption pops), pitch-vary them (bright / mid / higher) rather than reusing one
  identical sample, so a repeated cue type still feels hand-tuned. A checklist recap can pitch
  each subsequent confirm tone up a step (a rising, satisfying "ta-da-da-DA" contour) rather than
  repeating the same ding.
- **Front-load energy; follow the same envelope as the visuals:** build → payoff → HOLD →
  re-build → climax → hard-cut.
- **Level-setting (no master limiter available):** keep the music bed at a **constant** level
  (e.g. ~0.58 on a 0–1 scale) so it reads as background with SFX cutting through on top; set an
  SFX bus gain (e.g. ~0.62) and trim individual hero hits for headroom so the summed final file
  lands a couple dB below full scale with zero clipping (a real example: whole-file peak −1.4 to
  −2.5 dB). **Don't duck the music under SFX** — audible ducking dips read as out of place; a
  constant bed plus well-leveled SFX on top reads cleaner.
- **Verify levels with a windowed loudness/peak analysis** (e.g. ffmpeg's `volumedetect` filter
  run over short time windows) so you can see per-section max/mean rather than trusting one
  whole-file number.
- **Gate any paid SFX-generation call behind explicit per-action confirmation** if you're using a
  paid text-to-audio service — don't generate speculative variations and report after the fact;
  confirm the specific cue and prompt first.

---

## 5. Footage / content variety discipline

- **Never recycle the same still or clip**, and avoid leaning on soft, low-energy, half-body
  b-roll as a crutch — repeated or low-energy footage is consistently the biggest visual miss in
  these edits. Every visible slot should show something distinct, in-focus, and ideally real
  (personal, branded, or product footage) rather than generic stock.
- **Draw from a mix of sources**: real personal/brand photos, a cinematic b-roll library (nature,
  city, architecture, abstract/science visuals — whatever fits the brand), and the product's own
  existing content pieces. Genuine, specific footage beats generic stock every time.
- **Build a no-repeat map** across every place footage appears (hero cards, montage snaps, export
  previews, thumbnails, etc.) and check that adjacent moments never share the same subject.
- **Cover-crop consistently** to each slot's aspect ratio (e.g. scale to fill then center-crop)
  so content swaps are asset-only and don't require code/timeline changes.
- **Curate visually before picking** — build a contact-sheet grid of candidate frames/clips and
  eyeball it side by side rather than picking blind from a file list.
- **Don't cut a beat to fix a repeated visual — swap the underlying asset instead.** The timing
  and the content are separate problems; solve a repetition problem by changing what's shown, not
  by changing when it's shown.

---

## 6. Max-quality render pipeline

The dull or artifact-y look of a "normal" export is almost always the **encode**, not the
composition. Steps, in order:

1. **Render frames as PNG, not JPEG.** Many render pipelines default to JPEG-quality frame
   export, which compresses every single frame *before* the video codec even runs. Switching to
   lossless PNG intermediate frames alone removes a lot of visible artifacting.
2. **Master to ProRes 422 HQ, 10-bit** (`yuv422p10le`), not an 8-bit delivery codec. 10-bit kills
   the gradient banding that shows up hardest on dark end-cards and soft/blurred backgrounds. Use
   PCM/uncompressed audio and the correct color space tag (e.g. bt709) at native resolution
   (no unnecessary rescale). This is your pristine master and the only thing you should ever feed
   into a subsequent upscale step. (A smaller-file alternative deliverable: 10-bit H.265 at a low
   CRF, e.g. ~14, `yuv420p10le`.)
3. **Render with the same programmatic bundling/asset resolution your preview uses**, so audio and
   SFX actually make it into the master — a bare CLI render command can silently drop audio tracks
   if it's not pointed at the right asset/public directory.
4. **"Brighter/nicer" is usually a grade pass, not an AI upscale.** A subtle, restrained grade on
   top of the ProRes master (e.g. a modest contrast/saturation/gamma lift — deepen without
   crushing blacks, add a bit of pop to warm tones) can make a huge perceptual difference. Keep
   both a neutral master and the graded version.
5. **AI upscale for a crisp 4K deliverable**, feeding the cleanest possible source (the ProRes
   master, never a compressed H.264 delivery file):
   - Pick a model tuned for clean CG/graphics/text if your source is a screen-recording or motion
     graphics piece (sharp text edges matter); use a general-purpose model with compression
     correction if your source is genuinely compressed/lossy footage.
   - Upscale 2× to reach 4K from a 1080p master; keep the output at the native frame rate.
   - **Turn frame interpolation OFF** — it morphs fast-moving text and beat-synced whips instead
     of preserving them.
   - Output back to ProRes or a high-bitrate H.265 depending on the final delivery need.

---

## 7. Fast verify loop

- **Stills first.** Render a handful of individual frames at the exact frames where key
  events/hits land (bundle assets once, ignore audio) and actually *look* at the pixels before
  claiming a timing fix worked — don't reason from the timing map alone; the render can diverge
  from the plan in ways a spreadsheet won't show.
- **Low-res draft with audio** for a fast end-to-end sanity check of timing feel (small resolution,
  standard codec, but audio present) before committing to a full-quality master render.
- **Full master** only once the draft passes; this is the slow, expensive step (PNG frames +
  ProRes), so don't iterate on it directly.
- **Live studio/preview mode** (if your tool has one) with the *real* asset directory — a
  stripped-down or "empty" asset cache used for fast still renders can 404 hashed audio paths, so
  don't trust audio behavior from that mode; hard-refresh after any edit.
- **Audio verification** via a windowed loudness/peak scan (ffmpeg `volumedetect` or equivalent)
  rather than trusting your ears alone for clipping/level checks.
- **Read the actual rendered output before declaring done.** A timing map or beat chart is a plan,
  not a proof — only the rendered frames/audio are the proof.

---

## 8. Determinism + build hygiene (applies to code-driven pipelines, e.g. Remotion)

- All motion must be **frame-driven and deterministic** — no wall-clock time, no unseeded
  randomness, no argless "current date/time" calls anywhere in the render path. If a still-frame
  render and the full render of the same frame number don't match pixel-for-pixel, something in
  the composition isn't deterministic and needs to be found and fixed.
- Watch for renderer-specific gotchas that flatten effects — e.g. combining a 3D-preserving
  transform with a blur filter on the *same* node can silently flatten 3D depth in some renderers;
  apply the blur to an inner leaf node instead.
- Keep unrelated in-progress work out of a beat-synced-ad commit — stage only the files that
  belong to this edit rather than a blanket "add everything," especially if a shared root/config
  file has unrelated work-in-progress in it.
- Gate any paid generation call (SFX, voice, AI images/video) behind explicit per-action
  confirmation — never generate speculative variants and report after the fact.
- If the deliverable needs a vertical/native-platform cut in addition to a 16:9 master, remember
  that platform-native or trending-audio cuts are typically voice-only/original-audio (baked
  licensed music usually only survives on a direct 16:9/off-platform master) — confirm platform
  audio rules before assuming the same music bed can ship everywhere.
- No render or publish step should happen without an explicit go-ahead at the actual
  publish/delivery point — building and previewing freely is fine, shipping is a separate,
  confirmed step.

---

## 9. Iteration lessons

- **Do a real frame-by-frame motion study of any reference before building from it.** A text-only
  beat-map (a spreadsheet of "cut here, pop there") misses the actual 3D/zoom/transition craft —
  building straight from a beat-map alone is how you end up with something that reads as an
  "animated PowerPoint" instead of a crafted motion piece.
- **"On a beat" is not the same as "with the music."** Sync text and hits to the *voice* and the
  *real* extracted beats — not a rounded grid — or the piece will feel correct on paper and dead
  on screen.
- **Everything should dance** (bounce/tilt on every beat via the idle bed + pulse layer) but must
  still land exactly on the beat; don't let cumulative drift creep in.
- **Variety of real, in-focus footage beats one recycled hero clip every time.** If a cut feels
  repetitive, swap the footage — don't retime the cut to disguise a content problem.
- **Route any named tool/brand mentioned on-screen to your own product**, never a competitor's —
  decide this explicitly at the script stage, not as an afterthought during editing.

---

## Quick numeric reference (example at 132.5 BPM / 30fps — recompute for your actual track)

- 1 beat = `60 / bpm` seconds → at 132.5 BPM: 0.4528s = **13.58 frames** (not a whole number —
  this is exactly why you anchor to real timestamps, not a rounded integer grid).
- 1 bar (4 beats) ≈ **54.3 frames** (~1.81s).
- 8th note (hi-hat subdivision) ≈ **6.8 frames**; 16th note ≈ **3.4 frames**.
- Anticipation/pre-roll window: **2–4 frames** before the transient.
- Scale-punch recipe: 1.0 → 0.94 (beat −1f) → 1.08 (beat +0f) → 1.0 by (beat +7f).
- Entrance duration: **5–8 frames** (ease-out). Exit duration: **4–6 frames** (ease-in, faster
  than entrance).
- Stagger between cascading elements: **2–3 frames** each.
- 1–3 word text hold: **15–21 frames** (0.5–0.7s). Headline/CTA hold: **~1 bar minimum**.
- Overshoot amount: **15–20%** on hard hits, **2–5%** on soft hits.
- Back-easing overshoot constant: **~1.0** subtle, **~1.7** default punchy, **~2.5–3.0** cartoony
  bass-hit.
- Manual overshoot decay sequence: **120% → 90% → 105% → 97.5% → 101.25% → 100%**, ~5 frames per
  step.
- Speed-ramp S-curve over ~10 frames: **0–3 = 10% of distance, 3–7 = 80%, 7–10 = last 10%**.
- Silence hold: **4–8 frames** of genuinely empty frame before the next entrance.
- Music bed level (no limiter, mixing by ear against SFX): keep it **constant** (no ducking);
  budget for a final mix a few dB under full scale (real example: whole-file peak **−1.4 to
  −2.5 dB**) with zero clipping.
