# Cinematic Rotating Photo Transition (keyframes + mask)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/32jaC1kG9Fk |
| **ID** `32jaC1kG9Fk` · **1:18** · difficulty: medium |
| **Files** `CapCut/_raw/32jaC1kG9Fk.*` · `CapCut/_frames/32jaC1kG9Fk/sheet_1.jpg` |

## Effect
An anime-style portrait spins in from a tilted angle, straightens, and hands off to the
next photo through a **mirror mask** wipe — a very "premium intro" look made only from
keyframes.

## Steps
1. **Photo 1** on main track (3.5 s in the short). Keep the original colours.
2. **Keyframe the rotation** — at 0 s: **Rotate −12°**, **Scale 0.8**; at 1.5 s:
   **Rotate 0°**, **Scale 1.0**. Add a third keyframe at the end that scales to 1.15 so the
   frame keeps breathing.
3. **Easing** — open **Graphs** → **Ease Out** on the first keyframe, **Cubic In** on the
   last. Never leave both on Linear; that is the difference between "cheap" and "cinematic".
4. **Second photo** — **Add overlay** (or place on main after the first) and give it the
   mirrored keyframes: **Rotate +12° → 0°**.
5. **Mask wipe** — select the outgoing clip → **Mask → Mirror** (the row is **None ·
   Horizontal · Mirror · Circle · Rectangle · Heart**). Feather ~20. Keyframe the mask
   **Position/Rotate** so the seam sweeps across.
6. **Splice** — clip menu **Splice** for a soft blend at the join (0.3–0.5 s).
7. **Clone/Duplicate** — the clip menu has **Duplicate / Replace / Main track / Adjust /
   Filters / Retouch**; *Replace* is the fastest way to reuse the animation with a new
   photo (keeps all keyframes).
8. **Colour** — subtle **Filters → Adjust**: brightness +5, contrast +8, saturation +5.
9. **Sound** — a riser into the transition, then the drop.

## Numbers
| Setting | Value |
|---|---|
| Rotation | −12° → 0° (prev +12° → 0°) |
| Scale | 0.8 → 1.0 → 1.15 |
| Easing | Ease Out / Cubic In |
| Mask feather | ~20 |
| Splice | 0.3–0.5 s |

## Traps
- Rotating a photo past ±15° on 9:16 shows empty corners.
- **Replace** after keyframing is fine; **Replace** before keyframing loses nothing but saves
  time — the short uses it for photo 2.
- Mask without feather reads as a hard tear.
