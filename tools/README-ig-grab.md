# ig-grab — import Instagram content for Claude to analyze

Lets you hand Claude any Instagram reel/post by URL. Claude runs `ig-grab.ps1`,
which downloads the video locally, and then analyzes it (frames, transcript, the grade, etc.).

## Why this is needed

Instagram only serves video to **logged-in** sessions. Tools like `yt-dlp` *can*
download it — but they need your login. The easy method (`--cookies-from-browser`)
is **broken on Chrome/Edge/Brave** because of Chrome 127+ "App-Bound Encryption,"
which we confirmed on this machine:

- Edge → `Could not copy Chrome cookie database`
- Chrome → `Failed to decrypt with DPAPI`

So instead we authenticate with a **one-time exported cookie file**. That's the whole trick.

## Open-source tools used

- **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** — the downloader (already installed). Pulls full 1080×1920 reels; instaloader caps at 720p.
- **[Get cookies.txt LOCALLY](https://github.com/kairi003/Get-cookies.txt-LOCALLY)** — open-source browser extension to export cookies (the safe, audited one — *not* the old sketchy "cookies.txt" extensions).

---

## One-time setup (≈5 minutes — only the owner can do this part)

1. **Install the extension** "Get cookies.txt LOCALLY" in Edge or Chrome
   (Chrome Web Store; works in Edge too).
2. **Log into Instagram** in that browser, on a normal `instagram.com` tab.
3. Click the extension → **Export** (Netscape format) → it downloads a `cookies.txt`.
4. **Move that file** to exactly this path and name:
   ```
   C:\Users\elija\AppData\Local\ig-grab\instagram-cookies.txt
   ```
   (This folder is already created. It's in `AppData\Local`, which **does not sync
   to OneDrive**, so the secret never leaves the machine.)

That's it. Tell Claude "cookies are set" and it'll test on a reel.

---

## Usage

```powershell
powershell -File tools/ig-grab.ps1 "https://www.instagram.com/reel/XXXXXXXX/"
```

It prints `DOWNLOADED: <path>` and Claude analyzes that file. Downloads go to
`%LOCALAPPDATA%\ig-grab\downloads`.

---

## Security & maintenance (read once)

- **The cookie file = login access to the Instagram account.** Keep it where it is
  (outside OneDrive). **Never** commit it, paste it, or move it into the project tree.
  This script and README contain no secrets — they're safe in git; the cookie file is not.
- **Cookies expire.** When downloads suddenly fail with an auth/empty error, just
  **re-export** (repeat steps 2–4). Roughly every few weeks to months.
- **Ban risk is low but nonzero.** Pulling the occasional reference reel with your
  main account is fine. Don't bulk-scrape hundreds of posts on automation — Instagram
  can flag accounts for that. If you ever want heavy use, export cookies from a
  throwaway account instead.

## If you'd rather not deal with cookies

Alternative: the **Claude-in-Chrome** extension can open a reel in your already-logged-in
browser and screenshot it directly — no cookie file. It's more manual per link and needs
the extension connected, but it avoids the export step entirely. Tell Claude "use my browser"
to go that route instead.
