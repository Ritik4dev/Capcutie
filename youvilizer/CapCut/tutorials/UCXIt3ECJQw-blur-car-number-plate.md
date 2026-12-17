# Blur a Car Number Plate (0.6 s segments + custom removal)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/UCXIt3ECJQw |
| **ID** `UCXIt3ECJQw` · **1:44** · difficulty: medium |
| **Files** `CapCut/_raw/UCXIt3ECJQw.*` · `CapCut/_frames/UCXIt3ECJQw/sheet_1.jpg` |

## Effect
A moving black car's plate is blurred for the whole clip. Because CapCut mobile has no real
tracker, the short **splits the clip into 0.6 s pieces** and re-applies the cutout on each
piece — the reliable way to follow a fast-moving plate.

## Steps
1. **Clip** on main track (12 s), 9:16.
2. **Split into short segments** — playhead at 0 s, **Split**; move 0.6 s, **Split** again.
   Repeat. The timeline in the short is a row of `0.6s` clips.
3. **Blur the base** — on the *first* segment: **Effects → Blur** → presets **Blur, Halo Blur,
   Radial Blur 2, Galaxy Blur, Dynamic Blur, Gaussian Blur**. **Gaussian** hides a plate
   cleanly.
4. **Cut the plate out** — select a segment → **Cutout → Custom removal** →
   **Quick brush / Brush / Quick erase / Erase / Stroke**, **Size** slider to ~mid → paint
   over the plate. Status shows **"Applying custom removal…"**; ✓ when done.
5. **Repeat per segment** — the plate position changes, so each 0.6 s piece gets its own
   paint pass. This is tedious but frame-accurate.
6. **Overlay method (alternative)** — **Add overlay** with a blurred copy and keyframe its
   position onto the plate; fewer steps but drifts on fast motion.
7. **Copy the effect** — long-press the finished segment → **Copy**/**Duplicate**, then
   re-paint only the changed area. Cuts the work in half.
8. **Check the edges** — watch at 2× speed; the blur must never lag one frame behind the
   plate.
9. **Export** 1080p. Keep the original file for the "unblurred" version if you need it later.

## Numbers
| Setting | Value |
|---|---|
| Segment length | 0.6 s |
| Blur | Gaussian |
| Brush | mid size, custom removal |
| Clip length | ~12 s |

## Traps
- One long cutout over a moving plate always slips — split first.
- **Auto removal** grabs the whole car, not the plate; go straight to **Custom removal**.
- Blur too strong reads as a glitch; match it to the surrounding footage.
