# Effect 16 — Fake Drop Shadow for a PNG / Logo

**Source:** `fYaZjvynq6k` · **7:05–9:52**

## Result
A cut-out object (money stack, product) casts a soft, dark, blurred shadow onto the background —
something CapCut's text shadow cannot do for images.

## Where
Duplicate the PNG layer · `Adjust → **Curves**` (drag down) · **Opacity** · `Effects → **Blur**`
(intensity 80).

## Build
1. Background: `Stickers → Shapes` → rectangle → **white** → full frame.
2. Import the PNG → `Cutout → **Auto removal**`.
3. **Add text** on top, sized to the object, colour picked from the object (harmonises it).
4. Keyframe the text: start off-frame → land on the object; `Animations → In → **Fade / Blur fade
   in**`; **right-click the keyframe → Cubic Out**; widen the keyframe gap for a slower arrival.
5. Keyframe the PNG the same way (arrive + fade in + Cubic Out).
6. Shadow: **Alt+drag** the PNG to duplicate → **right-click the first copy → Create compound clip**
   → `Adjust → **Curves**` → drag the curve **down** (blackens it) → **Opacity ↓** →
   `Effects → **Blur**` → **intensity ≈ 80**.
7. Offset the shadow a few pixels down-right and tune its opacity until it reads as light, not a
   sticker.

## Traps
- Curves alone leaves a hard black copy — the **Blur** layer is what makes it a shadow.
- Shadow offset must match the light direction of the background plate.
