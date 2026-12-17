# Effect 09 — Light Sweep (curves + mirror mask)

**Source:** `H6nWHe0D36I` · **1:04–2:14**

## Result
A bright band of light travels across an object (product, logo, phone), making it look photographed
in a studio. Works on boring objects — that is the point.

## Where
`Adjust → Curves` · `Video → Mask → Mirror` · mask keyframes + keyframe graph · `Compound clip` +
**Glow**.

## Build
1. Clip on the timeline → **Ctrl+C / Ctrl+V** to duplicate it.
2. On the duplicate: `Adjust → Curves` → drag the white/upper curve **up hard** so the object goes
   near-white. This is the "light".
3. `Video → Mask → **Mirror**` → **Rotate ≈ −45°** (the video says "-455°", i.e. spin it so the
   band is diagonal) → **Size ≈ 60** → **Feather ≈ 15**.
4. Keyframe the **mask position**: at clip start put the mirror band top-left; ~1 s later move it
   to the bottom-right.
5. **Right-click the keyframe → keyframe graph → Cubic Out / Ease Out** so the sweep decelerates.
6. Select both clips → **Create compound clip** → add **Glow** to the compound.
7. Optional: background overlays for extra depth.

## Sound
A soft *shimmer/rise* under the sweep; nothing percussive.

## Traps
- Mirror mask must be wider than the object (Size 60+) or you see band edges.
- Feather below ~10 looks like a hard diagonal cut.
