"""
gap_finder.py -- the "viral scraper finish": JOIN competitor winners to the owner's
own 2026 retention profile and surface REPLICABLE GAPS he can actually shoot.

WHERE THE OTHER ENGINES STOP, THIS ONE JOINS
--------------------------------------------
  - viral-radar.py     answers WHAT wins for competitors (by VIEWS).
  - viral_teardown.py  answers WHY it works + how to steal one card.
  - metrics2026.py     answers what wins for THE OWNER by 2026 RETENTION signals.
  - watchtime_ideator  answers which of HIS categories hold attention but are
                       under-posted (the arbitrage).

gap_finder crosses those two axes: for every PROVEN competitor pattern (a hook +
format used by >=2 distinct winners), it maps the pattern into the owner's own
category taxonomy and asks -- is this a category where the owner UNDER-posts but
HOLDS attention (a LEAN-IN gap, highest leverage), a category where he gets reach
but WEAK retention (a FIX gap), or one he already over-indexes AND scores well (a
NOT-A-GAP, reported honestly, no manufactured idea)?

CROSS-AXIS HONESTY CAVEAT (also stamped into the report header): competitors are
ranked by VIEWS; the owner is ranked by 2026 retention signals; they are joined on a
topic/format PATTERN. So every gap is a HYPOTHESIS TO TEST, not a guarantee.

ADDITIVE + READ-ONLY: reads intel/viral-report.md (via viral_teardown.parse_report),
ig-dashboard/store.json (via watchtime_ideator/metrics2026), and computes arithmetic.
Writes exactly TWO new files -- intel/viral-gaps.md and (if intel/data exists) a tiny
intel/data/gaps.json history. It never modifies store.json, refresh.py, viral.json,
viral-report.md, viral-teardown.md, or any other engine's file. No API calls, no
network, no secrets, no publish/comment/DM. Pure stdlib.

Usage:
  python gap_finder.py             # join -> write intel/viral-gaps.md
  python gap_finder.py --top 8     # cap ranked gaps shown (default 8)
  python gap_finder.py --self-test # run built-in tests, write nothing, exit
"""

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent

# Reuse viral_teardown's verified contract (same intel/ dir): parse_report(text)
# -> list of post dicts, plus the keyless classification rubric so a pattern is
# tagged the SAME way the teardown tags it.
from viral_teardown import (  # noqa: E402
    parse_report, HOOK_RULES, RETENTION_RULES, classify_format, first_match,
)

# Best-effort import of the owner's OWN 2026 engines from the sibling ig-dashboard/
# dir. Wrapped so gap_finder still runs (competitor side only) if they're absent.
sys.path.insert(0, str(BASE.parent / "ig-dashboard"))
try:
    import metrics2026
    import watchtime_ideator
    _HAVE_OWN = True
except Exception:
    metrics2026 = None
    watchtime_ideator = None
    _HAVE_OWN = False

REPORT = BASE / "viral-report.md"
OUT = BASE / "viral-gaps.md"
HIST = BASE / "data" / "gaps.json"

DEFAULT_TOP = 8

# A pattern is PROVEN only if this many DISTINCT competitor winners use it.
MIN_WINNERS = 2

# The uncategorized bucket. A pattern mapping only to "Other" means the topic
# doesn't fit the owner's lanes -- it's re-skinnable (an OPEN test), never a
# category he "already wins" (mirrors watchtime_ideator.NOISE_CATEGORIES, which
# excludes "Other" from arbitrage). Kept local so gap_finder stays importable.
NOISE_CATEGORIES = {"Other"}

# --------------------------------------------------------------------------- #
# the owner's category taxonomy.
#
# COPIED VERBATIM from ig-dashboard/refresh.py (CATEGORIES / categorize) on
# 2026-07-02 so a competitor caption maps into the SAME buckets store.json /
# watchtime_ideator use. We do NOT import refresh.py: importing it touches the IG
# API / access token at module load. Keep this list in sync if refresh.py's
# CATEGORIES ever change.
# --------------------------------------------------------------------------- #
CATEGORIES = [
    ("Child Safety / PSA", ["safety", "psa", "parent", "child", "kids", "predator", "blur your"]),
    ("Founder / Business", ["founder", "cofounder", "co-founder", "business", "entrepreneur",
                            "ceo", "startup", "company", "clients"]),
    ("AI / Tech",          ["ai ", " ai", "artificial intelligence", "software", "tech ",
                            "automation", "coding", "developer"]),
    ("Real Estate",        ["real estate", "property", "realtor", "housing", "development deal"]),
    ("Money / Finance",    ["money", "financ", "invest", "wealth", "broke", "rich", "income"]),
    ("Jewelry",            ["jewel", "diamond", "vvs", "gold chain", "custom piece"]),
    ("Faith",              ["jesus", "god ", "faith", "pray", "bible", "church", "scripture"]),
    ("Motivation / Life",  ["motivat", "lock in", "grind", "mindset", "discipline", "success",
                            "dream", "goal", "lazy", "potential", "yourself"]),
]


def categorize(caption):
    """Map a caption into the owner's taxonomy (mirrors refresh.py::categorize)."""
    c = (caption or "").lower()
    for name, kws in CATEGORIES:
        if any(kw in c for kw in kws):
            return name
    return "Other"


def log(msg):
    """cp1252-safe stdout (OneDrive console is cp1252; caption emoji blow up print)."""
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("cp1252", "replace").decode("cp1252"))


# --------------------------------------------------------------------------- #
# Competitor side: tag each winner, tally PROVEN patterns.
# --------------------------------------------------------------------------- #

def tag_winners(posts):
    """Attach hook / format / the owner-category to each competitor winner (pure)."""
    tagged = []
    for p in posts:
        cap = p.get("caption", "")
        tagged.append({
            **p,
            "hook": first_match(HOOK_RULES, cap, "Direct statement / pattern interrupt"),
            "format": classify_format(p.get("mtype", ""), cap),
            "cat": categorize(cap),
        })
    return tagged


def proven_patterns(tagged, min_winners=MIN_WINNERS):
    """Group tagged winners by (hook, the owner-category); a group is PROVEN when it
    is used by >= min_winners DISTINCT competitor accounts. Returns a list of
    pattern dicts sorted by evidence strength (distinct winners, then max views),
    each with the winners that prove it.

    Keying on (hook, category) -- not raw format string -- keeps the pattern about
    the transferable STRUCTURE + topic-lane, which is what maps onto the owner's mix.
    """
    groups = defaultdict(list)
    for w in tagged:
        groups[(w["hook"], w["cat"])].append(w)

    patterns = []
    for (hook, cat), winners in groups.items():
        distinct_users = {w["user"] for w in winners}
        if len(distinct_users) < min_winners:
            continue
        winners_sorted = sorted(winners, key=lambda w: w["views"], reverse=True)
        patterns.append({
            "key": f"{hook} :: {cat}",
            "hook": hook,
            "cat": cat,
            "n_winners": len(distinct_users),
            "max_views": max(w["views"] for w in winners),
            "format": winners_sorted[0]["format"],
            "winners": winners_sorted,
        })
    patterns.sort(key=lambda p: (p["n_winners"], p["max_views"]), reverse=True)
    return patterns


# --------------------------------------------------------------------------- #
# the owner side: his own 2026 retention profile from the live store.
# --------------------------------------------------------------------------- #

def own_profile(own_posts):
    """Build the owner's category profile from his own posts (pure over the list).

    Returns a dict:
      under_posted:  set of category names that hold attention but are under-posted
      skip_risk:     set of category names that get reach but weak retention
      cat_score:     {category -> mean metrics2026 composite score}
    Degrades to empty structures if the 2026 engines are unavailable or the input
    is empty (competitor-only mode).
    """
    prof = {"under_posted": set(), "skip_risk": set(), "cat_score": {}}
    if not _HAVE_OWN or not own_posts:
        return prof

    # Watch-time arbitrage -> under-posted (lean-in) and skip-risk categories.
    try:
        rows, _total = watchtime_ideator.category_stats(own_posts)
        under, skip = watchtime_ideator.arbitrage(rows)
        prof["under_posted"] = {r["name"] for r in under}
        prof["skip_risk"] = {r["name"] for r in skip}
    except Exception as e:
        log(f"WARN: watchtime arbitrage unavailable ({e}); no lean-in/skip signal")

    # Per-category mean 2026 composite score (so we can spot 'already wins here').
    try:
        dist = metrics2026.build_distributions(own_posts)
        by_cat = defaultdict(list)
        for p in own_posts:
            cat = p.get("category") or "Other"
            by_cat[cat].append(metrics2026.score_2026(p, dist))
        prof["cat_score"] = {c: (sum(v) / len(v) if v else 0.0) for c, v in by_cat.items()}
    except Exception as e:
        log(f"WARN: metrics2026 scoring unavailable ({e}); no per-category score")

    return prof


# --------------------------------------------------------------------------- #
# The JOIN: proven competitor pattern x the owner's profile -> classified gap.
# --------------------------------------------------------------------------- #

def _median(vals):
    s = sorted(vals)
    n = len(s)
    if not n:
        return 0.0
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2.0


def classify_gaps(patterns, prof):
    """Join proven patterns to the owner's profile. Returns (gaps, not_gaps).

    LEAN-IN  = proven pattern whose the owner-category is UNDER-POSTED (holds, but he
               under-supplies it) -> highest leverage.
    FIX      = proven pattern whose category is a SKIP-RISK (reach, weak retention).
    NOT-A-GAP= proven pattern in a REAL category the owner already OVER-indexes AND
               scores well (>= his median category score) -> reported honestly, no
               idea. The "Other" (uncategorized) bucket never counts as NOT-A-GAP:
               it's a noise bucket, not a lane he wins, so it routes to OPEN.
    Everything else is an "open" gap: proven for competitors, no strong own-side
    signal either way (still worth a test, ranked below lean-in/fix).
    """
    scores = list(prof["cat_score"].values())
    median_score = _median(scores) if scores else 0.0

    gaps, not_gaps = [], []
    for pat in patterns:
        cat = pat["cat"]
        score = prof["cat_score"].get(cat)
        rec = {**pat, "own_score": score, "median_score": median_score}

        if cat in prof["under_posted"]:
            rec["gap_type"] = "LEAN-IN"
            # leverage: strong competitor proof AND he under-supplies this lane.
            rec["leverage"] = pat["n_winners"] * 2 + (pat["max_views"] / 1_000_000.0)
            gaps.append(rec)
        elif cat in prof["skip_risk"]:
            rec["gap_type"] = "FIX"
            rec["leverage"] = pat["n_winners"] * 1 + (pat["max_views"] / 1_000_000.0)
            gaps.append(rec)
        elif (cat not in NOISE_CATEGORIES and score is not None
              and score >= median_score and median_score > 0):
            rec["gap_type"] = "NOT-A-GAP"
            not_gaps.append(rec)
        else:
            rec["gap_type"] = "OPEN"
            rec["leverage"] = pat["n_winners"] * 0.5 + (pat["max_views"] / 1_000_000.0)
            gaps.append(rec)

    # LEAN-IN above FIX above OPEN; within a tier, by leverage then evidence.
    tier = {"LEAN-IN": 0, "FIX": 1, "OPEN": 2}
    gaps.sort(key=lambda g: (tier[g["gap_type"]], -g.get("leverage", 0.0), -g["n_winners"]))
    return gaps, not_gaps


def what_to_make(gap):
    """One-line 're-skin' for the owner's AI / solo-founder lane -- borrow STRUCTURE,
    not topic. Keyed on the proven hook shape."""
    hook = gap["hook"].lower()
    return (f"Make a {gap['format'].split(' (')[0].lower()} using the *{hook}* structure, "
            f"re-skinned to AI / solo-founder (your lane) -- keep the hook shape that won, "
            f"swap the topic to something you'd actually say.")


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

def render(gaps, not_gaps, prof, top, generated, have_own):
    L = []
    L.append("# Viral gaps — replicable, ranked (competitor winners × the owner's 2026 retention)")
    L.append("")
    L.append(f"_Generated {generated} by `intel/gap_finder.py` (read-only). "
             "The 'viral scraper finish': it JOINS what wins for competitors to "
             "where the owner has the most room to win._")
    L.append("")
    L.append("> **Cross-axis honesty caveat.** Competitors are ranked by **VIEWS** "
             "(viral-radar / `business_discovery`); the owner is ranked by **2026 "
             "retention signals** (watch-time arbitrage + metrics2026 composite). "
             "These two axes are joined on a shared topic/format **pattern**, so "
             "each gap below is a **HYPOTHESIS TO TEST, not a guarantee** — the "
             "competitor number proves the pattern *travels*; the owner's number "
             "proves he *under-serves* that lane. Borrow the STRUCTURE, not the topic.")
    L.append("")
    if not have_own:
        L.append("> ⚠ **Own-side engines unavailable** (metrics2026 / watchtime_ideator "
                 "didn't import) — patterns below are proven for competitors but have "
                 "NO the owner-side leverage signal. Treat as 'open' candidates only.")
        L.append("")
    L.append(f"- **LEAN-IN** = a proven competitor pattern in a category the owner "
             f"UNDER-posts but HOLDS attention → highest leverage.")
    L.append(f"- **FIX** = a proven pattern in a category where he gets reach but "
             f"weak retention → tighten it with the winning structure.")
    L.append(f"- **OPEN** = proven for competitors, no strong own-side signal → still testable.")
    L.append("")
    L.append("---")
    L.append("")

    ranked = gaps[:max(1, top)]
    if not ranked:
        L.append("_No proven-and-replicable gaps this pull "
                 "(need a pattern used by ≥2 distinct competitor winners that maps "
                 "onto one of the owner's categories). Re-run viral-radar for fresh winners._")
        L.append("")
    for i, g in enumerate(ranked, 1):
        w = g["winners"][0]
        others = [x for x in g["winners"] if x["user"] != w["user"]]
        proof_users = ", ".join(sorted({x["user"] for x in g["winners"]}))
        own_leg = _own_leg(g, prof)
        L.append(f"## {i}. [{g['gap_type']}] {g['hook']} — in *{g['cat']}*")
        L.append(f"- **Competitor evidence:** {g['n_winners']} distinct winners "
                 f"(@{proof_users}); top hit @{w['user']} **{w['views']:,} views** "
                 f"({w['ratio']:.1f}× their median) — {w['url']}")
        if others:
            o = others[0]
            L.append(f"  - also: @{o['user']} {o['views']:,} views — {o['url']}")
        L.append(f"- **the owner leg (why it's a gap):** {own_leg}")
        L.append(f"- **Format:** {g['format']}")
        L.append(f"- **What to make:** {what_to_make(g)}")
        L.append("")

    if not_gaps:
        L.append("---")
        L.append("")
        L.append("## Reported honestly — NOT a gap (the owner already over-indexes + scores well)")
        L.append("")
        L.append("_Competitors win with these too, but the owner already posts into this "
                 "lane AND it beats his median 2026 score — no new idea manufactured._")
        L.append("")
        for g in not_gaps:
            proof_users = ", ".join(sorted({x["user"] for x in g["winners"]}))
            sc = g.get("own_score")
            sc_txt = f"{sc:.3f}" if sc is not None else "n/a"
            L.append(f"- **{g['hook']}** in *{g['cat']}* — proven by @{proof_users} "
                     f"({g['n_winners']} winners); the owner's own {g['cat']} avg 2026 "
                     f"score {sc_txt} ≥ his median {g['median_score']:.3f}. Keep doing it; "
                     "no gap to chase.")
        L.append("")

    L.append("---")
    L.append("")
    L.append("_Read-only join — no API calls, no posting. Competitor source: "
             "`viral-report.md` (re-run viral-radar.py to refresh). the owner source: "
             "`ig-dashboard/data/store.json` via metrics2026 + watchtime_ideator. "
             "Every gap is a hypothesis; test one, measure it, don't assume it._")
    L.append("")
    return "\n".join(L)


def _own_leg(gap, prof):
    """The the owner-side evidence sentence for one gap."""
    cat = gap["cat"]
    if gap["gap_type"] == "LEAN-IN":
        return (f"'{cat}' is on your watch-time LEAN-IN list — it holds attention but "
                "you UNDER-post it. A proven-elsewhere structure in a lane you already "
                "retain on is the highest-leverage bet.")
    if gap["gap_type"] == "FIX":
        return (f"'{cat}' is a SKIP-RISK for you — it gets reach but holds worse than it's "
                "viewed. Borrowing this winning structure is aimed at fixing the retention, "
                "not adding reach.")
    if cat in NOISE_CATEGORIES:
        return ("This pattern's TOPIC doesn't map to any of your named lanes (lands in "
                "the 'Other' bucket), so there's no own-side retention read — the "
                "opportunity is to re-skin the winning STRUCTURE into your AI/founder "
                "lane. Open test only.")
    sc = gap.get("own_score")
    if sc is not None:
        return (f"'{cat}' — your avg 2026 score here is {sc:.3f} (median {gap['median_score']:.3f}); "
                "no strong lean-in/skip signal, so this is an open test, not a sure thing.")
    return (f"'{cat}' — no own-side retention signal available; open test only.")


# --------------------------------------------------------------------------- #
# History (tiny, additive; only if intel/data exists)
# --------------------------------------------------------------------------- #

def write_history(gaps, top):
    """Append today's ranked gap keys to intel/data/gaps.json (if intel/data exists).
    Read-only w.r.t. every OTHER engine's file; this is our own new history file."""
    if not HIST.parent.exists():
        return None
    hist = {}
    if HIST.exists():
        try:
            hist = json.loads(HIST.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            hist = {}
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    hist[day] = [g["key"] for g in gaps[:max(1, top)]]
    HIST.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    return HIST


# --------------------------------------------------------------------------- #
# Self-test (writes nothing)
# --------------------------------------------------------------------------- #

def _self_test():
    # Fabricated competitor winners: two DISTINCT accounts share a listicle hook
    # in a "Money / Finance" caption (a PROVEN pattern), and two DISTINCT accounts
    # share an authority/proof hook in an "AI / Tech" caption (also proven).
    winners = [
        {"niche": "money", "views": 800000, "eng": 2.0, "ratio": 4.0, "user": "alpha",
         "date": "2026-05-18", "mtype": "REELS",
         "caption": "5 mistakes keeping you broke (money edition)", "url": "https://x/1"},
        {"niche": "money", "views": 500000, "eng": 2.2, "ratio": 3.0, "user": "beta",
         "date": "2026-05-16", "mtype": "REELS",
         "caption": "7 habits of rich people who invest their money", "url": "https://x/2"},
        {"niche": "ai", "views": 300000, "eng": 3.0, "ratio": 2.0, "user": "gamma",
         "date": "2026-05-10", "mtype": "REELS",
         "caption": "How I built an AI automation tool for coding", "url": "https://x/3"},
        {"niche": "ai", "views": 250000, "eng": 2.5, "ratio": 1.8, "user": "delta",
         "date": "2026-05-09", "mtype": "REELS",
         "caption": "I made $10k with this AI coding software", "url": "https://x/4"},
        # a lone winner (only ONE account) -> must NOT count as proven
        {"niche": "faith", "views": 100000, "eng": 5.0, "ratio": 2.0, "user": "epsilon",
         "date": "2026-05-01", "mtype": "REELS",
         "caption": "God is faithful, pray on it", "url": "https://x/5"},
        # two DISTINCT winners with a topic that maps to NO lane -> "Other".
        # Even with an above-median 'Other' score, this must NOT be a NOT-A-GAP.
        {"niche": "new-parent", "views": 400000, "eng": 3.0, "ratio": 2.0, "user": "zeta",
         "date": "2026-05-03", "mtype": "REELS",
         "caption": "The way you burp a baby makes a big difference", "url": "https://x/6"},
        {"niche": "new-parent", "views": 350000, "eng": 2.0, "ratio": 1.9, "user": "eta",
         "date": "2026-05-02", "mtype": "REELS",
         "caption": "The way you swaddle changes their sleep", "url": "https://x/7"},
    ]
    tagged = tag_winners(winners)
    # money captions must land in Money / Finance; ai captions in AI / Tech
    assert any(t["cat"] == "Money / Finance" for t in tagged), [t["cat"] for t in tagged]
    assert any(t["cat"] == "AI / Tech" for t in tagged), [t["cat"] for t in tagged]

    patterns = proven_patterns(tagged)
    keys = {p["key"] for p in patterns}
    # money-listicle proven (alpha+beta) and ai-authority proven (gamma+delta)
    assert any("Money / Finance" in k and "Listicle" in k for k in keys), keys
    assert any("AI / Tech" in k for k in keys), keys
    # the lone faith winner must NOT be proven (only 1 distinct account)
    assert not any("Faith" in k for k in keys), keys

    # Fabricated the owner profile: he UNDER-posts Money/Finance (lean-in) and already
    # WINS in AI/Tech (over median score -> NOT-A-GAP).
    # 'Other' is given a deliberately HIGH score to prove it still can't become a
    # NOT-A-GAP (it's the noise bucket, routes to OPEN).
    prof = {
        "under_posted": {"Money / Finance"},
        "skip_risk": set(),
        "cat_score": {"AI / Tech": 0.80, "Money / Finance": 0.10,
                      "Motivation / Life": 0.30, "Other": 0.90},
    }
    gaps, not_gaps = classify_gaps(patterns, prof)

    # (a) money-listicle pattern -> a LEAN-IN gap and it ranks at/near the top
    leanins = [g for g in gaps if g["gap_type"] == "LEAN-IN"]
    assert any(g["cat"] == "Money / Finance" for g in leanins), \
        f"expected Money/Finance LEAN-IN, got {[(g['cat'], g['gap_type']) for g in gaps]}"
    assert gaps[0]["gap_type"] == "LEAN-IN", f"lean-in must rank first, got {gaps[0]['gap_type']}"

    # (b) ai-authority pattern -> reported as NOT-A-GAP (he already wins there)
    assert any(g["cat"] == "AI / Tech" for g in not_gaps), \
        f"expected AI/Tech NOT-A-GAP, got {[(g['cat'], g['gap_type']) for g in not_gaps]}"

    # (b2) the 'Other'-bucket pattern must be an OPEN gap, never NOT-A-GAP, even
    # with an above-median 'Other' score.
    assert not any(g["cat"] == "Other" for g in not_gaps), \
        "'Other' must never be a NOT-A-GAP (it's the noise bucket)"
    assert any(g["cat"] == "Other" and g["gap_type"] == "OPEN" for g in gaps), \
        f"expected an OPEN 'Other' gap, got {[(g['cat'], g['gap_type']) for g in gaps]}"

    # render must produce a doc with the caveat + the gap, and not crash
    md = render(gaps, not_gaps, prof, 8, "2026-07-02T00:00:00Z", have_own=True)
    assert "HYPOTHESIS TO TEST" in md
    assert "LEAN-IN" in md and "NOT a gap" in md

    # (c) empty / missing inputs degrade with no crash
    assert proven_patterns([]) == []
    empty_prof = {"under_posted": set(), "skip_risk": set(), "cat_score": {}}
    g2, ng2 = classify_gaps([], empty_prof)
    assert g2 == [] and ng2 == []
    md2 = render([], [], empty_prof, 8, "2026-07-02T00:00:00Z", have_own=False)
    assert "No proven-and-replicable gaps" in md2
    # own_profile on empty own-posts must return empty structures, not crash
    op = own_profile([])
    assert op["under_posted"] == set() and op["cat_score"] == {}
    # emoji in a caption must not crash cp1252 log()
    log("self-test caption with emoji: \U0001f4b0 ok")

    print("self-test OK")
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Join competitor winners to the owner's 2026 retention profile -> replicable gaps.")
    ap.add_argument("--top", type=int, default=DEFAULT_TOP, help="max ranked gaps shown")
    ap.add_argument("--self-test", action="store_true", help="run built-in tests, write nothing")
    args = ap.parse_args(argv)

    if args.self_test:
        return 0 if _self_test() else 1

    # --- competitor side ---
    if not REPORT.exists():
        log(f"FATAL: {REPORT.name} not found — run viral-radar.py first to produce the leaderboard.")
        return 2
    posts = parse_report(REPORT.read_text(encoding="utf-8"))
    if not posts:
        log("No parseable competitor winners in viral-report.md (empty pull?).")
        return 3
    tagged = tag_winners(posts)
    patterns = proven_patterns(tagged)

    # --- the owner side ---
    own_posts = []
    if _HAVE_OWN:
        try:
            own_posts = watchtime_ideator.load_posts()
        except Exception as e:
            log(f"WARN: could not load the owner's store.json ({e}); competitor-only mode")
    prof = own_profile(own_posts)

    # --- join ---
    gaps, not_gaps = classify_gaps(patterns, prof)

    generated = datetime.now(timezone.utc).isoformat()[:19] + "Z"
    md = render(gaps, not_gaps, prof, args.top, generated, have_own=bool(own_posts))
    OUT.write_text(md, encoding="utf-8")
    log(f"gaps written: {OUT}  ({len(gaps)} ranked gap(s), {len(not_gaps)} not-a-gap)")

    hist = write_history(gaps, args.top)
    if hist:
        log(f"history appended: {hist}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
