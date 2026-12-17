# Effect 14 — Cinematic Title Intro (3D text + film-strip mask)

**Source:** `H6nWHe0D36I` · **9:07–10:24**

## Result
A name/title that appears with depth, is revealed through a tilted film-strip slot, slowly scales
up and glows — a movie-credits open.

## Where
`Text` (font **Red Hat**) · `Effects → **Cinematic 3D**` · **Compound clip** · `Mask → **Film
strip**` · **Glow**.

## Build
1. **Add text** → title/name → font **Red Hat** (stroke/shadow optional).
2. Go straight to `Effects → **Cinematic 3D**` → apply to the text clip.
3. **Right-click → Create compound clip**.
4. `Mask → **Film strip**` → **Rotate −5°** → **Size** so the slot is a bit wider than the text →
   **Feather ≈ 70**.
5. Keyframe mask: start **top-left**, end **bottom-right**.
6. `Basic` → transform keyframe: start **Scale 80 %**, end **100 %** (subtle push-in).
7. **Right-click → Create compound clip** again → **Glow: 15**, **Size max**.

## Sound
Low drone + a single deep hit on the reveal; no UI clicks.

## Traps
- Film strip mask too narrow crops letters permanently.
- Cinematic 3D on very thin fonts turns to mush — use a medium weight.
