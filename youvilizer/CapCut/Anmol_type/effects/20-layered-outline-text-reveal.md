# Effect 20 — Layered Outline Text with Film-Strip Reveal ("Devon Jado" style)

**Source:** `4-JVYjTx5Bk` · **10:44–15:33**

## Result
Two copies of the same word — one blue, one white — offset slightly, glowing, revealed through a
tilted film-strip slot that travels across frame. A question mark punctuates it.

## Where
Two text layers (same words) · **Glow** (colour-matched) · **Shadow** (distance + blur) ·
**Compound clip** + `Mask → **Film strip**` · keyframes + **Cubic ease / Ease**.

## Build
1. `Text` → type the phrase → **uppercase** → font (author uses *Tactic Sense*) → big.
2. Duplicate (Alt+drag) → second copy different words → **uppercase** → colour **blue**.
3. Duplicate the blue layer → this third copy becomes **white** → offset its position a few px.
4. On the white copy: **Glow → blue**, and **Shadow** → adjust **Distance** then **Blur** (this is
   what gives the thick coloured rim).
5. Duplicate the white copy again → keep it white → **right-click → Create compound clip**.
6. `Video → Mask → **Film strip**` → rotate/size so the slot is the width of the text.
7. Keyframe the mask at the start; move it across → **right-click keyframe → Show all presets →
   Cubic ease** (or Ease) → slide it onto the beat.
8. Tune the offset copy's colour (lighter blue if it reads too dark).
9. `Shadow` on the main text → **angle to the left** so light reads from one side.
10. **Question mark:** separate text, same font, coloured → duplicate → **compound clip** → colour
    the inner copy white → **mask** it → add **Shadow**.
11. Select all text → **compound clip** → animate the whole block with **transform + keyframes**;
    animate just the "?" with **Flicker**.
12. Optional: double-click into the compound and add **Glow** to individual words.

## Traps
- Offset copy too far = blurred duplicate; 3–6 px is enough.
- Film-strip mask on a *text* clip needs the compound first.
