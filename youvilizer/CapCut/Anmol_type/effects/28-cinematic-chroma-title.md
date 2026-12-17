# Effect 28 — Cinematic Title Through Chroma Key (green-screen text)

**Source:** `P3JOrFOSPS0` · **5:16–7:08**

## Result
A title that sits behind the subject with a black background plate, revealed by a huge scale jump —
the epic movie-title open.

## Where
Two text layers (black plate + green word) · **transform keyframes** (Scale 9000) ·
**Compound clip** · `Cutout → **Chroma key**` · `Adjust → **HSL**` · `Animations → In/Out → Fade`.

## Build
1. `Text` → type the word → **Size huge** → colour **black** (this is the backing plate).
2. `Text` again → the real title → colour **green** → it must sit *inside* the black plate.
3. Transform keyframe at the start; ~1 s later a second keyframe. Go back to the first keyframe and
   set **Scale ≈ 9000** (the word starts absurdly large).
4. Too slow? Shorten the keyframe gap. Copy keyframe 1 (**Ctrl+C**) and paste further along to
   repeat the punch-in.
5. Select both texts → **compound clip** → drop the video underneath.
6. On the compound: `Cutout → **Chroma key**` → colour-pick the **green** → raise clean-up edge.
7. `Adjust → **HSL**` → select **green** → **Saturation −100** (kills any green fringe).
8. Trim the compound where the title should vanish → `Animations → **Out → Fade out**`; add
   **Fade in** on the in-point.

## Sound
A deep boom on the scale landing; a reverse-riser into it.

## Traps
- Never key green text on a subject wearing green.
- Scale 9000 is intentional: it makes the motion read as an accelerating zoom.
