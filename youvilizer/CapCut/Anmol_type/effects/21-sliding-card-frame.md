# Effect 21 — Sliding Card Frame (whole layout slides in as one object)

**Source:** `4-JVYjTx5Bk` · **15:43–23:50**

## Result
An entire designed frame — background type, PNG product, labels — enters as **one tilted card**,
settles, and the labels finish animating. Chaining several makes a "space slide-up" sequence.

## Where
Text as background plate · `Cutout → **Chroma key**` · **Compound clip** (the card) ·
transform keyframes + **Cubic Out / Ease** · `Adjust → Curves` + `Effects → **Motion blur**` for
the shadow.

## Build
1. `Text` → type a large word → colour it → scale to fill as the **background plate** → **compound
   clip**.
2. Import the product **PNG** → `Cutout → **Chroma key**` → colour-pick the flat background.
3. Add labels: text colour sampled from the PNG (theme match) → font (author uses *Paper's New*) →
   **Character spacing ↓** → **Opacity ↓** for secondary labels.
4. Balance the layout: duplicate labels left/right so the frame is symmetric; add a **/** divider
   line, enlarged.
5. **Animate the card:** select *all* content layers → transform keyframe at the end position →
   go back → **rotate ~4–6°** and move off-frame → **right-click → Cubic Out**. Adjust the
   keyframe distance until it settles on the beat.
6. **Shadow of the product:** Alt+duplicate the PNG → **compound clip** the first copy → `Curves`
   drag down → `Effects → **Motion blur**` (horizontal ≈ 44) + `Blur` → **Opacity ↓** → offset.
7. **Frame labels:** add the caption text + a key icon; keyframe their positions to arrive *after*
   the card lands (add the end keyframe where the card stops).
8. Animate text with `Animations → **Type 1**` (or similar) — one preset per label, never mixed.
9. Key icon: `Cutout → Chroma key` on the **white** background → `Adjust → **Saturation 0**` →
   contrast up.
10. Chain: duplicate the whole compound card and repeat with the next asset — the sequence is the
    effect.

## Traps
- Every element must be inside the compound or it slides separately and breaks the illusion.
- Ease mismatch between card and labels makes the layout look glued together late.
