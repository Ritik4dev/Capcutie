# Cinematic Rotating Effect (smooth 3D photo rotation)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/_5EHaIcjcBE · **1:32** |
| **Files** | `_raw/_5EHaIcjcBE.*` · `_frames/_5EHaIcjcBE/sheet_1.jpg` · `_meta/ocr/_5EHaIcjcBE.txt` |

## What it does
A photo turns on a soft angle (14°) and drifts while the frame holds — a fake 3D "rotating
photo" that looks like a slow camera orbit.

## Flow from the recording
1. Clip/photo on the timeline (strip: **Split · Animations · AI image · Delete · AI video**).
2. **Cover** used on the photo so it fills 9:16 without bars.
3. **Rotate** panel opened — the readout shows **14°**.
4. Clip menu: **Crop · Duplicate · Replace · Adjust · Filters**; AI row **Eye contact ·
   Relight · Opacity · Edit on Hypic · Lip sync · Mimic motion**.
5. Timeline ends with `10f / 15f` micro-clips and repeated **Duplicate / Replace** — the effect
   is repeated with different photos.

## Steps
1. Photo → **Cover** → 9:16.
2. **Rotate** to ~14° (beyond ~20° the corners show).
3. Keyframe **Scale 1.05 → 1.15** and **Position** a few pixels so it drifts.
4. **Graphs → Ease Out** on the keyframes.
5. Slight **Adjust**: contrast +8, saturation +5 to keep it cinematic.
6. **Duplicate → Replace** with the next photo to reuse the whole animation instantly.

## Traps
- Rotation without the scale-up reveals empty corners.
- Keyframing rotation alone looks like a tilt, not an orbit — add position drift.
