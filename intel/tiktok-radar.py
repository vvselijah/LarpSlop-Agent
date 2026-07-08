"""
TikTok radar — keyword-driven DISCOVERY of TikTok posts with REAL engagement
metrics, via Bright Data's Datasets API (dataset gd_lu702nij2f790tmv9h,
type=discover_new, discover_by=keyword). This is a different, async, heavier
product than the Web Unlocker used by firehose-radar.py: a trigger call kicks
off a snapshot job server-side, which must then be polled until ready before
the records can be fetched — proven request shape, live-measured this build
(a 3-post job took 144s end to end). No MCP dependency at runtime, same
standalone curl.exe pattern as firehose-radar.py / competitor-radar.py.

Flow per keyword: trigger_job -> poll_job (15-20s interval, gives up after
8-10 min) -> fetch_snapshot -> score against the niche's view_floor (play_count
is TikTok's view metric) -> dedup by post_id (never username) -> resurface
once if a previously-seen post's views grow to >= 3x its value at discovery.

Usage:  python tiktok-radar.py

See intel/README.md for the full writeup (added separately).
"""

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
WATCHLIST = BASE / "tiktok-watchlist.json"
DATA = BASE / "data"
STORE = DATA / "tiktok-seen.json"
REPORT = BASE / "tiktok-report.md"

TRIGGER_ENDPOINT = "https://api.brightdata.com/datasets/v3/trigger"
PROGRESS_ENDPOINT = "https://api.brightdata.com/datasets/v3/progress"
SNAPSHOT_ENDPOINT = "https://api.brightdata.com/datasets/v3/snapshot"
DATASET_ID = "gd_lu702nij2f790tmv9h"

RESURFACE_MULTIPLIER = 3.0   # re-announce a seen post once views_last_seen >= 3x views_at_discovery
POLL_INTERVAL = 18           # seconds between progress polls (docs say 15-20s)
POLL_TIMEOUT = 600           # give up gracefully after ~10 minutes on one keyword
DEFAULT_NUM_POSTS = 10
CALL_SLEEP = 1.5             # gentler pacing between keyword jobs — shared paid credit pool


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


def _curl_json(args_extra, body=None):
    """Run curl.exe, capture raw bytes, decode UTF-8 ourselves (never text=True —
    see firehose-radar.py's scrape() docstring for the exact prior crash this
    avoids: subprocess text-mode reader threads decode using the OS default
    codepage on this Windows box, which throws on multi-byte sequences and
    silently drops non-ASCII response bytes)."""
    cmd = ["curl.exe", "-s", "-g", "--max-time", "60"] + args_extra
    r = subprocess.run(cmd, capture_output=True, input=body)
    out = (r.stdout or b"").decode("utf-8", errors="replace").strip()
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        log(f"  ! non-JSON response (first 200 chars): {out[:200]!r}")
        return None


def trigger_job(token, keyword, num_of_posts):
    """POST to /datasets/v3/trigger with discover_by=keyword. Returns snapshot_id or None."""
    url = (f"{TRIGGER_ENDPOINT}?dataset_id={DATASET_ID}"
           f"&type=discover_new&discover_by=keyword")
    body = json.dumps([{"search_keyword": keyword, "num_of_posts": num_of_posts}]).encode("utf-8")
    resp = _curl_json(
        ["-X", "POST", url,
         "-H", f"Authorization: Bearer {token}",
         "-H", "Content-Type: application/json",
         "--data-binary", "@-"],
        body=body)
    if not resp or "snapshot_id" not in resp:
        log(f"  ! trigger failed for {keyword!r}: {resp}")
        return None
    return resp["snapshot_id"]


def poll_job(token, snapshot_id, keyword):
    """Poll /datasets/v3/progress/<snapshot_id> every POLL_INTERVAL seconds until
    status == 'ready', or give up after POLL_TIMEOUT seconds. Returns True if ready,
    False if timed out or errored (logged, never raises — one bad keyword must not
    crash the whole run)."""
    url = f"{PROGRESS_ENDPOINT}/{snapshot_id}"
    waited = 0
    while waited <= POLL_TIMEOUT:
        resp = _curl_json(["-H", f"Authorization: Bearer {token}", url])
        status = (resp or {}).get("status")
        if status == "ready":
            records = (resp or {}).get("records")
            errors = (resp or {}).get("errors")
            log(f"  {keyword!r}: ready after {waited}s (records={records}, errors={errors})")
            return True
        if status == "failed" or status == "error":
            log(f"  ! {keyword!r}: job reported status={status!r} -- {resp}")
            return False
        log(f"  {keyword!r}: status={status!r}, waited {waited}s...")
        time.sleep(POLL_INTERVAL)
        waited += POLL_INTERVAL
    log(f"  ! {keyword!r}: gave up after {waited}s (timeout) -- will retry next scheduled run")
    return False


def fetch_snapshot(token, snapshot_id, keyword=""):
    """GET /datasets/v3/snapshot/<snapshot_id>?format=json. Returns a list of post records.

    LIVE SURPRISE (not in the documented schema): the progress endpoint can report
    status='ready' while the snapshot endpoint is still momentarily '{"status":
    "building", "message": "Dataset is not ready yet, try again in 30s"}' — a race
    between "job marked ready" and "snapshot actually queryable". Retry a few times
    with the suggested backoff before giving up."""
    url = f"{SNAPSHOT_ENDPOINT}/{snapshot_id}?format=json"
    for attempt in range(1, 4):
        resp = _curl_json(["-H", f"Authorization: Bearer {token}", url])
        if isinstance(resp, list):
            return resp
        if isinstance(resp, dict) and resp.get("status") == "building":
            log(f"  {keyword!r}: snapshot still building (attempt {attempt}/3) -- "
                f"waiting 30s per API message")
            time.sleep(30)
            continue
        log(f"  ! snapshot fetch did not return a list: {resp}")
        return []
    log(f"  ! {keyword!r}: snapshot never left 'building' after 3 retries")
    return []


def views_of(rec):
    return rec.get("play_count") or 0


def main():
    token = get_token()
    if not token:
        log("FATAL: BRIGHT_DATA_API_TOKEN not set")
        return

    watchlist = json.loads(WATCHLIST.read_text(encoding="utf-8"))
    watchlist.pop("_readme", None)

    DATA.mkdir(exist_ok=True)
    store = json.loads(STORE.read_text(encoding="utf-8")) if STORE.exists() else {}
    store.setdefault("seen", {})

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    report = [f"# TikTok radar — {today}",
              "Scoring rule: a post SURFACES the first time it's seen if views "
              "(play_count) >= the niche's view_floor; a previously-seen post is "
              f"RE-SURFACED once if its views grow to >= {RESURFACE_MULTIPLIER}x its "
              "views at discovery.",
              ""]
    errors = []

    for niche, cfg in watchlist.items():
        section_lines = []
        view_floor = cfg.get("view_floor", 0)
        num_of_posts = cfg.get("num_of_posts", DEFAULT_NUM_POSTS)

        for keyword in cfg.get("keywords", []):
            log(f"triggering job: keyword={keyword!r} niche={niche} num_of_posts={num_of_posts}")
            t0 = time.time()
            snapshot_id = trigger_job(token, keyword, num_of_posts)
            if not snapshot_id:
                errors.append(f"'{keyword}' ({niche}): trigger failed — see log")
                time.sleep(CALL_SLEEP)
                continue

            ready = poll_job(token, snapshot_id, keyword)
            if not ready:
                errors.append(f"'{keyword}' ({niche}): job timed out or errored "
                               f"(snapshot_id={snapshot_id})")
                time.sleep(CALL_SLEEP)
                continue

            records = fetch_snapshot(token, snapshot_id, keyword)
            elapsed = time.time() - t0
            log(f"  '{keyword}' ({niche}): fetched {len(records)} record(s) "
                f"in {elapsed:.0f}s total, floor {view_floor:,}")

            if not records:
                errors.append(f"'{keyword}' ({niche}): job ready but snapshot returned "
                               "zero records")
                time.sleep(CALL_SLEEP)
                continue

            records.sort(key=views_of, reverse=True)

            for rec in records:
                post_id = rec.get("post_id")
                if not post_id:
                    continue
                views = views_of(rec)
                username = rec.get("profile_username", "unknown")
                desc = (rec.get("description") or "").strip().replace("\n", " ")[:90]
                url = rec.get("url") or f"https://www.tiktok.com/@{rec.get('account_id','')}/video/{post_id}"

                entry = store["seen"].get(post_id)
                if entry is None:
                    surfaced = views >= view_floor
                    store["seen"][post_id] = {
                        "first_seen": today,
                        "last_seen": today,
                        "niche": niche,
                        "keyword": keyword,
                        "username": username,
                        "views_at_discovery": views,
                        "views_last_seen": views,
                        "surfaced": surfaced,
                        "last_resurface_multiplier": 1.0,
                    }
                    if surfaced:
                        section_lines.append(
                            f"- NEW @{username} — {views:,} views | '{keyword}' | "
                            f"{desc} | {url}")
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
                            f"({ratio:.1f}x since discovery) | '{keyword}' | {url}")

            time.sleep(CALL_SLEEP)

        report.append(f"## {niche}")
        if section_lines:
            report.extend(section_lines)
        else:
            report.append("- (nothing new or resurfaced this pull)")
        report.append("")

    if errors:
        report += ["## Errors / timeouts"] + [f"- {e}" for e in errors] + [""]

    report.append(
        f"_Generated {datetime.now(timezone.utc).isoformat()[:19]}Z — Bright Data "
        "Datasets API (`discover_by=keyword`, dataset "
        f"`{DATASET_ID}`), trigger/poll/fetch pattern against public TikTok search "
        "results. Not TikTok's official API. Discovery-only; dedup keyed by "
        "post_id, never by username._")

    STORE.write_text(json.dumps(store, ensure_ascii=False), encoding="utf-8")
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")
    log(f"report written: {REPORT}")


if __name__ == "__main__":
    main()
