# Effect 33 — "Brain Modes" Motion Graphic (text-as-background + single-line mask)

**Source:** `hqvqdvU3bjM` "Viral Motion Graphic Edit" (Hindi narration)

## Result
A dark motion-graphic frame: a brain PNG on a coloured plate, arrows sweeping in, and a column of
text scrolling with keyframes, titled "System 1 / System 2". The reusable technique here is bigger
than the edit: **a full-frame colour made from text**, and **single-line mask** to reveal it.

## Where
`Text` used as a background · `Mask → **Single line**` · `Cutout → **Chroma key**` (watermark
removal) · `Adjust → **Saturation / Scale**` · keyframes + **Ease In** graph · **Alt+G** compound ·
`Mirror` (vertical flip) for the twin arrow · `Effects → Blur`.

## Build — text-as-background (the core trick)
1. `Text` → type any letter → **Colour** the text (the plate colour).
2. `Font size` very large → then **Scale off** and pull the size up until the glyph **covers the
   whole screen**.
3. **Right-click → Create compound clip** → `Mask → **Single line**` → the letterform becomes an
   abstract background shape ("single line solves almost every problem here").
4. Optional: `Mask` again and keyframe it so the background edge travels.

## Build — the composition
1. Background clip + the text background plate stacked.
2. Import the subject PNG → key out its **watermark**: `Cutout → Chroma key` on the watermark colour
   → lower **strength** until it is invisible → `Adjust → Saturation ↓` → `Scale` unlocked to match
   the old plate.
3. **Split the PNG** into two halves with the **Crop** tool (conscious / non-conscious halves) so
   each can animate separately.
4. Keyframe both halves: start **off-frame**, end in place; set the keyframe graph to **Ease In**
   (the author uses the ease-it-is preset).
5. Shadow: build it from **text** (type a word, scale off, flatten) → compound → **Blur** →
   darken via **Curves**, **Saturation 0**, **Opacity ↓**. This gives a soft 3D-ish shadow that
   shape shadows cannot (no blur on shape shadow).
6. Arrows: shape/PNG → **Single line mask** keyframed so the arrow draws in; duplicate → **Mirror
   (vertical flip)** → the pair.
7. Text column: type the label (**System 1 / System 2**) → keyframe position → move the text down a
   few px at each keyframe → **Fade in**. Repeat for each line so the list scrolls smoothly.
8. `Effects → **Blur**` on the shadow layer + raise shadow opacity for realism.
9. **Alt+G** every group into compounds so each block moves as one.

## Sound
Ambient bed + one *swell* under the brain reveal; no per-element clicks.

## Traps
- Text-as-background needs **Scale off**, or the glyph cannot fill the frame.
- Keyframe the *group*, not each text layer, or the column drifts apart.
