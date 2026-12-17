# Creative Mask Tool — diagonal split + keyframed reveal

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/R5QpmWk5c3U |
| **ID** `R5QpmWk5c3U` · **1:22** · difficulty: medium |
| **Files** `CapCut/_raw/R5QpmWk5c3U.*` · `CapCut/_frames/R5QpmWk5c3U/sheet_1.jpg` |

## Effect
Two versions of the same dancer (BW background + colour) are split by a **rotated linear
mask** at −24° / −73°, and the split line animates across the frame — a clean "two worlds"
reveal. Uses the mask panel's Position / Rotate / Feather plus keyframes.

## Steps
1. **Two clips** of the same shot: one as main, one as **overlay** (both same length).
2. Optionally make the back layer BW: **Filters → Adjust → Saturation = 0** on the main clip.
3. **Mask on the overlay** — select overlay → **Mask → Linear** → the panel shows
   **Position · Rotate · Feather** with a degree readout.
4. **Rotate** to **−24°** (first shot) / **−73°** (second shot) — the short changes the angle
   between shots for variety.
5. **Feather ≈ 11** so the split line is a soft gradient, not a razor edge (0 = hard line,
   100 = fully dissolved).
6. **Position** — drag the mask line (the yellow line with the dot) to the left/right half.
7. **Keyframe** — ◆ at 0 s with the line at one edge; ◆ at the end with the line at the
   other edge → the overlay sweeps across.
8. **Invert** bottom-left if the wrong half is showing.
9. **Layer stack** — the short ends with three overlays stacked (**Overlays → Arrange layers
   → Front / Back**), each with a different mask angle, so the frame has 3 diagonal bands.
10. **Clip menu shortcuts** — *Crop · Duplicate · Replace · Main track · Adjust · Filters ·
    Ratio · Background*.

## Numbers
| Setting | Value |
|---|---|
| Mask angle | −24°, −73° |
| Feather | 11 |
| Keyframes | 2 per overlay (start/end position) |
| Layers | 2–3 overlays |

## Traps
- Feather above ~40 makes the two clips look like a dissolve and the "split" is lost.
- Masked overlay shorter than the main clip → the effect ends early; match lengths.
- Rotation near ±90° collapses the mask to a horizontal line.
