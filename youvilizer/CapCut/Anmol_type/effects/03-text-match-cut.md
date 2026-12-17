# Effect 03 — Text Match Cut (type carried across the cut)

**Source:** `rfS9nA2RmJA` · **8:12–12:25**

## Result
Half a word leaves frame as the shot cuts, and the other half arrives in the next shot — the word
"continues" across a cut. Needs a 16:9 canvas.

## Where
`Aspect ratio → 16:9` · `Text → Basic` (Scale, Letter spacing, Height/Width) · keyframes +
**Show preset → Cubic Out / Quad Out** · `Compound clip` · **Cut** at the frame.

## Build
1. **Aspect ratio → 16:9**; add the background colour clip; stretch it over the whole section.
2. Add the text, pick a condensed font, **uppercase**, **Size ↑**.
3. **Turn Scale OFF**, then **Height ↑** and **Width ↓** slightly → tall compressed letters.
4. **Turn Scale back ON.**
5. Break the words into groups by where the cut lands: **compound clip** the first 3 words, then
   the next 3, then the last 2 — each group must be its own compound so it can move separately.
6. Keyframe each compound's **Position**: start off-frame, land centred → **right-click → Show
   preset → Cubic Out** (Quad Out also works).
7. **Compound clip** the group again, drag it so its *end* overlaps the cut, then **right-click →
   Create compound clip** and **cut it exactly on the cut frame**. What leaves frame is now
   continuous with what enters.
8. Repeat for the next cut: raise the strength (distance), drag upward, **Quad Out**, compound,
   cut on the frame.

## Traps
- Must extend the clip length first ("+ Add ending") or there is no timeline room for the match.
- The same preset on both halves — mixing Cubic in and Quad out breaks the illusion.
- The two shots need compatible backgrounds or the eye catches the seam.
