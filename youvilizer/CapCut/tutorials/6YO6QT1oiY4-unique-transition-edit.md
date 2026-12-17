# Unique Transition — duplicate, rotate, fade (Adjustment track)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/6YO6QT1oiY4 |
| **ID** `6YO6QT1oiY4` · **1:08** · difficulty: medium |
| **Files** `CapCut/_raw/6YO6QT1oiY4.*` · `CapCut/_frames/6YO6QT1oiY4/sheet_1.jpg` |

## Effect
The shot "spins into" the next one: a duplicate of the clip is rotated off-axis and fades
out on top of the original while a colour adjustment pops. Built from stock CapCut tools —
no transition preset.

## Steps
1. **Clip** on the main track (~2 s per shot for a reel).
2. **Duplicate it** — clip menu → **Duplicate**. The copy sits right after the original.
3. **Hide the original for a moment** — put the duplicate on the **overlay** track
   (*Add overlay*) and align it with the original's start.
4. **Rotate** — select the overlay → **Rotate** panel → drag to ~ **−15°** (the panel shows
   the exact degree). Off-axis rotation is what makes the slide feel "3D".
5. **Opacity** — style panel → **Opacity** slider, set ≈ **32–50** (the number appears in
   the middle of the slider). Now the overlay is a translucent tilted copy.
6. **Keyframe it** — keyframe **Rotate** and **Opacity** at 0 s (32 opacity, −15°) and at
   the end (100 opacity, 0°) so the tilted copy swings into place and becomes the real
   image.
7. **Colour pop** — bottom toolbar **Adjust** (an *Adjust* track is added, purple clip):
   **Filters → Adjust → Smart → Customize**: *Color match, Color correction, Brightness,
   Contrast, Saturation, Brilliance, Sharpen, Clarity*. The short sets **Brightness ≈ 32**
   and **Contrast ≈ 36** (out of 100), slight saturation up, then **Sharpen/Clarity** for
   the crisp look.
8. **Apply to the rest** — **Duplicate** the Adjust clip along the timeline (that is why
   the purple track repeats in the short).
9. **Trim** the duplicate at the 1 s mark so the spin lasts one beat only.

## Numbers
| Setting | Value |
|---|---|
| Rotation | −15° → 0° |
| Opacity | 32 → 100 |
| Brightness / Contrast | 32 / 36 (of 100) |
| Duration of the spin | ~1 s |

## Traps
- Keyframing opacity without rotation looks like a plain dissolve.
- An **Adjust** track affects every clip underneath it — that is a feature here, a bug if
  you only wanted one clip changed.
- Rotating past ±20° shows black corners on 9:16.
