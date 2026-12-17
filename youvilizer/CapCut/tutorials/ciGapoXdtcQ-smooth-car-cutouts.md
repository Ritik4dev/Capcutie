# The ONLY way to get smooth car cutouts

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/ciGapoXdtcQ |
| **ID** `ciGapoXdtcQ` · **1:00** · difficulty: medium |
| **Files** `CapCut/_raw/ciGapoXdtcQ.*` · `CapCut/_frames/ciGapoXdtcQ/sheet_1.jpg` |

## Effect
A car is separated from its street background and placed over a new scene, with the camera
"pushing" toward the car using **keyframes with easing graphs** — the trick that makes
cutouts look expensive instead of glued on.

## Steps
1. **Two layers** — street plate on main track, the same shot as **overlay** (*Add overlay*).
2. **Remove the background** — overlay selected → **Remove BG** (or **Cutout**):
   - **Auto removal** for a clean car;
   - **Custom removal** to paint edges/wheels (Quick brush / Brush / Quick erase / Erase /
     Stroke, with a **Size** slider);
   - **Chroma key** if the car was shot on green.
   The confirmation **"Background removed"** means the cutout is live.
3. **New background** — add the second plate/photo underneath the overlay.
4. **Scale** — keyframe **Scale** from **1.0** to **2.6** (the short shows 2.6 and later
   2.0) so the car grows toward the lens.
5. **Easing** — open **Graphs** on the keyframe. Options: **Original · Linear · Ease In ·
   Quad In · Cubic In · Ease Out**. Choose **Ease Out** for a punchy start, or **Cubic In**
   so the push slows as it lands. This is the "smooth" part.
6. **Add a second car/shot** — repeat on a different plate, keyframing 2.0 → 1.0 so the next
   shot pulls back.
7. **Match the ground** — add a soft shadow: duplicate the cutout, colour it black
   (**Filters → Adjust → Brightness 0**), lower **Opacity**, squash and place under the car.
8. **Colour match** — **Filters → Adjust → Smart → Customize** with *Color match* so the car
   and the new street share the same grade.
9. **Sound** — engine **Sound FX** + a whoosh on each keyframe landing.

## Numbers
| Setting | Value |
|---|---|
| Scale push | 1.0 → 2.6 (and 2.0 → 1.0) |
| Easing | Ease Out / Cubic In |
| Shadow | duplicate, black, 30–40 % opacity |
| Cutout | Auto removal + custom edge paint |

## Traps
- Linear easing is what makes cutout pushes feel robotic — always change the graph.
- Wheels have motion blur; cut them out frame by frame or the edges shimmer.
- No ground shadow = the car floats.
