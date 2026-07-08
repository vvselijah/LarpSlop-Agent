#requires -Version 5
<#
.SYNOPSIS
    Download an Instagram reel/post so Claude can analyze it.

.DESCRIPTION
    Instagram only serves video to logged-in sessions. Chrome/Edge/Brave's
    "App-Bound Encryption" (Chrome 127+) blocks yt-dlp from reading their cookies
    live, so we authenticate with a one-time exported cookies.txt instead.

    The cookie file lives in %LOCALAPPDATA%\ig-grab (NOT in OneDrive/git) because
    it is effectively login access to the Instagram account — it must never sync
    or get committed. This script contains no secrets; it only references the path.

.PARAMETER Url
    The Instagram reel/post URL.

.PARAMETER OutDir
    Where to save the download. Defaults to %LOCALAPPDATA%\ig-grab\downloads.

.EXAMPLE
    powershell -File tools/ig-grab.ps1 "https://www.instagram.com/reel/XXXXXXpla/"

.NOTES
    One-time setup + troubleshooting: tools/README-ig-grab.md
#>
param(
    [Parameter(Mandatory = $true)][string]$Url,
    [string]$OutDir = (Join-Path $env:LOCALAPPDATA "ig-grab\downloads")
)

$ErrorActionPreference = "Stop"
$cookieFile = Join-Path $env:LOCALAPPDATA "ig-grab\instagram-cookies.txt"

if (-not (Get-Command yt-dlp -ErrorAction SilentlyContinue)) {
    Write-Error "yt-dlp is not on PATH. Install it or check C:\Users\$env:USERNAME\.local\bin."
    exit 1
}

if (-not (Test-Path $cookieFile)) {
    Write-Error @"
No Instagram cookie file found at:
  $cookieFile

Do the one-time setup in tools/README-ig-grab.md:
  1. Install the open-source "Get cookies.txt LOCALLY" browser extension.
  2. Log into Instagram, then export instagram.com cookies.
  3. Save the file to the path above.
"@
    exit 1
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

# IG reels are normally a single combined MP4, so the default format avoids any
# ffmpeg-merge dependency. Named by post id so re-runs don't duplicate.
yt-dlp --cookies "$cookieFile" `
       -o (Join-Path $OutDir "%(id)s.%(ext)s") `
       --no-warnings `
       --no-playlist `
       $Url

if ($LASTEXITCODE -ne 0) {
    Write-Error "Download failed (exit $LASTEXITCODE). Most likely the cookies expired — re-export them (see README)."
    exit $LASTEXITCODE
}

$newest = Get-ChildItem -Path $OutDir -File |
          Sort-Object LastWriteTime -Descending |
          Select-Object -First 1
Write-Output "DOWNLOADED: $($newest.FullName)"
