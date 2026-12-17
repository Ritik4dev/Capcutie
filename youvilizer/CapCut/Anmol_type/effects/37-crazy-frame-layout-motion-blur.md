# Effect 37 — "Crazy Frame" Premium Layout (shapes + motion blur)

**Source:** `bDLg4FnoDjE` "Learn How to make Crazy Frames Edits" · **0:00–2:34**

## Result
The difference between a beginner frame (a PNG over a counting effect) and a pro frame: rounded
shape cards, thin white outlines, a rotated ghost card, SRT text, small corner PNGs, and **motion
blur + rotation blur** on everything that enters. This is a full frame recipe, not a single effect.

## Where
`Stickers → **Shapes**` (square, rectangle) · **Fill / Stroke / Opacity / Corner radius** ·
`Captions → **Local captions**` (SRT import) · **Compound clip** · transform keyframes + **Quad Out**
· `Effects → **Motion blur**`, `**Rotation blur**`.

## Build
1. **Card:** `Stickers` → `Shapes` → **square** → drop on the timeline → stretch it long → round the
   corners → set the **fill colour**.
2. **Outline card:** drop a second shape (rectangle) → `Fill → **white**` → `Stroke → **width 1**` →
   lower **fill opacity** so it is a rim, not a block. **Duplicate** it → **rotate** it a few degrees
   → lower opacity again → this is the offset "ghost" card that makes the layout look designed.
3. **Subject PNG:** drag the PNG in and place it over the cards.
4. **Animate in:** on both the PNG and the card, keyframe **transform** at the settled position → go
   **backwards** in the timeline → **reduce scale** → `right-click keyframe → preset → **Quad Out**`.
5. **Text:** `Captions → **Local captions**` → import the text SRT → change the font → select all the
   text lines → **compound clip** → position the block.
6. **Corner details:** **duplicate** the subject PNG twice → shrink one and park it top-left, one
   bottom-right → keyframe their **transform** → go back → change position → **Quad Out** on both.
7. **Motion blur:** move the two small PNGs **under** the shape layers (so the blur does not smear
   the cards) → `Effects → **Motion blur**` → copy the values from the reference frame → add
   `**Rotation blur**` and copy those values too.
8. Play it back: cards scale in, PNGs fly in with blur, text sits in the frame.

## Sound
One whoosh per element that enters, arranged on the same beats as the Quad Out pops. A soft riser
under the text block.

## Traps
- No motion blur / rotation blur = the pops look flat, which is exactly the beginner frame this video
  compares against.
- Apply the blur after the small PNGs are **below** the shapes, or the card edges smear.
- Compound the SRT before positioning, or every line moves on its own.
