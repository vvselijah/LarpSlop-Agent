---
name: cinematic-hero-carousel
description: Build an Instagram carousel using the cinematic AI-photo hero style — one reused, high-production-value photoreal image as the background across every slide, with bold poster typography floating directly on it (no cards, no chrome). Reverse-engineered from a real best-performing carousel post (swap in your own top-performing post's numbers once you have one, per the template below). Use when the owner wants a carousel with real visual drama for a hook-driven reveal, tool-launch, or growth-story post — NOT for reference/checklist content, where a flatter archetype/template system is a better fit.
---

# Cinematic Hero Carousel

A second carousel production system, distinct from the flat-CSS archetype system in
`carousel-builds/viral-methods-10/_kit.py`. That system is right for reference/utility
content (checklists, comparisons, myth-vs-fact). This system is for **hook-driven reveal
content** — because it's the one his data actually proved out.

## The evidence this is built from

This system was reverse-engineered from a real best-performing carousel post — one whose
reach, save rate, and comment count blew past everything else the account had posted, checked
live via the instagram MCP. **Once you have a post like that, log its numbers here** (reach as
% of followers, save rate, comment count, permalink) and use it as your own calibration case —
nothing else you've posted should be within 2x of it on any metric, or you haven't found your
real outlier yet. Full learning + the topic-selection half of this lesson belongs in
`team/memory.md` once you have your own version of it.

**This skill captures the VISUAL half of why a post like that wins. The other half is a
pattern worth checking for in your own outlier post: a comments-to-likes ratio that's
unusually high for its like count is a tell — that's not what an emotionally-resonant story
gets, it's what a "give me the thing" transaction gets (e.g. a caption that ends on a
keyword-to-comment mechanic). If your top caption reads as a pitch ("this solves problem X"),
check whether the proof number (a before/after stat, a capability claim) is placed AFTER the
pitch, not as the hook — and whether the pain point named in the FIRST slide is broad enough
that most of your audience has felt it, not a narrow subset. The hook needs to be legible
from slide one alone (a capability-shock claim, not throat-clearing), not revealed three
slides in.**

## The visual system (exact, reverse-engineered from all 7 real slides)

- **One photoreal hero image, reused unchanged across every single slide.** Not a
  different photo per slide, not a flat CSS gradient — a single AI-generated,
  high-production-value photographic scene (in the reference: a smartphone on a dark
  reflective surface erupting with warm amber/gold sparks, with glossy 3D social-media
  icons — IG logo, hearts, comment bubbles, mini bar/line-chart cards, an up-arrow —
  swirling upward through the light in a vortex). This is the entire "wow" of the design;
  everything else is typography laid on top of it.
- **A strict left/right safe-zone split.** Text lives in the left ~55-60% of the frame.
  The visually busy part of the hero image (the spark burst, the floating icons) is
  confined to the right ~40-45%. Text and image never overlap. This is why it stays
  legible slide after slide despite a genuinely busy photo background.
- **Zero chrome.** No card, no panel, no border, no background tint behind the text —
  it floats directly on the photo. This is the single biggest departure from the flat
  archetype system, which always wraps copy in some kind of container.
- **Typography: heavy-weight, condensed, all-caps grotesk** (functionally in the
  Anton / Oswald 700 / Bebas Neue family — closest freely-available matches; confirm
  by eye against a rendered test slide, the exact face wasn't identifiable with
  certainty). Stacked left-aligned, usually 3-4 lines per slide, tight leading.
- **Two-color headline, color-matched to the photo.** Most of the headline is white;
  ONE phrase per slide is picked out in a warm amber/orange that matches the hero
  image's own spark/glow color exactly — the accent isn't an arbitrary brand color,
  it's sampled from the photo. This detail is why the text reads as unified with the
  image instead of stamped on top of it.
- **A thin horizontal rule** in the same accent color directly under the headline block,
  on every slide — the one consistent structural device tying the deck together.
- **A small, plain, light-grey subhead** (1-2 lines, regular weight, notably smaller
  than the headline) below the rule — the "here's what this actually means" line.
- **Narrative arc across the 7 slides**, in order: disbelief hook → what it is → specific
  proof of value → the payoff feature → his own real credibility numbers ("nearly 100M
  views, 11M in the last 30 days") → the free/no-catch framing → the comment-keyword CTA.
  Worth reusing this beat order for future hero-style decks regardless of topic.

## How to build one

1. **Generate the hero image once**, via `higgsfield-generate` (or another image tool
   already in the stack) — a single cinematic, photoreal scene that's thematically
   right for the post's topic, NOT a generic stock photo. Keep the composition
   asymmetric: dense/bright visual interest on one side, a clean darker field on the
   other, so a safe zone for text exists by construction. Aim for the same warm,
   high-contrast, single-accent-color lighting the reference uses (it's most of what
   reads as "expensive" here) — but the specific palette should shift with the topic;
   don't just clone amber/orange for everything.
2. **Reuse that one image as the full-bleed background for every slide** — same
   approach as the flat-theme decks (`_kit.py`'s `--bg` pattern), just swap a CSS
   gradient for `background-image: url(data:image/jpeg;base64,...)` (or a local file
   path pre-render) sized/positioned identically on every slide so the safe zone stays
   fixed.
3. **Overlay text directly** — eyebrow (optional), a 3-4 line all-caps headline with
   one accent-colored phrase sampled from the image, a thin accent rule, a small grey
   subhead. No card. No background tint. Confine all of it to the safe-zone side.
4. **Render the same way as every other deck this session** — HTML/CSS →
   `carousel-builds/headroom/render.ps1` (headless Edge, 1080x1350). Nothing about the
   render pipeline changes; only the background source and the absence of a card
   container do.
5. **QA at full resolution, not board-thumbnail scale**, specifically for text-over-photo
   legibility — a flat CSS background can't have a stray bright patch behind your
   headline the way a photo can. Check every slide, not just the cover.

## Concrete improvements to make on top of the original (this is "make it better," not just clone it)

- **Vary the hero image slide-to-slide instead of reusing one static frame verbatim.**
  The reference reused the identical image on all 7 slides — functional, but a missed
  chance for more visual momentum. A subtle zoom, pan, rotation, or a small set of
  stylistically-matched hero shots (same scene, same lighting recipe, different
  crop/angle per beat) would read as more alive without breaking the safe-zone
  discipline or the "one cohesive world" feel.
- **Treat the safe zone as a hard constraint, verified per slide**, not just a general
  intention — some slides in the reference get close to the busy zone's edge. Building
  the layout with an explicit CSS max-width on the text column (rather than eyeballing
  it) makes this reliable across every new deck built with this system.
- **Sample the accent color from the actual generated image programmatically** (or at
  minimum eyeball-match it per image) rather than hardcoding one hex value across
  topics — this is what makes the color read as "of the photo," not "a template
  default," and it needs to be redone per hero image, not copy-pasted from deck to
  deck.
- **Pair this visual system with a hook naming a widely-shared pain point** — this style is highest-leverage
  when the underlying tool/reveal solves something a broad slice of the audience
  actually feels (bad native analytics, outdated best-practices), lower-leverage on
  a genuinely useful tool that's scoped to a narrow subset (e.g. developer-specific
  tooling). The visual alone isn't what won; don't expect it to carry a niche pain
  point to the same result. And make the pain point legible from slide 1 itself —
  that's the load-bearing slide, not a warm-up.

## Rules

- **DRAFT only** — this skill produces a deck + caption, same as `carousel-builder`;
  never publishes. the owner's per-action confirmation is required before anything posts.
- **Any tool named in the copy routes to the owner's own products** ({{YOUR_PRODUCTS}}),
  never a competitor — same standing rule as every other content skill in
  this hub. The hero IMAGE can be produced with whatever generation tool is best
  (Higgsfield, etc.) since that's production plumbing, not a claim made to the audience —
  the reference post itself never named an image tool, only "Claude."
- Save the finished deck + caption + thread as a vault `idea` note
  (`{{VAULT_PATH}}/20-Content/Ideas/`), following the property contract exactly,
  same as `carousel-builder`.
