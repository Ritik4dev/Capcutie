# Caption Preset — Documentary Highlight Captions

**Source:** `H6nWHe0D36I` · **3:13–5:24**

## Look
Screenshot/article footage with one word boxed in a coloured bar, cut every 5 frames, a sweep
revealing the highlight, and a tick on every cut. Reads as "evidence", not decoration.

## Style spec
| Property | Value |
|---|---|
| Text | blank rectangle (`Space` typed) with **Background ON, second style** |
| Highlight colour | yellow (or brand colour), **Blend → Multiply** |
| Bar opacity | 100 after alignment (20–30 while positioning) |
| Cut rhythm | every **5 frames** |
| Reveal | `Mask → **Split**`, rotated 90°, L→R, 0.4 s |
| Grade | Vignette + Hazy (BG blur) + Chromatic quirk + Wide angle |
| Finish | **compound clip + Motion blur ≈ 50** |

## Build
1. Import 3–5 screenshots where the keyword appears in different type.
2. Scale each so the keyword sits centre-frame.
3. Add blank text → Background ON → second style → colour → **opacity down** to align over the
   word → **opacity 100 → Blend Multiply**.
4. Move 5 frames → cut → next screenshot → repeat.
5. Keyframe the split mask L→R for the reveal.
6. `Sound effects → "tick"` on **every cut**.
7. Effects stack, then compound + motion blur.

## Sound design
- **Tick** per cut (dry, 100 % level).
- One low **thump** when the highlight lands.
- Music ducked 3 dB under the ticks so they cut through.

## Traps
- Multiply blend on a dark screenshot disappears — lighten the screenshot first.
- Ticks on every frame = noise; only on cuts.
