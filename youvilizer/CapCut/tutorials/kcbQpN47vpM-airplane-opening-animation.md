# Smooth Airplane Opening Animation

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/kcbQpN47vpM · **1:59** |
| **Files** | `_raw/kcbQpN47vpM.*` · sheet `_frames/kcbQpN47vpM/sheet_1.jpg` · OCR `_meta/ocr/kcbQpN47vpM.txt` |

## What it does
A travel intro where an airplane GIPHY sticker flies across the frame and "opens" the next shot.
Made from library stickers, not graphics work.

## Flow from the recording
1. Clip on the main track; **Audio → Extract · Sounds · Sound FX · Record · Text to audio**
   (airplane whoosh).
2. Clip strip: **Split · Animations · Effects · Crop · Delete**.
3. **Stickers → GIPHY** search: *Countdown 10 second, Easy, Overlay, follow, loading, arrow,
   happy birthday, Airpl…, Airplanes*.
4. The airplane sticker is placed on an overlay and animated across the frame; the next clip
   starts where it exits.
5. **Captions · Filters · Adjust · Stickers · Aspect ratio · Background** for finishing.

## Steps
1. Black/blue background clip, 1 s.
2. **Stickers → GIPHY → "Airplane"** → add the plane, keyframe it from left to right.
3. Add the travel clip so it starts exactly when the plane leaves frame.
4. **Sound FX** whoosh synced to the plane's pass.
5. **Animations → In** on the travel clip (0.3 s) to soften the reveal.

## Traps
- GIPHY stickers are low-res; keep them under ~40 % of frame width.
- Sticker timing off by 2 frames ruins the "opening" illusion.
