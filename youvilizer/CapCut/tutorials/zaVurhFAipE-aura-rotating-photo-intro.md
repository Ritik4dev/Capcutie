# Cinematic Rotating Photo Intro ("AURA" diagonal split)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/zaVurhFAipE · **0:40** |
| **Files** | `_raw/zaVurhFAipE.*` · `_frames/zaVurhFAipE/sheet_1.jpg` · `_meta/ocr/zaVurhFAipE.txt` |

## What it does
Two versions of the same portrait are split by a **diagonal mask**, one layer rotating in, with
the word **AURA** stamped on top — a 40-second anime/WWE edit intro.

## What the frames show
- Diagonal split: a large portrait behind, a narrower second copy on top, edge at ~35–40°.
- Both layers are the same character, different crop/grade (one cooler, one red-lit).
- **AURA** text bottom-left, small, white, semi-transparent.
- The diagonal **rotates/scales** between cuts, so the seam travels; a third frame shows a
  full-bleed shot before returning to the split.

## Steps
1. Put portrait A on the **main track**, portrait B as an **overlay**.
2. On the overlay: **Mask → Linear**, **Rotate ≈ 35–40°**, **Feather 5–10**.
3. Keyframe the mask **Position** so the diagonal sweeps across the frame.
4. Add **AURA** text (small, bold, 60–70 % opacity) bottom-left.
5. **Filters → Adjust** the two layers differently (one warm, one cool) so the split reads.
6. Cut on the beat; a full-bleed shot every 3rd beat prevents fatigue.

## Numbers
| Setting | Value |
|---|---|
| Mask angle | 35–40° |
| Feather | 5–10 |
| Text opacity | 60–70 % |
| Cut interval | 1 beat |

## Traps
- Both layers colour-graded the same way makes the split invisible.
- Feather 0 turns the seam into a hard tear on faces.
