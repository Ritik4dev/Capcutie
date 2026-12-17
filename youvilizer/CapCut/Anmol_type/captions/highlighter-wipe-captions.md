# Caption Preset — Highlighter Wipe (split-mask sweep over white bar)

**Source:** `fYaZjvynq6k` · **13:09–15:13**

## Result
A white highlighter bar wipes across the phrase from left to right, revealing black text on top of
it — the "marker pen" caption used in sales/explainer reels.

## Where
Text ×2 (white + black) · `Stickers → Shapes` (the bar) · **Compound clip** · `Mask → **Split**`
+ rotate + keyframes · **Ease/Quad** preset.

## Style spec
| Property | Value |
|---|---|
| Layers | text 1 (white) / bar / text 2 (black) |
| Text | same font, **identical position and size** on both |
| Bar | white shape, sized to the text's bounding box + 10 % |
| Mask | **Split**, rotated to match the bar |
| Easing | **Ease Out / Quad Out** |
| Reveal length | ~0.4–0.6 s |

## Build
1. **Add text** → type the phrase → choose font → duplicate the layer (**Alt+drag**).
2. `Stickers → Shapes` → drop a rectangle **between** the two text layers → size to the phrase →
   **white**.
3. Top text → **colour white**; the duplicated (bottom) text → **colour black**.
4. Select all three → **right-click → Create compound clips** (bar + texts), keeping layer order.
5. `Video → Mask → **Split**` → **rotate** so the edge is vertical → place at the **left** of the
   phrase.
6. Keyframe mask at the start; move to the **right** later → sweep.
7. **Right-click the keyframe → preset → Ease Out / Quad Out**.
8. Widen/narrow the keyframe distance to set speed; extend the first text layer for a hold.
9. Add an entrance animation to the whole compound for the caption's arrival.

## Sound
A **marker squeak / pen swipe** on the sweep (pitched to taste). Optional soft click on the hold.

## Traps
- The two text layers must be pixel-identical; a 1 px offset shows as a ghost.
- Split mask rotation must be perpendicular to the sweep or the edge drifts.
