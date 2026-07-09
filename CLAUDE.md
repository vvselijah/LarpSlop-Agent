# CLAUDE.md — LarpSlop-Agent (workspace root)

This folder is a blank-slate AI-agent-team hub template: a working set of Claude Code skills,
local Python engines, and MCP connections for running a creator/founder's content, analytics,
and business ops. It started life as a real, in-production hub — this copy has had every piece
of personal/business-identifying content stripped out so you can make it yours. Read this file
first; it routes you everywhere else. See [CAPABILITIES.md](CAPABILITIES.md) for a full explainer
of every skill, workflow, engine, and MCP tool included.

## First things to do

1. **Fill in `team/profile.md`** — your name, handle, niches, voice, ventures. Every content
   skill reads this before doing anything.
2. **Point the vault paths at your own notes system.** Several skills write draft notes to a
   `{{VAULT_PATH}}` (an Obsidian-style vault, or any folder of markdown notes with a
   `_templates/idea.md` template and a `20-Content/Ideas/` folder). Either adopt that
   convention in your own notes tool, or search-and-replace `{{VAULT_PATH}}` for wherever
   yours lives.
3. **Set your own secrets via OS environment variables** (`setx` on Windows, `export` in your
   shell profile on macOS/Linux) — never in files, per the rule below. See `.mcp.json` for
   which env vars each connected tool expects (e.g. `INSTAGRAM_ACCESS_TOKEN`,
   `INSTAGRAM_ACCOUNT_ID`, `ELEVENLABS_API_KEY`, `EXA_API_KEY`, `TAVILY_API_KEY`,
   `FIRECRAWL_API_KEY`).
4. **Replace the placeholder IG Account ID** in `ig-dashboard/refresh.py` and
   `intel/competitor-radar.py` / `intel/viral-radar.py` (`YOUR_IG_BUSINESS_ACCOUNT_ID`) with
   your own Instagram Business Account ID (Meta Business Suite → Settings).
5. **Read [CAPABILITIES.md](CAPABILITIES.md)** for what every skill/engine/tool actually does
   before you start using them.
6. **Optional — [ENVIRONMENT-SETUP.md](ENVIRONMENT-SETUP.md)**: if you want the broader
   Claude Code account setup (the video-editing plugin suite, extra MCP connectors like
   computer-use/Slack/Higgsfield) to match the original hub's owner, that doc is the checklist.
   Not required to use anything in this repo.

## Read-first map

| When you're doing… | Read / use |
|---|---|
| Anything (session start) | This file, then [CAPABILITIES.md](CAPABILITIES.md) |
| Matching the broader account-level setup (plugins, extra MCPs) | [ENVIRONMENT-SETUP.md](ENVIRONMENT-SETUP.md) |
| Content or business planning | `team/profile.md` (who you are) + `team/stats.md` (live numbers, once `ig-dashboard/` has run) + `team/memory.md` (accumulated learnings) |
| Vault note work | Your own notes vault's CLAUDE.md/contract, once you set one up |
| Building/changing a Python engine, or any long session | `docs/` — working method (`dev-workflow` + `context-checkpoint` skills) |
| ANY research task | `docs/RESEARCH-PROTOCOL.md` — try direct WebFetch/API first; use the `research-lean` workflow (not the throttle-prone built-in `deep-research`) for surveys; one workflow at a time |

## Standing rules (non-negotiable)

1. **Never publish, post, comment, or DM on any platform without explicit per-action
   confirmation from you.** Drafts and container-creation are fine; the final publish click
   is yours.
2. **Meta Ads:** read/report freely; confirm before ANY write (create, edit, pause, budget).
3. **Secrets:** only in OS environment variables (`setx` / `export`) — never in files,
   especially if this tree syncs to a cloud drive (OneDrive/Dropbox/iCloud/etc.).
4. **IG API publishing:** voice-only / original-audio reels only (API-published reels can't
   use licensed/trending audio). Pre-flight with `get_content_publishing_limit` before bulk
   publishing.
5. **Notes vault:** if you set one up with a property-based contract, follow it exactly;
   never invent property names; keep a `_templates/` folder as the schema.
6. **After a planning run or experiment, append one dated learning to `team/memory.md`.**

## Working method (adapted from Tanner Carlson's `tworkflow`, applied where valid)

Source: **https://github.com/clarity-digital-development/tworkflow** (MIT). Lives in `docs/`
(skills in `.claude/skills/`). **Apply it where it fits your setup; don't over-apply it.**

- **Context hygiene — the 40% rule.** If your sessions run long and heavy, and your
  continuity model relies on session handoffs, reset deliberately at the next clean
  boundary once context passes ~40% — don't wait for auto-compact. The `context-checkpoint`
  skill measures real usage and walks the compact-vs-clear call; a hook in
  `.claude/settings.json` auto-nudges at 40%. **Before any `/clear` or `/compact`, write a
  baton note** (`docs/templates/SESSION-HANDOFF.md`).
- **`dev-workflow` (Plan→Implement→Review→QA→Ship→Retro) — for CODE changes only.** Use the
  full loop when changing the Python engines (`ig-dashboard/refresh.py`, `intel/*.py`) or any
  dashboard UI: write a `docs/plans/<date>-<slug>.md` from the PLAN template, verify premises
  against the real code, then the three review lenses + QA. **Lighter touch for docs/content
  edits** — those aren't the dev loop's target; a one-line plan inline is enough.

## Capability quick-map

See [CAPABILITIES.md](CAPABILITIES.md) for the full explainer of everything below.

- **IG data + publishing:** `instagram` MCP (insights, comments, publish, DMs) + `ig-dashboard/`
  (analytics engine + local dashboard)
- **Ads:** `meta-ads` MCP (official, OAuth-managed)
- **Content intelligence:** `intel/` (competitor + trend radars), `content-intel-2026` skill
- **Content creation:** `carousel-builder`, `cinematic-hero-carousel`, `weekly-content-plan`,
  `comment-triage`, `product-ad-ideator`, `longform-ideator`, `viral-gap-to-draft` skills
- **Video production:** `auto-clip/` engine (long video → ranked 9:16 shorts) + `colorkit/`
  (headless color-grading engine) + `remotion-scene-director`, `beat-synced-launch-ad`,
  `reference-signature-extractor` skills + the `docs/video-techniques/` knowledge base
- **Research:** Exa + Tavily (search) + Firecrawl (deep crawl), the `research` skill +
  `research-lean` workflow
- **Self-improvement:** `self-improve` skill (grades the hub's own scoring models against
  real outcomes), `level-up` skill + workflow (recurring capability/frontier audit)
- **Working method:** `dev-workflow`, `context-checkpoint` skills

## Folder map

- `team/` — the context system: `profile.md` (fill this in first) / `stats.md`
  (auto-generated, gitignored) / `memory.md` (accumulated learnings) / `state-of-play.md`
  (strategic synthesis, fill in once you have data)
- `ig-dashboard/` — analytics engine + local dashboard
- `intel/` — competitive intelligence radars (competitor view-counts, trend early-warning)
- `auto-clip/` — long-video → vertical-shorts engine (+ vendored `colorkit/` color stage)
- `colorkit/` — standalone headless color-correction/grading engine
- `self-improve/` — read-only grader that checks the hub's own scoring models against
  real outcomes
- `docs/` — working method reference (`workflow/`) + templates (PLAN, REVIEW, QA,
  SESSION-HANDOFF, SELF-IMPROVE-PROPOSAL) + research protocol/setup guides
- `docs/video-techniques/` — deep video-production reference docs (editing-style spec,
  motion-graphics element catalog, Remotion implementation techniques)
- `tools/` — small standalone utilities (`ig-grab.ps1` — import your own IG content for
  analysis via yt-dlp)
- `CAPABILITIES.md` — full explainer of every skill/workflow/engine/MCP tool in this repo
