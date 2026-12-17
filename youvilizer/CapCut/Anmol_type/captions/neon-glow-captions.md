# Caption Preset — Neon Glow Captions (black plate + chroma key)

**Source:** `P3JOrFOSPS0` · **5:16–7:08** (technique), `fYaZjvynq6k` · **15:13+** (gloss variant)

## Look
Captions sit on a pure black plate that keys out, so the words float over the footage with a glow,
entering with a violent scale punch then settling.

## Style spec
| Property | Value |
|---|---|
| Plate | text-sized black rectangle (a giant "blob" word works too) |
| Caption | coloured word inside the plate |
| Key | `Cutout → **Chroma key**` on green, or **Remove BG** on the black plate |
| Clean-up | `Adjust → HSL → green → Saturation −100` if keying green |
| Entry | transform **Scale 9000 → 1.0** over ~0.6 s |
| Fade | `Animations → In → Fade in` / `Out → Fade out` |
| Glow | compound + duplicate → **Blur** → low opacity |

## Build
1. Black/coloured plate text behind the caption text → compound.
2. Key the plate out → check edges at 100 % zoom.
3. Keyframe scale from huge to normal → the punch-in.
4. Fade the compound in/out at its boundaries.
5. Glow: duplicate the compound → **Blur** → **Opacity ~40** → place under.

## Sound design
- **Boom/impact** on the scale landing (low, short).
- **Reverse riser** 0.4 s before each caption change.
- No ticks — this preset is impact-led.

## Traps
- Green key on green clothing = holes in the subject.
- Scale punch beyond 1.0 overshoot reads as a glitch, not emphasis.
