# Smooth Transition Tutorial — 2.0x + rotating mask

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/ZXCbnrQUO68 · **0:4x** |
| **Files** | `_raw/ZXCbnrQUO68.*` · sheet `_frames/ZXCbnrQUO68/sheet_1.jpg` · OCR `_meta/ocr/ZXCbnrQUO68.txt` |

## What it does
Two clips at **2.0x**, joined by a masked overlay whose seam is rotated ~10° — a fast, modern
transition for music edits.

## Flow from the recording
1. Clips already at **2.0x** speed (`6s 2.0x` badge on the clip).
2. Clip strip: **Split · Volume · Animations · Delete · Speed · Beats · Crop · Duplicate ·
   Replace**.
3. **Add overlay** → **Split · Volume · Splice · Animations**.
4. **Mask** → **None · Horizontal · Mirror · Circle · Rectangle · Heart · Stars** + **Invert**;
   controls **Position · Rotate · Feather · Reset**, with the readout at **10°**.
5. Audio: **Enhance · Freeze · Reverse · Mask**.

## Steps
1. Speed both clips to 2.0x so the cut lands on a fast beat.
2. Duplicate the incoming clip → **Add overlay**, aligned.
3. **Mask → Horizontal**, **Rotate 10°**, **Feather ~10**.
4. Keyframe the mask **Position** across the frame during the cut.
5. Add **Beats** markers first — at 2.0x everything must land precisely.

## Traps
- At 2.0x a 1-frame error is visible; zoom the timeline to trim.
- Feather 0 at high speed flickers; keep 5–15.
