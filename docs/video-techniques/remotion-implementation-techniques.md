# Remotion implementation techniques for premium motion-graphics compositions

**Scope:** a set of production techniques for matching high-end motion-graphics quality
(glassmorphism, volumetric light, particle atmosphere, animated counters, 3D carousels,
streaming-text reveals, gradient shimmer, film grain) in **deterministic frame-driven
Remotion** (a `frame` prop / `useCurrentFrame()`, never CSS `animation`/`transition` time).
Code assumes a typical Remotion build's conventions: a shared `THEME` token object
(colors/gradients defined once, e.g. in `theme.ts`), and `clamp` + `interpolate` + `Easing`
helpers from a shared `motion.tsx` utility module. Swap in your own token names/values —
the techniques themselves are project-agnostic.

**The one Remotion superpower to internalize:** the web's classic limitation — "CSS can't
interpolate gradients / mask-image between keyframes" — **does not apply to us**. We recompute
the gradient/mask *string* every frame from `frame`, so any gradient-position, mask-edge, or
clip-path value is freely animatable. Several techniques below lean on this.

**Global headless-Chrome facts (verified against Remotion docs):**
- Headless Chromium **disables the GPU by default**. GPU-accelerated CSS (`box-shadow`,
  `filter: blur()`, `drop-shadow`, gradients, transforms, `backdrop-filter`) still renders
  **correctly** via software raster, just slower per frame. For local Windows renders add
  `--gl=angle` (CLI) / `chromiumOptions: { gl: "angle" }` to use the real GPU — big speedup on
  blur-heavy frames; known caveat: a Chrome memory leak can kill very long renders, so for a
  ~750-frame 1080p job it's fine, for multi-thousand-frame jobs render in chunks.
- Because every frame is an independent screenshot, "janky" effects (blend modes, backdrop
  blur) can't drop frames — they only cost render TIME. Budget accordingly: the traps flagged
  below are *render-time* traps at 1920x1080, not visual-correctness traps, except where noted.

---

## 1. Premium glassmorphism panels on dark backgrounds

**Verdict: USE, but ration `backdrop-filter` to hero panels only (2–4 per frame) and know the
backdrop-root trap.** The look = frosted translucent fill + **1px lighter top-edge border** +
soft outer glow + visible z-depth. Current consensus recipe on dark bg: fill alpha 0.3–0.5,
blur 12–20px, border `rgba(255,255,255,0.10–0.15)` with a brighter top edge, and a tinted
(never pure-white) rim so it doesn't glow harshly.

```tsx
// GlassPanel — the workhorse. p = 0..1 reveal progress, frame-driven by the caller.
export const GlassPanel: React.FC<{
  p?: number;                 // reveal progress (drive with reveal(frame, s, e))
  hero?: boolean;             // hero panels get real backdrop blur; ghosts get the fake
  radius?: number;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}> = ({ p = 1, hero = false, radius = 22, style, children }) => (
  <div
    style={{
      position: "relative",
      borderRadius: radius,
      background: THEME.glass,                       // rgba dark fill ~0.44
      border: `1px solid ${THEME.glassBorder}`,
      // the signature 1px TOP-EDGE light: an inset shadow, not a second border —
      // it hugs the border-radius and never doubles the box size
      boxShadow: [
        `inset 0 1px 0 ${THEME.glassBorderTop}`,      // top-edge light
        `inset 0 0 0.5px rgba(255,255,255,0.06)`,     // hairline all-round sheen
        `0 0 44px ${THEME.accentGlow}`,                // soft outer glow
        `0 18px 50px rgba(0,0,0,0.55)`,               // drop = z-depth over the field
      ].join(", "),
      ...(hero ? { backdropFilter: "blur(16px) saturate(1.3)" } : null),
      opacity: p,
      ...style,
    }}
  >
    {/* inner sheen: a diagonal light film so "glass" reads even without backdrop-filter */}
    <div style={{
      position: "absolute", inset: 0, borderRadius: radius, pointerEvents: "none",
      background:
        "linear-gradient(165deg, rgba(255,255,255,0.07) 0%, rgba(255,255,255,0.015) 34%, transparent 60%)",
    }}/>
    {children}
  </div>
);
```

**Why the `hero` split:** a scene with a field of dozens of ghost/decorative panels can't
afford dozens of `backdrop-filter`s at 1080p — each one re-samples and blurs its backdrop
region per frame, and this is the single biggest render-time trap in a glass-heavy build.
Over a mostly-flat gradient background, the fake (translucent fill + inner sheen + borders)
is ~90% visually identical and near-free. Reserve real `backdrop-filter` for panels that
visibly overlap busy content (a dashboard over a beam/grid, a card over a particle field).

**Backdrop-root trap (visual-correctness, spec-level):** `backdrop-filter` samples the
"backdrop root". An **ancestor** with `filter`, `opacity < 1`, `mask`, `clip-path`, or
`transform-style: preserve-3d` starts a new backdrop root — the glass then samples only that
subtree and can render as clear glass (no blur). Practical rules:
- Never fade a whole scene wrapper with `opacity` if glass children use `backdrop-filter` —
  fade the panel itself (its `opacity` on the SAME element as the filter is fine) or crossfade
  the backdrop separately.
- Never put `filter: blur()` on a scene container that holds glass panels (e.g. a defocus
  transition) — swap the panels to fake-glass for those frames.
- See §5: `backdrop-filter` on 3D-transformed carousel cards is broken by design — bake it.

---

## 2. Volumetric god-ray / light-beam in pure CSS

**Verdict: BUILD as 2–3 layered gradient divs with `filter: blur` + `mix-blend-mode: screen`;
animate opacity only, never the blur radius.** Community pattern (CSS god-rays gists/pens,
blend-mode "shader" writeups): a bright directional gradient shape, heavily blurred,
screen/plus-lighter-blended over the dark field; a narrower hot core inside a wide soft cone.

```tsx
// GodRay — vertical beam, top-center.
// intensity 0..1, frame-driven (e.g. swell on scene reveals, duck during pull-backs).
export const GodRay: React.FC<{ intensity?: number; x?: number }> = ({
  intensity = 1, x = 0.5,
}) => (
  <>
    {/* wide soft cone */}
    <div style={{
      position: "absolute", left: `${x * 100}%`, top: -80, width: 900, height: "115%",
      transform: "translateX(-50%)",
      background: `linear-gradient(to bottom, rgba(255,224,170,0.30), rgba(245,166,35,0.10) 45%, transparent 78%)`,
      clipPath: "polygon(38% 0, 62% 0, 100% 100%, 0 100%)",   // trapezoid spread
      filter: "blur(42px)",
      mixBlendMode: "screen",
      opacity: 0.55 * intensity,
      pointerEvents: "none",
    }}/>
    {/* hot narrow core */}
    <div style={{
      position: "absolute", left: `${x * 100}%`, top: -60, width: 260, height: "95%",
      transform: "translateX(-50%)",
      background: `linear-gradient(to bottom, rgba(255,240,214,0.5), rgba(255,214,158,0.14) 55%, transparent 85%)`,
      clipPath: "polygon(30% 0, 70% 0, 92% 100%, 8% 100%)",
      filter: "blur(22px)",
      mixBlendMode: "screen",
      opacity: 0.8 * intensity,
      pointerEvents: "none",
    }}/>
  </>
);
```

For a multi-ray fan (e.g. an endcard stage-light look), swap the core layer for a
`repeating-conic-gradient(from 180deg at 50% -5%, transparent 0deg 4deg, rgba(255,224,170,0.10) 6deg 8deg)`
masked with `maskImage: linear-gradient(to bottom, black 20%, transparent 80%)` and keep the
same blur+screen treatment.

**Perf traps:** (a) `filter: blur(40px+)` on a viewport-sized element is one of the most
expensive rasters in software rendering — keep beam elements bounded (≤ ~900px wide), not
`inset: 0`; (b) each `mix-blend-mode` layer forces a full-region composite — 2–3 beam layers
fine, don't stack 10; (c) NEVER animate the blur radius per frame (re-rasters at a new kernel
size every frame for no visible gain) — modulate `opacity`/`transform` only.

---

## 3. Particle dust fields in React without canvas

**Verdict: 60–120 absolutely-positioned divs, positions from Remotion's `random()` (seeded,
deterministic), drift + twinkle from `sin(frame)`. No canvas, no library.** This is exactly
what Remotion's `random(seed)` exists for — stable across preview and every render worker.

```tsx
import { random } from "remotion";

type Mote = { x: number; y: number; r: number; phase: number; speed: number; drift: number };

const makeMotes = (n: number, seed: string): Mote[] =>
  Array.from({ length: n }, (_, i) => ({
    // concentrate in the lit zone: bias x toward center, y toward upper 2/3 (beam area)
    x: 0.5 + (random(`${seed}-x${i}`) - 0.5) * 0.9,
    y: Math.pow(random(`${seed}-y${i}`), 1.4),            // pow-bias upward
    r: 1 + random(`${seed}-r${i}`) * 2.4,                 // 1.0–3.4px
    phase: random(`${seed}-p${i}`) * Math.PI * 2,
    speed: 0.015 + random(`${seed}-s${i}`) * 0.03,        // rad/frame
    drift: 6 + random(`${seed}-d${i}`) * 14,              // px amplitude
  }));

export const DustField: React.FC<{ frame: number; n?: number; seed?: string; opacity?: number }> =
({ frame, n = 90, seed = "dust", opacity = 1 }) => {
  const motes = React.useMemo(() => makeMotes(n, seed), [n, seed]);
  return (
    <div style={{ position: "absolute", inset: 0, pointerEvents: "none", opacity }}>
      {motes.map((m, i) => {
        const tw = 0.55 + 0.45 * Math.sin(frame * m.speed * 2.1 + m.phase);   // twinkle
        const dx = Math.sin(frame * m.speed + m.phase) * m.drift;
        const dy = Math.cos(frame * m.speed * 0.7 + m.phase) * m.drift * 0.6
                   - frame * 0.06;                                            // slow rise
        // beam-proximity brightness: brighter near x=0.5 (the god-ray)
        const lit = 1 - Math.min(1, Math.abs(m.x - 0.5) * 2.2);
        return (
          <div key={i} style={{
            position: "absolute",
            left: `${m.x * 100}%`, top: `${m.y * 100}%`,
            width: m.r * 2, height: m.r * 2, borderRadius: "50%",
            background: `rgba(255,228,180,${(0.16 + 0.5 * lit) * tw})`,
            transform: `translate(${dx}px, ${dy}px)`,
            ...(m.r > 2.6 ? { filter: "blur(1px)" } : null),   // soften only the big ones
          }}/>
        );
      })}
    </div>
  );
};
```

**Perf traps:** per-particle `filter: blur` or `box-shadow` at 100+ particles is the killer —
plain alpha circles are fine; blur only the few largest. Memoize the mote array
(`useMemo`) so positions aren't regenerated per frame (`random()` makes it deterministic
anyway, but recreating 100 objects per frame is waste). 120 divs re-painted per frame is a
non-issue in Remotion (every frame is a full repaint regardless).

---

## 4. Count-up tickers synced with SVG arc draws

**Verdict: ONE eased progress value drives BOTH the number and `strokeDashoffset` — sync is
then mathematically perfect.** Standard SVG ring math (circumference dasharray, offset =
C × remaining).

```tsx
export const ArcTicker: React.FC<{
  frame: number;
  start: number; end: number;              // frame window of the count-up
  from?: number; to: number;               // e.g. 50 → 92
  max?: number;                            // scale of the arc (default 100 = %)
  r?: number; strokeW?: number;
  suffix?: string;
}> = ({ frame, start, end, from = 0, to, max = 100, r = 54, strokeW = 9, suffix = "%" }) => {
  const p = interpolate(frame, [start, end], [0, 1], {
    ...clamp, easing: Easing.out(Easing.cubic),
  });
  const value = from + (to - from) * p;                    // one driver…
  const C = 2 * Math.PI * r;
  const dashOffset = C * (1 - value / max);                // …drives both
  return (
    <div style={{ position: "relative", width: (r + strokeW) * 2, height: (r + strokeW) * 2 }}>
      <svg width="100%" height="100%" viewBox={`0 0 ${(r + strokeW) * 2} ${(r + strokeW) * 2}`}
           style={{ transform: "rotate(-90deg)" }}>       {/* start at 12 o'clock, draw CW */}
        <circle cx={r + strokeW} cy={r + strokeW} r={r}
          fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth={strokeW} />
        <circle cx={r + strokeW} cy={r + strokeW} r={r}
          fill="none" stroke={THEME.accent} strokeWidth={strokeW} strokeLinecap="round"
          strokeDasharray={C} strokeDashoffset={dashOffset}
          style={{ filter: `drop-shadow(0 0 8px ${THEME.accentGlow})` }} />
      </svg>
      <div style={{
        position: "absolute", inset: 0, display: "grid", placeItems: "center",
        color: THEME.ink, fontSize: 34, fontWeight: 700,
        fontVariantNumeric: "tabular-nums",   // CRITICAL: no width-jitter while counting
      }}>
        {Math.round(value)}{suffix}
      </div>
    </div>
  );
};
```

**A non-monotonic background re-roll** (e.g. 99→89→96→99, a "working product" feel) is just a
keyframe array on the same pattern:
`Math.round(interpolate(frame, [f0, f1, f2, f3], [99, 89, 96, 99], clamp))`.
Stagger `start` per card so a dashboard/UI feels alive, and keep each ticker's window a
musical multiple from your timing module if the piece is beat-synced.

**Traps:** forgetting `fontVariantNumeric: "tabular-nums"` (numbers shimmy horizontally every
frame — an instant amateur tell); `drop-shadow` on many rings adds up — glow only the hero arc.

---

## 5. CSS 3D cylinder card carousel

**Verdict: real `preserve-3d` transforms — the math is 3 lines (desandro's carousel chapter is
still the canonical source); works fine in headless Chrome. But `backdrop-filter` DOES NOT
survive 3D transforms — bake the glass look on the cards.**

Geometry: `n` cards of width `w` around a cylinder → per-card angle `theta = 360/n`, cylinder
radius (apothem) `R = (w / 2) / tan(PI / n)`. Each card: `rotateY(i·theta) translateZ(R)`.
Yaw the parent, not the cards.

```tsx
const CARDS = 6, W = 460, GAP = 36;
const THETA = 360 / CARDS;
const R = ((W + GAP) / 2) / Math.tan(Math.PI / CARDS);   // ≈ 429px for 6×496

export const Cylinder: React.FC<{ frame: number; cards: React.ReactNode[] }> = ({ frame, cards }) => {
  // constant-velocity yaw; entrance rise handled by the parent scene
  const yaw = interpolate(frame, [0, 99], [0, -THETA * 2.2], clamp); // ~2.2 cards over 3.3s
  return (
    <div style={{ perspective: 1500, width: "100%", height: "100%",
                  display: "grid", placeItems: "center" }}>
      <div style={{
        position: "relative", width: W, height: 560,
        transformStyle: "preserve-3d",
        transform: `rotateY(${yaw}deg)`,
      }}>
        {cards.map((card, i) => {
          const cardAngle = i * THETA + yaw;                        // world-facing angle
          const facing = Math.cos((cardAngle * Math.PI) / 180);     // 1=front, -1=back
          return (
            <div key={i} style={{
              position: "absolute", inset: 0,
              transform: `rotateY(${i * THETA}deg) translateZ(${R}px)`,
              backfaceVisibility: "hidden",                         // cull rear-facing
              // depth cueing: dim + de-emphasize as cards turn away
              opacity: Math.max(0, 0.25 + 0.75 * facing),
              filter: `brightness(${0.55 + 0.45 * Math.max(0, facing)})`,
            }}>
              {card}   {/* GlassPanel with hero={false} — see trap below */}
            </div>
          );
        })}
      </div>
    </div>
  );
};
```

**Traps (both build-critical):**
1. **`backdrop-filter` breaks inside `preserve-3d`** — Chromium flattens/ignores it on
   3D-transformed elements (and an ancestor with `preserve-3d` re-roots the backdrop anyway,
   §1). Carousel cards must use the fake-glass recipe (translucent fill + inner sheen +
   borders + glow). At carousel distance nobody can tell.
2. **Text raster softness:** text on 3D-transformed elements is rasterized at its transformed
   scale — small card copy can go slightly soft. Keep card type ≥ ~20px at 1080p, or author
   the card content ~1.25x and scale the composition down.
- `perspective: 1400–1600` gives a gentle barrel curve; lower values fish-eye.
- The `facing` value is also the right driver for per-card parallax shimmer or edge-light.

---

## 6. LLM-style streaming text reveal (soft trailing edge + blur settle)

**Verdict: per-line `maskImage` linear-gradient whose stop positions are recomputed from
`frame` — the classic "CSS can't animate mask gradients" limitation vanishes in Remotion.**
The soft dissolving trailing edge is the transparent tail of the mask; words cut mid-glyph
automatically (the wipe is geometric).

```tsx
// StreamLine — one line of an AI answer card. Wipe L→R with a soft edge + blur settle.
export const StreamLine: React.FC<{
  frame: number; start: number; dur?: number; children: React.ReactNode;
}> = ({ frame, start, dur = 22, children }) => {
  const p = interpolate(frame, [start, start + dur], [0, 1], {
    ...clamp, easing: Easing.out(Easing.quad),
  });
  const EDGE = 28;                                    // soft-edge width, % of line
  const head = p * (100 + EDGE);                      // overdrive so 100% fully clears
  const mask = `linear-gradient(to right, black ${head - EDGE}%, transparent ${head}%)`;
  const blur = interpolate(p, [0.55, 1], [2.5, 0], clamp);      // settle sharp at the end
  const rise = interpolate(p, [0, 1], [6, 0], clamp);
  return (
    <div style={{
      WebkitMaskImage: mask, maskImage: mask,
      filter: blur > 0.05 ? `blur(${blur}px)` : undefined,
      transform: `translateY(${rise}px)`,
      opacity: Math.min(1, p * 4),                    // kill the first-frame full-blur pop
    }}>
      {children}
    </div>
  );
};

// Usage: stagger lines top-first, ~10–14f apart, beat-derived from a timing module if used:
// {lines.map((l, i) => <StreamLine key={i} frame={frame} start={s0 + i * 12}>{l}</StreamLine>)}
```

Precede with a typing-indicator (3 dots pulsing on `sin(frame)`) and a typewriter-style
question reveal (`text.slice(0, Math.floor((frame - s) * charsPerFrame))` + a blinking `▍`
cursor — roughly 1 char/frame reads naturally at 30fps).

**Traps:** apply the mask per LINE, not per WORD (per-word masks stagger like a slideshow, not
a stream); the `filter: blur` here is on a small line-sized element = cheap; remember the §1
rule — if this card is a real-backdrop-filter GlassPanel, put the blur/mask on inner line
divs (they're descendants, fine), never on the panel itself.

---

## 7. Text gradient fills + moving shimmer sweep

**Verdict: `background-clip: text` for the fill; drive the shimmer with a frame-computed
`backgroundPosition` (or a gradient whose stops move). Two layers: a static vertical fill
+ a sweeping brightness band, so the shimmer boundary can land mid-word at any frame.**

```tsx
// GradientShimmerText — headline fill + slow L→R brightness sweep (e.g. an endcard subline).
export const GradientShimmerText: React.FC<{
  frame: number; sweepStart: number; sweepDur?: number;
  children: React.ReactNode; style?: React.CSSProperties;
}> = ({ frame, sweepStart, sweepDur = 70, children, style }) => {
  const sp = interpolate(frame, [sweepStart, sweepStart + sweepDur], [0, 1], clamp);
  const clip = {
    WebkitBackgroundClip: "text", backgroundClip: "text",
    WebkitTextFillColor: "transparent", color: "transparent",
  } as const;
  return (
    <div style={{ position: "relative", ...style }}>
      {/* base: the static vertical fill, e.g. white fading into a brand ink color */}
      <div style={{ backgroundImage: `linear-gradient(180deg, #ffffff 8%, ${THEME.ink} 82%)`, ...clip }}>
        {children}
      </div>
      {/* sweep: identical text stacked on top, bright band travels through; the band
          boundary sits mid-word at any given frame for a natural shimmer read */}
      <div aria-hidden style={{
        position: "absolute", inset: 0,
        backgroundImage: `linear-gradient(100deg,
          rgba(255,255,255,0) ${sp * 140 - 55}%,
          rgba(255,246,225,0.95) ${sp * 140 - 20}%,
          rgba(255,255,255,0) ${sp * 140 + 5}%)`,
        ...clip,
      }}>
        {children}
      </div>
    </div>
  );
};
```

(The single-layer variant — one `linear-gradient(100deg, dim 40%, bright 50%, dim 60%)` at
`backgroundSize: "220% 100%"` with `backgroundPosition: `${interpolate(...)}% 50%`` — is
cheaper and fine for a subtle sheen; the two-layer stack gives independent control of fill
vs sweep and lets the sweep end uniformly bright.)

**Traps:** in React style objects you need BOTH `WebkitBackgroundClip` and `backgroundClip`;
`text-shadow` on transparent-fill text paints the shadow *through* the glyphs (looks like a
solid fill of the shadow color) — for glow on clipped-gradient text use
`filter: drop-shadow(...)` on the element instead. This is compositor-cheap; safe on
headlines, don't clip-and-sweep paragraph blocks.

---

## 8. Film grain via SVG feTurbulence at 1080p

**Verdict: do NOT run a live full-frame `feTurbulence` per frame — pre-bake ONE noise tile and
jitter its `backgroundPosition` with `random(frame)`. Indistinguishable from real animated
grain, ~free.** Community perf consensus: `fractalNoise`, `numOctaves ≤ 2–3`, and rasterize
when filter cost matters — a 1920×1080 turbulence evaluation is millions of noise samples on
the CPU per frame in headless.

```tsx
// One static tile as an inline SVG data-URI (evaluated once, 280px, cheap):
const GRAIN_TILE = `data:image/svg+xml;utf8,${encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" width="280" height="280">
     <filter id="g"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch"/>
       <feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 0.6 0"/>
     </filter>
     <rect width="280" height="280" filter="url(#g)"/>
   </svg>`)}`;

export const FilmGrain: React.FC<{ frame: number; opacity?: number }> = ({ frame, opacity = 0.05 }) => {
  // deterministic per-frame jump — reads as live grain at 30fps
  const jx = Math.floor(random(`gx-${frame}`) * 280);
  const jy = Math.floor(random(`gy-${frame}`) * 280);
  return (
    <div style={{
      position: "absolute", inset: 0, pointerEvents: "none",
      backgroundImage: `url("${GRAIN_TILE}")`,
      backgroundRepeat: "repeat",
      backgroundPosition: `${jx}px ${jy}px`,
      mixBlendMode: "overlay",           // or "soft-light" for a gentler bite
      opacity,
    }}/>
  );
};
```

**Notes:** `stitchTiles="stitch"` kills tile seams; the `feColorMatrix` forces white noise with
alpha-only variation so `overlay` brightens AND darkens (true grain, not just dirt). If the
single-tile repeat ever reads as patterned on a big flat area, pre-bake 3 tiles (seeds 1/2/3 in
the data-URI) and cycle `GRAIN_TILES[frame % 3]` — still no per-frame turbulence evaluation.
Keep opacity 0.04–0.08 at 1080p; grain above ~0.1 visibly fights the h264 encoder and inflates
bitrate/banding. **Trap:** an `inset: 0` element with `mix-blend-mode` is a full-frame
composite per frame — that's fine as the ONE topmost grain layer, but don't also stack a
full-frame vignette blend + grade blend + grain blend as four separate blend layers; merge
vignette+grade into plain (non-blended) gradient overlays where possible.

---

## Cross-cutting render-perf budget at 1920×1080 (worst offenders first)

| Cost | Source | Rule |
|---|---|---|
| Very high | many `backdrop-filter` panels per frame | ≤ 2–4 real; fake the rest (§1) |
| Very high | live full-frame `feTurbulence` per frame | pre-baked tile + jitter (§8) |
| High | `filter: blur(40px+)` on huge/viewport elements | bound the element, never animate radius (§2) |
| Medium | each full-frame `mix-blend-mode` layer | max ~2–3 full-frame blends total (§2, §8) |
| Medium | `drop-shadow`/`box-shadow` glows en masse | hero elements only (§4) |
| Low | 100+ plain-alpha particle divs | fine; no per-particle blur/shadow (§3) |
| Low | preserve-3d transforms, masks, background-clip text | compositor-core, cheap (§5–7) |

And the two determinism rules that make everything above render-identical every time:
**never CSS `animation`/`transition`** (all motion from `frame`), and **all randomness through
`remotion.random(seed)`** (never `Math.random()`).

## Sources

- Remotion docs: [GPU](https://www.remotion.dev/docs/gpu), [--gl flag](https://www.remotion.dev/docs/gl-options), [Chromium flags](https://www.remotion.dev/docs/chromium-flags)
- Glassmorphism recipes/perf: [LogRocket](https://blog.logrocket.com/implement-glassmorphism-css/), [uxpilot](https://uxpilot.ai/blogs/glassmorphism-ui), [csstopsites dark-bg guide](https://csstopsites.com/glassmorphism-dark-backgrounds)
- God rays / blend-mode shaders: [Robb Owen](https://robbowen.digital/wrote-about/css-blend-mode-shaders/), [CSS God Rays gist](https://gist.github.com/LukaBostick/2e68cda08370c2c7226f132026d0a56a), [CSS-Tricks dappled light](https://css-tricks.com/css-dappled-light-effect/)
- Deterministic RNG: [Remotion random()](https://www.remotion.dev/docs/random), [prando](https://github.com/zeh/prando)
- Arc + ticker: [LogRocket SVG circular progress](https://blog.logrocket.com/build-svg-circular-progress-component-react-hooks/)
- Cylinder math: [desandro Intro to CSS 3D transforms — Carousel](https://3dtransforms.desandro.com/carousel), [SitePoint 3D carousel](https://www.sitepoint.com/building-3d-rotating-carousel-css-javascript/)
- Mask-wipe reveals: [Frontend Masters conic text reveal](https://frontendmasters.com/blog/text-reveal-with-conic-gradient/), [Matt Kenefick wiping gradient reveal](https://medium.com/@mattkenefick/css-gradient-text-reveal-739e7fe36221), [Smashing mask animations](https://www.smashingmagazine.com/2023/09/revealing-images-css-mask-animations/)
- Text shimmer: [Spell UI shimmer](https://spell.sh/blog/shimmer-text-effect-css), [dev.to animated text gradient](https://dev.to/tchaflich/how-to-actually-animate-a-text-gradient-in-css-3a33)
- feTurbulence perf: [Codrops feTurbulence texture](https://tympanus.net/codrops/2019/02/19/svg-filter-effects-creating-texture-with-feturbulence/), [CSS-Tricks grainy gradients](https://css-tricks.com/grainy-gradients/), [Frontend Masters grainy gradients](https://frontendmasters.com/blog/grainy-gradients/)
