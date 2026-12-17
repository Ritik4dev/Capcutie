# Effect 22 — PNG Match Cut (object morphs into the next object)

**Source:** `4Cg0UMIC-HY` "3 Crazy Animation" · **0:55–3:24**

## Result
A coffee cup PNG becomes a Starbucks cup PNG at the exact frame the two are in identical position
— a product "match cut" that feels like a morph.

## Where
Two PNGs · transform keyframes on both · **keyframe easing: Ease / Quad Ease / Cubic Ease /
Circular Ease** · **compound clip** each PNG · **Delete left / Delete right** at the speed-up frame.

## Build
1. Drop PNG 1 → `Cutout → **Auto removal**` → resize; drop PNG 2 → resize to the **same box**.
2. Place both in the same position → keyframe **transform on both** at the start.
3. Move both together to the end position, then **right-click → Full reset** if the motion looks
   off.
4. Set easing on both to the **same** preset — for a match cut use **Ease, Quad Ease, Cubic Ease or
   Circular Ease** only. Cubic Ease = slow start, fast end.
5. **Right-click each PNG → Create compound clip** (no visual change yet).
6. Find the frame where the movement is **fastest** → cut there.
7. On PNG 1: **Delete right**; on PNG 2: **Delete left** → the second object inherits the first's
   momentum, so it reads as one object changing.
8. Place them back-to-back on the timeline at the cut.
9. Add a **sticker background** so both objects sit in the same world.

## Sound
A short *whoosh* on the cut frame; nothing else.

## Traps
- Different easing on the two halves = visible jump.
- Cut must be at peak speed, not at rest.
