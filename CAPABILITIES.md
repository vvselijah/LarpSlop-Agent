# CAPABILITIES.md — everything in this toolkit, explained

A full catalog of every custom skill, workflow, local engine, and connected tool in this repo:
what it is, and what it actually does. Read [CLAUDE.md](CLAUDE.md) first for the operating
rules; this doc is the reference for what each piece is *for*.

All content-producing skills here share the same safety rule: **they draft, they never
publish.** Every skill that touches Instagram, Meta Ads, or a notes vault stops at a draft/
container/note and requires your explicit per-action confirmation before anything goes live —
see Standing Rule 1 in [CLAUDE.md](CLAUDE.md).

---

## Custom skills (`.claude/skills/`)

### Content creation

**`carousel-builder`**
Turns an idea, or a transcript/reference from an already-successful reel, into a draft
Instagram carousel: hook slide, body slides, closing CTA, a caption with hashtags, and an
optional cross-posted text-thread version — written in your defined voice/niche priorities and
optimized for save-rate. Writes the draft as a note into your notes vault; never publishes.
Logs one learning back to `team/memory.md` after each run.

**`cinematic-hero-carousel`**
A second carousel production system for hook-driven reveal content (as opposed to
reference/checklist content): one reused, high-production-value photoreal AI hero image as the
full-bleed background across every slide, with bold chromeless poster typography floating
directly on it, confined to a safe zone. Reverse-engineered from a real best-performing
carousel post — log your own equivalent outlier post's numbers once you have one, and use them
as the calibration case for what "worth building this way" looks like.

**`comment-triage`**
Pulls recent Instagram comments (read-only, via the `instagram` MCP), classifies each into
FAQ / lead / spam / needs-human, and drafts a proposed action per bucket — an on-brand reply,
a reversible hide, or a hand-off flag. Presents everything in a review table; only executes a
reply or hide after you approve that specific item — nothing is ever auto-sent. Logs
approved/edited/rejected outcomes back to memory so future replies and an FAQ knowledge base
improve over time.

**`weekly-content-plan`**
Reads your voice profile, live performance stats, accumulated learnings, and idea backlog,
refreshing stats via the dashboard/API if they're more than 24 hours stale. Compares
posts-per-category against views-per-post to find under/over-posted categories, then drafts a
7-slot weekly plan (category, hook, format, CTA, which slots are API-publishable vs. need
manual posting). Writes the plan as a vault note; never schedules or publishes anything itself.

**`product-ad-ideator`**
Drafts analytics-grounded ad concepts for one of your own product ventures — one concept per
tool/feature in a JSON catalog you maintain, each grounded in what's actually working on your
Instagram by your own analytics signals. Saves each concept as a draft vault note. Hard-stops
short of any real action: never creates/edits a Meta ad campaign, never publishes, zero ad
spend — the publish/spend click is always yours.

**`longform-ideator`**
Runs a local short-form analytics engine over your own post history plus a competitor
viral-report to find content "lanes" where posts hold attention but you haven't covered them in
long-form yet. For the top-ranked briefs, writes prose (title, hook, segment outline, thumbnail
angle) in your established voice, grounded in a cited seed post's real numbers, and saves each
as a draft vault note.

**`live-software-review`**
Show-prep for a recurring two-host "grade this software live" segment. Inspects a given
product/app/URL against a fixed 100-point rubric (Quality 25 / Looks 20 / Virality 20 / Pro-fix
20 / Performance 15), scores each axis with cited evidence, and drafts a two-host segment
script, a filled-in rubric card, a "top 3 fixes" list, and a 60-second recap — all DRAFT-only.
Never publishes, posts, comments, or DMs; only performs read-only inspection (no signups, no
paid actions).

### Intelligence & research

**`content-intel-2026`**
Runs three local, read-only analytics engines (a rate-based engagement scorer, a watch-time/
retention arbitrage tool, and a competitor leaderboard scraper) via PowerShell, then
cross-references their output against your stored profile/stats/memory to write one synthesized
"what should I post next" briefing: what's working by rate-based signals, which category to
post more/less of, which competitor posts are worth studying, and concrete next-post ideas each
tied to a specific data point.

**`niche-intel`**
Runs a competitor-radar and a trend-radar, optionally queries the Meta Ads Library for live
competitor ad creatives on a topic, cross-references findings against your own historical
performance, and synthesizes 5–10 concrete content ideas (hook, format, angle, source signal).
Saves the best ideas as vault notes. Read-only/non-publishing by rule.

**`viral-gap-to-draft`**
Chains three competitor-intelligence scripts (`viral-radar` → `viral_teardown` → `gap_finder`)
to find content patterns proven to work for competitors that your own account under-serves by
retention signal — a "gap." Sharpens the top 3–5 candidates (optionally re-watching the actual
competitor video via a video-analysis MCP to confirm the hook), then drafts the single strongest
gap as a vault note. Never publishes/comments/DMs.

**`research`**
A decision procedure for picking the cheapest adequate research method for a given question: a
four-rung ladder from a direct fetch/API call, up through a few targeted fetches, a
throttle-safe multi-source workflow, to a full adversarial deep-research workflow — pick the
lightest rung that answers the question. Encodes hard-won rules: never run two research
workflows concurrently (trips the rate limiter), prefer the throttle-safe `research-lean`
workflow over a heavier built-in one, and synthesize partial results instead of blindly retrying
a throttled run.

**`self-improve`**
A recurring self-audit that closes the predict-vs-observe loop for the hub's own
content-scoring models. Runs a read-only grader script comparing each model's predictions
(a composite content score, a skip-rate gate, a virality predictor, a category classifier, a
watch-time picker) against recorded real-world outcomes, computing held-out correlations and
validity checks. Drafts (never auto-applies) recalibration proposals — the only permitted
auto-writes are an append-only ledger and one dated memory-log line; everything else requires
your explicit approval before any production-code change.

### Working method

**`context-checkpoint`**
Monitors the current session's context-window usage and recommends when to reset. Under 40%,
just reports the number; at/past 40%, recommends pausing at a clean boundary and either
"clear and reseed" (if state is already written down) or "compact" with an explicit
preservation instruction; past 60%, always pushes for a full clear. Also watches for rot
symptoms (re-reading files, re-asking answered questions, contradicting prior decisions) and
recommends an immediate reset regardless of the percentage. Can only recommend — never executes
`/compact` or `/clear` itself.

**`dev-workflow`**
Defines a structured six-phase process for non-trivial code changes: Plan → Implement →
Review → QA → Ship → Retro, producing a written artifact at each phase (a plan doc, commits, a
review report, a QA report) that you read before the next phase begins. Specifies concrete
mechanics: one branch per plan with one commit per step, three separate fresh-context review
passes (correctness, security, plan conformance), a required visual QA pass, and a retro that
feeds lessons back into CLAUDE.md or the plan template.

**`level-up`**
A recurring "improve the whole project" pass, run as a background workflow so it doesn't burn
the calling session's context. Recalls prior decisions, runs parallel research sweeps for
anything genuinely new in relevant strategy/tooling areas, re-scores the value of every
tool/component already built, and synthesizes one dated, prioritized draft plan
(Do-now/Later/Skip). Only ever writes proposal documents — never edits production code, never
publishes/spends money, never touches a data store directly.

### Video/media

**`auto-clip`**
Drives the `auto-clip/` engine: transcribe a long video to a word-level transcript, have Claude
itself pick the best self-contained highlight moments (title, hook, score), cut and reframe
those picks to 1080×1920 9:16 (with a face-tracking option for wide multi-person footage),
optionally tighten pacing by trimming silence/filler words, and burn in word-timed captions
with cleaned-up audio. All outputs land in a local `out/` folder with a manifest — stops there,
never publishes.

**`remotion-scene-director`**
The orchestration layer for producing a *long* motion-graphics video (talking-head + generated
scenes) as a series of self-contained Remotion scenes composited over a face-cam. Covers
batch-generating scenes in rotating "creative-direction-locked" batches for visual variety,
clean scene versioning (never overwrite — version as V2/V3), a metaphor quick-table for turning
abstract lines into concrete visuals, and two production-ready revision prompts (chroma-key-ready
green-screen output, and recomposing a scene to sit beside a webcam rather than just scaling it
down).

**`beat-synced-launch-ad`**
The full method for building a music-driven, beat-synced launch/promo video (product reveal, hype
montage, brand film) whose motion and sound design lock to a track's *real* extracted timing
instead of a rounded BPM grid. Covers librosa-based beat/downbeat/onset/vocal-phrase extraction,
why real tracks drift from a uniform grid, anticipation/pre-roll timing, layer-mapping rules
(vocal→text, kick/bass→scale-punch, snare→card accents, hi-hat→micro-motion), hold-duration and
easing/overshoot rules, sound-design rationing principles, footage-variety discipline, a
max-quality render pipeline (PNG frames, ProRes 10-bit master, optional grade pass, AI upscale),
a fast verify loop, and the pitfalls that make beat-synced motion read as a robotic "animated
PowerPoint" instead of something that feels alive.

**`reference-signature-extractor`**
The methodology for reverse-engineering any reference video into a structured, rebuildable
"motion signature" doc: measure → interpret → synthesize, with a four-tier provenance-tagging
system (`[measured]` from deterministic tools like scene-hash detection/pixel-diff motion
energy/audio analysis/transcription, `[agent-read]` from a verified double-read of on-screen
text/colors, `[inferred]` interpreted labels, `[defaulted]` stated design rules) so every claim
in the output is traceable to how confident it is. Produces a 9-section signature (scene/shot
spine with replicability tags, pacing curve, caption/text system, color mood, motion language +
transition mechanics, hook/narrative structure, sound-design signature, coverage/provenance
summary, and target-mapping notes for your own rebuild).

---

## Custom workflows (`.claude/workflows/`)

**`level-up.js`**
The orchestration behind the `level-up` skill: four sequential phases (Recall → Frontier
research → Asset re-eval → Synthesize), each dispatching subagents so state lives on disk
instead of in context. Frontier research fans out 5 parallel research sweeps (viral/short-form,
content strategy, business/monetization, new tools/MCPs, agent-engineering practices) to find
what's new since the last pass. Enforces hard guardrails: read-only everywhere except the one
output doc, never edit production engines, never publish/post/spend money, never invoke git.

**`research-lean.js`**
A throttle-safe multi-agent research pipeline: decomposes a question into 4 search angles, runs
4 parallel searches, dedupes and fetches up to 14 source pages (extracting rated claims from
each), adversarially verifies the top 8 claims with 2-vote batched sub-agents (a claim survives
unless all voters refute it), and synthesizes a structured report (summary, findings with
confidence/sources, caveats, open questions). Tuned to stay well under the rate limiter by
capping batch sizes throughout — use this instead of a full unbounded deep-research fan-out.

---

## Local engines

**`ig-dashboard/`**
A local Instagram analytics engine. `refresh.py` pulls account and post-level metrics from the
Instagram Graph API (reach, profile visits, bio-link taps, engagement) into a JSON store and
renders it as a browsable, filterable local dashboard (Overview / Posts / Strategy / Compare
views). A daily scheduled run keeps history accruing past Meta's ~30-day metrics retention
window. Category rules, tracked-post count, and re-fetch window are tunable constants at the
top of `refresh.py`.

**`intel/`**
A competitive/trend intelligence engine — independent, mostly-keyless Python scripts scanning
Instagram, TikTok, YouTube, and general web/news sources. A competitor radar pulls tracked IG
accounts via the official Graph API and flags view-count breakouts; a trend radar compares
Wikipedia/GDELT/Hacker-News signal velocity against a rolling median to catch topics before they
peak; a firehose/niche radar scrapes IG hashtag pages (via Bright Data) or uses Apify to
discover new accounts; a TikTok radar does keyword discovery via Bright Data's Datasets API; a
YouTube Shorts radar uses the official YouTube Data API. All read-only with respect to the
platforms, designed to run unattended on a schedule.

**`auto-clip/` (engine)**
The Python pipeline behind the `auto-clip` skill: transcribe → LLM-picks-highlights → reframe to
9:16 (with face-tracking for multi-person footage) → tighten (trim dead air/fillers) →
optional color-correction/film-look grading → burn in word-timed captions with audio cleanup.
Stops at a local `out/` folder with a manifest; never publishes to any platform.

**`colorkit/`**
A headless, DaVinci-free Python+FFmpeg color-correction and film-grading engine (also vendored
inside `auto-clip/colorkit/` for the video pipeline). Given a frame or video, derives a neutral,
exposure-anchored correction (white balance, black point, contrast, highlight roll-off,
vibrance) computed once per shot and applied as a flicker-free constant transform. Can layer one
of 10 built-in film looks at adjustable opacity, match color across shots for cut-to-cut
continuity, tonemap HDR to SDR, and apply an input LUT for log footage. Includes a
self-validation module that measures graded output against colorist-standard scope targets
(waveform/parade/vectorscope, skin tone on the I-line). Output always lands in local files —
never uploads or publishes.

**`self-improve/`**
A read-only grader (`grade.py`) that closes the predict-vs-observe loop for the hub's own
content-scoring models — the engine behind the `self-improve` skill. Compares each model's
implicit predictions (a composite content score, a skip-rate gate, a category classifier, a
watch-time picker) against recorded real-world outcomes in `ig-dashboard`'s data store,
computing held-out correlations and validity checks, and writes a `grade-report.md`. Pure
arithmetic — Claude (via the skill) reads the report and decides what's signal vs. noise; the
script itself never edits a production engine or auto-applies anything.

---

## Video-technique reference docs (`docs/video-techniques/`)

Deep-reference companions to the skills above — longer than a skill file should be, so they live
as standalone docs the relevant skills point to.

**`high-energy-reel-style-complete-spec.md`**
A complete, very detailed production specification (~1,000 lines) reverse-engineered from
frame-by-frame analysis of a publicly-posted, widely studied high-energy motivational
short-form editing style: the full pipeline, file structure, the rounded-card layout, audio
architecture, a 5-treatment caption system, a 33-font system, b-roll rules, color grading, and
more — every number and rule kept, not summarized.

**`saas-video-elements-catalog.md`**
A catalog of reusable motion-graphics elements and components for SaaS/product-style marketing
videos — the building blocks (UI cards, dashboards, tickers, glass panels, etc.) to reach for
when a scene needs to look like a polished software product demo.

**`remotion-implementation-techniques.md`**
Concrete Remotion CSS/animation implementation techniques with real code: animatable
gradients/masks driven per-frame (working around the web's usual "CSS can't interpolate
gradients between keyframes" limitation), premium glassmorphism panel recipes, GPU rasterization
facts for headless-Chrome renders, and other render-time-vs-visual-correctness tradeoffs worth
knowing before building a scene.

---

## Connected MCP tools (`.mcp.json`)

**`instagram`** — Instagram Graph API access for a connected Business account: account/media
insights, comments, DMs, hashtag search, and `business_discovery` (read another public
account's basic stats — the official, scraping-free way to check competitors). Write actions
(publish reel/media/carousel, comment, reply, hide, send DM) exist but every content skill in
this repo gates them behind your explicit per-action confirmation.

**`meta-ads`** — The official Meta Ads MCP: campaigns, ad sets, ads, audiences, and insights for
your connected ad account. Read freely; any write (create/edit/pause a campaign, change a
budget) needs your confirmation first. OAuth-managed, added via browser login.

**`exa`** — Semantic/neural web search tuned for finding pages by meaning rather than exact
keyword match. One of three research-stack search providers (needs `EXA_API_KEY`).

**`tavily`** — An LLM-oriented web search API that returns pre-summarized, source-cited results.
The search provider the `research-lean` workflow leans on most (needs `TAVILY_API_KEY`).

**`firecrawl`** — Deep web crawling and JS-rendered page extraction — turns a URL, or a whole
site, into clean markdown/structured data. The tool to reach for when a page needs real
rendering, not just a search snippet (needs `FIRECRAWL_API_KEY`).

**`bright-data`** — A proxy-backed scraping and structured-dataset platform with pre-built
scrapers (Instagram, TikTok, YouTube, Amazon, LinkedIn, and more) plus a general scraping
browser. The fallback discovery path the `intel/` radars use for platforms without an official
read API.

**`video-analyzer`** — Extracts transcripts, key frames, metadata, comments, and annotated
timelines from a video URL (YouTube, TikTok, Instagram, Vimeo, Loom, etc.) or a local file —
for studying a reference video frame-by-frame or pulling a fast transcript without downloading.

**`gemini-video`** — Google Gemini's video-understanding model exposed as an MCP tool — analyzes
bug-report videos, design/UX walkthroughs, or tutorials and returns a structured breakdown
(needs `GEMINI_API_KEY`).

**`ffmpeg`** — Direct FFmpeg operations (probe video info, extract audio, resize/re-encode)
callable as MCP tools instead of shelling out manually.

**`elevenlabs`** — Text-to-speech, voice cloning, sound effects, music composition,
speech-to-speech, dubbing, and conversational-agent tools — the voiceover/audio layer for any
video content (needs `ELEVENLABS_API_KEY`).

**`fal`** — fal.ai's hosted model-inference platform (image/video/audio generation models)
reachable over MCP — an alternate generation backend (needs `FAL_KEY`).

**`figma`** — Read and generate Figma designs, design systems, and diagrams directly from
Claude Code — useful if design handoffs are part of the workflow.

**`lottiefiles`** — Search and inspect Lottie/dotLottie animations from LottieFiles' library —
for dropping a ready-made motion graphic or icon animation into a video/HTML composition instead
of building one from scratch.

---

## Not included in this template

A few pieces from the original hub were deliberately left out because they were either
one-off personal utilities, generated personal content, or too specific to be a useful generic
starting point:

- A personal notes-vault (Obsidian or similar) — set up your own and point the `{{VAULT_PATH}}`
  references at it (see [CLAUDE.md](CLAUDE.md)).
- Personal-SEO / Knowledge-Panel tooling, generated carousel/video output folders, and dated
  research/planning history — these were specific to one person's projects, not reusable
  capability.
- A one-off repo-extraction script (used once to split an engine into its own repo) and a
  couple of Windows Task Scheduler `.bat` wrappers tied to a specific folder path — recreate
  these for your own schedule once you're set up.

## What's in this repo vs. what's in your Claude Code account

If you're comparing this toolkit's breadth to another agent harness (or to someone else's
Claude Code setup) and counting skills/tools, it matters which of these three buckets a given
capability falls into — only one of them travels with this git repo:

1. **This repo** (`.claude/skills/`, `.claude/workflows/`, `.mcp.json`, the Python engines) —
   everything cataloged above. This is the only bucket a `git clone` actually gives you.
2. **The Claude Code platform itself** — the base tools (Bash/Read/Edit/Write/Grep/Glob),
   context files (`CLAUDE.md` auto-load), `@file` references, subagent delegation, hooks,
   prompt caching, IDE integration, vision. You get all of this automatically just by running
   Claude Code — nothing to install, nothing repo-specific.
3. **Your own Claude Code account/plugin marketplace** — things like the video-editing skill
   suite (`hyperframes`, the `remotion-*` skills, `caption-engine`, `broll-inserter`,
   `platform-exporter`, the `higgsfield-*` skills) and the business-function plugin bundles
   (`legal:*`, `marketing:*`, `sales:*`, `data:*`, `figma`, `small-business:*`, etc.) are
   **not part of this repo at all** — they live in `~/.claude/skills/` and get installed from
   Claude Code's own plugin marketplace (`claude-plugins-official`, a public marketplace —
   e.g. `hyperframes` installs from `github.com/heygen-com/hyperframes.git`). Same story for
   MCP connections beyond the 13 wired in `.mcp.json`: `computer-use`, `claude-in-chrome`,
   Slack, a Higgsfield connector, Desktop Commander, PDF viewer, and scheduled-task tools are
   all connected per Claude Code account/machine, not per repo.

**The practical upshot:** cloning this repo gives you 100% of bucket 1 — everything that was
actually custom-built for this hub. For bucket 3's breadth (the extra ~dozens of skills and
MCPs), browse the same official plugin marketplace and connect the same MCP servers yourself —
that's a few clicks in your own Claude Code settings, not something that can or needs to be
"uploaded." Nothing in bucket 3 is proprietary to the original hub's owner.
