# Reference — Making Keyframe Animation Smooth

**Source:** `8sCpDwup4dc` "Make your animations Smoother in just 1min" · **0:00–0:39** and
`E7ftvRZ5K_8` "Smooth animation (motion graphics)" · **0:00–0:36**

## The problem
Two keyframes and a move = a **linear** slide that looks cheap. CapCut adds the second keyframe by
itself when you move an object in the timeline, so most people never touch the easing.

## The fix (two steps, both in the same right-click menu)
1. **Stretch the keyframes.** Drag the two keyframes further apart in the timeline. The author
   states it directly: *"the longer you stretch the keyframe, the smoother it will be."*
2. `Right-click the keyframe → **Show all presets**` → pick one of the three **curve graphs**.
   - `Cubic Out` — the workhorse for moves that arrive and stop (PNG slide-in, pop-in).
   - `Quad Out` — slightly lighter; used for scale pops in the frame layouts and zoom hooks.
   - `Linear` — constant speed; used when the motion must not slow down (rotating outline shine,
     mask sweeps).
   - `Ease In` — used on drifting gradient masks.
3. Re-apply after stretching. Stretching alone helps; stretching plus a preset is what the before /
   after comparison in both videos shows.

## What NOT to click
`Show variable speed animation` is a different tool — it opens an editable **graph** for value
curves (used for counters and timeline scrolls, Effect 12). For a plain position/scale move it just
complicates the curve. Use **Show all presets** instead.

## Where this is used across this library
Effects 04, 07, 12, 19, 21, 25, 26, 30, 34, 35, 36, 37, 38 all depend on one of these presets. If a
guide says "Quad Out" or "Cubic Out", this is the menu it means.
