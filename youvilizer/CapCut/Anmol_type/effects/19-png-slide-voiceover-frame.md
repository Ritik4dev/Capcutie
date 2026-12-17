# Effect 19 — Talking-Point PNG Frame (voice-over + cut-out subject)

**Source:** `4-JVYjTx5Bk` "3 Most Viral Animations" · **1:00–10:34**

## Result
A talking-head style frame where a cut-out person (PNG) slides in on the spoken word, with a
coloured outline, a curved arrow pointing at them, and body text fading in.

## Where
`View → Guidelines & rulers` (horizontal + vertical centre lines) · transform keyframes +
**Cubic Out** · **Blend/Opacity** keyframes · `Adjust → Curves` (red) · `Effects → Blur` ·
**slash "/" + Curve** for the arrow · `Mask → Split`.

## Build
1. Drop the voice-over; set the **video opacity low** (you only need the audio bed).
2. Drop the subject **PNG** → scale up → open **Guidelines & rulers** → add horizontal + vertical
   guides → snap the PNG dead centre.
3. Transform keyframe on the PNG → go back in time → move it off-frame → **right-click keyframe →
   Show all presets → Cubic Out**. Widen the gap for a slower entry.
4. **Outline/shadow:** duplicate the PNG → **compound clip** the first copy → `Adjust → **Curves →
   Red**` drag → nudge X → thin it out (this is the coloured edge).
5. **Glow:** duplicate the PNG again → **compound clip** → `Effects → **Blur**` → raise blur →
   place *under* the subject layer → scale slightly for more glow.
6. **Blend ramp:** keyframe **Blend/Opacity** on the background PNG so the subject "arrives" instead
   of popping; start ~10 %, end 100 %.
7. **Arrow:** `Text` → type **/** → **Curve** setting to bend it → **Glow**, colour red → **compound
   clip** → `Mask → **Split**` → keyframe the mask from one end to the other → **Quad Normal** so it
   draws on. Place it *under* the subject PNG.
8. If the arrow appears too early: keyframe its **opacity 0 → 100** so it starts with the draw.
9. **Name text:** one layer per word (Alt+drag to duplicate) → same font → animate with
   **transform + Cubic Out**; add a **Flicker** animation on one word; body paragraph with
   **Typewriter/Type 2** animation, low opacity, plus **Blur** keyframed 80 → 0.
10. Final polish: duplicate the headline → **compound clip** → colour red + glow = the accent title.

## Traps
- Guides are essential here — eyeballing the centre makes the slide look crooked.
- Curves-shadow needs **Motion blur** *and* low opacity, or it reads as a second copy.
