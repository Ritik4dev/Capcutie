# Effect 24 — Glassy Card with Moving Sheen (masked stroke, not a filter)

**Source:** `4Cg0UMIC-HY` · **7:19–12:29**

## Result
A translucent glass panel with a bright edge and a light streak that sweeps across it as it slides
in — no blur plugin needed; the "glass" is two shape layers and two film-strip masks.

## Where
`Stickers → Shapes` (rounded, gradient) · **Fill off / Stroke on** on the duplicate ·
`Mask → **Film strip**` + **Feather** + **Invert** · keyframed mask **rotation** · text with
**Blur fade in**.

## Build
1. Background: shape → **Colour → Gradients** → point 1 **black**, point 2 a colour (author used
   **21BF82**, darkened twice) → **Rotation** to taste.
2. Card shape: new rectangle → **corner radius** → **Fill opacity ≈ 20–30** (this is the glass
   body).
3. **Alt+duplicate** the card → on the copy **Fill OFF**, **Stroke ON**, **weight 1** (this is the
   lit edge) → **compound clip**.
4. On the stroke compound: `Mask → **Film strip**` → size to the card edge → **Feather ↑**.
5. Duplicate the stroke layer → make it **white**, **Opacity ↑**, **compound clip** → same film
   strip mask → **Invert** it → `Basic → Opacity ↓` → this is the sheen.
6. Tone the first edge darker and lower its opacity until it reads as glass, not plastic.
7. **Animate the sheen:** keyframe **mask rotation** slightly so the streak moves across the card.
8. Text on the card → good font → **Line spacing ↓** → transform keyframe in →
   **Cubic Out** → `Animations → **Blur fade in**`.
9. **Compound** text → `Mask` → feather → place on the card.
10. Select all layers **except the background** → **compound clip** → transform keyframe → slide in
    → `Animations → **Fade in**` → **Cubic Out**; tune keyframe distance for smoothness.
11. Final glow: **duplicate** the whole compound → `Effects → **Blur**` on the copy → **Opacity ↓**
    → underneath.

## Traps
- Inverted film-strip mask is the sheen; without the invert it just doubles the edge.
- Keep the background outside every compound or the glass loses its backdrop.
