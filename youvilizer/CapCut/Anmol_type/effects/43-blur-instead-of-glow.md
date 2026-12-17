# Effect 43 — Blur Copy Instead of Glow (when Glow will not load)

**Source:** `Y5Zp6ag-Ogw` · **20:29–20:47**

## Result
The same soft coloured halo that `Text → Glow` gives, built from a blurred duplicate. Use it when the
Glow panel stays blank or the effect refuses to render.

## Where
`Text → Glow` (the broken one) → duplicate layer → `Effects → **Blur**` → `Basic → Opacity`.

## Build
1. Duplicate the text layer (`Alt`+drag) and keep the duplicate **under** the original.
2. Duplicate again for a wider spread if the halo is too thin.
3. Put `Effects → **Blur**` on the lower copies.
4. Raise the blur until the colour spreads out around the sharp word — the blur spreads the warm
   colour outward and reads as glow.
5. Lower `Basic → **Opacity**` on the blurred copies (≈ 40 %) so it stays a halo, not a smear.
6. Optional: `Adjust → **Temp**` up a little on the blurred copies to push the tint.

## Sound
None — this is a look, not an event.

## Traps
- The author hits this bug mid-edit ("sometimes CapCut shows glitch"); if the Glow panel is empty,
  do not keep clicking it, switch to this method.
- Blur over the sharp copy hides the letter edges. Order matters: blurred copy below.
- Save the compound after it works; the glow bug can return on reload.
