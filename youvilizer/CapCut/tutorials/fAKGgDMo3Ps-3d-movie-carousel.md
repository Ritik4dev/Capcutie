# 3D Movie Carousel (keyframes & layers)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/fAKGgDMo3Ps · **1:27** |
| **Files** | `_raw/fAKGgDMo3Ps.*` · sheet `_frames/fAKGgDMo3Ps/sheet_1.jpg` · OCR `_meta/ocr/fAKGgDMo3Ps.txt` |

## What it does
The 3D variant of the carousel: photos stacked in depth with **Layers** and **Mask**, rotating as
a group so it reads as a 3D ring.

## Flow from the recording
1. Photos added from **Trending · Christmas&NewYear · Green Screen** library or your own.
2. **Add overlay · Split · Splice · Animations** for each photo.
3. Clip menu: **Opacity · Edit on Hypic · Transform · Layers · Mask**.
4. **Mask** → **Horizontal · Mirror · Circle · Rectangle · Heart** + **Invert**.
5. `15f` clips between the poses; **Crop · Duplicate · Replace · Main track · Adjust · Filters**.

## Steps
1. Put 4–6 photos as **overlays**, each scaled smaller to fake depth.
2. **Layers** to order them back-to-front.
3. Mask each with **Circle** (feather 10) so the ring looks consistent.
4. Keyframe **Position** and **Scale** so the group rotates around the centre.
5. `15f` cuts between angle changes give the 3D step-motion feel.

## Traps
- Same scale on every card flattens the 3D illusion; step the scale down 10 % per layer.
- Mask without feather shows hard circles.
