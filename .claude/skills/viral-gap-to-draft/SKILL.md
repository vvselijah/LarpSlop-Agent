---
name: viral-gap-to-draft
description: Turn competitor viral winners into a REPLICABLE-GAP draft for the owner — run the deterministic viral chain (viral-radar → teardown → gap_finder), find where a proven competitor pattern maps onto a lane the owner UNDER-serves by 2026 retention signals, sharpen the top 3-5 gaps (optionally confirming the hook by watching the actual reel), and DRAFT the single best one as a vault idea note. Use when he says "find my content gaps", "what are competitors doing that I'm not", "viral gap", "gap to draft", "steal a viral structure", "what should I copy from competitors", or wants a competitor-grounded next-post idea. Joins competitor VIEWS to his own retention data so each gap is a testable hypothesis, not a guess. DRAFT-only — saves ONE vault idea note for his review, NEVER auto-posts / comments / DMs; the publish click is always the owner's.
---

# Viral gap → draft

Cross competitor winners against the owner's OWN 2026 retention profile, find the
replicable GAPS (proven-elsewhere patterns in lanes he under-serves), sharpen the
top few, and DRAFT the single best one as a vault idea note for his review. This
is the "viral scraper finish": where viral-radar answers WHAT wins and
viral_teardown answers WHY, this answers **"what should THE OWNER make, and where's
his leverage."** The vault contract at `{{VAULT_PATH}}/CLAUDE.md` is law;
this skill DRAFTS only — the final publish click is always the owner's (CLAUDE.md
Rule 1).

**Why this skill exists.** viral-radar ranks competitors by VIEWS; metrics2026 /
watchtime_ideator rank the owner by 2026 RETENTION signals. Those are two different
axes. `intel/gap_finder.py` JOINS them on a shared topic/format pattern so a
"gap" carries BOTH evidence legs (a competitor winner proves the pattern travels;
one of the owner's own numbers proves he under-serves that lane). Each gap is a
**hypothesis to test, not a guarantee** — say so.

## Steps (workspace root: `{{WORKSPACE_ROOT}}`)

1. **Run the deterministic chain (via PowerShell — `python` is NOT on the Bash
   PATH here).** All three engines are read-only and already committed; do not
   edit them. Run in order:
   - `python intel/viral-radar.py`
     → refreshes competitor leaderboards by VIEWS (live `business_discovery`);
     **writes** `intel/viral-report.md`. Makes ~live API calls: if the token is
     expired/throttled or usernames error, it writes an EMPTY report. **If it
     degrades**, do NOT re-run it in a loop — fall back exactly like
     `content-intel-2026`: proceed on the existing `intel/viral-report.md` (if it
     still holds winners) plus the two local engines. Note the degradation in the
     briefing; never fabricate competitor data.
   - `python intel/viral_teardown.py --top 6 --stdout`
     → the "why it works" teardown of the top 6 winners; **writes**
     `intel/viral-teardown.md` and echoes it. (Exits non-zero with a clear message
     if the report is empty — that's the degraded path, not a crash to fix.)
   - `python intel/gap_finder.py`
     → the JOIN; **writes** `intel/viral-gaps.md` (ranked replicable gaps, each
     with both evidence legs + a "what to make") and appends `intel/data/gaps.json`
     history. Exits non-zero cleanly if there are no parseable competitor winners.

   **If the IG token is expired or invalidated**, viral-radar returns an empty report and
   the chain degrades. When that happens, use the most recent NON-empty `viral-report.md` /
   `viral-teardown.md` you can find (working tree or a prior session's), state the data's
   age, and proceed. Do not touch the token; renewal is the owner's.

2. **Read the outputs + his context.** After the runs:
   - `intel/viral-gaps.md` — the ranked gaps (LEAN-IN > FIX > OPEN), each with the
     competitor leg + the owner leg + a re-skin line. This is the spine.
   - `intel/viral-teardown.md` — the per-winner hook/format/retention teardown, to
     enrich the top gaps' "why it works."
   - `team/profile.md` — the owner's voice, ranked niches, ventures (a gap can feed a
     venture: {{YOUR_PRODUCTS}} — route named tools to the owner's products,
     never a competitor's).
   - `team/memory.md` — accumulated learnings; do NOT re-propose a failed idea.

3. **Sharpen the top 3-5 gaps.** For each, tighten the hook + the re-skin into
   the owner's AI/founder lane. **Optionally confirm the hook** by watching the actual
   reel at its permalink via the `gemini-video` or `video-analyzer` MCP (the
   caption is only a proxy — the real cold-open may differ).
   - **NO-INVENTION rule:** every claim must cite card evidence (a `viral-gaps.md`
     line / a `viral-teardown.md` observation / a metrics2026 or watchtime number)
     OR a watched-reel observation. If a reel is unwatchable (private / removed /
     MCP unavailable), the claim stays rubric-level and you SAY so ("caption-based,
     unconfirmed"). Never assert an on-screen detail you didn't watch.

4. **Draft the single top gap as a vault `idea` note (DRAFT, gated).** Copy the
   property block from `{{VAULT_PATH}}/_templates/idea.md` **VERBATIM**:
   ```
   ---
   type: idea
   domain: content
   stage: raw
   status: open
   date_captured: <today>
   tags: []
   ---
   ```
   Never invent or rename a property; leave unknown fields blank. Save to
   `{{VAULT_PATH}}/20-Content/Ideas/<Title-Case>.md` (a Title-Case
   filename of the idea). The body uses the template's four required H2 sections —
   `## The idea`, `## Why it might work`, `## Why it might not`, `## Next step (if
   any)` — written in his voice (per `team/profile.md`: high-energy, plain-spoken,
   direct "you", CAPS for emphasis, disbelief/urgency hooks; faith natural never
   preachy; never corporate), plus a footer:
   ```
   **Source signal:** <the exact viral-gaps.md line> · competitor permalink
   <url> · <the metrics2026 / watchtime_ideator number that makes it a gap>
   ```
   `## Why it might not` MUST carry the cross-axis caveat: competitors are ranked
   by VIEWS, the owner by 2026 retention, joined on a pattern — so this is a
   hypothesis to test, not a guarantee. Use `[[wikilinks]]` for referenced
   people/projects/ventures. This is a DRAFT for his review — it is NOT a publish.

5. **Log ONE dated learning** to `team/memory.md` (newest-first, one line): which
   gap you drafted, its type (LEAN-IN / FIX / OPEN), and the competitor + own-side
   numbers that made it a gap — so the next session builds on it.

## Rules

- **PUBLISH GATE (CLAUDE.md Rule 1): this skill STOPS at a DRAFT vault note.** It
  must NEVER call `publish_reel` / `publish_media` / `publish_carousel` /
  `post_comment` / `reply_to_comment` / `send_dm` or any other publish/comment/DM
  tool. The final post is the owner's click. Container creation and drafts are fine;
  the publish action is his and requires explicit per-action confirmation.
- **Read-only engines.** viral-radar, viral_teardown, gap_finder, metrics2026,
  watchtime_ideator and their data (`store.json`, `viral.json`, `viral-report.md`,
  `viral-teardown.md`) are read-only inputs; do NOT edit them. The skill consumes
  their output. gap_finder writes only its own new files (`viral-gaps.md`,
  `intel/data/gaps.json`).
- **Run Python via PowerShell, not Bash** — `python` is not on the Bash PATH here.
- **Graceful degradation:** if viral-radar's live API is throttled or the token is
  dead, note it and proceed on the most recent non-empty report + the local
  engines — never fabricate competitor data, never loop-retry the API.
- **NO-INVENTION:** every gap claim cites card evidence or a watched-reel
  observation; unwatchable → rubric-level and flagged as unconfirmed.
- **Cross-axis honesty:** always frame a gap as a hypothesis to test — competitor
  VIEWS × the owner retention joined on a pattern, not a guarantee.
- **Route named tools to the owner's products** ({{YOUR_PRODUCTS}}), never a
  competitor's, and lead with the FORMAT — the tool is a light tag.
- **Vault property contract is law** (`{{VAULT_PATH}}/CLAUDE.md` +
  `_templates/idea.md`): copy the `idea` block exactly; never add or rename a
  property; leave unknown fields blank.
- **Rule 3 (CLAUDE.md): secrets only in Windows env vars (`setx`)** — never paste
  `INSTAGRAM_ACCESS_TOKEN` or any token into a vault note or anywhere on disk; this
  tree syncs to OneDrive.
- **Rule 7 (CLAUDE.md): after the run, append one dated learning to
  `team/memory.md`.**
