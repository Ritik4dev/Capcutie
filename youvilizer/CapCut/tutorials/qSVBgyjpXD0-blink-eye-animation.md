# Blink Eye Animation (mask keyframes)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/qSVBgyjpXD0 · **1:46** |
| **Files** | `_raw/qSVBgyjpXD0.*` · `_frames/qSVBgyjpXD0/sheet_1.jpg` · `_meta/ocr/qSVBgyjpXD0.txt` |

## What it does
A photo of a person "blinks": a **Circle mask** sits on the eye, and an inverted mask/keyframe
makes the eyelid close and open. Cheap, and it reads as real motion for one second.

## Flow from the recording
1. Photo on the timeline; header shows **480P** preset + **Export**.
2. **Mask** → shapes **None · Horizontal · Mirror · Circle · Rectangle · Heart** (plus
   **Stars**), with **Invert**.
3. Mask controls: **Position · Rotate · Size · Feather** (and **Reset**).
4. **Invert** toggled to hide everything except the masked area.
5. Clip strip: **Crop · Duplicate · Replace · Overlay**; then **Freeze · Reverse · Mask ·
   Link · voice translator**.
6. Text/stickers added (**+ Add text**, **Stickers · Aspect ratio · Background**) for the
   flicker accents.

## Steps
1. Duplicate the photo → overlay. On the overlay, **Mask → Circle**, size it to the eye,
   feather ~5–10.
2. **Invert** so only the eye region is visible from the overlay (the "open eye" layer).
3. Keyframe **Size** (or the mask **Position**): at 0 s full open, at 0.2 s squeezed to a thin
   line, at 0.4 s open again → that is one blink.
4. Duplicate the blink keyframes for a second blink 1–2 s later.
5. Optional: **Stickers → stars/sparkle** and a short **Effects** glint on the eye.

## Traps
- The eye must be **still** in the source photo; a tilted face needs the mask rotated.
- Feather too high makes the eye a blob; keep it under 15.
- Blink every frame = a twitch. One blink per 2 seconds reads natural.
