# Keyframes — PART 2 (easing graphs, the real skill)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/QaoRbZWzrTk |
| **ID** `QaoRbZWzrTk` · **0:40** · difficulty: medium |
| **Files** `CapCut/_raw/QaoRbZWzrTk.*` · `CapCut/_frames/QaoRbZWzrTk/sheet_1.jpg` |

## Effect
A car sticker slides across a black frame, and the video is a direct comparison of the four
**easing curves**: same two keyframes, four completely different feels.

## The four graphs (as shown, side by side)
| Curve | Shape | Feels like |
|---|---|---|
| **Red** (steep start, flat end) | Ease Out | Fast launch, gentle stop — "settle" |
| **Blue** (flat start, steep end) | Ease In | Creeps then accelerates — "pull away" |
| **Green S-curve** | Ease In + Out | Smooth both ends — cinematic default |
| **Purple S-curve (flipped)** | Inverted S | Snaps at both ends — "whip" |

The on-screen labels are the takeaway: **FAST ON VERTICAL, SLOW ON HORIZONTAL** — vertical
movement should decelerate, horizontal movement should travel slowly.

## Steps
1. **Sticker** (the car) on a black canvas; duration 3 s.
2. **Keyframe at 0 s** — car at the left edge (Position), then ◆.
3. **Keyframe at ~1 s** — car at the right edge. Motion exists but looks robotic.
4. **Open Graphs** — select either keyframe → **Graphs** button at the bottom of the
   keyframe strip → pick **Ease Out** for a "landing" feel, **Ease In** for an "exit".
5. **Copy the curve to other keyframes** — CapCut applies per-keyframe; set both ends.
6. **Add a second property** — keyframe **Scale** 100 → 85 on the same beats so the car
   shrinks as it lands (this is what sells the speed).
7. **Text layer** — "Car" text on an orange track under the sticker, keyframed with the same
   easing so both move as one unit.
8. **Duplicate** the sticker clip and swap the car (**Replace**) to build a sequence without
   re-keyframing.

## Numbers
| Setting | Value |
|---|---|
| Keyframe spacing | ~1 s |
| Curves | Ease Out (landing), Ease In (exit) |
| Scale | 100 → 85 |
| Sticker length | 3 s |

## Traps
- Default **Original/Linear** easing is the #1 reason beginner keyframes look cheap.
- Scaling and moving in the same keyframe pair without matching curves looks rubbery.
- Graphs only exist where keyframes are: no keyframe, no curve.
