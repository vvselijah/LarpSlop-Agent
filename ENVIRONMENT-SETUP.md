# ENVIRONMENT-SETUP.md — matching the original account-level setup

This repo (bucket 1, see [CAPABILITIES.md](CAPABILITIES.md)'s last section) gives you everything
that was actually custom-built for this hub. It can't give you buckets 2 and 3 — those live in
*your own* Claude Code account, not in git. This doc is the checklist for closing that gap
yourself.

## Part 1 — Claude Code itself (nothing to do)

Base tools (Bash/Read/Edit/Write/Grep/Glob), `CLAUDE.md` auto-loading, `@file` references,
subagent delegation, hooks, prompt caching, IDE integration, vision — all of this comes with
Claude Code itself. If you're running Claude Code (desktop app or CLI) and signed in, you
already have it. Nothing to install.

## Part 2 — Install the same plugin-marketplace skills

The video/content-editing skill suite and the business-function skill bundles referenced
throughout this toolkit are **not part of this repo** — they're installed from Claude Code's
own official, public plugin marketplace (`claude-plugins-official`). In an **interactive**
Claude Code session (a normal terminal or the desktop app — these install commands aren't
available in a non-interactive/automated session), run `/plugin` to browse the marketplace, or
`/plugin install <name>@claude-plugins-official` for a specific one. If `/plugin` isn't
available in your Claude Code version, check Settings → Plugins/Marketplace in the desktop app.

**Video, motion, and content-production skills** (confirmed present in the original setup —
install whichever you'll actually use; you don't need all 41 if you're not doing video work):

- Hyperframes ecosystem: `hyperframes`, `hyperframes-cli`, `hyperframes-media`,
  `hyperframes-registry`, `contribute-catalog`
- Animation adapters used by Hyperframes: `animejs`, `css-animations`, `gsap`, `lottie`, `three`,
  `typegpu`, `waapi`, `tailwind`, `website-to-hyperframes`
- Remotion ecosystem: `remotion-best-practices`, `remotion-longform`, `remotion-to-hyperframes`
- Higgsfield generation: `higgsfield-generate`, `higgsfield-marketplace-cards`,
  `higgsfield-product-photoshoot`, `higgsfield-soul-id`
- Editing/production: `caption-engine`, `broll-inserter`, `platform-exporter`,
  `transition-library`, `template-creator`, `template-library`, `color-grade-system`,
  `brand-aesthetic-guide`, `robthebank-style`, `carson-raps-style`, `edit-video`, `auto-editor`,
  `frame-by-frame-video`, `video-intake`, `podcast-interview-editor`, `reel-analytics`,
  `viral-shortform-2026`, `agentic-build-loop`

(`dev-workflow` and `context-checkpoint` are also available in this marketplace, but you
already have both as project-level skills in this repo's `.claude/skills/` — no need to
install them separately.)

**Business-function skill bundles** (only relevant if your work spans these — optional, browse
and pick what's useful): `legal`, `marketing`, `sales`, `data`, `figma`, `small-business`,
`operations`, `airtable`, `finance`, `enterprise-search`, `base44`, `fastly-agent-toolkit`,
`cowork-plugin-management`, `anthropic-skills`, `productivity`, `design`. These showed up as
plugin-namespaced skills (e.g. `marketing:campaign-plan`) in the original setup — same
marketplace, install the ones that match your own work.

## Part 3 — Connect the same MCP servers / integrations

These are connected per Claude Code account or machine, not per repo — you'll need to set each
one up yourself if you want it:

| Tool | What it needs | How |
|---|---|---|
| **computer-use** | Desktop screen/app control | Claude Desktop app feature — enable it in-app; you'll be prompted to grant access per application. |
| **claude-in-chrome** | Browser automation | Install the Chrome extension from the Chrome Web Store, then connect it to your Claude Code session. |
| **Slack** | Workspace OAuth | Connect via your claude.ai connector settings (or `/mcp` in an interactive session), authorize your Slack workspace. |
| **Higgsfield** | Their own account | A hosted MCP connector — needs a Higgsfield account; connect via claude.ai connector settings or `claude mcp add`. |
| **Desktop Commander** | None (local) | Marketplace plugin, or add directly: source is `github.com/wonderwhy-er/DesktopCommanderMCP`. |
| **PDF viewer** | None (local) | Available via the plugin marketplace. |
| **Scheduled tasks / cron** | None | Built into Claude Code itself (the `schedule` skill + cron tools) — nothing extra to connect. |

Exact menu paths vary by Claude Code version and client (desktop vs. CLI vs. web) — if a step
above doesn't match what you see, check that client's own docs for "plugins" or "MCP servers,"
or ask Claude directly (`/help`, or just ask "how do I connect an MCP server here").

## What you do NOT need any of this for

Everything cataloged in [CAPABILITIES.md](CAPABILITIES.md) — the 16 skills, 2 workflows, 4
engines, and the 13 MCP servers in `.mcp.json` — works with **just this repo** plus your own API
keys/tokens (see [CLAUDE.md](CLAUDE.md)'s setup checklist). Parts 2 and 3 above are only for
matching the *broader* Claude Code account setup the original hub's owner happened to have —
not required to use anything this repo actually ships.
