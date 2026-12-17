# Effect 15 — Object Inside Text (PNG through the letters)

**Source:** `fYaZjvynq6k` "3 Underrated Effects" · **3:50–7:05**

## Result
A product/object (coffee cup, shoe, bottle PNG) sits *inside* the letterforms and moves, while the
letters keep a clean white stroke around it.

## Where
`Stickers → Shapes` (background plate) · `Text → Basic → Line spacing / Stroke` · `Cutout → Auto
removal` · `Cutout → **Chroma key**` on a text compound · transform keyframes + **Cubic Out**.

## Build
1. `Stickers → Shapes` → rectangle → stretch to full frame → **colour black** → **right-click →
   Create compound clip** (this is the background).
2. **Add text** → type the word → pick a heavy font.
3. Drag the text box border to force **two lines**; **Line spacing → −4** → the two lines nearly
   touch.
4. Import the **PNG** (object), `Cutout → **Auto removal**` if it has a background.
5. **Duplicate the text** → the PNG sits **between** the two text layers.
6. Select both text layers → `Stroke ON` → **white**, **weight 4**.
7. Select the *lower* text → **colour green** → **right-click → Create compound clip** → `Cutout →
   **Chroma key**` → **colour picker on the green** → raise **Clean-up edge**.
8. Stroke disappears in the keyed layer → double-click into the compound → **stroke weight 6** on
   both text layers.
9. Animate: transform keyframe on the PNG → go back → **Scale → 1**, **Rotation → 180°** →
   **right-click keyframe → Show all presets → Cubic Out**.
10. Keyframe both text layers → drag them apart/back together → **Cubic Out** on each.

## Traps
- Chroma-key green text also keys any green in the PNG — pick a colour the object does not contain.
- Stroke must be **outside** the fill or keying eats it.
