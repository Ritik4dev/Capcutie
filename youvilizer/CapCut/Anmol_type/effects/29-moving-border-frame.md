# Effect 29 — Smooth Moving Border (light travelling around a frame)

**Source:** `P3JOrFOSPS0` · **7:50–10:16**

## Result
A thin white frame around the video with a bright segment that travels around its edge — the
"premium client edit" frame from this channel's reels.

## Where
White background clip · `Mask → **Rectangle**` + **Round corners** · **Compound clip** ·
**inverted mask** · **duplicate + `Mask → Film strip`** keyframed rotation · **Opacity** ·
`Adjust → Curves` for colour.

## Build
1. Drop a **white background** → `Video` → **decrease Size** so it sits inside the frame.
2. `Mask → **Rectangle**` → **Round corners ↑** → shape it as the inner cut-out → **compound clip**.
3. `Mask` again on the compound → size it to the white background → tick **Invert / Reverse** → this
   leaves a border ring.
4. Increase **Size**, adjust **Round corners** in **Basic** until the ring thickness is even.
5. Move: **Alt+drag** duplicate → on the **first** layer set **Opacity ≈ 60**.
6. On the **second** layer → **compound clip** → `Mask → **Film strip**` → keyframe the mask at the
   start, move ahead and **rotate** it → the bright segment orbits.
7. **Feather ↑** on both mask keyframes so the travelling light is soft.
8. Lower the first layer's opacity to ~30 → the ring is a faint frame with one hot spot.
9. Colour: `Adjust → **Curves → Blue**` drag → the border takes a tint; re-adjust mask + feather.

## Sound
A quiet *whoosh* as the light completes a lap (optional); usually silent.

## Traps
- Without **invert**, the mask cuts the middle out of the frame instead of leaving a ring.
- Feather consistent across keyframes or the light flickers.
