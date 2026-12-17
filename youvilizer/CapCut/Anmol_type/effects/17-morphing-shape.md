# Effect 17 — Morphing Shape (circle → rectangle → profile card)

**Source:** `fYaZjvynq6k` · **9:52–13:09**

## Result
A square morphs into a circle, stretches into a rounded rectangle and becomes a profile card —
smooth, bouncy, used as a client-friendly transition.

## Where
`Stickers → Shapes` (square, **corner radius** handles) · transform keyframes · **Rebound Out** /
**Rewind Out** presets · **non-uniform scale** toggle.

## Build
1. `Stickers → Shapes` → drop the square → **Shift** while scaling = proportional shrink.
2. **Corner-radius icon**: drag it inward → the square becomes a **circle**.
3. Keyframe the transform at the end position → go back → **Scale 1** → automatic keyframe.
4. **Right-click keyframe → Show all presets** → **Cubic Out** for smooth, or **Rebound Out** for a
   bounce.
5. **Turn off Uniform scale** → now you can animate **corner radius** independently: keyframe the
   radius, then **stretch** the circle horizontally and **reduce radius** → rectangle.
6. Last keyframe: **Rewind Out** so the rectangle settles with a snap.
7. Add the profile image → `Cutout → Auto removal` → place inside → keyframe **Scale 0 → 1** at the
   same moments as the shape.
8. Text: name + a second line; duplicate for the bio; align with **Paragraph** alignment and
   **Line spacing** reduced to kill gaps.
9. Animate all text with **Blur fade in** + **Cubic Out**, staggered.

## Sound
A single soft *pop* on each shape snap; nothing on the morph itself.

## Traps
- Corner radius only animates with uniform scale **off**.
- Text alignment must be paragraph-level or the stacked lines drift.
