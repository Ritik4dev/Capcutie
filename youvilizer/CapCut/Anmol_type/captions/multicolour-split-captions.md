# Caption Preset — Multi-Colour Split Captions (2–3 tones in one word)

**Source:** `P3JOrFOSPS0` · **3:58–5:16**

## Look
A single caption word carries two or three colour bands divided by soft diagonal seams — the
"gradient text" of paid ads.

## Style spec
| Property | Value |
|---|---|
| Layers | 2 or 3 identical text clips, same font/size/position |
| Colours | one brand colour per layer |
| Seam | `Compound clip` → `Mask → **Split**` + **Feather** |
| Third colour | duplicate the compound → **Invert mask** |
| Entry | `Animations → **Slide Up**`, duration extended |
| Seam angle | a different angle per seam |

## Build
1. Text → word → font → `Animations → Slide Up` → lengthen the animation.
2. Alt+duplicate → change colour → **compound clip**.
3. `Mask → Split` → feather 20–40 → angle the seam.
4. Third colour: duplicate the compound → colour change inside → `Mask → **Invert**`.
5. Nudge feathers so seams don't double-line.

## Sound design
- **Soft whoosh** per column of text arriving.
- No per-letter sounds — the colours already carry the rhythm.

## Traps
- All three layers must share identical text metrics; retyping one ruins the seams.
- Feather > 60 turns the seam into a gradient smear.
