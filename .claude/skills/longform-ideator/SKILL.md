---
name: longform-ideator
description: Turn the owner's watch-time arbitrage into ranked, structured LONG-FORM content briefs — for each winning "lane" (a category that holds attention and is worth deepening), write a full long-form concept in his voice (title, YouTube-style hook, segment outline, thumbnail/title angle) grounded in a real seed reel + the 2026 signals, and DRAFT each keeper as a vault idea note. Use when he says "long-form ideas", "what should I make a long video about", "turn my reels into long-form", "YouTube ideas", "podcast/video topics", "longform brief", "what holds attention", or wants a data-grounded plan for longer content. Runs longform_engine.py (read-only over his own store.json + competitor viral-report), reads the ranked briefs, and writes prose + optional DRAFT vault idea notes for his review. DRAFT-only — NEVER publishes, schedules, or DMs; the publish click is always the owner's.
---

# Long-form ideation from watch-time arbitrage

Thin, in-session skill on top of `ig-dashboard/longform_engine.py`. The engine does
the math (which categories hold attention, where the watch-vs-views arbitrage is,
which hook family each top-hold reel used, the long-form structure that expands it,
and a deterministic priority rank). This skill turns the engine's ranked briefs into
PROSE in the owner's voice and DRAFTS each keeper as a contract-exact vault idea note for
his review. The vault contract at `{{VAULT_PATH}}/CLAUDE.md` is law; this skill
DRAFTS only — never posts.

**Why this skill exists:** the owner's shorts already prove what holds attention. Long-form
(YouTube, podcast, multi-part) is his biggest untapped lane, and the 2026 IG/YouTube
algorithms both reward watch-time/retention first. `longform_engine.py` finds the lanes
where he holds attention but under-supplies depth; this skill authors the actual concept
so he can shoot it — grounded in a real seed reel + a real number, not vibes.

## Steps (workspace root: `{{WORKSPACE_ROOT}}`)

1. **Run the engine.** Python is NOT on the Bash PATH here — run it via **PowerShell**
   (`python ...`), read-only over local `store.json` + `intel/viral-report.md`. It
   already exists and is verified; do not edit it.
   - `python ig-dashboard/longform_engine.py`  (add `--n 5` for more briefs/lane,
     `--days 30` to restrict the window, `--no-competitor` to skip the viral-report
     cross-reference). It **writes** `ig-dashboard/data/longform-briefs.json` (the
     structured briefs) and `ig-dashboard/data/longform-briefs.md` (the readable report).
   - If it prints `FATAL: store.json not found` or `no posts in window`, stop and tell
     the owner the dashboard needs a refresh (`ig-dashboard/refresh.py`) — do not fabricate.
   - If the header notes a degraded run (metrics2026 unavailable, or viral-report
     missing/skipped), carry that caveat into the briefing — don't hide it.

2. **Read the engine output + his context.**
   - `ig-dashboard/data/longform-briefs.json` — the ranked briefs (lane, lane_flag,
     lane_priority, seed reel fields, hook_family, longform_structure, competitor_xref).
     This is the source of truth for the ideation; read it, don't re-derive it.
   - `team/profile.md` — the owner's voice + ranked niches + ventures (an idea can feed a
     venture like {{YOUR_PRODUCTS}}).
   - `team/memory.md` — accumulated learnings; **do NOT re-pitch a known flop** or an
     already-proposed angle. If a brief's lane/angle was flagged as a miss, skip it or
     note why it's different now.

3. **Keep 2–4 briefs.** From the ranked list, keep the top briefs (default 2–4), skipping
   any whose lane/angle memory.md flags as a known flop, and any that duplicate a seed
   already covered. Prefer the **under-posted** lanes (the arbitrage win) over neutral ones
   at equal priority. Lead with the honest limiter the report states: avg-watch is RAW
   seconds + a RELATIVE category signal, NOT true % completion (no per-post duration from
   Meta).

4. **For each kept brief, write PROSE in the owner's voice.** Per `team/profile.md`
   (high-energy, plain-spoken, direct "you", CAPS for emphasis, disbelief/urgency hooks;
   faith natural never preachy; never corporate). For each kept brief produce:
   - **Title** — the long-form working title (YouTube/podcast style).
   - **YouTube-style hook** — the first 10–15 seconds, in his voice, expanding the seed
     reel's hook family into a reason to watch a LONGER piece.
   - **Segment outline** — 4–7 beats following the brief's `longform_structure`
     (e.g. disbelief → "what actually happened + why it matters + what to do about it").
   - **Thumbnail / title angle** — the visual + text angle for the click.
   - Cite the **source signal**: the exact seed reel (hold seconds, views, date, 2026
     score) + the lane's arbitrage flag + any competitor winner the xref surfaced. No vibes.

5. **Save each KEPT brief as a contract-exact vault idea note (DRAFT, gated).** Follow the
   vault contract EXACTLY (`{{VAULT_PATH}}/CLAUDE.md` + `_templates/idea.md`):
   - **Copy the property block from `{{VAULT_PATH}}/_templates/idea.md` verbatim:**
     `type: idea`, `domain: content`, `stage: raw`, `status: open`,
     `date_captured:` today (`YYYY-MM-DD`), `tags: []`. Never invent or rename a property;
     leave any unknown field blank.
   - Save to `{{VAULT_PATH}}/20-Content/Ideas/`.
   - **Filename: stable, Title-Case, = lane + hook-slug + date**, e.g.
     `AI Tech - Disbelief Breakdown - 2026-07-02.md` (slug the lane + hook family so the
     same lane/hook on the same day maps to the same file — deterministic, no dupes).
   - **Body** (under the copied property block): the Title, the YouTube-style hook, the
     segment outline, the thumbnail/title angle, and a **Source signal** line citing the
     exact seed reel + arbitrage flag + competitor winner. Use `[[wikilinks]]` for any
     referenced people / projects / ventures.
   - **If the note already exists:** do NOT blind-overwrite. Show the owner the diff and update
     the body/YAML only WITH his confirmation. Never clobber an existing idea note silently.
   - This is a DRAFT for his review — it is NOT a publish.

6. **Print the ranked brief list in chat.** A tight summary: each kept brief's rank, lane,
   hook family, working title, and the one number it rides. Note any skipped-for-flop
   briefs and the degraded-run caveat if present.

7. **Log ONE dated learning to `team/memory.md`** (newest-first, one line): which lane /
   hook family led the long-form briefing and the angle proposed — so the next session
   builds on it and doesn't re-pitch it.

## Rules

- **PUBLISH GATE — this skill stops at DRAFT vault notes.** It NEVER publishes, schedules,
  comments, or DMs on any platform, and never calls any `publish_*` / `post_comment` /
  `send_dm` / `reply_to_comment` tool. The final publish/schedule click is ALWAYS the owner's
  (CLAUDE.md standing rule 1).
- **Read-only engine + inputs.** Do NOT edit `longform_engine.py`, `watchtime_ideator.py`,
  `metrics2026.py`, `store.json`, `viral-report.md`, or any engine file. This skill consumes
  the engine's output (`longform-briefs.json` / `.md`); it does not change the engine.
- **Run Python via PowerShell, not Bash** — `python` is not on the Bash PATH in this hub.
- **Vault property contract is law** (`{{VAULT_PATH}}/CLAUDE.md` +
  `_templates/idea.md`): copy the `idea` block exactly; never add or rename a property;
  leave unknown fields blank. Idea notes go to `20-Content/Ideas/` with `domain: content`,
  `stage: raw`, `status: open`.
- **Never blind-overwrite an existing idea note** — update body/YAML only with the owner's
  explicit confirmation.
- **Honest limiter, always.** avg-watch is RAW seconds + a RELATIVE category signal, NOT
  true % completion (Meta exposes no per-post video duration). State it; don't over-claim
  retention.
- **Don't re-pitch a known flop.** Check `team/memory.md` before keeping a brief; skip or
  differentiate anything already tried and flagged as a miss.
- **Secrets stay in env vars** (CLAUDE.md rule 3) — never paste `INSTAGRAM_ACCESS_TOKEN` or
  any token into a vault note or anywhere on disk; this tree syncs to OneDrive.
- **Ground every idea in a number** pulled from the brief (the seed reel's hold/views/2026
  score, the lane's arbitrage flag, or a competitor winner). No un-sourced ideas.
- **After the run, append one dated learning to `team/memory.md`** (CLAUDE.md rule 7).
