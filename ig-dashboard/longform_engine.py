"""
longform_engine.py -- the "long-form creation engine": turn @youraccount's own
watch-time arbitrage into ranked, structured LONG-FORM briefs.

WHY THIS EXISTS
---------------
watchtime_ideator.py already finds which of the owner's categories hold attention
the longest and where the watch-time-vs-views arbitrage is (holds attention but
under-posted = the bet; gets views but low hold = skip-rate risk). It stops at a
report + seed reels. This engine takes the NEXT step: for each winning "lane" it
picks the top-hold seed reels, classifies the HOOK the short used (6 families),
maps that hook to a concrete LONG-FORM STRUCTURE, cross-references what
competitors are winning with in the same niche, and ranks the resulting briefs by
a deterministic long-form priority. The output is a ranked brief set the
`longform-ideator` skill turns into prose + vault idea notes for the owner's review.

The core editable IP is STRUCTURE_MAP (module-level): the hook-family -> long-form
structure playbook. Tune it there in one place.

HONEST LIMITER (stated in the report header too, mirroring watchtime_ideator):
Meta exposes NO per-post video duration on the IG Media object, so avg-watch is
RAW seconds and a RELATIVE category signal, NOT true % completion. A 17s hold on
a 20s reel is near-complete; 17s on a 90s reel is a big drop-off. Treat the
seconds as a relative category signal, not absolute retention.

ADDITIVE + READ-ONLY: reads ig-dashboard/data/store.json (via watchtime_ideator's
loader) and, best-effort, intel/viral-report.md. Reuses watchtime_ideator +
metrics2026 for their verified contracts. Does NOT modify store.json, refresh.py,
viral.json, viral-report.md, or any other engine's files -- it only writes its OWN
new outputs: data/longform-briefs.json + data/longform-briefs.md. Never publishes,
comments, or DMs. Pure stdlib (json, statistics, sys, argparse, re, datetime,
pathlib, collections).

Usage:
  python longform_engine.py                 # write briefs + print summary
  python longform_engine.py --n 5           # 5 briefs per lane (default 3)
  python longform_engine.py --days 30       # restrict window (default: all history)
  python longform_engine.py --no-competitor # skip the viral-report cross-reference
  python longform_engine.py --self-test
"""

import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

# Reuse the verified watch-time contract (load/window/category_stats/arbitrage/
# seeds/score-lookup + the MIN_N and NOISE gates + per-post field access). This
# engine is a thin structuring layer on top of it, so it never re-implements the
# aggregation math.
import watchtime_ideator as wt

# Best-effort: the canonical 2026 ranker, so briefs can carry the same composite
# score the rest of the hub uses. If it is unavailable the 2026-score term is
# dropped and the priority weights are re-normalized (noted in the header).
try:
    import metrics2026  # sibling module in ig-dashboard/
    _HAVE_METRICS = True
except Exception:
    metrics2026 = None
    _HAVE_METRICS = False

BASE = Path(__file__).resolve().parent
STORE = BASE / "data" / "store.json"
VIRAL_REPORT = BASE.parent / "intel" / "viral-report.md"
BRIEFS_JSON = BASE / "data" / "longform-briefs.json"
BRIEFS_MD = BASE / "data" / "longform-briefs.md"

# Re-export the gates from watchtime_ideator so the thresholds stay single-sourced.
MIN_N = wt.MIN_N
NOISE_CATEGORIES = wt.NOISE_CATEGORIES


def log(msg):
    """cp1252-safe console line, mirroring the other engines' log() helper."""
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("cp1252", "replace").decode("cp1252"))


# --------------------------------------------------------------------------- #
# Hook classification -- the 6 families (stdlib keyword map)
# --------------------------------------------------------------------------- #
# Each family is a (name, [keyword substrings]) pair. Matched case-insensitively
# against the caption. First family with a hit wins (order matters: the more
# specific "comment-bait" is checked before generic families). A caption with no
# hit -> the "expanded" fallback family.

HOOK_FAMILIES = [
    ("disbelief",
     ["can't believe", "cant believe", "unbelievable", "insane",
      "audacity", "ain't no way", "aint no way"]),
    ("demonstration",
     ["watch the whole", "wait for it", "trust me"]),
    ("comment-bait",
     ["comment the word", "dm me", "i'll send you", "ill send you", "comment "]),
    ("confession",
     ["what it cost me", "i lost", "nobody tells you", "what success cost"]),
    ("how-to",
     ["how i", "the way to", "steps to"]),
]

# The core editable IP: hook family -> the long-form structure that expands it.
STRUCTURE_MAP = {
    "disbelief":
        "The full breakdown: what actually happened + why it matters + what to do about it",
    "demonstration":
        "Full walkthrough, unedited + the 3 things the 30-sec clip couldn't show",
    "comment-bait":
        "Deep-dive tutorial + the resource on-screen, no comment gate",
    "confession":
        "The full story, start to finish + what I'd do differently",
    "how-to":
        "The complete playbook: every step, the mistakes, the numbers",
    # fallback family key
    "expanded":
        "Expanded explainer: the short was the hook; here's the whole argument",
}


def classify_hook(caption):
    """Classify a caption into one of the 6 hook families via a keyword map.

    Returns the family key (a key of STRUCTURE_MAP). A None/empty caption or one
    that matches nothing falls back to 'expanded'. Pure + None-safe so the
    self-test can feed fabricated strings.
    """
    text = (caption or "").lower()
    if not text.strip():
        return "expanded"
    for name, keywords in HOOK_FAMILIES:
        for kw in keywords:
            if kw in text:
                return name
    return "expanded"


def map_structure(hook, cat=None):
    """Map a hook family -> its long-form structure sentence via STRUCTURE_MAP.

    `cat` is accepted for future per-category tuning but is not currently used to
    branch (kept in the signature so callers/self-test can pass it). Unknown hook
    keys degrade to the 'expanded' fallback.
    """
    return STRUCTURE_MAP.get(hook, STRUCTURE_MAP["expanded"])


# --------------------------------------------------------------------------- #
# Competitor cross-reference (best-effort parse of intel/viral-report.md)
# --------------------------------------------------------------------------- #
# viral-report.md is markdown with per-niche section headers ("## money-finance",
# "## motivation", "## new-parent", "## ai-entrepreneur", plus a "biggest hits"
# section) and bullet lines shaped like:
#   - **910,000 views** (eng 2.3%, 2.5x @creator_c's median) | @creator_c | DATE |
#     REELS | caption text | https://.../reel/XXXX/
# We only need a best-effort read: 0-3 rows for the niche that maps to a store
# category. If the file is missing/throttled/unparseable, return [] (never crash,
# never fabricate).

# Map the store's own `category` label -> the viral-report niche section slug(s).
# A category may map to more than one niche; first non-empty match wins.
CATEGORY_TO_NICHE = {
    "AI / Tech": ["ai-entrepreneur"],
    "Founder / Business": ["money-finance", "ai-entrepreneur"],
    "Money / Finance": ["money-finance"],
    "Motivation / Life": ["motivation"],
    "Faith": ["motivation"],
    "Child Safety / PSA": ["new-parent"],
}

# Parse a viral-report bullet line. Lenient: only requires the "views" count and
# the pipe-delimited tail; anything missing is filled with "".
_VIEWS_RE = re.compile(r"\*\*([\d,]+)\s+views\*\*")


def _parse_viral_line(line):
    """Parse one viral-report bullet into a dict, or None if not a data line."""
    s = line.strip()
    if not s.startswith("- "):
        return None
    m = _VIEWS_RE.search(s)
    if not m:
        return None
    try:
        views = int(m.group(1).replace(",", ""))
    except ValueError:
        return None
    parts = [p.strip() for p in s.split("|")]
    handle = next((p for p in parts if p.startswith("@")), "")
    permalink = next((p for p in parts if p.startswith("http")), "")
    # caption = the pipe-cell before the URL (or the last non-url cell)
    caption = ""
    for p in parts:
        if p.startswith("http") or p.startswith("- ") or p.startswith("@"):
            continue
        if p in ("REELS", "VIDEO", "IMAGE", "CAROUSEL_ALBUM"):
            continue
        if re.match(r"\d{4}-\d{2}-\d{2}", p):
            continue
        caption = p
    return {"views": views, "handle": handle,
            "caption": caption[:140], "permalink": permalink}


def _read_viral_sections(text):
    """Split viral-report markdown into {niche_slug: [line, ...]} by '## ' headers."""
    sections = defaultdict(list)
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            # header text -> slug: lowercase, strip emoji/punctuation, spaces->-
            head = line[3:].strip().lower()
            head = re.sub(r"[^a-z0-9 \-]", "", head).strip()
            head = head.replace(" ", "-")
            current = head
        elif current is not None:
            sections[current].append(line)
    return sections


def competitor_xref(niche_category, report_path=None, disabled=False, report_text=None):
    """Return up to 3 competitor winner rows for a store category, best-effort.

    `niche_category` is the store's category label (e.g. "Money / Finance"). It is
    mapped to the viral-report niche slug(s) via CATEGORY_TO_NICHE. Returns [] if
    disabled (--no-competitor), if the report is missing/unreadable, or if no
    matching niche has parseable rows. `report_text` lets the self-test inject a
    fabricated report without touching disk.
    """
    if disabled:
        return []
    if report_text is None:
        path = Path(report_path) if report_path else VIRAL_REPORT
        if not path.exists():
            return []
        try:
            report_text = path.read_text(encoding="utf-8")
        except Exception:
            return []
    try:
        sections = _read_viral_sections(report_text)
    except Exception:
        return []
    for niche in CATEGORY_TO_NICHE.get(niche_category, []):
        rows = []
        for line in sections.get(niche, []):
            parsed = _parse_viral_line(line)
            if parsed:
                rows.append(parsed)
        if rows:
            rows.sort(key=lambda r: r["views"], reverse=True)
            return rows[:3]
    return []


# --------------------------------------------------------------------------- #
# Long-form priority ranking (deterministic blend)
# --------------------------------------------------------------------------- #

def longform_priority(lane, seed_score_2026, use_metrics=True):
    """Deterministic long-form priority for one lane, in [0, 1] (higher = better).

    A blend of four terms, all normalized to [0, 1]:
      (a) HOLD PERCENTILE  -- the lane's avg-hold rank within eligible lanes
          (passed in on the lane as `hold_pct`). The category's retention strength.
      (b) ARBITRAGE        -- +bonus if under-posted (post MORE), -penalty if
          skip-risk (rides reach, weak retention). Passed as `arb` in [-1, 1].
      (c) SEED 2026 SCORE  -- the top seed reel's metrics2026 composite (0..1).
          Dropped + weights re-normalized when metrics2026 is unavailable.
      (d) CONSISTENCY      -- tight-IQR bonus: 1 - (iqr / mean_watch), clamped
          [0,1]. A category that holds attention EVERY time, not on one fluke.

    Weights (sum to 1 with metrics on): hold .40, arbitrage .25, 2026 .20,
    consistency .15. With metrics off the .20 is re-distributed proportionally
    across the other three (so the ranking stays a proper convex blend).
    """
    hold_pct = lane["hold_pct"]              # [0, 1]
    arb = lane["arb"]                         # [-1, 1]
    consistency = lane["consistency"]         # [0, 1]

    arb_term = (arb + 1.0) / 2.0             # map [-1,1] -> [0,1]
    seed_term = seed_score_2026 if (use_metrics and seed_score_2026 is not None) else 0.0

    if use_metrics:
        w_hold, w_arb, w_seed, w_cons = 0.40, 0.25, 0.20, 0.15
    else:
        # re-normalize the remaining three so they sum to 1 (drop the 2026 term)
        w_hold, w_arb, w_seed, w_cons = 0.40 / 0.80, 0.25 / 0.80, 0.0, 0.15 / 0.80

    return (w_hold * hold_pct
            + w_arb * arb_term
            + w_seed * seed_term
            + w_cons * consistency)


def _consistency(row):
    """Tight-IQR consistency bonus in [0, 1]: 1 - IQR/mean_watch, clamped."""
    mean = row.get("mean_watch")
    iqr = row.get("iqr_watch") or 0.0
    if not mean:
        return 0.0
    return max(0.0, min(1.0, 1.0 - (iqr / mean)))


# --------------------------------------------------------------------------- #
# Lane selection + brief assembly (the pipeline core, all data-in for self-test)
# --------------------------------------------------------------------------- #

def select_lanes(rows, under_posted, skip_risk):
    """Turn category_stats rows + the arbitrage lists into ranked LANE dicts.

    A lane is an eligible category (n >= MIN_N, not NOISE, has watch data) enriched
    with the signals longform_priority needs: hold_pct (percentile of avg hold
    among eligible lanes), arb (arbitrage term in [-1,1]), consistency, and flags.
    Under-posted-high-hold lanes get a positive arb; skip-risk lanes a negative
    one; neutral lanes 0. Returns [] if no lane is eligible.
    """
    eligible = [r for r in rows
                if r["n"] >= MIN_N
                and r["name"] not in NOISE_CATEGORIES
                and r["mean_watch"] is not None]
    if not eligible:
        return []

    under_names = {r["name"] for r in under_posted}
    skip_names = {r["name"] for r in skip_risk}

    # hold percentile among eligible lanes (rank / count). Highest hold -> 1.0.
    by_hold = sorted(eligible, key=lambda r: r["mean_watch"], reverse=True)
    n = len(by_hold)
    hold_pct = {}
    for i, r in enumerate(by_hold):
        # top gets (n)/(n) = 1.0, next (n-1)/n, ... lowest 1/n
        hold_pct[r["name"]] = (n - i) / n

    lanes = []
    for r in eligible:
        name = r["name"]
        if name in under_names:
            arb, flag = 1.0, "under-posted"
        elif name in skip_names:
            arb, flag = -1.0, "skip-risk"
        else:
            arb, flag = 0.0, "neutral"
        lanes.append({
            **r,
            "hold_pct": hold_pct[name],
            "arb": arb,
            "flag": flag,
            "consistency": _consistency(r),
        })
    return lanes


def build_briefs(posts, lanes, top_n, score_lookup, use_metrics,
                 competitor_enabled, viral_report_text=None):
    """Assemble ranked long-form briefs.

    For each lane: pull its top-N highest-hold seed reels, classify each seed's
    hook, map to a long-form structure, attach the lane's competitor xref, compute
    the lane's longform_priority (using the TOP seed's 2026 score), and emit one
    brief per (lane x seed). Briefs are sorted by (lane priority desc, seed hold
    desc). Returns a list of brief dicts.

    `competitor_enabled` False => empty xref. `viral_report_text` lets the
    self-test inject a report; otherwise competitor_xref reads the file.
    """
    briefs = []
    for lane in lanes:
        seeds = wt.top_hold_reels(posts, lane["name"], top_n, score_lookup)
        top_seed_score = seeds[0]["score_2026"] if seeds else None
        priority = longform_priority(lane, top_seed_score, use_metrics=use_metrics)
        xref = competitor_xref(lane["name"], disabled=not competitor_enabled,
                               report_text=viral_report_text) if competitor_enabled else []
        for s in seeds:
            hook = classify_hook(s["caption"])
            briefs.append({
                "lane": lane["name"],
                "lane_flag": lane["flag"],
                "lane_priority": priority,
                "lane_mean_watch": lane["mean_watch"],
                "lane_median_watch": lane["median_watch"],
                "lane_iqr_watch": lane["iqr_watch"],
                "lane_n": lane["n"],
                "lane_consistency": lane["consistency"],
                "seed_watch_s": s["watch_s"],
                "seed_views": s["views"],
                "seed_score_2026": s["score_2026"],
                "seed_date": s["date"],
                "seed_caption": s["caption"],
                "seed_permalink": s["permalink"],
                "hook_family": hook,
                "longform_structure": map_structure(hook, lane["name"]),
                "competitor_xref": xref,
            })
    briefs.sort(key=lambda b: (b["lane_priority"], b["seed_watch_s"] or 0),
                reverse=True)
    return briefs


# --------------------------------------------------------------------------- #
# Report rendering (mirrors watchtime-ideas.md style)
# --------------------------------------------------------------------------- #

def _fmt_s(v):
    return f"{v:.1f}s" if v is not None else "  -- "


def render_markdown(briefs, lanes, total_posts, window_label, use_metrics,
                    competitor_note):
    now = datetime.now(timezone.utc)
    L = []
    L.append("# Long-form creation engine — @youraccount")
    L.append("")
    L.append(f"_Generated {now.strftime('%Y-%m-%d %H:%M UTC')} by "
             "`ig-dashboard/longform_engine.py` (read-only). Window: "
             f"{window_label}. {total_posts} reels._")
    L.append("")
    L.append("> **How to read this.** Takes the watch-time arbitrage from "
             "`watchtime_ideator.py` and turns each winning **lane** (a category "
             "that holds attention and is worth deepening) into ranked LONG-FORM "
             "briefs: the top-hold seed reel, the HOOK family it used, and the "
             "long-form STRUCTURE that expands that hook. **Caveat:** Meta exposes "
             "no per-post video duration, so avg-watch is RAW **seconds** + a "
             "RELATIVE category signal, NOT true % completion (a 17s hold on a 20s "
             "reel is near-complete; 17s on a 90s reel is a big drop-off). "
             f"Categories with n<{MIN_N} get no brief.")
    L.append("")
    notes = []
    if not use_metrics:
        notes.append("metrics2026 unavailable — the 2026-composite term was dropped "
                     "and the priority weights re-normalized across hold/arbitrage/"
                     "consistency.")
    if competitor_note:
        notes.append(competitor_note)
    if notes:
        L.append("> _Degraded run:_ " + " ".join(notes))
        L.append("")

    # --- Lane overview ---
    L.append("## Lanes (ranked by long-form priority)")
    L.append("")
    if lanes:
        L.append("| Lane | n | avg hold | consistency | arbitrage |")
        L.append("|---|---:|---:|---:|---|")
        # order lanes by their best brief's priority (fall back to hold)
        lane_prio = {}
        for b in briefs:
            lane_prio[b["lane"]] = max(lane_prio.get(b["lane"], 0.0), b["lane_priority"])
        for lane in sorted(lanes, key=lambda r: lane_prio.get(r["name"], 0.0),
                           reverse=True):
            L.append(f"| {lane['name']} | {lane['n']} | "
                     f"{_fmt_s(lane['mean_watch'])} | {lane['consistency']:.2f} | "
                     f"{lane['flag']} |")
        L.append("")
        L.append("_`consistency` = 1 − IQR/mean (tight = holds attention every time). "
                 "`arbitrage`: **under-posted** = holds attention but under-supplied "
                 "(post MORE, best long-form bet); **skip-risk** = rides reach, weaker "
                 "retention (tighten before going long); **neutral** otherwise._")
        L.append("")
    else:
        L.append("_No eligible lanes in window (every category below the "
                 f"n≥{MIN_N} gate, or only Other)._")
        L.append("")

    # --- The briefs ---
    L.append(f"## Long-form briefs (ranked)")
    L.append("")
    if not briefs:
        L.append("_No briefs — no eligible lane produced a seed reel this window._")
        L.append("")
    else:
        for i, b in enumerate(briefs, 1):
            score_cell = (f" · 2026 {b['seed_score_2026']:.3f}"
                          if b["seed_score_2026"] is not None else "")
            L.append(f"### {i}. {b['lane']} — {b['hook_family']} hook "
                     f"(priority {b['lane_priority']:.3f})")
            L.append("")
            L.append(f"- **Lane:** {b['lane']} · {b['lane_flag']} · avg hold "
                     f"{_fmt_s(b['lane_mean_watch'])} (n={b['lane_n']}, "
                     f"consistency {b['lane_consistency']:.2f})")
            cap = b["seed_caption"][:140] or "(no caption)"
            L.append(f"- **Seed reel:** {_fmt_s(b['seed_watch_s'])} hold · "
                     f"{b['seed_views']:,} views{score_cell} · {b['seed_date']}")
            L.append(f"  - {cap}")
            if b["seed_permalink"]:
                L.append(f"  - {b['seed_permalink']}")
            L.append(f"- **Hook family:** `{b['hook_family']}`")
            L.append(f"- **Long-form structure:** {b['longform_structure']}")
            if b["competitor_xref"]:
                L.append("- **Competitor winners in this niche (study the format):**")
                for c in b["competitor_xref"]:
                    ccap = c["caption"] or "(no caption)"
                    L.append(f"  - {c['views']:,} views · {c['handle']} — {ccap}")
            L.append("")

    # --- Bottom line ---
    L.append("## Bottom line")
    L.append("")
    if briefs:
        top = briefs[0]
        L.append(f"- **Top long-form bet: {top['lane']}** "
                 f"({top['hook_family']} hook → \"{top['longform_structure']}\"). "
                 f"Priority {top['lane_priority']:.3f}.")
        under = sorted({b["lane"] for b in briefs if b["lane_flag"] == "under-posted"})
        skip = sorted({b["lane"] for b in briefs if b["lane_flag"] == "skip-risk"})
        if under:
            L.append(f"- **Lean in (under-posted, holds): {', '.join(under)}.**")
        if skip:
            L.append(f"- **Tighten before going long (skip-risk): {', '.join(skip)}.**")
    else:
        L.append("- No eligible lanes in window.")
    L.append("- _Next step is the owner's call (or the `longform-ideator` skill): "
             "expand a brief into a script + vault idea note. This engine stops at "
             "the report; no vault write, no publish._")
    L.append("")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- #
# Score lookup (reuse watchtime_ideator's, which reuses metrics2026)
# --------------------------------------------------------------------------- #

def build_score_lookup(posts):
    """id(post) -> metrics2026 composite score, delegating to watchtime_ideator's
    canonical builder (empty dict if metrics2026 is unavailable)."""
    return wt.build_score_lookup(posts)


# --------------------------------------------------------------------------- #
# Self-test (writes NOTHING)
# --------------------------------------------------------------------------- #

def _self_test():
    """Inline sanity check (no framework, matches hub style). Writes nothing."""
    # (2) hook classifier: the 6 families + empty caption -> expected structures.
    assert classify_hook("I can't believe this happened") == "disbelief"
    assert classify_hook("wait for it...") == "demonstration"
    assert classify_hook("comment the word AI and I'll send you the guide") == "comment-bait"
    assert classify_hook("nobody tells you what it cost me") in ("confession", "disbelief")
    assert classify_hook("what it cost me to get here") == "confession"
    assert classify_hook("how i built this in a weekend") == "how-to"
    assert classify_hook("") == "expanded"
    assert classify_hook(None) == "expanded"
    assert classify_hook("just a normal caption about my day") == "expanded"
    # structure mapping covers every family + fallback
    for fam in ("disbelief", "demonstration", "comment-bait", "confession",
                "how-to", "expanded"):
        assert map_structure(fam, "AI / Tech") == STRUCTURE_MAP[fam]
    assert map_structure("nonexistent") == STRUCTURE_MAP["expanded"]

    # (1) synthetic posts: AI/Tech holds long + under-posted (make it a small
    # share by padding many Money/Finance high-view low-hold posts).
    fake = []
    # 6 AI/Tech reels: long hold, modest views (under-posted high-hold lane)
    for i in range(6):
        fake.append({
            "category": "AI / Tech", "timestamp": f"2026-06-{10+i:02d}T00:00:00+0000",
            "caption": "how i automated my whole business with ai" if i == 0 else "ai deep dive",
            "insights": {"ig_reels_avg_watch_time": 18000 - i * 100,
                         "ig_reels_video_view_total_time": 90000, "views": 5000,
                         "reach": 4000, "shares": 5, "saved": 10},
            "like_count": 100, "comments_count": 5})
    # 20 Money/Finance reels: short hold, huge views (skip-risk, high share -> post it more)
    for i in range(20):
        fake.append({
            "category": "Money / Finance", "timestamp": f"2026-05-{1+i:02d}T00:00:00+0000",
            "caption": "get rich quick money hack",
            "insights": {"ig_reels_avg_watch_time": 6000,
                         "ig_reels_video_view_total_time": 600000, "views": 200000,
                         "reach": 150000, "shares": 50, "saved": 100},
            "like_count": 3000, "comments_count": 200})

    rows, total = wt.category_stats(fake)
    assert total == 26
    under, skip = wt.arbitrage(rows)
    lanes = select_lanes(rows, under, skip)
    lane_names = {l["name"] for l in lanes}
    assert "AI / Tech" in lane_names, "AI/Tech should be an eligible lane"
    ai_lane = next(l for l in lanes if l["name"] == "AI / Tech")
    money_lane = next(l for l in lanes if l["name"] == "Money / Finance")
    assert ai_lane["flag"] == "under-posted", "AI/Tech holds + under-posted"
    assert money_lane["flag"] == "skip-risk", "Money/Finance rides reach, weak hold"

    lookup = build_score_lookup(fake)
    briefs = build_briefs(fake, lanes, top_n=3, score_lookup=lookup,
                          use_metrics=_HAVE_METRICS, competitor_enabled=False)
    # brief count == eligible lanes x n (each lane has >=3 seeds here)
    assert len(briefs) == len(lanes) * 3, \
        f"expected {len(lanes)*3} briefs, got {len(briefs)}"
    # AI/Tech (under-posted, high hold) must out-rank Money (skip-risk) -> its
    # brief priority is strictly higher.
    ai_prio = next(b["lane_priority"] for b in briefs if b["lane"] == "AI / Tech")
    money_prio = next(b["lane_priority"] for b in briefs if b["lane"] == "Money / Finance")
    assert ai_prio > money_prio, "under-posted high-hold out-ranks skip-risk"
    assert briefs[0]["lane"] == "AI / Tech", "top brief is the AI/Tech lane"

    # (3) longform_priority monotonic: higher hold + under-posted + higher 2026
    # out-ranks a same-hold skip-risk lane.
    good = {"mean_watch": 18.0, "median_watch": 18.0, "iqr_watch": 1.0,
            "hold_pct": 1.0, "arb": 1.0, "consistency": 0.9}
    bad = {"mean_watch": 18.0, "median_watch": 18.0, "iqr_watch": 1.0,
           "hold_pct": 1.0, "arb": -1.0, "consistency": 0.9}
    assert longform_priority(good, 0.9, True) > longform_priority(bad, 0.2, True), \
        "under-posted+high-2026 must beat same-hold skip-risk"
    # more hold beats less hold, all else equal
    hi = {"hold_pct": 1.0, "arb": 0.0, "consistency": 0.5,
          "mean_watch": 10, "iqr_watch": 5}
    lo = {"hold_pct": 0.2, "arb": 0.0, "consistency": 0.5,
          "mean_watch": 10, "iqr_watch": 5}
    assert longform_priority(hi, None, True) > longform_priority(lo, None, True)

    # (4) metrics2026 disabled -> still produces ranked briefs without 2026 term.
    briefs_no_m = build_briefs(fake, lanes, top_n=3, score_lookup={},
                               use_metrics=False, competitor_enabled=False)
    assert len(briefs_no_m) == len(lanes) * 3
    assert briefs_no_m[0]["lane"] == "AI / Tech", "ranking holds without 2026 term"
    # priorities must be finite floats in [0,1]
    for b in briefs_no_m:
        assert 0.0 <= b["lane_priority"] <= 1.0

    # competitor_xref: parses an injected report, maps category->niche, caps at 3.
    fake_report = (
        "# Viral radar\n"
        "## money-finance\n"
        "- **910,000 views** (eng 2.3%, 2.5x @creator_c's median) | @creator_c | "
        "2026-06-09 | REELS | add a bonus instead of a discount | "
        "https://www.instagram.com/reel/AAA/\n"
        "- **818,000 views** (eng 2.0%) | @creator_b | 2026-05-18 | REELS | "
        "millionaire reacts | https://www.instagram.com/reel/BBB/\n"
        "- **775,000 views** (eng 2.2%) | @creator_b | 2026-05-16 | REELS | "
        "average net worth by age | https://www.instagram.com/reel/CCC/\n"
        "- **663,000 views** (eng 3.1%) | @creator_c | 2026-06-11 | REELS | "
        "the person you marry | https://www.instagram.com/reel/DDD/\n"
        "## ai-entrepreneur\n"
        "- (no posts over the views floor this pull)\n")
    x_money = competitor_xref("Money / Finance", report_text=fake_report)
    assert len(x_money) == 3, "capped at 3 rows"
    assert x_money[0]["views"] == 910000 and x_money[0]["handle"] == "@creator_c"
    x_ai = competitor_xref("AI / Tech", report_text=fake_report)
    assert x_ai == [], "empty niche section -> no rows"
    x_disabled = competitor_xref("Money / Finance", report_text=fake_report, disabled=True)
    assert x_disabled == [], "--no-competitor -> empty xref"
    x_missing = competitor_xref("Money / Finance", report_path=BASE / "does-not-exist.md")
    assert x_missing == [], "missing report -> empty xref"

    log("self-test OK")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def _build_parser():
    p = argparse.ArgumentParser(
        description="Long-form creation engine: rank watch-time lanes into "
                    "structured long-form briefs (read-only).")
    p.add_argument("--n", type=int, default=3,
                   help="briefs (seed reels) per lane (default 3)")
    p.add_argument("--days", type=int, default=None,
                   help="restrict to posts within N days (default: all history)")
    p.add_argument("--no-competitor", action="store_true",
                   help="skip the intel/viral-report.md cross-reference")
    p.add_argument("--self-test", action="store_true",
                   help="run inline asserts, write nothing, print 'self-test OK'")
    return p


def main(argv=None):
    args = _build_parser().parse_args(argv)

    if args.self_test:
        _self_test()
        return 0

    if not STORE.exists():
        log(f"FATAL: store.json not found at {STORE}")
        return 1

    all_posts = wt.load_posts()
    posts = wt.filter_window(all_posts, args.days)
    window_label = f"last {args.days}d" if args.days else "all tracked history"
    if not posts:
        log("FATAL: no posts in window")
        return 1

    use_metrics = _HAVE_METRICS
    score_lookup = build_score_lookup(posts)
    if _HAVE_METRICS and not score_lookup:
        # import present but scoring failed at runtime -> treat as unavailable
        use_metrics = False

    rows, total = wt.category_stats(posts)
    under_posted, skip_risk = wt.arbitrage(rows)
    lanes = select_lanes(rows, under_posted, skip_risk)

    # competitor note for the header
    competitor_enabled = not args.no_competitor
    competitor_note = ""
    if args.no_competitor:
        competitor_note = "competitor cross-reference skipped (--no-competitor)."
    elif not VIRAL_REPORT.exists():
        competitor_enabled = False
        competitor_note = (f"competitor cross-reference skipped — "
                           f"{VIRAL_REPORT.name} not found (run intel/viral-radar.py).")

    briefs = build_briefs(posts, lanes, args.n, score_lookup, use_metrics,
                          competitor_enabled)

    md = render_markdown(briefs, lanes, total, window_label, use_metrics,
                         competitor_note)
    BRIEFS_MD.parent.mkdir(parents=True, exist_ok=True)
    with open(BRIEFS_MD, "w", encoding="utf-8") as f:
        f.write(md)

    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "window": window_label,
        "total_posts": total,
        "metrics2026": use_metrics,
        "competitor_enabled": competitor_enabled,
        "competitor_note": competitor_note,
        "lanes": [{"name": l["name"], "n": l["n"], "mean_watch": l["mean_watch"],
                   "median_watch": l["median_watch"], "iqr_watch": l["iqr_watch"],
                   "consistency": l["consistency"], "flag": l["flag"],
                   "hold_pct": l["hold_pct"], "arb": l["arb"]} for l in lanes],
        "briefs": briefs,
    }
    with open(BRIEFS_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # --- stdout summary ---
    log(f"longform-engine — {total} reels | window: {window_label} | "
        f"2026 scoring: {'on' if use_metrics else 'off'} | "
        f"competitor xref: {'on' if competitor_enabled else 'off'}")
    if competitor_note:
        log(f"  note: {competitor_note}")
    log(f"briefs written: {BRIEFS_JSON}")
    log(f"report written: {BRIEFS_MD}")
    log("")
    if not lanes:
        log("no eligible lanes in window (every category below the "
            f"n>={MIN_N} gate, or only Other) — empty brief set.")
        return 0
    log("Lanes (ranked by long-form priority):")
    lane_prio = {}
    for b in briefs:
        lane_prio[b["lane"]] = max(lane_prio.get(b["lane"], 0.0), b["lane_priority"])
    for lane in sorted(lanes, key=lambda r: lane_prio.get(r["name"], 0.0), reverse=True):
        log(f"  {lane['name']:<24} n={lane['n']:>3}  hold {_fmt_s(lane['mean_watch']):>6}  "
            f"prio {lane_prio.get(lane['name'], 0.0):.3f}  [{lane['flag']}]")
    log("")
    log(f"Top {min(len(briefs), 5)} briefs:")
    for i, b in enumerate(briefs[:5], 1):
        log(f"  {i}. {b['lane']} — {b['hook_family']} hook — "
            f"\"{b['longform_structure']}\" (prio {b['lane_priority']:.3f})")
    log("")
    log("Full ranked briefs + structures in: " + str(BRIEFS_MD))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
