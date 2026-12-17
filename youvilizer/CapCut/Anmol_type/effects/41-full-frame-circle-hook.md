# Effect 41 — Full-Frame Circle Hook (ringed circles, rotating PNGs, text on the face)

**Source:** `Y5Zp6ag-Ogw` · **13:09–28:46** (hook 2)

## Result
A full designed frame: two **stroked circles**, stock PNGs (Bitcoin, a watch, a trading chart) inside
**circle masks** that slowly rotate, a word-per-box text stack, a grid overlay and moving triangles —
then the camera pushes in on the eyes. Subject: real-estate investing.

## Where
`Stickers → Shapes → Circle` · `Text → Stroke` · `Right-click → Create compound clip` ·
`Video → Mask → Circle / Split` + **Reverse** + **Feather** · `Adjust → Saturation / Temp` ·
`Cutout → Auto removal` · `Adjust → Blend → Multiply` · `Animations → In → Fade in`.

## Build
### 1. The two rings
1. `Shapes → Circle` → **Add to track** → scale it up to frame size.
2. **Stroke on** → pick a colour → then a **darker** version of it (the dark stroke is what gets
   highlighted at the end) → **Fill opacity down**.
3. `Right-click → Create compound clip` → `Video → Mask → **Circle**` → **Reverse** → scale the mask
   → **increase feather** → a soft, glowing ring.
4. Drop a second circle, make the same ring, then `Alt`+drag to duplicate it four more times and place
   them around the frame at slightly different sizes.

### 2. Rotating PNGs
5. Drag each PNG onto the timeline, set it over a ring, `Video → Mask → **Circle**` → fit the mask to
   the art.
6. `Alt`+drag the clips so they land on the four ring slots (Bitcoin, watch, chart, S1).
7. `Rotation` keyframe at the start and the end of each clip → the PNG turns inside its circle.
8. Select all PNGs → `Adjust → **Saturation down**` → `**Temp up**` → the mismatched stock art now
   looks like one set.

### 3. Words
9. `Text → +` per word → place each word **over the centre of the face**.
10. Keyframe each text (`Z` shortcut) → step forward → `Right-click → Show all presets → **Cubic Out**`.
11. Several text layers → select → `Create compound clip` → repeat `Create compound clip` on the
    result until one layer carries the whole line.
12. Text too big → reduce scale and keyframe **Cubic Out** so it settles.
13. **Text must go behind the head:** duplicate the footage → `Cutout → **Auto removal**` on the upper
    copy → mute the duplicate's audio → the cut-out head now covers the words.

### 4. Bars, accents, grid
14. `Text → ///` (slashes) with a **rounded font** (`Public Sans`) → the divider bars.
15. Accent word → **red** → `Shadow` **white**, low blur, angle adjusted → duplicate → **black** shadow
    with distance + blur → lower opacity.
16. `Glow` sometimes will not load (the author hits this at 20:29). Fix: duplicate the word →
    `Effects → **Blur**` on the lower copy → the blurred copy spreads the colour like a glow
    (see Effect 43).
17. `Text → Background` pill behind a word → black fill, **white stroke, weight ≈ 1** → **fill opacity
    down** → the outlined label look.
18. Background texture: import a **grid PNG** → `Adjust → **Blend → Multiply**`.

### 5. Moving triangles
19. `Shapes → Triangle` → **hold Shift** to scale it evenly, **right-drag** for free-form.
20. Lower its opacity → keyframe `Transform` → step forward → slide it across → rotate it with
    `Show all presets`.
21. `Create compound clip` → `Mask → **Split**` → **Reverse** → **feather** → the triangle reveals
    like a light beam.

### 6. The push
22. Align the **eyes** to the centre of frame, then keyframe `Transform` → step forward → **scale up**
    → keyframe preset **Cubic Out** (the author says Quad Out for the last layer at 28:09).
23. Trim the tail with **Q** (cut right of the playhead), then `Animations → Out → **Fade out**` on the
    text compound and on the triangle.

## Sound design
- **Whoosh** on each circle that flies in, panned with the direction of travel.
- **Tick / click** per word box.
- **Riser** under the last two seconds before the push.
- Low **impact** when the ring lands fully visible.

## Traps
- Stock art with different white balance destroys the frame — fix it with saturation and temperature
  before you animate.
- Text over the mouth reads as a mistake; the auto-removal duplicate is not optional.
- Blur-based glow must sit *under* the sharp copy, or the word loses its edge.
- Alignment beats decoration: the author repeats that the text must be aligned before the zoom.
