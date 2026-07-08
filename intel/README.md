# intel/ — competitive content intelligence + virality radar

The outward-facing twin of `ig-dashboard/` (which tracks the owner's own account).
Two independent engines, both free and keyless. Full strategy: `../CONTENT-INTEL-PROTOCOL.md`.

## A. Competitor radar — who's winning, and with what

- **`watchlist.json`** — niches → Instagram usernames to track. **the owner edits this freely.**
  Accounts must be public Business/Creator accounts; bad usernames are flagged in the
  report, not fatal.
- **`competitor-radar.py`** — pulls each watched account via the official
  `business_discovery` API (same token as the dashboard, zero scraping): followers,
  last 25 posts with **view counts**, likes, comments. Flags **breakouts** (≥3× the
  account's own median views and ≥25k views), accrues follower/post history in
  `data/competitors.json`, writes `radar-report.md` grouped by niche.
  Run: `python competitor-radar.py` (~2s per account; trivial vs rate limits).
- **`radar-report.md`** — the latest sweep. Breakouts = formats/topics proven to
  out-perform for that audience — the swipe-file feed.

## B. Trend radar — what's breaking out, before it peaks

- **`trend-watchlist.json`** — per niche: Wikipedia article titles, GDELT news phrases,
  Hacker News keywords. **the owner edits this freely.** (Wikipedia titles must be EXACT.)
- **`trend-radar.py`** — three keyless sources: Wikipedia daily pageviews (per-entity
  velocity), GDELT news-mention volume, Hacker News front-page velocity. Compares each
  signal to its **28-day rolling median** and fires at ≥2.5× (or z≥3). An alert is
  **STRONG** only if multi-source (Wikipedia + GDELT agree) or persistent (rising 2+
  days) — single-day pops are flagged **watch**, not alerted, so blips don't cry wolf.
  Accrues `data/trend-history.json` (persistence needs ≥2 days). Run: `python trend-radar.py`
  (~3 min; GDELT self-rate-limits to 1 req/5s).
- **`trend-report.md`** — STRONG / watch / Hacker-News sections. When a STRONG trend
  fires in a niche, **ship content fast** — speed-to-trend is the whole edge.

Both are safe to add to the daily 7 AM scheduled task (alongside `ig-dashboard`).

## C. Firehose radar — keyword/hashtag discovery of NEW accounts

**What it does:** competitor-radar and trend-radar both require you to already know
*who* or *what* to watch. Firehose radar is the opposite: it scrapes public Instagram
hashtag/explore pages (no login, no API key beyond Bright Data's) to surface
accounts and posts you did **not** already know about — real usernames, real view
counts, straight off the hashtag grid.

- **`firehose-watchlist.json`** — niches → 1-3 hashtags each + a per-niche
  `view_floor`. **the owner edits this freely.** Floors are per-niche (not one global
  number like competitor-radar's 25,000) because audience size varies hugely by
  topic — a live pull put `#motivation`'s typical grid in the tens of millions of
  views, which would drown a smaller niche's floor.
- **`firehose-radar.py`** — standalone, cron-safe Python script. Calls Bright Data's
  REST API **directly via `curl.exe`** (`subprocess.run`, no MCP dependency at
  runtime) — auto-discovers an active "unblocker" zone, then POSTs each hashtag's
  `explore/tags/<tag>/` URL to Bright Data's Web Unlocker and parses the raw HTML
  response. Scores each post: **NEW** if views ≥ the niche's `view_floor` on first
  sight; **RESURFACED** (once) if a previously-seen post's views grow to ≥3× its
  views at discovery. Dedup/history is keyed by IG **shortcode**, never username,
  in `data/firehose-seen.json` (already covered by the existing `intel/data/`
  gitignore rule — no separate entry needed).
  Run: `python firehose-radar.py` (~7 hashtags/run, ~2-3 min incl. retries/sleeps).
- **`firehose-report.md`** — the latest hashtag-grid sweep, grouped by niche, with
  an errors/flaky-pulls section and an honest source-transparency footer.
- **Manual-only SERP mode (never scheduled):** `python firehose-radar.py --serp "<keyword>"`
  runs a Google `site:instagram.com/reel <keyword>` discovery pass instead of the
  hashtag-grid path, using the same scrape/zone/token plumbing. Writes to a
  **separate** file, `firehose-serp-ideas.md` — reel URLs only, no view counts
  (SERP snippets carry no reliable metrics), ideation-only. This mode is
  **deliberately excluded from `Daily Agent Refresh.bat`**: there is live, unresolved
  litigation over SERP-scraping vendor products (Google v. SerpApi, filed Dec 2025,
  motion to dismiss pending), directly comparable to what this mode does. Run it
  by hand when you want keyword ideation; re-check this scoping decision if/when
  that case resolves.

**Architecture note — why this one IS wired into the cron, unlike the SERP mode:**
this build proved, live, that the zone-discovery + curl POST path works as a plain
standalone `subprocess.run` script with no interactive Claude/MCP session in the
loop (see Open risks below — this was the one thing the recon phase hadn't proven).
That makes the default (no-flag) hashtag-grid mode exactly as cron-safe as
`competitor-radar.py` / `trend-radar.py`, so it's added to `Daily Agent Refresh.bat`
the same way. The `--serp` mode uses identical plumbing but is excluded from the
`.bat` file for the legal reason above, not a technical one.

**NOT IN V1 — see recon findings:**
- **TikTok trend/hashtag discovery** — ❌ blocked. Hashtag/search pages render
  JS-empty via the Web Unlocker, and the `scraping_browser` fallback that could
  render JS is outright compliance-blocked by Bright Data's own KYC policy (not a
  technique gap — a vendor policy wall).
- **YouTube Shorts discovery** — ⚠️ partial, SERP-only, no metrics. Direct page
  scrapes come back empty on every URL shape tried; only a `site:youtube.com/shorts`
  SERP pass finds real post URLs, and view/engagement metrics leak into snippets
  only occasionally and unreliably. Not built in v1 — would need the same two-stage
  discover-then-enrich pipeline this build deliberately did NOT attempt (more
  complex and more credit-hungry than IG's one-shot win, per the recon).
- **X/Twitter discovery** — ⚠️ partial, SERP-only, no metrics, text-only. Direct
  scraping hits a hard login wall; SERP discovery finds real post URLs but zero
  engagement metrics and no video. Not built in v1, same reasoning as YouTube above.

**Open risks (carried over from recon, still true after this build — read before
trusting this unattended for weeks):**
- Instagram hashtag-grid pages are confirmed **flaky** (the same hashtag can render
  a full grid, a stub, or nothing across different pulls — live-reproduced in this
  build's own test runs: `#passiveincome` came back empty on one run, and
  `#aitools`/`#moneymindset` came back empty on an earlier run before a bug fix)
  and **locale-dependent** (non-English label text has been observed) — the parser
  never assumes English labels or a guaranteed full grid, and an empty pull is
  logged and skipped, not treated as an error to chase.
- Raw HTML (this script's direct-curl transport) and markdown (an interactive MCP
  session's `scrape_as_markdown` transport) are structurally different renderings
  of the same underlying page. `parse_hashtag_page()` tries a markdown-shaped
  line-scan first, then falls back to an HTML-shaped `play_count`/`code`/`username`
  regex-proximity match — **the HTML-shaped fallback is the one that actually fires
  in production**, since this script always uses the direct-curl/raw transport; it
  was live-verified against real raw HTML pulled in this build (11-12 clean records
  per hashtag, correct usernames and view counts).
- One real bug this build found and fixed: `subprocess.run(text=True)` on this
  Windows box decodes curl's stdout using the OS default codepage (cp1252), which
  throws inside the internal reader thread on multi-byte UTF-8 sequences (common
  in non-English hashtag-grid pages) and silently returns an empty string instead
  of raising — `scrape()` and `get_zone()` now capture bytes and decode as UTF-8
  themselves. Confirmed fixed by re-running against `#moneymindset` and
  `#motivation`, which had both silently failed under the old code and parsed
  cleanly (10 records each) after the fix.
- Per-niche `view_floor` starting values are editorial guesses seeded from a
  single live pull's median for one niche — expect to tune these after a week or
  two of real report output.
- Credit consumption is real quota, not a free API — `MAX_HASHTAGS_PER_RUN=15` and
  `CALL_SLEEP=1.5` are conservative defaults, but there's no dashboard-confirmed
  per-call credit cost yet. Check Bright Data's usage page after the first few
  real cron runs before trusting the daily cost is trivial long-term.
- Bright Data zone `mcp_unlocker` was auto-provisioned by the MCP connection; if
  the owner ever disconnects/reconnects/renames it, `get_zone()` re-queries fresh
  each run and handles a missing zone with a clear FATAL log pointing back to
  this section — it does not crash silently.

## D. TikTok radar — keyword discovery with REAL engagement metrics

**What it does:** the recon phase (section C above) found IG's own hashtag pages
scrapeable but TikTok's JS-empty and compliance-blocked via the Web Unlocker path.
This build closes that gap through a **different Bright Data product**: the
**Datasets API** (`discover_by=keyword`), an async, heavier, per-job-billed
pipeline — trigger a job, poll until ready, fetch the snapshot — not the
one-shot Web Unlocker `curl` that `firehose-radar.py` uses.

- **`tiktok-watchlist.json`** — niches → 1-2 search keywords each + a per-niche
  `view_floor` (TikTok's `play_count`) + `num_of_posts` (how many posts Bright
  Data returns per keyword per run). **the owner edits this freely.** Keep the
  keyword list small — each keyword is a real, paid, multi-minute job, not a
  free instant call.
- **`tiktok-radar.py`** — standalone Python, same path-constants/`log()`/
  `get_token()` (env var then `HKEY_CURRENT_USER\Environment` fallback)
  conventions as `firehose-radar.py`/`competitor-radar.py`. Per keyword:
  `trigger_job()` POSTs to `datasets/v3/trigger` → `poll_job()` polls
  `datasets/v3/progress/<snapshot_id>` every 18s (gives up after 10 min,
  logs and continues rather than hanging) → `fetch_snapshot()` GETs
  `datasets/v3/snapshot/<snapshot_id>?format=json`. Scores each post: **NEW**
  if `play_count` ≥ the niche's `view_floor` on first sight; **RESURFACED**
  (once) if a previously-seen post's views grow to ≥3× its views at discovery.
  Dedup/history is keyed by TikTok's durable **`post_id`**, never username, in
  `data/tiktok-seen.json`.
  Run: `python tiktok-radar.py` (~55s-140s per keyword observed; budget
  generously, one slow/stuck keyword is logged and skipped, not fatal).
- **`tiktok-report.md`** — the latest keyword sweep, grouped by niche, with an
  errors/timeouts section and an honest footer naming the Bright Data Datasets
  API + `discover_by=keyword` method (explicitly not TikTok's official API).

**Live-tested this build, 4 real runs against the "ai agents" keyword
(ai-entrepreneur niche, floor 50,000):** completion times ranged 56s-136s for a
5-post `num_of_posts` request; 11 unique `post_id`s accumulated cleanly in
`data/tiktok-seen.json` with zero dedup collisions; one surfaced post
(`7646458357003472129`, 108,200 views) matched exactly to a record in Bright
Data's own sample payload, confirming genuine live data, not a fabricated response.

**Two real surprises found and fixed in this build:**
1. **Undocumented "snapshot still building" race** — the progress endpoint can
   report `status: "ready"` while the snapshot endpoint still momentarily
   returns `{"status": "building", ...}`. `fetch_snapshot()` retries up to 3
   times with the API's own suggested 30s backoff; live-verified this recovers
   (one test run hit it, retried once, succeeded).
2. **Windows console encoding, not an API bug** — em-dash characters in
   `log()` f-strings mojibake'd on this box's stdout (cp1252, not UTF-8 by
   default); fixed by using plain `--` in all `log()` calls (report-file
   content still uses real em-dashes, since that writes via explicit
   `encoding="utf-8"`).

**Cost note:** unlike Layers 1-2 and the official YouTube API below, this is a
**paid, per-job** Bright Data product (Datasets API, distinct from the
Web Unlocker credits `firehose-radar.py` spends) — keep `tiktok-watchlist.json`
keyword counts small until the owner has watched a few real cron runs and
confirmed the per-call cost on Bright Data's usage page.

## E. YouTube Shorts radar — official API, free, keyless-ambiguity-free

**What it does:** closes the "YouTube Shorts discovery" gap the recon flagged
as SERP-only/no-metrics, using the **official, first-party YouTube Data API
v3** instead of any scraper — free, faster, and zero ToS ambiguity, unlike
every other row in this document except the Meta/IG official APIs.

- **`youtube-watchlist.json`** — niches → 1-2 search keywords each + a
  per-niche `view_floor`. **the owner edits this freely.** Starter floors are
  editorial guesses (ai-entrepreneur 100k, money-finance 250k, motivation
  500k, new-parent 100k) — YouTube view counts run high and these have no
  live-data backing yet.
- **`youtube-shorts-radar.py`** — same conventions as the rest of `intel/`:
  path constants, `log()`, `get_token()` (env var `YOUTUBE_API_KEY` then
  registry fallback, copied from `firehose-radar.py`), dedup/seen-store keyed
  by the durable **`videoId`** (never channel), per-niche `view_floor`,
  resurface-once at ≥3×, niche-grouped markdown report with an errors section.
  Two calls per keyword: `search.list` (`part=snippet`, `videoDuration=short`,
  100 quota units) finds candidates, then a single batched `videos.list`
  (`part=statistics,contentDetails,snippet`, up to 50 ids, **1 quota unit
  total no matter how many ids**) pulls `viewCount`/`likeCount`/`commentCount`
  + `contentDetails.duration`. `videoDuration=short` only means "under 4
  minutes"; the script hand-parses the ISO-8601 duration
  (`parse_iso8601_duration()`, no external library) and refines to
  "Shorts-like" at ≤180s. Also carries over the raw-bytes-decode-as-UTF-8
  `subprocess` pattern (never `text=True`) since titles/descriptions are
  frequently non-English.
  Run: `python youtube-shorts-radar.py` — a daily sweep of 10-15 keywords
  fits comfortably inside the free 10,000-unit/day quota with huge headroom.
- **`youtube-shorts-report.md`** — not yet generated; the script has never
  run past its FATAL gate (see below).

**Status: code-complete, NOT yet live-verified — the owner needs to set up a key
first.** `GEMINI_API_KEY` does **not** work here (live-tested this session: a
Google AI Studio key is a different namespace than a standard Google Cloud API
key and returns an "API keys are not supported, use OAuth2" style error).
Confirmed this build: with no `YOUTUBE_API_KEY` set, the script exits in
**~0.07 seconds** with a clean multi-line FATAL log (no stack trace, no
network calls attempted) — exactly the fast/clean failure mode required
before wiring into `Daily Agent Refresh.bat`. Steps to unblock:
1. Open Google Cloud Console on the project behind his existing
   `GEMINI_API_KEY` (or any project).
2. Enable **YouTube Data API v3** under APIs & Services → Library.
3. Create an API key under APIs & Services → Credentials.
4. Run `setx YOUTUBE_API_KEY "<the key value>"`, then fully restart the
   terminal/session (`setx` doesn't affect already-open shells).
5. Re-run `python youtube-shorts-radar.py` — first real run creates
   `data/youtube-shorts-seen.json` and `youtube-shorts-report.md`.
6. Tune the starter `view_floor` values once real pull data is in.

The search/stats/parsing logic (including duration parsing and the
NEW/RESURFACED decision rules) is verified only via offline unit tests this
session (18/18 pass, no network) — not an end-to-end real pull, since no
working key existed.

## F. Niche radar — a second, Apify-based discovery path (parallel to Firehose)

**What it does:** answers the same "find top posts in a niche I don't track yet"
question as Firehose radar (section C), but via a **different vendor/method** —
Apify's `instagram-hashtag-scraper` instead of Bright Data's Web Unlocker. Built
before Firehose radar existed; kept as a second independent path rather than
merged, since the two use unrelated scraping backends and either can degrade
independently of the other.

- **`niche-hashtags.json`** — niche → bare hashtags + `min_views`. **the owner edits
  this freely.** Reads `APIFY_TOKEN` from a Windows env var (`setx APIFY_TOKEN
  "…"`); fed to curl over stdin, never on argv.
- **`niche-radar.py`** — the official Graph API hashtag endpoints
  (`ig_hashtag_search`/`top_media`) are **App-Review-gated for this app**
  (live-probed 2026-06-29 → `OAuthException #10`), so this is the one engine that
  uses a scraper — which still returns **true view counts** on arbitrary posts.
  Writes `niche-report.md` + `data/niche.json`. **Costs Apify credit** (free tier
  ≈ $5/mo, ~$0.08 per 30-post hashtag) — see the `_budget` block in the config.
  `python niche-radar.py --dry-run` shows the cost with **no API call**; if
  `APIFY_TOKEN` is unset it skips itself cleanly so the rest of the chain still runs.
- Discovers winning *new authors* and lists them under "Suggested watchlist
  additions" — add the good ones to `watchlist.json` and the official
  `competitor-radar.py`/`viral-radar.py` then track them with true numbers next run.

**The viral pipeline (discover → track → tear down), run in this order by
`Weekly Agent Refresh.bat`:** `niche-radar.py` (DISCOVERY) → `viral-radar.py`
(TRACKING, ranks the accounts already named in `watchlist.json` via the official
`business_discovery` API, true views, no scraper, writes `viral-report.md` +
`data/viral.json`) → `viral_teardown.py` (WHY, reads **both** leaderboards and
writes a keyless "why it works" teardown card per top post — hook / format /
retention / replicable angle — to `viral-teardown.md`; `--self-test` runs
offline). All three are read-only w.r.t. Instagram and never publish.

## How this fits the bigger protocol

| Signal | Source | Status |
|---|---|---|
| Competitor reels w/ view counts, per niche | `competitor-radar.py` (official API) | ✅ live |
| Top ad creatives per niche/keyword | `meta-ads` MCP `ads_library_search` (live-verified) | ✅ live |
| Own-account ground truth | `ig-dashboard/` + `team/stats.md` | ✅ live |
| Trend velocity (what's breaking out) | `trend-radar.py` (Wikipedia + GDELT + HN, keyless) | ✅ live |
| IG hashtag/trending-audio surfaces | `firehose-radar.py` (Bright Data Web Unlocker, direct curl) | ✅ live |
| IG hashtag top posts (true views), 2nd path | `niche-radar.py` (Apify IG Hashtag Scraper) | ✅ built — ⏳ needs `APIFY_TOKEN` |
| TikTok keyword discovery w/ real metrics | `tiktok-radar.py` (Bright Data Datasets API, `discover_by=keyword`) | ✅ live |
| YouTube Shorts keyword discovery | `youtube-shorts-radar.py` (official YouTube Data API v3) | ⚠️ code-complete, needs `YOUTUBE_API_KEY` |
| X discovery | — | ⚠️ partial, SERP-only, no metrics, not built in v1 |

Standout breakouts worth keeping should be saved to the vault as hook notes
(`{{VAULT_PATH}}/20-Content/Hooks/`, `hook` template property block) with
the permalink + why it worked — that's the durable swipe file the bases query.
