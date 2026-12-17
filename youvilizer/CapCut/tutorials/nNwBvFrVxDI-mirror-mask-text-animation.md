# Mirror Mask Text Animation ("YOUR NAME" slit reveal)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/nNwBvFrVxDI |
| **ID** `nNwBvFrVxDI` · **1:42** · difficulty: medium |
| **Files** `CapCut/_raw/nNwBvFrVxDI.*` · `CapCut/_frames/nNwBvFrVxDI/sheet_1.jpg` |

## Effect
A name reveal where the letters come through a thin rotating slit — a black shape is masked
with a narrow **rotated line mask**, and as it turns, the white text underneath appears
letter by letter.

## Steps
1. **Black canvas** — **Background → Colour → Black** (or add a black colour layer as the
   main clip, 5 s).
2. **Text** — **Text → Add text** → "YOUR NAME" → **Fonts**: *SYSTEM, ELEGANT, BUNGEE, Block,
   SPEEDLINES, ChunkFive, Belizzo, BANGERS, NOSIFER-RG* → pick a wide italic
   (*SPEEDLINES* / *BANGERS*) → white fill, **Scale** to ~70 %.
3. **Cover layer** — a second black clip **on top** of the text (overlay), so the text is
   hidden behind it.
4. **Mask the cover** — select the cover → **Mask → Linear**. The panel gives
   **Position · Rotate · Feather** with a degree readout.
5. **Rotate the mask to −84°** (the short uses −84°, then −90°). The thin visible band is
   the "slit" the text shows through.
6. **Feather ≈ 0** — a sharp slit. Raise it only for a softer glow.
7. **Keyframe the rotation** — ◆ at 0 s with **−84°**, ◆ at the end with **−90°**, and a
   middle keyframe with **−87°**; the small angle change sweeps the slit across the name.
   Two or three keyframes are enough; the motion is tiny.
8. **Mask position** — keyframe **Position** as well to push the slit from left to right
   across the whole word.
9. **Second reveal** — duplicate the black cover, offset it 0.5 s, and give it the mirrored
   rotation (**+90°**) so the next word appears from the other side.
10. **Export** — the short shows the render screen: *"Exporting… Please don't close CapCut
    or lock your screen."* Keep the phone awake.

## Numbers
| Setting | Value |
|---|---|
| Mask | Linear, feather 0 |
| Rotation | −84° → −90° (or ±90° mirrored) |
| Keyframes | 2–3 per slit |
| Text scale | ~70 %, wide italic |

## Traps
- Mask rotation near ±90° collapses the slit — keep it 1–6° inside.
- If the cover layer is not *above* the text in **Arrange layers**, nothing is hidden.
- Feather > 10 turns the slit into a soft gradient and the reveal looks blurry.
