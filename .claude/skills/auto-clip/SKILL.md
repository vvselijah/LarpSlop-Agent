---
name: auto-clip
description: Turn one long video (10-30 min YouTube, 1-2 hr podcast/interview) into ranked 9:16 vertical shorts using the local auto-clip engine — transcribe, let Claude pick the best self-contained moments, and cut + reframe them to 1080x1920 in out/ for the owner to review. Use when he says "clip this video", "make shorts/reels from this", "turn this podcast into clips", "auto-clip", "find the best moments", "cut this into shorts", or hands over a long video to repurpose. Stops at files in out/ — NEVER publishes.
---

# Auto-Clip — long video → vertical shorts (local)

Drives the `auto-clip/` engine (entry scripts at `{{WORKSPACE_ROOT}}\auto-clip\`).
The engine adds transcribe, the highlight "brain", and 9:16 reframe on top of the shared
editing/rendering tooling.
The engine **stops at files in `out/`** and prints a manifest — it NEVER publishes (CLAUDE.md rule 1).

## When to run which path
- **Interactive (default, this skill):** Claude is the highlight selector — `--provider agent`. No API key,
  no Ollama, no install. Best quality, and it's free.
- **Unattended/scheduled:** `--provider anthropic` (needs `ANTHROPIC_API_KEY`) or `--provider ollama`
  (needs local Ollama). Only wire these when chaining auto-clip into your own scheduled/automation
  task (see ENVIRONMENT-SETUP.md's note on recreating scheduled-task wrappers for your own schedule).

## Steps (run from the `auto-clip/` folder; use PowerShell — `python` is not on the Bash PATH here)

1. **Locate the source video** the owner names (a file path, or something already in the tree). Confirm it exists.
   Probe it if useful (`mcp__ffmpeg__get-video-info`). Note its aspect ratio — see step 4.

2. **Transcribe** to word-level JSON:
   `python transcribe.py <video> [--model base.en] [--device cpu]`
   → writes `data/<stem>.transcript.json`. CPU/int8 by default (≈12x realtime). Once torch cu128 + cuDNN9
   are installed, add `--device cuda` for a big speedup (GPU fix is a separate, the owner-gated multi-GB install).

3. **Select highlights — Claude IS the brain** (two-step agent provider, keeps seg→time mapping deterministic):
   - `python highlight.py data/<stem>.transcript.json --provider agent --n 6`
     → writes `data/<stem>.agent-prompt.json` (the numbered transcript + the task) and stops.
   - **Read that brief and make a genuine editorial selection.** Each clip MUST open on a scroll-stopping
     hook, contain exactly ONE complete idea, and stand alone (prefer 20–60s). Favor concrete payoffs —
     numbers, secrets, bold claims. **Lean into whatever niches `team/profile.md`'s "Content niches" list
     ranks highest** (and `team/stats.md` once `ig-dashboard/` has generated it) — rank picks in the
     owner's top niches highest.
   - Write your picks to `data/<stem>.picks.json` as a JSON array, each item exactly:
     `{"start_seg": int, "end_seg": int (inclusive), "title": str, "hook": str, "score": 0-100, "reason": str}`.
   - `python highlight.py data/<stem>.transcript.json --provider agent --from-picks data/<stem>.picks.json`
     → validates, snaps to segment boundaries, sorts by score, writes `data/<stem>.highlights.json`.

4. **Reframe + cut** to 9:16 and deliver:
   `python reframe.py <video> data/<stem>.highlights.json [--encoder libx264]`
   → writes `out/<stem>_clip<NN>.mp4` (1080×1920, H.264, AAC) + `out/<stem>.manifest.json`.
   - If the source is already ~9:16, `reframe.py` trims + encodes; if it's a single-subject wide shot it center-crops.
   - **For a WIDE / 16:9 multi-person source (interview/podcast), use `facetrack.py` instead** — it follows ONE
     chosen speaker (OpenCV Haar lock-and-hold; FFmpeg `sendcmd` crop, audio kept):
     `python facetrack.py <video> --start S --end E --target largest|left|right --name <clipNN>` → `out/<name>_track.mp4`.
     Run it per-highlight with the speaker featured in that clip (pick `--target` by glancing at a frame + the
     transcript). v2 = **LR-ASD active-speaker AUTO-switch / multicam** (not yet built — a future enhancement).
   - Swap `--encoder h264_nvenc` only after the GPU (torch cu128) is enabled.

5. **Caption (recommended) — burn word-timed captions + clean audio:**
   `python caption.py data/<stem>.transcript.json data/<stem>.highlights.json [--style word-pop|block] [--no-clean-audio]`
   → writes `out/<clip>_cap.mp4`. Default = **word-pop** (karaoke: the spoken word highlighted) + **audio cleanup**
   (loudnorm/afftdn — the biggest amateur-vs-pro tell). Needs the transcript's word-level `words[]`. For the
   premium animated house style instead, use the `caption-engine` skill (Remotion, heavier); see `viral-shortform-2026`.

6. **Report the manifest** to the owner: per clip — rank, file, title, hook, duration. These are review files in
   `out/`, NOT posted. Offer the obvious next steps (below) but do not act on them without his go-ahead.

## Optional polish — tighten pacing (cut dead air + um/uh)
When a clip drags, run `tighten.py` BEFORE captioning to remove long silences + disfluencies (it uses the
word-level transcript, cleaner than `silencedetect`):
`python tighten.py <source> --transcript data/<stem>.transcript.json --start S --end E --name <clipNN>`
→ `out/<clipNN>_tight.mp4` + a remapped `data/<clipNN>.tight.transcript.json`. Then caption the tightened clip:
`python caption.py data/<clipNN>.tight.transcript.json --clip out/<clipNN>_tight.mp4`. (For a wide source, run
`facetrack.py` on the tightened clip first, then caption its output.) Default filler set is conservative
(um/uh/er...), NOT like/so/you-know.

## Next layer (offer, don't auto-run)
- **Captions:** built-in via `caption.py` (step 5, pure-FFmpeg). For the premium animated house style instead,
  wire the word-level transcript into the `caption-engine` skill; see `viral-shortform-2026` for polish.
- **B-roll / platform export:** `broll-inserter` + `platform-exporter` for finishing.
- **Carousel cross-format:** feed a top clip's transcript to the `carousel-builder` skill for a saveable swipe post.

## Rules (CLAUDE.md)
- **Rule 1 — never publish/post without explicit per-action confirmation.** The engine stops at `out/`.
  Any future IG-API publish path must be **voice-only / original-audio** (rule 4) with a
  `get_content_publishing_limit` pre-flight; the per-action confirmation is always the owner's click.
- **Rule 3 — secrets only in env vars**, never written to files (OneDrive-synced). The agent provider needs none.
- **First engine with third-party deps** (`faster-whisper`, FFmpeg, `opencv-python` for facetrack) —
  see `auto-clip/requirements.txt`; the agent highlight path itself needs nothing beyond a transcript.
- **Rule 7 — after a real repurposing run, append one dated learning to `team/memory.md`** (which source, which
  niches ranked highest, anything about clip quality).
