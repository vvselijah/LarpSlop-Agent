# LarpSlop-Agent

A blank-slate **Claude Code** hub template that runs a creator-founder's entire operation —
content, Instagram analytics, paid ads, competitive intelligence, video repurposing, and
business ops — on the official Meta/Instagram MCPs plus a set of local Python engines, custom
skills, and a disciplined session workflow.

> **This is the framework only.** It was extracted from a real, in-production hub with every
> piece of personal data, business narrative, real names, handles, and stats scrubbed out and
> replaced with placeholders (`{{LIKE_THIS}}`) or blank templates. Bring your own credentials
> and your own `team/profile.md`. See [CLAUDE.md](CLAUDE.md) for the first things to do, and
> **[CAPABILITIES.md](CAPABILITIES.md) for a full, plain-language explainer of every skill,
> workflow, engine, and connected tool included here — what it is and what it actually does.**

## Get started — paste this first

Do the technical setup below first (prereqs + secrets), then open Claude Code in this folder
and paste this as your first message. It'll interview you instead of making you fill out
`team/profile.md` by hand:

```
I just cloned this repo and want to set it up for my own use. Please:

1. Read CLAUDE.md, CAPABILITIES.md, and ENVIRONMENT-SETUP.md so you know what's here before
   we start.
2. Interview me about my own brand/business, one question at a time (not a giant form), to
   fill in team/profile.md accurately:
   - My name and the handle(s)/platform(s) I actually post on
   - Roughly how many followers/subscribers I have, and where
   - How I'd describe my bio/positioning in one line
   - My content niches, ranked by what I think performs best (or "not sure yet" if I'm new)
   - My voice — tone, catchphrases, anything I always do or never do
   - My products or ventures, and what kind of content each one needs
   - Key collaborators or co-hosts, if any
   - Whether I already keep a notes vault (Obsidian or similar) and where it lives, or whether
     I want to start one
3. Once you have my answers, write them into team/profile.md yourself.
4. Then walk me through whatever's still open on the setup checklist in CLAUDE.md (secrets,
   the placeholder IG Account ID, etc.) — check what I've already done vs. what's still open,
   and help me finish it rather than just listing it back to me.
5. Don't start any real content, analytics, or business work until this is done — this
   conversation is the first task.
```

## How this works

- **Skills** (`.claude/skills/`) activate automatically — Claude Code matches what you ask for
  against each skill's description and pulls it in. You don't "run" a skill like a command;
  just ask for the thing it does in plain English (e.g. "build me a carousel from this reel"
  triggers `carousel-builder`). You can also name one directly: "use the weekly-content-plan
  skill."
- **Workflows** (`.claude/workflows/`) are heavier, multi-agent background processes — invoke
  them by name ("run the level-up workflow") or through whatever workflow-launching command
  your Claude Code client exposes.
- **MCP tools** (`.mcp.json`) connect automatically once their env vars are set and Claude Code
  has been restarted — Claude calls them as needed (asking about your Instagram performance
  calls the `instagram` MCP; asking to research something calls Exa/Tavily/Firecrawl).
- **Local engines** (`ig-dashboard/`, `intel/`, `auto-clip/`, `colorkit/`) are plain Python
  scripts — run them yourself from the command line, or just ask Claude to run them for you.

See [CAPABILITIES.md](CAPABILITIES.md) for what each individual skill/engine/tool actually does.

## What it does

- **Knows the numbers.** A self-updating Instagram analytics engine (`ig-dashboard/`) tracks
  your last 300 posts with daily history that outlives Meta's 30-day window, feeding a local
  dashboard and an auto-generated stats file the agent reads before any planning.
- **Watches the field.** Competitive + trend radars (`intel/`) pull competitors' reels *with
  view counts* via the official `business_discovery` API (no scraping) and flag rising topics
  from free, keyless sources.
- **Makes the content.** Skills draft carousels/threads and triage comments (draft → approve →
  reply, never auto-send); a local **auto-clip** engine turns one long video into ranked
  vertical shorts (transcribe → highlight → reframe), feeding a Remotion/HyperFrames editing
  suite.
- **Plans and remembers.** A file-based context system (`team/profile.md` + `memory.md`) and a
  written-artifact discipline (plans, handoffs) carry state across sessions; a context-hygiene
  rule keeps long sessions sharp.

## What's inside

See [CAPABILITIES.md](CAPABILITIES.md) for the full explainer of every item below.

| Area | What it is |
|---|---|
| **`ig-dashboard/`** | Self-updating IG analytics engine (`refresh.py`) + a self-contained local dashboard. |
| **`intel/`** | Competitive + trend intelligence radars over official APIs and free keyless sources. |
| **`auto-clip/`** | Local long-video → vertical-shorts engine (transcribe → highlight → reframe → tighten → color → caption), stops at files, never auto-publishes. |
| **`colorkit/`** | Standalone headless color-correction/film-grading engine (also vendored inside `auto-clip/`). |
| **`self-improve/`** | Read-only grader that checks the hub's own content-scoring models against real outcomes and drafts recalibration proposals. |
| **`team/`** | The file-based context system — `profile.md` (fill in first) + `memory.md` (accumulated learnings). `stats.md` is auto-generated (gitignored). |
| **`.claude/skills/`** | 19 custom skills (content, intelligence, video production, and working-method) — see CAPABILITIES.md. |
| **`.claude/workflows/`** | `research-lean.js` (throttle-safe deep research) + `level-up.js` (recurring capability audit). |
| **`docs/video-techniques/`** | A deep video-production knowledge base: a complete reverse-engineered editing-style spec, a SaaS motion-graphics element catalog, and Remotion implementation techniques. |
| **`docs/`** | The working method (adapted from [tworkflow](https://github.com/clarity-digital-development/tworkflow)) + research protocol + reusable plan/review/QA templates. |
| **Root docs** | `CLAUDE.md` (the hub's operating contract, auto-loaded each session), `CAPABILITIES.md` (full tool/skill catalog). |

## Connected capabilities (MCPs)

Wired via `.mcp.json` using env-var placeholders only — **no secrets committed**:

- **Instagram Graph** — insights, comments, media, demographics, publishing *(publishing
  requires explicit per-action confirmation)*.
- **Meta Ads** — campaigns / ad sets / ads / audiences / insights *(read freely; any write is
  confirmed first)*.
- **Research** — Exa + Tavily (search) + Firecrawl (deep crawl / JS render).
- **Media & generation** — ElevenLabs (TTS/voice), Gemini video understanding, FFmpeg, a video
  analyzer, LottieFiles, Figma, fal.ai.
- **Discovery** — Bright Data (keyless-first scanning fallback for the `intel/` radars).

## Setup

1. **Prereqs:** Python 3.12+, Node 20+ (`npx`), `uv`/`uvx`, git, Claude Code (desktop or CLI),
   FFmpeg on PATH.
2. **Secrets via OS env vars (never in files):**
   ```
   setx INSTAGRAM_ACCESS_TOKEN "<your IG Graph token>"
   setx INSTAGRAM_ACCOUNT_ID   "<your IG business account id>"
   ```
   Optional (research / media / auto-clip): `EXA_API_KEY`, `TAVILY_API_KEY`, `FIRECRAWL_API_KEY`,
   `ANTHROPIC_API_KEY` (for `auto-clip/highlight.py`, or run a local Ollama), `ELEVENLABS_API_KEY`,
   `GEMINI_API_KEY`.
3. **MCP servers** load from `.mcp.json` (env-var placeholders). **Fully quit and relaunch**
   Claude Code after setting env vars — they load only on a fresh process. The Meta Ads
   connector is added via browser OAuth.
4. **Replace the placeholder Instagram Account ID** (`YOUR_IG_BUSINESS_ACCOUNT_ID`) in
   `ig-dashboard/refresh.py` and `intel/competitor-radar.py` / `intel/viral-radar.py` with your
   own IG Business Account ID.
5. **Fill in `team/profile.md`** with your own identity, niches, voice, and ventures — or skip
   this and use the [Get started](#get-started--paste-this-first) prompt above to have Claude
   interview you and fill it in for you.
6. **Run the engines:** `python ig-dashboard/refresh.py` · `python intel/competitor-radar.py` ·
   `python intel/trend-radar.py`. A scheduled task can keep history accruing daily.
7. **Auto-clip (optional):** `python auto-clip/transcribe.py <video>` →
   `python auto-clip/highlight.py data/<stem>.transcript.json` →
   `python auto-clip/reframe.py <video> data/<stem>.highlights.json`. Outputs land in
   `auto-clip/out/`.

## Design principles

- **Official APIs first, scraping last** — most competitive data is reachable via
  `business_discovery` and the Ad Library with zero scraping risk.
- **Human-in-the-loop publishing** — agents draft, create containers, and queue actions; you
  make every final publish/reply/DM click.
- **Secrets only in OS env vars** — nothing sensitive touches disk.
- **Context hygiene** — long sessions reset deliberately around 40% (the `context-checkpoint`
  skill + a hook).
- **Written artifacts over conversation** — plans, handoffs, and memory files carry state
  across sessions.

## Credits

Working method adapted from Tanner Carlson's
[tworkflow](https://github.com/clarity-digital-development/tworkflow) (MIT).
Built collaboratively in Claude Code.
