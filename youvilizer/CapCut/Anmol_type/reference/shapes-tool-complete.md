# Reference — CapCut PC Shapes Tool (complete)

**Source:** `933Byw51Ss4` "Learn CapCut Shapes Tool" · **2:13–18:58** (the whole video is this panel)

> There is no "Shapes" button in the toolbar. It lives **inside `Stickers`**: open Stickers, switch
> Stickers **off**, and the **Shapes** tab appears with **8 shapes**.

## The 8 shapes
Square · Circle · Triangle · Line · Arrow · Dotted line · (two further primitives) · **Custom**.

## Transform basics
| Control | Behaviour |
|---|---|
| **Scale** | Hold **Shift** while dragging = proportional. Without Shift you get squash/stretch. |
| **Width / Height** | Independent; drag the numbers for exact sizes. |
| **Position** | **X** = horizontal, **Y** = vertical. |
| **Rotation** | Free rotate. |
| **Alignment** | Click the element-align buttons to snap to canvas centre on X and/or Y. Turning **both** on = dead centre. |
| **Opacity** | Whole-shape transparency (separate from fill/stroke opacity). |

## Fill
- Solid colour: swatch, slider, **colour picker** (eyedropper from the video), or **hex code**
  (e.g. `FF8800`).
- **+** next to a colour saves it as a preset swatch for reuse.
- **Fill opacity** is independent of shape opacity.
- **Gradient:** 3 default stops; drag stops to move the blend, add/remove with the **⋮ → Delete**
  menu, rotate to angle it, per-stop opacity.

## Stroke
- **Solid / Dashed / Dotted** styles, **weight**, **opacity**.
- **Corner radius**: global value, or per-corner; a **reset** button zeroes it.
- **Roundness shortcut** button for quick rounding of any shape.

## Shadow
Distance · Angle · Opacity. **There is no blur on shape shadows** (the author calls this the one
weakness) — fake it by duplicating the shape, blackening it, and adding a **Blur** effect.

## Texture
Turning off the fill reveals **Texture**: built-in textures with opacity, scale, alignment and
rotation. Import your own — must be **≤ 800 × 800 px**.

## Line & Arrow specifics
- Line has **no fill**, only stroke.
- **Style**: solid / dashed / dotted.
- **Cap**: **arrow**, **round**, **dot** — and **End** cap can be set separately (arrow at both
  ends, etc.).

## Custom (pen tool) — the game changer
1. Drag **Custom** to the timeline → **pen tool** appears.
2. Click to place points (draw a Z, a logo, a signature).
3. Clicking the **first point again closes the path** → the line becomes a **filled shape** with
   fill + stroke + gradient.
4. To re-edit later: select the shape, **double-click** → the pen tool returns and you can add /
   drag / delete points. (This defeats the common "I can't edit a custom shape" complaint.)
5. Works on the built-in shapes too: turn **fill off, stroke on**, double-click → convert a triangle
   into any polygon.

## Animation inside the shape panel
`Animation` tab: **Zoom In Bounce**, **Spring**, **Slide Up / Slide Down**, **Rising Blur**, plus
duration control (slider or numeric). **Tracking** is available for shapes as well.
