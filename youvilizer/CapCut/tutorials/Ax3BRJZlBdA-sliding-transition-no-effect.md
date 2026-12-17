# Smooth Sliding Transition — no pro effect needed

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/Ax3BRJZlBdA · **1:24** |
| **Files** | `_raw/Ax3BRJZlBdA.*` · sheet `_frames/Ax3BRJZlBdA/sheet_1.jpg` · OCR `_meta/ocr/Ax3BRJZlBdA.txt` |

## What it does
A slide between shots made with a **mask + keyframed position**, so it works on any footage
without a transition pack.

## Flow from the recording
1. Two clips on the timeline (`Split · Animations · Crop · Delete · Duplicate`).
2. Select a clip → **Relight · Opacity · Transform · Mask** in the clip menu.
3. **Mask** shapes: **None · Horizontal · Mirror · Circle · Rectangle · Heart · Stars**, with
   **Invert**.
4. Controls: **Position · Rotate · Size · Feather · Round corners · length / width · Reset** —
   the short spends its time on **Round corners** and **Feather**.
5. **Animations** on top for the entry.

## Steps
1. Clip B on an **overlay** above clip A.
2. **Mask → Rectangle**, **Round corners** ~25, **Feather** ~10.
3. Keyframe **Position** from off-screen right to centre → the panel slides in.
4. On clip A keyframe **Position** in the opposite direction so the two move as one.
5. Add **Animations → In → Slide** (0.2 s) to hide the seam.

## Traps
- Round corners + feather are what sell it; a hard rectangle looks like a crop.
- Without overlapping keyframes a gap flashes between the clips.
