# Player Effect Photo Edit (smooth photo transition)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/I8MK8yOChFk · **1:44** |
| **Files** | `_raw/I8MK8yOChFk.*` · sheet `_frames/I8MK8yOChFk/sheet_1.jpg` · OCR `_meta/ocr/I8MK8yOChFk.txt` |

## What it does
Photos of a player slide through the frame with **Graphs**-eased keyframes, layered as overlays
and joined with **Splice** — a photo montage that moves like video.

## Flow from the recording
1. Photos on the timeline; **Split · Animations · AI image · Delete · AI video** in the strip.
2. **Add overlay** for the next photo, then **Splice** on the join.
3. **Graphs** panel opened on the keyframed photo (the recording returns to it repeatedly).
4. **Adjust / Stickers / AI avatar / AI media / Aspect ratio / Background** in the bottom bar.
5. **Crop · Duplicate · Replace** for recycling the same motion on new photos.

## Steps
1. Photo 1 on the main track (~1 s).
2. Photo 2 as **Add overlay**, offset so it overlaps the tail of photo 1.
3. Keyframe **Position** (slide across) + **Scale** (1.0 → 1.05) on each photo.
4. **Graphs → Ease Out** on all keyframes.
5. **Splice → Slide** at the joins (0.3 s) so the photos push each other.
6. **Duplicate → Replace** to apply the same animation to every new photo.

## Traps
- Linear easing makes photo montages feel like a slideshow.
- Photos of different sizes need **Cover** before keyframing or the slide shows bars.
