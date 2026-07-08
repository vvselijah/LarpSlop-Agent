"""
Firehose radar — keyword/hashtag-driven DISCOVERY of new Instagram accounts and
posts, via Bright Data's Web Unlocker (direct curl.exe against their REST API,
same standalone pattern as competitor-radar.py / trend-radar.py — no MCP
dependency at runtime).

This is the opposite of competitor-radar.py: that engine tracks accounts you
ALREADY know by handle via the official business_discovery API. This one
scrapes public Instagram hashtag/explore-tag pages (no login) to surface
accounts and posts you did NOT already know about, scored against a per-niche
view floor (not a per-account median, since a stranger has no history yet).

Default mode (no args): hashtag-grid discovery, scheduled-safe.
  python firehose-radar.py

Manual-only mode (NEVER cron this): Google `site:instagram.com/reel <kw>` SERP
discovery, for ideation only (no view counts — SERP snippets carry no reliable
metrics). There is live, unresolved litigation over SERP-scraping vendor
products (Google v. SerpApi, filed Dec 2025, motion to dismiss pending) — this
mode is monitored, not scheduled. Writes a separate firehose-serp-ideas.md so
the cooler/hotter outputs never mix.
  python firehose-radar.py --serp "some keyword"

See intel/README.md section C for the full writeup, caveats, and known risks.
"""

import argparse
import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

BASE = Path(__file__).resolve().parent
WATCHLIST = BASE / "firehose-watchlist.json"
DATA = BASE / "data"
STORE = DATA / "firehose-seen.json"
REPORT = BASE / "firehose-report.md"
SERP_REPORT = BASE / "firehose-serp-ideas.md"

BRIGHT_DATA_ENDPOINT = "https://api.brightdata.com/request"
ZONES_ENDPOINT = "https://api.brightdata.com/zone/get_active_zones"

RESURFACE_MULTIPLIER = 3.0   # re-announce a seen post once views_last_seen >= 3x views_at_discovery
CALL_SLEEP = 1.5             # gentler than competitor-radar's 0.5 -- shared paid credit pool
MAX_HASHTAGS_PER_RUN = 15    # hard safety cap even if the watchlist grows past intent


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def get_token():
    import os
    tok = os.environ.get("BRIGHT_DATA_API_TOKEN", "").strip()
    if not tok:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                tok = winreg.QueryValueEx(k, "BRIGHT_DATA_API_TOKEN")[0].strip()
        except OSError:
            tok = ""
    return tok


def get_zone(token):
    """One-time GET to discover an active 'unblocker' zone. Never prints the token."""
    r = subprocess.run(
        ["curl.exe", "-s", "-g", "--max-time", "30",
         "-H", f"Authorization: Bearer {token}", ZONES_ENDPOINT],
        capture_output=True)
    out = (r.stdout or b"").decode("utf-8", errors="replace").strip()
    if not out:
        log("FATAL: no response from get_active_zones — check BRIGHT_DATA_API_TOKEN / network")
        return None
    try:
        zones = json.loads(out)
    except json.JSONDecodeError:
        log("FATAL: get_active_zones did not return valid JSON")
        return None
    for z in zones:
        if z.get("type") == "unblocker":
            return z.get("name")
    log("FATAL: no 'unblocker'-type zone found on this Bright Data account. "
        "If the Bright Data MCP was ever disconnected/reconnected/renamed, re-check "
        "the dashboard for the active zone name — see intel/README.md section C.")
    return None


def scrape(url, zone, token):
    """POST to Bright Data's Web Unlocker; returns raw page text, or '' on failure.

    NOTE: captured as bytes (not text=True) and decoded as UTF-8 ourselves —
    hashtag pages are frequently non-English (Agent D observed Malay output)
    and curl's stdout is UTF-8, but subprocess's text-mode reader threads
    decode using the OS default codepage (cp1252 on this Windows box), which
    throws on multi-byte sequences and silently drops the whole response.
    Live-verified during this build: #passiveincome and #motivation both hit
    this exact crash under text=True and came back as empty scrapes.
    """
    body = json.dumps({"zone": zone, "url": url, "format": "raw"})
    for attempt in (1, 2, 3):
        r = subprocess.run(
            ["curl.exe", "-s", "-g", "--max-time", "60",
             "-X", "POST", BRIGHT_DATA_ENDPOINT,
             "-H", f"Authorization: Bearer {token}",
             "-H", "Content-Type: application/json",
             "--data", body],
            capture_output=True)
        out = (r.stdout or b"").decode("utf-8", errors="replace")
        if out.strip():
            return out
        time.sleep(1.5 * attempt)
    return ""


# ---- hashtag-grid parser ---------------------------------------------------
# Two extraction paths for the SAME underlying page, because raw HTML (this
# script's direct-curl transport) and markdown (an interactive MCP session's
# scrape_as_markdown transport) render structurally differently:
#   1. Markdown-shaped 3-pass line-scan (proven against MCP scrape_as_markdown output)
#   2. HTML-shaped play_count/code/username regex pairing (proven against raw HTML,
#      live-verified in this build: "code":"<shortcode>" sits close to
#      "username":"<name>" and "play_count":<digits> in the raw page JSON blobs)
# Try #1 first; if it yields zero records, fall back to #2. Log which path won.

PERMALINK_RE = re.compile(r"/(?:popular|tags)/[\w.]+/reels?/([A-Za-z0-9_-]{5,15})")
USERNAME_RE = re.compile(r"^@?([A-Za-z0-9_.]{2,30})$")
VIEWCOUNT_RE = re.compile(
    r"(?:views|plays|tontonan|dilihat)[\s:]*([\d.,]+)\s*([KkMmBb]?)", re.IGNORECASE)
SUFFIX_MULTIPLIERS = {"": 1, "k": 1_000, "m": 1_000_000, "b": 1_000_000_000}

# HTML-shaped fallback: pull username/play_count/code triplets from the raw
# JSON blobs embedded in the page, in proximity to each other (not adjacent
# key order is not guaranteed, so scan a window around each play_count hit).
HTML_PLAYCOUNT_RE = re.compile(r'"play_count":(\d+)')
HTML_CODE_RE = re.compile(r'"code":"([A-Za-z0-9_-]{5,15})"')
HTML_USERNAME_RE = re.compile(r'"username":"([A-Za-z0-9_.]{2,30})"')
HTML_WINDOW = 2500  # chars to search backward from a play_count hit for code/username


def _normalize_views(num_str, suffix):
    try:
        n = float(num_str.replace(",", ""))
    except ValueError:
        return 0
    return int(n * SUFFIX_MULTIPLIERS.get(suffix.lower(), 1))


def _parse_markdown_shaped(text):
    """3-pass line-scan: permalink, then nearby username + view count."""
    records = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = PERMALINK_RE.search(line)
        if not m:
            continue
        shortcode = m.group(1)
        # scan a small nearby window (this line +/- a few) for username/views
        window = lines[max(0, i - 4):i + 4]
        username, views = None, 0
        for wl in window:
            vm = VIEWCOUNT_RE.search(wl)
            if vm and not views:
                views = _normalize_views(vm.group(1), vm.group(2))
            candidate = wl.strip().lstrip("@").split()[0] if wl.strip() else ""
            um = USERNAME_RE.match(candidate)
            if um and not username:
                username = um.group(1)
        records.append({
            "shortcode": shortcode,
            "username": username or "unknown",
            "views": views,
            "caption": line.strip()[:200],
        })
    return records


def _parse_html_shaped(text):
    """Fallback: pair play_count with the nearest preceding code + username."""
    records = []
    seen_codes = set()
    for pm in HTML_PLAYCOUNT_RE.finditer(text):
        views = int(pm.group(1))
        window_start = max(0, pm.start() - HTML_WINDOW)
        window = text[window_start:pm.start()]
        codes = HTML_CODE_RE.findall(window)
        users = HTML_USERNAME_RE.findall(window)
        if not codes:
            continue
        shortcode = codes[-1]  # closest preceding match
        if shortcode in seen_codes:
            continue
        seen_codes.add(shortcode)
        username = users[-1] if users else "unknown"
        records.append({
            "shortcode": shortcode,
            "username": username,
            "views": views,
            "caption": "",
        })
    return records


def parse_hashtag_page(text, hashtag):
    if not text:
        return []
    records = _parse_markdown_shaped(text)
    if records:
        log(f"  #{hashtag}: parsed via markdown-shaped path ({len(records)} records)")
        return records
    records = _parse_html_shaped(text)
    if records:
        log(f"  #{hashtag}: parsed via HTML-shaped fallback path ({len(records)} records)")
        return records
    return []


# ---- SERP (manual-only) parser --------------------------------------------

SERP_REEL_RE = re.compile(r"instagram\.com/reel/([A-Za-z0-9_-]{5,15})")


def parse_serp_page(text):
    if not text:
        return []
    codes = []
    seen = set()
    for m in SERP_REEL_RE.finditer(text):
        code = m.group(1)
        if code not in seen:
            seen.add(code)
            codes.append(code)
    return codes


# ---- main: hashtag-grid (default, cron-safe) -------------------------------

def main():
    token = get_token()
    if not token:
        log("FATAL: BRIGHT_DATA_API_TOKEN not set")
        return

    zone = get_zone(token)
    if not zone:
        return

    watchlist = json.loads(WATCHLIST.read_text(encoding="utf-8"))
    watchlist.pop("_readme", None)

    DATA.mkdir(exist_ok=True)
    store = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    store.setdefault("seen", {})

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report = [f"# Firehose radar — {today}",
              "Scoring rule: a post SURFACES the first time it's seen if views >= "
              "the niche's view_floor; a previously-seen post is RE-SURFACED once "
              f"if its views grow to >= {RESURFACE_MULTIPLIER}x its views at discovery.",
              ""]
    errors = []
    hashtag_count = 0

    for niche, cfg in watchlist.items():
        section_lines = []
        for hashtag in cfg.get("hashtags", []):
            if hashtag_count >= MAX_HASHTAGS_PER_RUN:
                log(f"MAX_HASHTAGS_PER_RUN ({MAX_HASHTAGS_PER_RUN}) reached — "
                    "skipping remaining hashtags this run")
                break

            url = f"https://www.instagram.com/explore/tags/{hashtag}/"
            text = scrape(url, zone, token)
            hashtag_count += 1

            if not text:
                errors.append(f"#{hashtag} ({niche}): scrape returned empty after retries")
                log(f"  #{hashtag}: empty scrape, skipping")
                time.sleep(CALL_SLEEP)
                continue

            records = parse_hashtag_page(text, hashtag)
            if not records:
                log(f"  #{hashtag}: no grid rendered (flaky pull), skipping")
                time.sleep(CALL_SLEEP)
                continue

            view_floor = cfg.get("view_floor", 0)
            records.sort(key=lambda r: r["views"], reverse=True)

            for rec in records:
                code = rec["shortcode"]
                views = rec["views"]
                entry = store["seen"].get(code)
                if entry is None:
                    surfaced = views >= view_floor
                    store["seen"][code] = {
                        "first_seen": today,
                        "last_seen": today,
                        "niche": niche,
                        "hashtag": hashtag,
                        "username": rec["username"],
                        "views_at_discovery": views,
                        "views_last_seen": views,
                        "surfaced": surfaced,
                        "last_resurface_multiplier": 1.0,
                    }
                    if surfaced:
                        section_lines.append(
                            f"- NEW @{rec['username']} — {views:,} views | "
                            f"#{hashtag} | {rec['caption'][:90]} | "
                            f"https://www.instagram.com/reel/{code}/")
                else:
                    entry["last_seen"] = today
                    entry["views_last_seen"] = views
                    base = entry.get("views_at_discovery", views) or 1
                    ratio = views / base
                    prior_tier = entry.get("last_resurface_multiplier", 1.0)
                    if ratio >= RESURFACE_MULTIPLIER and ratio > prior_tier:
                        entry["last_resurface_multiplier"] = RESURFACE_MULTIPLIER
                        section_lines.append(
                            f"- RESURFACED @{entry['username']} — now {views:,} views "
                            f"({ratio:.1f}x since discovery) | #{hashtag} | "
                            f"https://www.instagram.com/reel/{code}/")

            log(f"  #{hashtag} ({niche}): {len(records)} records parsed, "
                f"floor {view_floor:,}")
            time.sleep(CALL_SLEEP)

        report.append(f"## {niche}")
        if section_lines:
            report.extend(section_lines)
        else:
            report.append("- (nothing new or resurfaced this pull)")
        report.append("")

        if hashtag_count >= MAX_HASHTAGS_PER_RUN:
            break

    if errors:
        report += ["## Errors / flaky pulls"] + [f"- {e}" for e in errors] + [""]

    report.append(
        f"_Generated {datetime.now(timezone.utc).isoformat()[:19]}Z — Instagram "
        "hashtag-grid firehose via Bright Data Web Unlocker (public, logged-off "
        f"scrape of explore/tags pages), zone '{zone}'. Not the official Graph API. "
        "Discovery-only; no engagement outside public post metrics is stored; "
        "dedup keyed by shortcode, not username._")

    STORE.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")
    log(f"report written: {REPORT}")


# ---- SERP mode (manual/session-triggered only — NOT part of Daily Agent Refresh.bat) --

def run_serp(keyword):
    """
    Manual/session-triggered only — NOT part of Daily Agent Refresh.bat.
    See Agent C's Google v. SerpApi caution (live unresolved DMCA suit, Dec 2025)
    — this mode is monitored, not scheduled. No view counts are extracted (SERP
    snippets carry no reliable metrics); this is ideation-only discovery of
    reel URLs to go look at manually.
    """
    token = get_token()
    if not token:
        log("FATAL: BRIGHT_DATA_API_TOKEN not set")
        return
    zone = get_zone(token)
    if not zone:
        return

    query = f"site:instagram.com/reel {keyword}"
    url = f"https://www.google.com/search?q={quote(query)}"
    log(f"SERP discovery for: {query!r}")
    text = scrape(url, zone, token)
    if not text:
        log("SERP scrape returned empty")
        codes = []
    else:
        codes = parse_serp_page(text)

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [f"# Firehose SERP ideas — {today}",
             f"Keyword: `{keyword}` — manual/session-triggered only, not scheduled. "
             "No view counts (SERP snippets carry no reliable metrics) — ideation "
             "only, go look at these manually.", ""]
    if codes:
        for code in codes:
            lines.append(f"- https://www.instagram.com/reel/{code}/")
    else:
        lines.append("- (no reel URLs found in this SERP pull)")
    lines.append("")
    lines.append(f"_Generated {datetime.now(timezone.utc).isoformat()[:19]}Z — Google "
                 f"`site:instagram.com/reel` SERP scrape via Bright Data Web Unlocker, "
                 f"zone '{zone}'. Monitor pending Google v. SerpApi litigation before "
                 "relying on this mode long-term._")

    SERP_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"{len(codes)} reel URL(s) found — written to {SERP_REPORT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Firehose radar — hashtag-grid discovery (default) or manual SERP ideation (--serp).")
    parser.add_argument("--serp", metavar="KEYWORD", default=None,
                         help="Manual-only: Google site:instagram.com/reel discovery for KEYWORD. "
                              "Never cron this — see docstring / README caveats.")
    args = parser.parse_args()

    if args.serp:
        run_serp(args.serp)
    else:
        main()
