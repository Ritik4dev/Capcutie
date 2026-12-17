# Effect 26 — Floating Object (two methods)

**Source:** `P3JOrFOSPS0` "Become a CapCut Pro" · **1:58–3:58**

## Result
A product/PNG drifts and bobs gently in place — the "hovering" look used on logos and product shots.

## Method A — Play Pendulum effect (fastest)
1. Clip on the timeline → `Effects` → search **"Play Pendulum"** → drop it on the clip → drag the
   effect clip **longer** so it doesn't reset mid-shot.
2. Open **Effect details** → set **Twist = 0** and **Sharpen = 0** (otherwise the object sways and
   looks sharpened/aliased).
3. Tune **Strength** (amount of float) and **Speed** (bob rate) — low strength + medium speed reads
   as weightless rather than wobbly.

## Method B — Keyframe drift (full control)
1. Place the object where it starts → **transform keyframe**.
2. Move ahead → second keyframe → nudge **Position** (up and slightly sideways).
3. **Ctrl+C** on the first keyframe → move ahead → **Ctrl+V** to paste → the motion returns to the
   start, so the loop is seamless.
4. Select the **middle** keyframe → **Ease Out**; the **last** → **Ease In**.
5. Copy the *second* keyframe and paste further along to extend the float.
6. To run it longer: copy the **last two keyframes** and paste repeatedly.

## Sound
Nothing — ambient bed. A soft whoosh only if the object travels far.

## Traps
- Pendulum default twist makes the object rotate; must be zeroed.
- Uneven keyframe spacing makes the float speed pulse.
