# Caption Preset — Layered Outline Captions ("Dejato" style)

**Source:** `4-JVYjTx5Bk` · **10:44–15:33**

## Look
Each caption line is doubled: a coloured copy offset behind a white copy, both with glow, revealed
through a travelling tilted slot. Bold, poster-like, used on hooks.

## Style spec
| Property | Value |
|---|---|
| Font | heavy display sans (author: *Tactic Sense*), UPPERCASE |
| Layers | text (white) + duplicate (accent colour) offset 3–6 px |
| Glow | accent colour, low–medium |
| Shadow | distance raised first, then blur — never defaults |
| Reveal | `Compound clip` + `Mask → **Film strip**` keyframed across |
| Easing | **Cubic ease / Ease** |
| Extra | one word gets **Flicker** for punctuation |

## Build
1. Type the phrase uppercase, size it to fill the safe area.
2. Duplicate → colour the copy (blue).
3. Duplicate again → keep white → **Glow → accent colour** + **Shadow** (distance, then blur).
4. Compound the white copy → **film strip mask** → keyframe the sweep.
5. Tune the offset copy's brightness (lighter = reads as light, darker = reads as print).
6. Select all → compound → animate the block in; add **Flicker** to the punch word.

## Sound design
- **Whoosh** on the mask sweep.
- **Flicker buzz** only if a word flickers.
- One **impact** on the last word of the hook.

## Traps
- Offset > 6 px becomes a ghost, not a rim.
- Two mask sweeps at once (Slot A + Slot B) is too busy — one per line.
