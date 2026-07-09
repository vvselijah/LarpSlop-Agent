# High-Energy Motivational Reel Style — Complete Production Specification

**Version:** 1.0
**Status:** Proven & Tested (3 edits completed: Example Edit A, Example Edit B, Example Edit C)
**Framework:** Remotion 4.0.446 (React-based video renderer)
**Style reference:** Derived from frame-by-frame analysis of a widely studied, high-energy motivational short-form Instagram Reel editing style. This document treats it as a reusable technique reference.

---

## Table of Contents

1. [Overview & Philosophy](#1-overview--philosophy)
2. [Full Pipeline (Step-by-Step)](#2-full-pipeline-step-by-step)
3. [File Structure Per Edit](#3-file-structure-per-edit)
4. [Layout — The Rounded Card](#4-layout--the-rounded-card)
5. [Audio Architecture](#5-audio-architecture)
6. [Caption System — 5 Text Treatments](#6-caption-system--5-text-treatments)
7. [Font System — 33 Google Fonts](#7-font-system--33-google-fonts)
8. [B-Roll System](#8-b-roll-system)
9. [Color Grading](#9-color-grading)
10. [Ending Sequence](#10-ending-sequence)
11. [Render Configuration](#11-render-configuration)
12. [Composition Registration](#12-composition-registration)
13. [Component Reference](#13-component-reference)
14. [Caption Data Format](#14-caption-data-format)
15. [B-Roll Schedule Format](#15-b-roll-schedule-format)
16. [Composition Architecture (Full Code Pattern)](#16-composition-architecture-full-code-pattern)
17. [Creative Decision Framework](#17-creative-decision-framework)
18. [Hard Rules — What to NEVER Do](#18-hard-rules--what-to-never-do)
19. [Proven Edit Examples](#19-proven-edit-examples)
20. [Dependencies](#20-dependencies)

---

## 1. Overview & Philosophy

This is a short-form Instagram Reel editing style derived from frame-by-frame analysis of a widely-studied high-energy motivational Reel style. It produces high-energy motivational reels with:

- A floating rounded card layout on a black background
- 5 distinct caption treatments that switch rapidly (every 0.25-0.5s)
- Contextual b-roll covering 70-80% of the video
- Completely separated voice audio (never interrupted by transitions)
- A signature ending sequence (speaker darkens, red power word fades last)

**Key principle:** The STRUCTURE stays constant across all videos. The CREATIVE CHOICES (which fonts, which b-roll, which words get emphasis) adapt per video based on the speech content's emotional arc.

---

## 2. Full Pipeline (Step-by-Step)

### Step 1: Prepare Video Files

Take the raw talking-head video and split it into separate audio and video tracks.

```bash
FFMPEG=$(node -e "console.log(require('ffmpeg-static'))")

# Extract voice as standalone MP3
"$FFMPEG" -i "<source-video>" -vn -acodec libmp3lame -q:a 2 "public/<name>-voice.mp3" -y

# Create audio-stripped video (video only, no audio track)
"$FFMPEG" -i "<source-video>" -an -c:v copy "public/<name>-noaudio.mp4" -y
```

**Why this matters:** The voice plays as a separate `<Audio>` element in Remotion. This means b-roll transitions NEVER interrupt the speaker's voice. The main video and ALL b-roll clips must have zero audio tracks.

### Step 2: Get Transcription (Word-Level Timestamps)

```bash
# Index the video in TwelveLabs
npx tsx src/tools/index-video.ts <video-file> <index-name>

# Extract word-level analysis
npx tsx src/tools/extract-analysis.ts <indexId> <videoId> <name>
```

**Output:** `src/data/<name>-analysis.json` containing:
- Full transcript text
- Word-level timestamps (start/end for every single word)
- Total video duration in seconds

This JSON is the timing backbone — every caption frame and b-roll cut references these exact timestamps.

### Step 3: Craft Caption Frames (Creative Step)

This is the most important creative step. Read the full transcription, understand the message and emotional arc, then create caption frames that match the energy of each moment.

**Process:**
1. Read the full transcript — understand the overall message and tone
2. Identify KEY words — which words carry the most emotional/conceptual weight?
3. Identify the STRUCTURE — where are the build-ups, climaxes, pauses, pivots?
4. Assign treatments based on MEANING:
   - Aspiration/dreams/goals words → gold italic script (Treatment B)
   - Power/determination/action words → uppercase display (Treatment C)
   - The recurring THEME word of the video → red impact (Treatment D)
   - Emotional/feeling words → cursive/handwritten fonts
   - Contrast/negative words → different treatment for visual distinction
5. Pick a DIFFERENT font for each emphasis word — never same font twice consecutively
6. Position captions based on content flow, not a rotation pattern
7. Use exact timestamps from the analysis JSON for frame-perfect sync

**Output:** `src/data/<name>-captions.ts` (see Section 14 for exact format)

### Step 4: Source B-Roll (Creative Step)

Search for b-roll clips that match the VIBE and FEELING of the speech — never search literally for the exact word spoken.

**Process:**
1. Break the speech into emotional segments (build-up, climax, reflection, call-to-action)
2. For each segment, ask: "What VISUAL would a viewer associate with this feeling?"
3. Search Pexels with cinematic/moody terms that capture that feeling
4. Use 3 ranked queries per segment (specific → medium → broad fallback)
5. Download in portrait orientation (9:16)
6. Strip audio from every clip:
   ```bash
   "$FFMPEG" -i broll.mp4 -an -c:v copy public/broll-clean/slot##-<description>.mp4 -y
   ```

**Search strategy examples:**
| Speech Content | Query 1 (Specific) | Query 2 (Medium) | Query 3 (Broad) |
|---|---|---|---|
| "stop making excuses" | "person covering ears ignoring alarm frustrated dark" | "man lying couch phone scrolling lazy night" | "person procrastinating distracted" |
| "obtain freedom" | "silhouette cliff overlooking vast landscape cinematic" | "person standing mountain summit sunrise" | "freedom open landscape" |
| "everybody's crazy until they're a genius" | "lightbulb dark room single light creative" | "inventor workshop building cinematic" | "genius moment creative" |

**Rules:**
- NEVER search for the literal word. "Freedom" → "person standing cliff vast landscape", NOT "freedom"
- Add cinematic modifiers: "silhouette", "slow motion", "dark", "cinematic", "sunset", "dramatic"
- Every clip must be unique — ZERO reuse within a single video
- For 3-minute videos, budget 35-40 unique clips
- Run a duplicate check after building any b-roll schedule — non-negotiable
- Never reuse b-roll from a previous video edit
- Save to `public/broll-clean/slot##-<description>.mp4`

### Step 5: Build Composition

Create `src/edits/<Name>Edit.tsx` using the core components:
- `RoundedCard` — black border with rounded corners
- `MultiTreatmentCaptions` — multi-font caption renderer
- `BRollClip` (inline component) — hard-cut b-roll renderer
- Separate `<Audio>` elements for voice and music

See Section 16 for the full code architecture pattern.

### Step 6: Register in Root.tsx

```tsx
import { <Name>Edit, get<Name>EditDuration } from "./edits/<Name>Edit";

<Composition
  id="<Name>Edit"
  component={<Name>Edit}
  durationInFrames={get<Name>EditDuration()}
  fps={30}
  width={1080}
  height={1920}
/>
```

### Step 7: Preview in Remotion Studio

```bash
npm start  # Opens Remotion Studio at localhost:3000
```

Review the composition in studio. Adjust caption timing, b-roll matching, and transitions. **Never render until the preview is approved.**

### Step 8: Render

```bash
npx remotion render <Name>Edit out/<name>-final.mp4 --codec h264 --crf 18
```

Output lands in `out/` folder, ready for Instagram upload.

**Instagram optimization:** Music is NOT baked into the render. Add music via Instagram Edits app post-upload — this gives better algorithm signal because Instagram can identify the track.

---

## 3. File Structure Per Edit

```
src/data/<name>-analysis.json       # TwelveLabs transcription (words + timestamps)
src/data/<name>-captions.ts         # Hand-crafted caption frames (TypeScript)
src/edits/<Name>Edit.tsx            # Remotion composition (React component)
public/<name>-voice.mp3             # Extracted voice audio
public/<name>-noaudio.mp4           # Audio-stripped speaker video
public/broll-clean/slot##-*.mp4     # B-roll clips (audio-stripped, portrait)
```

---

## 4. Layout — The Rounded Card

The defining visual element is an inset rounded card — the video does NOT fill edge-to-edge.

| Property | Value |
|---|---|
| Background | `#000000` (pure black fills entire 9:16 frame) |
| Card border-radius | 22px |
| Card padding top | 100px |
| Card padding sides | 30px each side |
| Card height | 68% of frame (1310px at 1920px height) |
| Card border/stroke | None — just rounded corners clipping content |
| Resolution | 1080 x 1920 (9:16 portrait) |

This creates a "floating card" look with black bars around the video content. The ending sequence breaks this format — text can extend below the card into the black area.

**Component:** `src/components/RoundedCard.tsx`

```tsx
<RoundedCard paddingTop={100} paddingSide={30} cardHeight="1310px" borderRadius={22}>
  {/* Speaker video + B-roll rendered inside here */}
</RoundedCard>
```

---

## 5. Audio Architecture

This is the most critical technical architecture decision in the entire system.

### The Problem
If speaker footage and b-roll both carry their own audio, every visual transition (b-roll cut) interrupts the voice. The viewer hears audio pops, cuts, and silence between clips.

### The Solution — Complete Audio Separation

```
Layer 1: <Audio src="<name>-voice.mp3" volume={1} />           → Always playing, never interrupted
Layer 2: <OffthreadVideo src="<name>-noaudio.mp4" />           → Speaker video, MUTED (no audio track)
Layer 3: <OffthreadVideo src="broll-clean/slot##.mp4" />       → B-roll clips, MUTED (no audio track)
Layer 4: <Audio src="music.mp3" volume={0.06} />               → Subtle background music
```

### Audio Processing Specs

| Property | Value |
|---|---|
| Voice extraction | `ffmpeg -vn -acodec libmp3lame -q:a 2` |
| Voice volume | 1.0 (full) |
| B-roll audio | Completely stripped (`ffmpeg -an -c:v copy`) |
| Background music volume | 0.06 (barely audible) |
| Music fade in | 0 → 0.06 over first 25 frames |
| Music fade out | 0.06 → 0 over last 60 frames |
| EQ (optional) | 80Hz high-pass, +3dB at 3kHz (presence), +2dB at 8kHz (air) |

### Music Strategy
Music is NOT baked into the final render. The 0.06 volume layer is for preview/studio purposes only. For Instagram upload, add music via the Instagram Edits app — this gives better algorithm signal because Instagram can identify and index the track.

---

## 6. Caption System — 5 Text Treatments

The caption system is the most distinctive element of this style. There are FIVE text treatments that switch rapidly within the same video, sometimes within a single frame.

### Treatment A: "Normal" (~60% of words)

| Property | Value |
|---|---|
| Font | Inter Bold (or Poppins, Raleway, Lexend, Quicksand) |
| Case | **lowercase** — "have you ever", "to know", "the money" |
| Size | 50px (at 1080p) |
| Color | White `#FFFFFF` |
| Weight | 800 |
| Position | Centered, lower 35% of card |
| Shadow | `0 2px 12px rgba(0,0,0,0.95), 0 0 40px rgba(0,0,0,0.7)` |

### Treatment B: "Italic Script" (aspiration/emotion words)

| Property | Value |
|---|---|
| Font | Varies per word — Dancing Script, Great Vibes, Sacramento, Satisfy, Pacifico, Caveat, Lobster, Playfair Display, Cormorant, Kalam |
| Case | lowercase italic |
| Size | 57.5px (50 * 1.15 multiplier) |
| Color | Gold `#FFD700` for aspiration words, White for neutral |
| Style | italic |
| Letter spacing | 1px |
| Pattern | Usually BELOW a normal word, creating stacked two-line look |

**Stacking pattern example:**
- Line 1: "gonna" (normal, white, small)
- Line 2: "succeed" (italic script, gold, large) ← visual focus

### Treatment C: "UPPERCASE Impact" (power moments)

| Property | Value |
|---|---|
| Font | Varies — Bebas Neue, Oswald, Bangers, Russo One, Titan One, Alfa Slab One, Archivo Black |
| Case | ALL CAPS — "SELF", "PEACE", "HUMANITY" |
| Size | 60px (50 * 1.2 multiplier for "normal" size, scales up with size param) |
| Color | White `#FFFFFF` |
| Weight | 400 (display fonts have built-in weight) |
| Letter spacing | 4px |
| Usage | Single concept words needing maximum visual weight |

### Treatment D: "Red Impact" (climax/final words)

| Property | Value |
|---|---|
| Font | Montserrat Bold, Permanent Marker, or Unbounded |
| Case | lowercase or UPPERCASE depending on context |
| Size | 96-126px (huge to massive) |
| Color | RED `#FF0000` |
| Weight | 900 |
| Usage | Final power word, key emotion words, recurring theme word |
| Special | Can extend BELOW the rounded card border into black area |

### Treatment E: "Ghost/Secondary" (context words)

| Property | Value |
|---|---|
| Font | Inter |
| Case | lowercase |
| Size | 42.5px (50 * 0.85 multiplier) |
| Color | `rgba(255,255,255,0.85)` |
| Weight | 700 |
| Usage | Setup words displayed above a bigger emphasis word |
| Example | "you'll be" (ghost, small) + "inevitable" (red-impact, massive) |

### Text Behavior Patterns

**Rapid Word Cycling:**
- Words change every 0.25-0.5 seconds (every 8-15 frames at 30fps)
- Single words get their own frame
- 2-3 word phrases share a frame
- Text appears INSTANTLY — no fade-in on normal words

**Pop Animation:**
- Scale 0.88 → 1.0 over 2 frames (instant pop)
- Opacity 0 → 1 over 1 frame

**Stacked Multi-Font Frames (SIGNATURE element):**
- Line 1 (top): Normal/ghost text (Treatment A or E)
- Line 2 (bottom): Emphasis text (Treatment B, C, or D) — LARGER
- The emphasis line is the visual focus; the normal line provides context
- Almost every emphasis word gets this stacked treatment

**Dramatic Beats:**
- Some frames have NO text at all — just intense b-roll
- Used for dramatic pauses between phrases
- Lasts 0.25-0.5 seconds

**Position Variation:**
- `center` (default, ~80%): lower-center of card
- `left`: left-aligned, for stacked emphasis moments (40px inner padding)
- `mid-center`: slightly higher, for big impact words
- `right`: right-aligned, sparingly for contrast
- Position is CONTENT-DRIVEN, not randomly rotated
- 60px safe-zone padding on all sides

### Position Coordinates (at 1080x1920)

| Position | Top Offset | Alignment |
|---|---|---|
| top-center | 680px | center |
| top-left | 680px | flex-start + 40px padding |
| top-right | 680px | flex-end + 40px padding |
| mid-center | 750px | center |
| mid-left | 750px | flex-start + 40px padding |
| mid-right | 750px | flex-end + 40px padding |
| center (default) | 850px | center |
| left | 850px | flex-start + 40px padding |
| right | 850px | flex-end + 40px padding |
| bottom-left | 950px | flex-start + 40px padding |
| bottom-right | 950px | flex-end + 40px padding |

---

## 7. Font System — 33 Google Fonts

All fonts are loaded via `@remotion/google-fonts` for guaranteed availability during render. File: `src/fonts.ts`.

### Sans-Serif (Normal captions)
| Export Key | Font Family | Usage |
|---|---|---|
| `FONT.sans` | Inter | Default normal text |
| `FONT.bold` | Montserrat | Red impact treatment default |
| `FONT.poppins` | Poppins | Normal text variation |
| `FONT.raleway` | Raleway | Normal text variation |
| `FONT.lexend` | Lexend | Normal text variation |

### Display / Impact (Uppercase moments)
| Export Key | Font Family | Usage |
|---|---|---|
| `FONT.anton` | Anton | Impact emphasis |
| `FONT.display` | Bebas Neue | Default uppercase treatment |
| `FONT.oswald` | Oswald | Impact variation |
| `FONT.bangers` | Bangers | Playful impact |
| `FONT.russo` | Russo One | Tech/power impact |
| `FONT.titan` | Titan One | Heavy impact |
| `FONT.alfaSlab` | Alfa Slab One | Bold slab impact |
| `FONT.orbitron` | Orbitron | Futuristic impact |
| `FONT.archivoBlack` | Archivo Black | Dense impact |

### Serif / Elegant (Italic emphasis)
| Export Key | Font Family | Usage |
|---|---|---|
| `FONT.serif` | Playfair Display | Default italic script treatment |
| `FONT.cinzel` | Cinzel | Formal/classic emphasis |
| `FONT.cormorant` | Cormorant Garamond | Elegant emphasis |
| `FONT.yeseva` | Yeseva One | Decorative serif |

### Script / Cursive (Flowing emotion words)
| Export Key | Font Family | Usage |
|---|---|---|
| `FONT.cursive` | Dancing Script | Default cursive |
| `FONT.greatVibes` | Great Vibes | Elegant cursive |
| `FONT.sacramento` | Sacramento | Light cursive |
| `FONT.satisfy` | Satisfy | Bold cursive |
| `FONT.pacifico` | Pacifico | Casual cursive |
| `FONT.caveat` | Caveat | Handwritten cursive |

### Handwritten / Unique
| Export Key | Font Family | Usage |
|---|---|---|
| `FONT.marker` | Permanent Marker | Raw/rough emphasis |
| `FONT.kalam` | Kalam | Natural handwriting |
| `FONT.indie` | Indie Flower | Casual handwriting |
| `FONT.comfortaa` | Comfortaa | Rounded modern |
| `FONT.righteous` | Righteous | Bold display |
| `FONT.quicksand` | Quicksand | Soft sans |
| `FONT.unbounded` | Unbounded | Geometric display |
| `FONT.syne` | Syne | Modern variable |
| `FONT.fredoka` | Fredoka | Playful rounded |
| `FONT.lobster` | Lobster | Bold script |

**Design Rule:** Use a DIFFERENT font for each emphasis word. Never repeat the same font consecutively.

---

## 8. B-Roll System

### Specifications

| Property | Value |
|---|---|
| Coverage | 70-80% of total video duration |
| Clip duration | 1.0-2.0 seconds each |
| Overlap between clips | 0.15 seconds (prevents flash of speaker between cuts) |
| Playback rate | 0.85 (slightly slowed for cinematic pacing) |
| Ken Burns zoom | 1.0 → 1.06 scale over each clip duration |
| Audio | Completely stripped (zero audio track) |
| Transition style | HARD CUTS ONLY — no fades, no dissolves |
| Unique clips per video | 25-40 depending on video length (ZERO reuse) |

### Speaker Visibility Rules

| Moment | Speaker Visible? |
|---|---|
| Opening hook (first 1-2s) | Yes |
| During b-roll segments | No (opacity = 0) |
| Strategic emotional returns (2-3x per video) | Yes |
| Closing sequence (last 3-5s) | Yes (then darkens) |

### Contextual Matching Philosophy

Every b-roll clip is matched to the MEANING of the words being spoken, not literal content:

| Speech Content | Visual Match | Why |
|---|---|---|
| "succeed" | Character achieving victory | Aspiration visualization |
| "excuses/complaints" | Frustrated person, phone scrolling | Negative state visualization |
| "freedom" | Cliff overlooking landscape, bird flying | Liberation visualization |
| "ego" | Villain/antagonist stance | Power/conflict visualization |
| "peace" | Calm water, meditating figure | Serenity visualization |
| "building/action" | Keyboard, working late | Effort visualization |
| "breakthrough" | Glass shattering, light through tunnel | Breakthrough visualization |

### B-Roll File Organization

**Location:** `public/broll-clean/`
**Naming:** `slot##-<descriptive-name>.mp4`
**Examples:** `slot01-pressure.mp4`, `slot02-break.mp4`, `slot03-reach.mp4`

### Technical Implementation

Speaker footage is hidden during b-roll using opacity, not by removing the element:

```tsx
const isInBroll = brollSchedule.some(
  (clip) => currentTime >= clip.startTime && currentTime < clip.endTime
);

// Speaker: opacity 0 during b-roll (prevents any flash)
<AbsoluteFill style={{ opacity: isInBroll ? 0 : endDarken }}>
  <OffthreadVideo src={staticFile("<name>-noaudio.mp4")} />
</AbsoluteFill>

// B-roll: hard cut via Sequence, NO opacity interpolation
{brollSchedule.map((clip, i) => (
  <Sequence key={i} from={startFrame} durationInFrames={durationFrames}>
    <BRollClip src={clip.src} durationFrames={durationFrames} />
  </Sequence>
))}
```

---

## 9. Color Grading

### Available Presets (ColorGrade.tsx)

| Preset | Contrast | Saturation | Brightness | Use Case |
|---|---|---|---|---|
| `warm-cinematic` | 1.15 | 0.82 | 1.03 | Orange-teal film look |
| `clean-bright` | 1.08 | 1.2 | 1.1 | Modern YouTube |
| `moody-dark` | 1.3 | 0.65 | 0.82 | Editorial/dramatic |
| `commercial-premium` | 1.1 | 0.95 | 1.02 | Brand ad look |
| `high-energy` | 1.2 | 1.35 | 1.08 | Bold vibrant |
| `none` | — | — | — | No grading |

### Style Usage

- **Speaker footage:** NO filters applied. Clean, natural, slightly enhanced. Professional look without processing artifacts.
- **B-roll:** NO color grade forced on top. Each clip retains its native palette.
- **Visual variety** comes from the diverse source material (different movie color palettes, different shooting conditions), not from post-processing.

---

## 10. Ending Sequence

The ending is consistent across all edits built with this style and follows this exact pattern:

### Timeline (Last 3 Seconds)

```
Frame [totalFrames - 90] → [totalFrames - 15]:
  Speaker footage opacity: 1.0 → 0.12 (progressive darkening)

Frame [totalFrames - 40] → [totalFrames]:
  Caption text opacity: 1.0 → 0.0 (fades AFTER footage darkens)
```

### Sequence

1. Speaker returns on camera for final statement
2. Final phrase displays with stacked treatment:
   - Ghost text: "you'll be" (small, dimmer)
   - Red Impact text: "inevitable" or theme word (MASSIVE, RED `#FF0000`)
3. Red text extends BELOW the rounded card border into the black area
4. Speaker footage progressively darkens over ~3 seconds
5. Text persists and slowly fades — text fades AFTER footage darkens
6. Final frame is near-black with last traces of the red power word

### Code Pattern

```tsx
const endDarken = interpolate(frame, [totalFrames - 90, totalFrames - 15], [1, 0.12],
  { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

const endTextFade = interpolate(frame, [totalFrames - 40, totalFrames], [1, 0],
  { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
```

---

## 11. Render Configuration

File: `remotion.config.ts`

| Setting | Value | Why |
|---|---|---|
| Image format | JPEG | Fast frame capture during preview |
| Overwrite output | true | No confirmation prompts |
| Codec | H.264 | Instagram's preferred codec, universal playback |
| Audio bitrate | 320k | Max AAC quality (default 128k crushes audio) |
| CRF | 18 | Visually lossless (lower = bigger file, 0 = actual lossless) |
| Pixel format | yuv420p | Required for Instagram/social media compatibility |
| FPS | 30 | Standard for short-form |
| Resolution | 1080 x 1920 | Instagram Reels standard |

### Render Command

```bash
npx remotion render <CompositionId> out/<name>-final.mp4 --codec h264 --crf 18
```

---

## 12. Composition Registration

File: `src/Root.tsx`

Every edit must be registered as a `<Composition>` with standardized specs:

```tsx
import { <Name>Edit, get<Name>EditDuration } from "./edits/<Name>Edit";

<Composition
  id="<Name>Edit"
  component={<Name>Edit}
  durationInFrames={get<Name>EditDuration() || 1500}
  fps={30}
  width={1080}
  height={1920}
/>
```

The duration function reads from the analysis JSON to get the exact video length:

```tsx
export function get<Name>EditDuration(): number {
  return Math.round(TOTAL_DURATION * OUTPUT_FPS);
}
```

---

## 13. Component Reference

### Core Components

| Component | File | Lines | Purpose |
|---|---|---|---|
| `RoundedCard` | `src/components/RoundedCard.tsx` | 43 | Black background + rounded rectangle clip |
| `MultiTreatmentCaptions` | `src/components/MultiTreatmentCaptions.tsx` | 242 | Multi-treatment caption renderer |
| `BRollLayer` | `src/components/BRollLayer.tsx` | 225 | Auto-generated b-roll from word triggers |
| `ColorGrade` | `src/components/ColorGrade.tsx` | 128 | CSS-based color grading presets |

### Per-Edit Components

Each edit file (`src/edits/<Name>Edit.tsx`) contains an inline `BRollClip` component:

```tsx
const BRollClip: React.FC<{ src: string; durationFrames: number }> = ({ src, durationFrames }) => {
  const frame = useCurrentFrame();
  const zoom = interpolate(frame, [0, durationFrames], [1.0, 1.06], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        <OffthreadVideo
          src={staticFile(`broll-clean/${src}`)}
          playbackRate={0.85}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
```

Note: The inline `BRollClip` in the edit files uses NO opacity interpolation (hard cut). The `BRollLayer.tsx` component has a slight fade and is used for the older/auto-generated approach. For new edits, use the inline pattern.

---

## 14. Caption Data Format

File: `src/data/<name>-captions.ts`

```typescript
import { FONT } from "../fonts";
import { CaptionFrame } from "../components/MultiTreatmentCaptions";

export const <name>Captions: CaptionFrame[] = [
  // Normal word
  {
    startTime: 0.00,    // Exact timestamp from analysis JSON
    endTime: 0.92,
    lines: [
      { text: "the moment", treatment: "normal", size: "normal" }
    ],
    position: "center"
  },

  // Stacked emphasis (ghost + italic-script)
  {
    startTime: 1.44,
    endTime: 2.04,
    lines: [
      { text: "stop", treatment: "ghost", size: "normal" },
      { text: "caring", treatment: "italic-script", size: "huge", color: "#FFD700", font: FONT.cursive }
    ],
    position: "left"
  },

  // Uppercase impact
  {
    startTime: 5.20,
    endTime: 5.80,
    lines: [
      { text: "FREEDOM", treatment: "uppercase-impact", size: "huge", font: FONT.oswald }
    ],
    position: "mid-center"
  },

  // Red impact (final word)
  {
    startTime: 48.50,
    endTime: 50.20,
    lines: [
      { text: "you'll be", treatment: "ghost", size: "normal" },
      { text: "inevitable", treatment: "red-impact", size: "massive" }
    ],
    position: "center"
  },

  // Dramatic beat (no text)
  {
    startTime: 12.00,
    endTime: 12.40,
    lines: [],
    noText: true
  }
];
```

### TypeScript Interface

```typescript
interface CaptionFrame {
  startTime: number;          // Seconds (from transcription)
  endTime: number;            // Seconds (from transcription)
  lines: {
    text: string;
    treatment: "normal" | "italic-script" | "uppercase-impact" | "red-impact" | "ghost";
    color?: string;           // Override default color
    size?: "small" | "normal" | "large" | "huge" | "massive";
    align?: "left" | "center" | "right";
    font?: string;            // Override font family (use FONT.xxx constants)
  }[];
  position?: "center" | "left" | "right" | "bottom-left" | "bottom-right" |
    "top-center" | "top-left" | "top-right" | "mid-center" | "mid-left" | "mid-right";
  noText?: boolean;           // Dramatic beat with no text
  yOffset?: number;           // Manual Y offset in pixels
}
```

### Size Map (pixels at 1080p)

| Size Key | Pixels | Usage |
|---|---|---|
| `small` | 34px | Secondary/supporting text |
| `normal` | 50px | Default for all treatments |
| `large` | 66px | Slightly emphasized |
| `huge` | 96px | Power words, impact moments |
| `massive` | 126px | Final power word, climax |

---

## 15. B-Roll Schedule Format

Defined at the top of each edit composition file:

```typescript
interface BRollSegment {
  startTime: number;  // In seconds
  endTime: number;    // In seconds
  src: string;        // Filename in public/broll-clean/
}

const brollSchedule: BRollSegment[] = [
  // Comment: what speech content this covers
  { startTime: 1.9, endTime: 3.15, src: "slot01-pressure.mp4" },
  { startTime: 3.0, endTime: 4.15, src: "slot02-break.mp4" },      // 0.15s overlap
  { startTime: 4.0, endTime: 5.35, src: "slot03-reach.mp4" },      // 0.15s overlap
  { startTime: 5.2, endTime: 7.15, src: "slot04-vast.mp4" },       // 0.15s overlap
  // ... continuous back-to-back segments with 0.15s overlap
];
```

### Overlap Pattern

Consecutive b-roll clips overlap by 0.15 seconds. This is critical — without overlap, there's a brief flash of the speaker footage between clips (because the speaker opacity is 0 only when `isInBroll` is true, and there's a gap between clips).

```
Clip 1: |=====startTime=1.9===endTime=3.15=====|
Clip 2:                         |=====startTime=3.0===endTime=4.15=====|
                          0.15s overlap ↑
```

---

## 16. Composition Architecture (Full Code Pattern)

This is the complete architecture for every edit built with this style. Copy this pattern for new edits:

```tsx
import React from "react";
import {
  AbsoluteFill, Audio, OffthreadVideo, staticFile,
  useCurrentFrame, useVideoConfig, interpolate, Sequence,
} from "remotion";
import { RoundedCard } from "../components/RoundedCard";
import { MultiTreatmentCaptions } from "../components/MultiTreatmentCaptions";
import { <name>Captions } from "../data/<name>-captions";
import analysisData from "../data/<name>-analysis.json";

const TOTAL_DURATION = analysisData.duration;
const OUTPUT_FPS = 30;
const CARD_TOP = 100;
const CARD_HEIGHT = 1310;
const CARD_SIDE = 30;

// B-roll schedule
interface BRollSegment { startTime: number; endTime: number; src: string; }
const brollSchedule: BRollSegment[] = [
  // ... clips with 0.15s overlap
];

export const <Name>Edit: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const totalFrames = Math.round(TOTAL_DURATION * fps);

  // Ending: darken speaker in last 3 seconds
  const endDarken = interpolate(frame, [totalFrames - 90, totalFrames - 15], [1, 0.12],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Ending: text fades last
  const endTextFade = interpolate(frame, [totalFrames - 40, totalFrames], [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // Subtle slow zoom
  const subtleZoom = interpolate(frame, [0, totalFrames], [1.0, 1.04],
    { extrapolateRight: "clamp" });

  // Is speaker currently hidden behind b-roll?
  const currentTime = frame / fps;
  const isInBroll = brollSchedule.some(
    (clip) => currentTime >= clip.startTime && currentTime < clip.endTime
  );

  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {/* Voice — separate file, never interrupted */}
      <Audio src={staticFile("<name>-voice.mp3")} volume={1} />

      {/* Rounded Card */}
      <RoundedCard paddingTop={CARD_TOP} paddingSide={CARD_SIDE}
        cardHeight={`${CARD_HEIGHT}px`} borderRadius={22}>

        {/* Speaker — hidden (opacity 0) during b-roll */}
        <AbsoluteFill style={{ opacity: isInBroll ? 0 : endDarken }}>
          <AbsoluteFill style={{ transform: `scale(${subtleZoom})` }}>
            <OffthreadVideo src={staticFile("<name>-noaudio.mp4")}
              style={{ width: "100%", height: "100%", objectFit: "cover" }} />
          </AbsoluteFill>
        </AbsoluteFill>

        {/* B-roll — hard cuts, no fade */}
        {brollSchedule.map((clip, i) => {
          const startFrame = Math.round(clip.startTime * fps);
          const durationFrames = Math.round((clip.endTime - clip.startTime) * fps);
          return (
            <Sequence key={i} from={startFrame} durationInFrames={durationFrames}>
              <BRollClip src={clip.src} durationFrames={durationFrames} />
            </Sequence>
          );
        })}
      </RoundedCard>

      {/* Captions — full screen positioning */}
      <AbsoluteFill style={{ opacity: endTextFade, pointerEvents: "none" }}>
        <MultiTreatmentCaptions frames={<name>Captions} />
      </AbsoluteFill>

      {/* Background Music */}
      <Audio src={staticFile("music.mp3")} endAt={totalFrames}
        volume={(f) => interpolate(f, [0, 25, totalFrames - 60, totalFrames],
          [0, 0.06, 0.06, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })} />
    </AbsoluteFill>
  );
};

// Inline BRollClip — hard cut, Ken Burns zoom, NO opacity fade
const BRollClip: React.FC<{ src: string; durationFrames: number }> = ({ src, durationFrames }) => {
  const frame = useCurrentFrame();
  const zoom = interpolate(frame, [0, durationFrames], [1.0, 1.06],
    { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${zoom})` }}>
        <OffthreadVideo src={staticFile(`broll-clean/${src}`)} playbackRate={0.85}
          style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export function get<Name>EditDuration(): number {
  return Math.round(TOTAL_DURATION * OUTPUT_FPS);
}
```

---

## 17. Creative Decision Framework

This style is a FRAMEWORK, not a rigid template. Here's how to make creative decisions for each new video:

### Step 1: Find the Theme Word
Every video has ONE recurring theme word that carries the most weight. This word gets Treatment D (red-impact) at the climax and ending.

| Video | Theme Word | Treatment |
|---|---|---|
| Example Edit A | "corny" | Red impact at ending |
| Example Edit B | "inevitable" | Red impact at ending |
| Example Edit C | "aligned" | Red impact at ending |

### Step 2: Map the Emotional Arc
Break the speech into emotional segments:
1. **Hook** (0-3s) — grab attention, speaker on camera
2. **Build-up** — escalating energy, b-roll heavy
3. **Climax** — peak emotional moment, biggest text, most impactful b-roll
4. **Resolution/pivot** — speaker returns briefly for personal statement
5. **Call-to-action** — final push, speaker on camera
6. **Ending** — theme word in red, darkening

### Step 3: Assign Fonts to Match Energy
- Calm/reflective words → flowing script fonts (Sacramento, Great Vibes)
- Aggressive/powerful words → heavy display fonts (Bangers, Titan One)
- Technical/modern words → geometric fonts (Orbitron, Unbounded)
- Personal/emotional words → handwritten fonts (Caveat, Kalam)
- Aspirational words → elegant fonts (Cinzel, Playfair Display)

### Step 4: Source B-Roll for Emotional Match
Match the FEELING, not the literal word. Budget unique clips based on video length:
- 30s video: 15-20 unique clips
- 60s video: 25-30 unique clips
- 120s video: 35-40 unique clips
- 180s video: 38-45 unique clips

---

## 18. Hard Rules — What to NEVER Do

1. Never use uppercase for normal/filler words (lowercase is the default)
2. Never put a background pill/box behind captions
3. Never use the same text size for all words — size hierarchy is critical
4. Never keep the same b-roll for more than ~2 seconds
5. Never use edge-to-edge video — always the rounded card with black border
6. Never keep text in the same position for every word — vary it
7. Never use only one font — mix bold sans-serif with italic script
8. Never cut the speaker's voice during b-roll transitions
9. Never use stock footage for b-roll when animated movie scenes are available
10. Never ignore the stacked multi-font pattern — it's the signature of this style
11. Never replicate a studied reference video's own username watermark (an Instagram download artifact)
12. Never use fade/dissolve transitions between b-roll — always hard cuts
13. Never apply CSS filters or overlays to speaker footage — clean video only
14. Never let a caption sit longer than 1.5 seconds
15. Never reuse b-roll clips within a single video — every clip must be unique
16. Never reuse b-roll clips from a previous video edit

---

## 19. Proven Edit Examples

### Example Edit A (First Approved)
- **Duration:** 50.2 seconds
- **B-roll clips:** 26 unique
- **Theme:** Being yourself, not caring about judgment
- **Theme word:** "corny"
- **File:** `src/edits/ExampleEditA.tsx`

### Example Edit B (Longest)
- **Duration:** 179 seconds (3 minutes)
- **B-roll clips:** 38 unique
- **Caption frames:** 160+
- **Words covered:** 603
- **Theme:** Money mindset, elite thinking
- **Theme word:** "inevitable"
- **File:** `src/edits/ExampleEditB.tsx`

### Example Edit C
- **Duration:** 116.6 seconds
- **B-roll clips:** 30 unique
- **Theme:** Brain alignment, professional development
- **EQ applied:** 80Hz high-pass, +3dB at 3kHz, +2dB at 8kHz
- **File:** `src/edits/ExampleEditC.tsx`

---

## 20. Dependencies

### Core (package.json)

```json
{
  "remotion": "^4.0.446",
  "@remotion/cli": "^4.0.446",
  "@remotion/google-fonts": "^4.0.446",
  "@remotion/bundler": "^4.0.446",
  "@remotion/renderer": "^4.0.446",
  "@remotion/media-utils": "^4.0.446",
  "@remotion/animation-utils": "^4.0.446",
  "@remotion/lottie": "^4.0.446",
  "react": "^19.2.4",
  "react-dom": "^19.2.4",
  "ffmpeg-static": "^5.3.0",
  "pexels": "^1.4.0",
  "twelvelabs-js": "^1.2.2",
  "dotenv": "^17.4.1",
  "typescript": "^6.0.2"
}
```

### External Services
- **TwelveLabs API** — Video indexing and word-level transcription
- **Pexels API** — B-roll sourcing (portrait video clips)
- **ffmpeg** — Audio extraction and stripping (via ffmpeg-static npm package)

### Environment Variables (.env)
```
TWELVE_LABS_API_KEY=<key>
PEXELS_API_KEY=<key>
```

---

## Quick Reference Card

```
Resolution:     1080 x 1920 (9:16)
FPS:            30
Codec:          H.264
CRF:            18
Audio:          320k AAC
Card radius:    22px
Card padding:   100px top, 30px sides
Card height:    68% (1310px)
Caption shadow: 0 2px 12px rgba(0,0,0,0.95), 0 0 40px rgba(0,0,0,0.7)
B-roll overlap: 0.15s
B-roll rate:    0.85x
B-roll zoom:    1.0 → 1.06
Speaker zoom:   1.0 → 1.04
Music volume:   0.06
End darken:     90 frames before end → 15 frames before end (1.0 → 0.12)
End text fade:  40 frames before end → 0 frames (1.0 → 0.0)
```
