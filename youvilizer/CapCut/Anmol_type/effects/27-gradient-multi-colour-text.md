# Effect 27 — Multi-Colour Text (2 and 3 colour split masks)

**Source:** `P3JOrFOSPS0` · **3:58–5:16**

## Result
One word carries two or three colours divided by soft diagonal seams — the ad-copy gradient look.

## Where
Two duplicated text layers · **Animation → Slide Up** · **Compound clip** · `Mask → **Split**`
+ **Feather** · **Invert** mask for the third colour.

## Build
1. `Text` → type the word → choose font → `Animations → **Slide Up**` → **increase duration**.
2. **Alt+drag** to duplicate the text → **change its colour**.
3. **Right-click → Create compound clip** on the duplicate → `Video → Mask → **Split**` →
   **Feather ↑** → position the seam diagonally.
4. Two colours done; for three: **Alt+duplicate** the compound → double-click into it → change the
   text colour again.
5. On the new compound: `Mask` → **Invert / Reverse mask** → adjust so the third colour occupies the
   opposite side of the seam.
6. Nudge feather on each layer so the seams don't double-line.

## Traps
- Mask must be applied **after** compounding; on raw text it fights the transform.
- Three colours need three different seam angles, or the middle band looks like a stripe.
