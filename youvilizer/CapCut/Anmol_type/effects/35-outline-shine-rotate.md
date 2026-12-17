# Effect 35 — Rotating Shine Around a PNG Outline

**Source:** `UTbaSiLS1nA` "Shine outline in capcut pc" · **0:00–0:45**

## Result
A bright arc runs **around the border** of a cut-out subject or logo, like a light ring rotating
behind it — the "premium outline shine" look.

## Where
PNG (background removed) ×2 · `Adjust → **Luma curve**` · `Video → Mask → **Film strip**` ·
mask **rotation** keyframes · preset **Linear** · **Feather** copy/paste between keyframes.

## Build
1. Import the PNG → **remove the background** (auto removal) so only the subject is left.
2. **Duplicate** the layer. Select the **first** layer (the one that will glow).
3. `Adjust → **Luma / Curves**` → drag the curve so this copy goes bright (it becomes the light
   source).
4. `Video → **Mask** → Add mask → **Film strip**` → resize the strip so its band is **as thick as
   the outline you want** → place it on the border.
5. Keyframe the mask **rotation** at the first frame.
6. Go **3–4 s** ahead → **rotate** the mask → the second keyframe is added automatically.
7. `Click the keyframe → **Show all presets** → **Linear**` → the arc now travels around the border
   at a constant speed.
8. To make it look like a real shine: select the first layer again → go to the **last** keyframe →
   raise **Feather** a little → **copy that value** → go back to the **first** keyframe → **paste**
   it there. Both ends now have the same softness, so the arc fades instead of popping.

## Sound
A soft metallic glint, or nothing at all. This effect is a polish pass, not a beat hit.

## Traps
- Keyframing rotation without the **Linear** preset makes the arc ease in and out — it reads as a
  wobble, not a lap.
- Setting Feather only on the end keyframe makes the arc snap in hard on frame one.
- Strip band wider than the outline bleeds the glow onto the subject.
