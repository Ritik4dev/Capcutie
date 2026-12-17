# Effect 38 — Intentional Zoom Hook (guides + eased keyframes + matched SFX)

**Source:** `5dVVEvJe4Oo` "Turn Flat Zoom Effect into Eye catch Hook" · **0:00–2:52**

## Result
The same zoom, but it lands: it is aimed with a guide on the eyes, eased with a curve preset, placed
on the stressed words, and covered by a slow whoosh. The author's point is that the *decision* is the
effect.

## Where
`Menu (three lines) → **Guides and rulers**` · `Transform → **Scale / Position**` keyframes ·
keyframe presets **Cubic Out / Quad Out** · `Audio → **Speed**` · `Video → **Blur**` (start only).

## Build
1. Open `Guides and rulers` → **add a horizontal guide** and a **vertical guide**.
2. Drag the vertical guide onto the subject's **eyes** — this is your tracking line for the whole
   zoom.
3. `Transform` → **keyframe** at the end of the zoom.
4. Go **backwards** in the timeline → **increase Scale** → drag Position so the **eyes stay on the
   guide**. Now the zoom is aimed, not centred by accident.
5. `Right-click the keyframe → **Show all presets** → **Cubic Out**` (or **Quad Out**) → the move
   eases and stops instead of sliding flat.
6. **Add zoom on the words that matter:** keyframe → a little later **scale up** on the stressed
   phrase → later again **scale to ~60** → `Quad Out` → then **back to 100, Position Y = 0** →
   `Quad Out`. Each accent is small; the sequence of accents is what holds attention.
7. **Sound:** drop a **whoosh** → `Audio → **Speed ≈ 0.7**` so its length matches the slow zoom. The
   whoosh must start where the zoom starts, not at the cut.
8. **Depth:** add a little **Blur** on the first frames of the zoom so the image is soft as it
   arrives and sharp when it stops.

## Sound
Slow whoosh (speed ≈ 0.7) per zoom. Nothing on the static stretches.

## Traps
- One keyframe pair with default easing = the "flat zoom" this video is fixing.
- Random zooms read as noise. Place them on stressed words or on a reveal.
- A full-speed whoosh under a slow zoom ends before the move does and the illusion breaks.
