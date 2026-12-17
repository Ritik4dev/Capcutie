# Text "Like" Animation on video (lyric-style pop-in)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/qulflNtdIyI |
| **Video ID** | `qulflNtdIyI` · **Length** 0:54 |
| **Difficulty** | Easy |
| **File** | `CapCut/_raw/qulflNtdIyI.*` · **Sheet** `CapCut/_frames/qulflNtdIyI/sheet_1.jpg` |

## What it makes
A word ("LIKE") that behaves like a lyric animation: it appears with a preset entrance,
stays for a beat, then a **Splice** transition glides to the next shot while the text
disappears. Classic "Instagram lyric edit" look inside a 9:16 canvas with letterboxed
16:9 footage.

## Step-by-step

1. **Canvas** — **New project** → import the clip → **Aspect ratio → 9:16**. The 16:9
   footage sits in the middle with black above/below (that is intentional; it gives room
   for text).
2. **Text** — bottom toolbar **Text → Add text**, type the word in caps, pick a bold
   condensed font.
3. **Size / colour** — **Style** tab: drag **Size** until the word nearly touches both
   sides; set the colour with the swatch row; keep **Opacity** at 100 %.
4. **Entrance animation** — **Animations → In**:
   - **Elemental** (used first),
   - then **Unfurl In**,
   - then **Moonlit Magic** for the later words.
   Drag the duration slider to ≈ 0.6 s so the motion is readable.
5. **Timing** — drag the text clip so it starts exactly on the beat, and trim it so it
   ends 2–3 frames before the cut. Text that overlaps a cut looks like a mistake.
6. **The splice (the "slide to next clip")** — with the text clip selected, open
   **Splice** in the clip menu. Options seen: **Normal, Filter, Darken, Overlay, Slide,
   Light**. Use **Slide** and drag the splice handle so the next clip pushes in from the
   left while the text slides out.
7. **Repeat** — copy the text clip (**Duplicate**), change the word, keep the same
   animation so the rhythm stays consistent.

## Settings seen on screen
| Panel | Control | Value |
|---|---|---|
| Canvas | Aspect ratio | 9:16 (16:9 footage letterboxed) |
| Text → Style | Size | ~90 % of frame width |
| Text → Animations → In | Preset | Elemental / Unfurl In / Moonlit Magic |
| Text → Animations | Duration slider | ~0.6 s |
| Clip → Splice | Mode | Slide |
| Text → Style | Opacity | 100 % |

## Why it works
- One word per clip = one animation per beat. Never animate a paragraph.
- The **Splice** carries the eye across the cut, so the edit does not feel like a series
  of stills.
- Letterboxing the 16:9 source inside 9:16 keeps the whole frame visible — no zoom-crop.

## Common mistakes
- Animating the whole sentence as one text clip → the presets restart on every word.
- Entrance animation longer than the text's screen time → the word never resolves.
- Forgetting the **Out** side: without it the text vanishes hard instead of sliding away.
