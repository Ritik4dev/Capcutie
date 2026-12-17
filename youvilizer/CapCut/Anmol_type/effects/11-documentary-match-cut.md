# Effect 11 — Documentary Text Match Cut (highlight sweep over screenshots)

**Source:** `H6nWHe0D36I` · **3:13–5:24**

## Result
Screenshots (Wikipedia, articles) where one word is highlighted by a coloured bar, cut every 5
frames, with a split-mask reveal sweeping across the highlight. Documentary/explainer style.

## Where
`Text → Basic → Background` (second style) + **Blend mode → Multiply** · `Video → Mask → Split` ·
`Audio → Sound effects → "tick"` · `Effects → Vignette / Hazy / Chromatic quirk / Wide angle` ·
**Motion blur**.

## Build
1. Grab 3–5 screenshots of your topic (Wikipedia) where the keyword appears in *different* styles.
2. Import, scale up, centre the highlighted word in frame.
3. **Add text** → press **Space** a few times to make a blank rectangle.
4. `Basic → Background ON` → **second style** → pick a highlight colour (yellow) → **Opacity down**
   so you can line it up over the word → centre it.
5. Fit each screenshot so its word sits exactly behind the rectangle.
6. **→ 5 frames**, cut (**C**); import the next image; repeat for every image.
7. Set rectangle **Opacity back to 100** → **Blend mode → Multiply**.
8. `Mask → **Split**` on the text layer → **Rotate 90°** → place at the **left** of the text →
   keyframe → at clip end move it to the **right** (sweep reveal).
9. `Audio → Sound effects → search "tick"` → place a tick on **every cut**.
10. Effects: **Vignette**, **Hazy** (blurs the BG slightly), **Chromatic quirk**, **Wide angle**.
11. Select all → **compound clip** → **Motion blur ≈ 50**.

## Traps
- Multiply blend is what makes the highlight look printed, not pasted.
- Ticks on the cut frames only; every frame = machine-gun noise.
