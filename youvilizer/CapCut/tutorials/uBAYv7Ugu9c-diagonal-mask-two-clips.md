# Master CapCut Like a Pro — duplicate + 50° mask on two flat clips

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/uBAYv7Ugu9c · **1:33** |
| **Files** | `_raw/uBAYv7Ugu9c.*` · `_frames/uBAYv7Ugu9c/sheet_1.jpg` · `_meta/ocr/uBAYv7Ugu9c.txt` |

## What it does
Fixes the "two clips look flat" problem: duplicate the first clip by one frame, rotate a mask
to 50°, and use **HSL** adjustment so the two halves share a grade — the diagonal split look.

## Burned-in captions from the recording
> WHILE DOING · NOTICED THAT IF · CLIPS TOGETHER · THEY · LOOK VERY FLAT · ANY IMPACT SO ·
> DUPLICATE THE FIRST · ONE FRAME AT · THE BEGINNING OF · NOW SELECT MY · MASK AND ADJUST ·
> FIFTY TO FIFTY · TOP LEFT CORNER · TO THE END · AND BOTTOM THE · RIGHT CORNER · FIT YOURSELF
> NOW · SELECT ADJUST IN · HSL · APPLY TO ALL

## Steps
1. Two clips back to back on the main track.
2. **Duplicate the first** clip → **Add overlay**: it becomes a one-frame-long overlay at the
   beginning (*"one frame at the beginning of"*).
3. Extend the overlay so it covers the whole edit.
4. **Mask → Horizontal** → **Rotate to 50°** (*"fifty to fifty"*) → drag the seam from the
   **top-left corner to the bottom-right corner**.
5. **Adjust → Filters / Adjust / Video quality** tabs → **Smart / Customize / HSL**:
   **Contrast, Saturation**, and per-colour HSL channels; **Apply to all** unifies the grade.
6. **Graphs** on any keyframes so mask movement eases.

## Numbers
| Setting | Value |
|---|---|
| Mask | Horizontal, 50° |
| Seam | top-left → bottom-right |
| Adjust | HSL + Contrast/Saturation, Apply to all |

## Traps
- Forgetting **Apply to all** leaves two different colour temperatures — the seam becomes
  visible.
- The duplicate must be on an **overlay**, not the main track, or it replaces the base clip.
