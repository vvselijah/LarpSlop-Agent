---
name: remotion-scene-director
description: Direct a MULTI-SCENE motion-graphics video in Remotion — draft N scenes from a script, generate them in rotating "creative-direction-locked" batches for visual variety, version revisions cleanly (Scene X V2/V3), and output scenes that composite over a face-cam (chroma-key-ready or recomposed to one side). Use when generating MANY Remotion scenes from a script/voiceover for a talking-head video, when asked to "draft scenes for this script", "build the next 5 scenes", "make this scene green-screen ready", "fit this scene next to my webcam / on one side", or to keep visual variety across a long motion-graphics video. Pairs with carson-raps-style (per-scene composition), brand-aesthetic-guide (house look), caption-engine (text), transition-library + platform-exporter (assembly/export). Distilled + de-duped from a 3rd-party Claude+Remotion blueprint — keeps only what our suite lacked.
---

# Remotion Scene Director — multi-scene generation for talking-head videos

This skill is the **orchestration layer** for making a *long* motion-graphics video as a series of
self-contained Remotion scenes that get composited against a face-cam in the edit. It does NOT
re-teach per-scene composition — that lives in **`carson-raps-style`** ("illustrate the idea, don't
overlay proof" + the concept→component library) and the look lives in **`brand-aesthetic-guide`**.
Use those for *what each scene looks like*; use this for *how to produce 20–40 of them with variety,
clean versioning, and post-ready output*.

Pipeline slot: `script → draft scenes → batch-generate (this skill) → render to out/ → assemble`
(transition-library + platform-exporter) `→ composite over face-cam`.

---

## 1. Batch generation: creative-direction lock + rotate

Generating every scene in one undifferentiated pass produces visual sameness. Instead, generate in
**batches of ~5 scenes**, and **lock a named creative direction before each batch**, rotating to a
NEW one each batch so the finished video has range.

**Per batch, state the lock explicitly before generating:**
```
Creative direction locked: <name of the direction>.
Think: <2–3 sentence concrete visual description — layout, motion language, the signature element>.
```
Then build that batch's scenes inside that direction. For the next batch, **rotate** to a direction
you have NOT used yet (announce the new lock, then generate).

- Keep the **house style constant** (brand-aesthetic-guide) — rotate the *direction within it*
  (e.g. "isometric software panels" → "full-bleed kinetic type" → "data-viz dashboards" →
  "floating glass cards on a grid" → "timeline / flow diagrams"), not the brand.
- **Push through all scenes first; don't refine mid-draft.** Draft the whole set, *then* revise
  (revisions are §2). Seeing the full range first prevents over-polishing scene 2 before scene 25 exists.
- Track each scene's locked direction in the draft list so variety is auditable.

## 2. Scene versioning — never overwrite, always version

When the user gives feedback on an existing scene ("add X to scene 4", "make scene 1 faster",
"try another version of scene 6"), treat it as a **revision, not a replacement**:

- **Never edit the original in place; never delete a prior version.** Create a new component/file:
  `Scene <N> V2 - <original title>`, then `V3`, `V4`, …
- The **scene number stays fixed**; only the **version** increments. Carry the original title.
- Always build the next revision from the **latest** version (V3 builds on V2, not the original).
- Keep originals so iterations can be compared side-by-side in the edit; drop the chosen version
  over the previous one on the timeline.

This keeps `out/` and the Remotion `Composition` registry legible: `Scene04-Hook`,
`Scene04-Hook-V2`, … rather than silently mutating history.

## 3. Composition discipline (defer to carson-raps-style) + two tightening rules

For *how a scene illustrates its line*, use **`carson-raps-style`** (the concept→component mapping:
growth→GrowthChart, networks→NetworkDiagram, comparison→ComparisonSplit, time→TimelineProgress, …).
Two disciplines worth enforcing on top of it, harvested from the blueprint:

- **Minimal text — 1–4 words per on-screen label** (a full sentence only when listing or when the
  line itself is the payoff). Forces a *conceptual* graphic instead of animated subtitles, and stops
  text from competing with the voiceover. "MESSY WORKFLOW → CLEAN SYSTEM", not the whole sentence.
- **Metaphor quick-table** (extends carson-raps-style's library — reach for these when the line is abstract):
  | The line is about… | Show (not the word) |
  |---|---|
  | speed / saving time | compressing timeline, fast-moving UI cards, progress bars, a time-saved counter |
  | confusion / chaos | scattered overlapping panels, blurred labels, chaotic grid, floating ⚠ icons |
  | clarity / focus | elements snapping into alignment, fog/blur clearing, one highlighted path, clean glass panels |
  | growth / results | rising graphs, blocks stacking upward, a dashboard "leveling up" |
  | AI / automation | clean automation flows, prompt cards, glowing connected nodes — **never** cheesy robots |
  | before / after | a literal split or wipe from the messy state to the resolved state |

## 4. Two production-ready revision prompts (the real gap)

These make a generated scene **post-ready for compositing over a face-cam** — we did not have them
packaged. Paste, fill the `<…>`, and Claude restructures the scene.

### A. Chroma-key-ready (green-screen) — to key the graphics over a face-cam
> For Scene `<N>`, use a solid pure chroma green background: `#00FF00`. No gradients, shadows,
> texture, fog, glow, vignette, or lighting variation — keep the background perfectly flat, clean,
> and fully consistent so it keys cleanly (e.g. DaVinci Resolve 3D Keyer). Do **not** use any green
> anywhere in the motion graphics, UI, text, icons, or design elements. Make all UI elements, panels,
> cards, graphics, and overlays **fully solid and opaque** (a gradient or glassy *look* is fine, but
> nothing actually transparent/semi-transparent — transparency causes edge/blending/keying problems).
> Foreground should read as strongly separated from the background: high contrast, clean edges, bold
> enough to pop for easy removal.

Implementation note: this is a "chroma-key variant" of carson-raps-style's light/dark component
variants — same components, BG forced to `#00FF00`, transparency/glow disabled, contrast forced up.

### B. Recompose to one side — to sit beside the webcam (NOT just scaled down)
> For Scene `<N>`, redesign the motion graphics to sit on the `<left 35% | right 35% | top 50% |
> bottom 50%>` of the screen only, with a sharp split at the center. Leave the opposite side
> completely empty for webcam placement. Do **not** just scale the scene down — recompose and
> restructure it so it still looks clean, balanced, and intentional within that side.

This is distinct from platform safe-zones (padding) and from cutaway b-roll (which replaces the
face-cam): here the graphic **coexists** with the talking head, restructured to share the frame.

## 5. Render & assemble (use existing skills — don't reinvent)

- **Render** every composition to `out/` (1080p or 4K) — standard Remotion render; one MP4 per scene
  (`Scene01-…mp4` … `SceneNN-…mp4`).
- **Assemble** against the face-cam timeline with **`transition-library`** (push/whoosh on scene
  in/out) and export per-platform with **`platform-exporter`**. Captions on the face-cam come from
  **`caption-engine`**; overall look from **`brand-aesthetic-guide`**; per-scene craft from
  **`carson-raps-style`**.

## What this skill deliberately does NOT duplicate
Composition philosophy & metaphor components (`carson-raps-style`), house look/typography/motion specs
(`brand-aesthetic-guide`, `caption-engine`), transitions (`transition-library`), export specs
(`platform-exporter`), long-render performance (`remotion-longform`). Reach for those directly.
