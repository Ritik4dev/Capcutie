# Effect 02 — Text Behind Person (clean cutout method)

**Source:** `rfS9nA2RmJA` · **4:50–8:12** (two methods shown)

## Result
Type sits *behind* the subject so the subject's edge cuts through the letters — the most requested
"impossible in CapCut" look, and it is three layers.

## Where
`Overlay` · `Cutout → Auto removal / Remove background` · `Text → Basic → Stroke` ·
`Adjust → HSL` · keyframe panel.

## Build — Method A (stroke sandwich, most reliable)
1. Duplicate the clip. On the **top copy**: `Cutout → Auto removal` → wait for *"Background
   removed"*.
2. **Add text** between the two video layers: order is **background clip → text → cutout clip**.
3. Style the text: same font as the edit, **Character size −1**, **Size ↑**.
4. Duplicate the text → set the copy **green** → keyframe both texts' position (start off-frame,
   end centred) → **right-click keyframe → Cubic Out**.
5. **Right-click the green text → Create compound clip** → drag that compound clip *between* the
   text and the removed-background video.
6. Add **Stroke** (white, ~2) to the main text.
7. Delete the green layer, then select the remaining text → **Stroke → Adjust → HSL → pick green →
   Saturation 0** (killing the green outright makes the stroke fall apart; desaturating keeps the
   shape).

## Build — Method B (fastest)
1. Remove background on the top clip as above.
2. Add text, then go to **Effects** and pick the **single-stroke / outline** text effect that draws
   an edge around the letters.
3. Layer order background → text → cutout. Done.

## Traps
- Cutting out on soft hair edges needs a **Feather** bump in Cutout, or you get a halo.
- Text must be *behind* the cutout layer, not just behind the subject visually.

---

## Variant — `Q`-trim reveal (the fast version in "Top 12 Effects")

**Source:** `JXO4kDBjH8k` · **0:00–1:07**

1. Drag the video to the timeline, then `Text` → drop a text clip → **enlarge** it → pick a **font**.
2. `**Alt + drag**` the video layer to **duplicate** it → on the duplicate `Remove background →
   **Auto removal**` → the text now sits behind the subject.
3. Click the **text layer** → enlarge it a little more → `**Alt + drag**` the text layer to duplicate
   it.
4. Move a little ahead in the timeline → trim the **first** text clip there; select the **second** text
   clip and **press `Q`** to cut off everything to its right.
5. Go **backwards** in the timeline → transform **keyframe** → go ahead → **second keyframe** → go
   back → **increase Scale**.
6. `Right-click the second keyframe → **Show all presets** → **Cubic Out**` → then `Animation →
   **Fade out**` → the text grows behind the subject and fades.

Sound: a soft whoosh on the scale-up; nothing on the fade.

Traps: the `Q` cut must match the end of the reveal exactly, or the text reappears for a few frames.
