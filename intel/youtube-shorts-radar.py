"""
YouTube Shorts radar -- keyword-driven DISCOVERY of YouTube Shorts via the
official, first-party YouTube Data API v3 (search.list + videos.list). No
scraping, no Bright Data -- this is the official-API sibling to
firehose-radar.py's Bright Data hashtag-grid discovery, applied to YouTube
instead of Instagram, with real view/like/comment counts straight from Google.

Two calls per keyword:
  1. search.list (part=snippet, videoDuration=short) -- 100 quota units,
     returns candidate video ids + snippet (title, channel, publishedAt).
     videoDuration=short means UNDER 4 MINUTES -- an approximation of
     Shorts, not an exact flag.
  2. videos.list (part=statistics,contentDetails,snippet) -- only 1 quota
     unit TOTAL no matter how many ids are batched in (up to 50), so every
     id from one search call is always batched into a single request.
     Returns statistics.viewCount/likeCount/commentCount (numeric strings,
     cast to int) and contentDetails.duration (an ISO-8601 duration string
     like PT45S or PT3M12S, hand-parsed below -- no external library).
     Videos with parsed duration <= ~180s are treated as Shorts-like; this
     refines the search-time videoDuration=short approximation.

Default free quota is 10,000 units/day, no billing account required. A daily
sweep of 10-15 keywords (100 units each for search, 1 unit for the batched
stats call) fits comfortably inside that with huge headroom.

Usage:  python youtube-shorts-radar.py
"""

import json
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

BASE = Path(__file__).resolve().parent
WATCHLIST = BASE / "youtube-watchlist.json"
DATA = BASE / "data"
STORE = DATA / "youtube-shorts-seen.json"
REPORT = BASE / "youtube-shorts-report.md"

YOUTUBE_API = "https://www.googleapis.com/youtube/v3"
SEARCH_ENDPOINT = f"{YOUTUBE_API}/search"
VIDEOS_ENDPOINT = f"{YOUTUBE_API}/videos"

RESURFACE_MULTIPLIER = 3.0   # re-announce a seen video once views_last_seen >= 3x views_at_discovery
CALL_SLEEP = 0.5
MAX_RESULTS_PER_KEYWORD = 25   # search.list maxResults
SHORTS_LIKE_MAX_SECONDS = 180  # refine videoDuration=short (< 4 min) down to <= ~3 min


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def get_token():
    import os
    tok = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not tok:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                tok = winreg.QueryValueEx(k, "YOUTUBE_API_KEY")[0].strip()
        except OSError:
            tok = ""
    return tok


def api(url):
    """GET via curl.exe with the URL fed over stdin (key stays off argv/process list).

    Captured as bytes and decoded as UTF-8 manually -- never subprocess
    text=True. Sibling engines (firehose-radar.py) hit a live, verified bug
    where text-mode stdout reading silently mis-decodes non-ASCII output on
    this Windows machine (OS-default-codepage decode throws / drops data).
    Video titles and descriptions here are frequently non-English.
    """
    for attempt in (1, 2, 3):
        r = subprocess.run(["curl.exe", "-s", "-g", "--max-time", "45", "--config", "-"],
                            capture_output=True, input=f'url = "{url}"\n'.encode("utf-8"))
        out = (r.stdout or b"").decode("utf-8", errors="replace").strip()
        if out:
            try:
                return json.loads(out)
            except json.JSONDecodeError:
                pass
        time.sleep(1.5 * attempt)
    return {"error": {"message": "no response after 3 attempts"}}


def search_videos(keyword, token):
    """GET search.list (100 quota units). Returns (video_ids, snippets_by_id, error_or_None)."""
    params = (
        f"part=snippet&q={quote(keyword)}&type=video&videoDuration=short"
        f"&maxResults={MAX_RESULTS_PER_KEYWORD}&key={token}"
    )
    r = api(f"{SEARCH_ENDPOINT}?{params}")
    if "error" in r:
        return [], {}, r["error"].get("message", "unknown error")[:200]

    ids = []
    snippets = {}
    for item in r.get("items", []):
        vid = item.get("id", {}).get("videoId")
        if not vid:
            continue
        ids.append(vid)
        snippets[vid] = item.get("snippet", {})
    return ids, snippets, None


def parse_iso8601_duration(dur_str):
    """Parse an ISO-8601 duration like PT45S / PT3M12S / PT1H2M3S into total seconds.

    No external library. YouTube's contentDetails.duration is always in the
    PT#H#M#S form (hours/minutes/seconds optional, seconds may be omitted
    entirely for exact-minute durations). Returns 0 for an unparseable string.
    """
    if not dur_str:
        return 0
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", dur_str)
    if not m:
        return 0
    hours, minutes, seconds = (int(g) if g else 0 for g in m.groups())
    return hours * 3600 + minutes * 60 + seconds


def get_stats(video_ids, token):
    """GET videos.list, ALL ids from one search batched into one call (1 quota unit
    total regardless of count, up to 50 ids). Returns dict video_id -> parsed record,
    plus an error string or None.
    """
    if not video_ids:
        return {}, None
    ids_param = ",".join(video_ids[:50])
    params = f"part=statistics,contentDetails,snippet&id={ids_param}&key={token}"
    r = api(f"{VIDEOS_ENDPOINT}?{params}")
    if "error" in r:
        return {}, r["error"].get("message", "unknown error")[:200]

    out = {}
    for item in r.get("items", []):
        vid = item.get("id")
        if not vid:
            continue
        stats = item.get("statistics", {})
        duration_str = item.get("contentDetails", {}).get("duration", "")
        snippet = item.get("snippet", {})
        out[vid] = {
            "view_count": int(stats.get("viewCount", 0) or 0),
            "like_count": int(stats.get("likeCount", 0) or 0),
            "comment_count": int(stats.get("commentCount", 0) or 0),
            "duration_seconds": parse_iso8601_duration(duration_str),
            "title": snippet.get("title", ""),
            "channel_title": snippet.get("channelTitle", ""),
            "published_at": snippet.get("publishedAt", ""),
        }
    return out, None


def main():
    token = get_token()
    if not token:
        log("FATAL: YOUTUBE_API_KEY not set.")
        log("FATAL: To fix, the owner needs to:")
        log("FATAL:   1. Open Google Cloud Console on the project behind his existing GEMINI_API_KEY (or any project)")
        log("FATAL:   2. Enable 'YouTube Data API v3' under APIs & Services > Library")
        log("FATAL:   3. Create an API key under APIs & Services > Credentials")
        log("FATAL:   4. Run: setx YOUTUBE_API_KEY \"<the key value>\"  (then restart the terminal/session)")
        log("FATAL: Note: GEMINI_API_KEY will NOT work here -- it's a Google AI Studio key in a "
            "different namespace than a standard Google Cloud API key (live-tested: returns an "
            "'API keys are not supported, use OAuth2' style error).")
        return

    watchlist = json.loads(WATCHLIST.read_text(encoding="utf-8"))
    watchlist.pop("_readme", None)

    DATA.mkdir(exist_ok=True)
    store = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    store.setdefault("seen", {})

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report = [f"# YouTube Shorts radar — {today}",
              "Scoring rule: a video SURFACES the first time it's seen if its duration "
              f"parses to <= {SHORTS_LIKE_MAX_SECONDS}s (refining the search-time "
              "videoDuration=short approximation, which is only 'under 4 minutes') AND "
              "views >= the niche's view_floor; a previously-seen video is RE-SURFACED "
              f"once if its views grow to >= {RESURFACE_MULTIPLIER}x its views at discovery.",
              ""]
    errors = []

    for niche, cfg in watchlist.items():
        section_lines = []
        for keyword in cfg.get("keywords", []):
            ids, snippets, err = search_videos(keyword, token)
            if err:
                errors.append(f"'{keyword}' ({niche}) — search.list: {err}")
                log(f"  ! '{keyword}': search.list error: {err}")
                time.sleep(CALL_SLEEP)
                continue
            if not ids:
                log(f"  '{keyword}' ({niche}): search.list returned 0 videos")
                time.sleep(CALL_SLEEP)
                continue

            stats, err = get_stats(ids, token)
            if err:
                errors.append(f"'{keyword}' ({niche}) — videos.list: {err}")
                log(f"  ! '{keyword}': videos.list error: {err}")
                time.sleep(CALL_SLEEP)
                continue

            view_floor = cfg.get("view_floor", 0)
            records = []
            for vid in ids:
                s = stats.get(vid)
                if not s:
                    continue
                records.append((vid, s))
            records.sort(key=lambda kv: kv[1]["view_count"], reverse=True)

            for vid, s in records:
                views = s["view_count"]
                shorts_like = s["duration_seconds"] <= SHORTS_LIKE_MAX_SECONDS
                entry = store["seen"].get(vid)
                if entry is None:
                    surfaced = shorts_like and views >= view_floor
                    store["seen"][vid] = {
                        "first_seen": today,
                        "last_seen": today,
                        "niche": niche,
                        "keyword": keyword,
                        "channel_title": s["channel_title"],
                        "views_at_discovery": views,
                        "views_last_seen": views,
                        "duration_seconds": s["duration_seconds"],
                        "surfaced": surfaced,
                        "last_resurface_multiplier": 1.0,
                    }
                    if surfaced:
                        section_lines.append(
                            f"- NEW {s['channel_title']} — {views:,} views | "
                            f"{s['duration_seconds']}s | \"{keyword}\" | "
                            f"{s['title'][:90]} | "
                            f"https://www.youtube.com/watch?v={vid}")
                else:
                    entry["last_seen"] = today
                    entry["views_last_seen"] = views
                    base = entry.get("views_at_discovery", views) or 1
                    ratio = views / base
                    prior_tier = entry.get("last_resurface_multiplier", 1.0)
                    if ratio >= RESURFACE_MULTIPLIER and ratio > prior_tier:
                        entry["last_resurface_multiplier"] = RESURFACE_MULTIPLIER
                        section_lines.append(
                            f"- RESURFACED {entry.get('channel_title', '')} — now {views:,} views "
                            f"({ratio:.1f}x since discovery) | \"{keyword}\" | "
                            f"https://www.youtube.com/watch?v={vid}")

            log(f"  '{keyword}' ({niche}): {len(records)} videos with stats, "
                f"floor {view_floor:,}")
            time.sleep(CALL_SLEEP)

        report.append(f"## {niche}")
        if section_lines:
            report.extend(section_lines)
        else:
            report.append("- (nothing new or resurfaced this pull)")
        report.append("")

    if errors:
        report += ["## Errors"] + [f"- {e}" for e in errors] + [""]

    report.append(
        f"_Generated {datetime.now(timezone.utc).isoformat()[:19]}Z — official YouTube "
        "Data API v3 (search.list + videos.list), first-party Google API, no scraping, "
        "distinct from any Bright Data product. videoDuration=short (< 4 min) refined by "
        f"a parsed-duration <= {SHORTS_LIKE_MAX_SECONDS}s check. Dedup keyed by videoId, "
        "not channel._")

    STORE.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")
    log(f"report written: {REPORT}")


if __name__ == "__main__":
    main()
