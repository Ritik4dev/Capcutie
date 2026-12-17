# Caption Preset — Pop-In Shadow Captions (white rim + black depth)

**Source:** `Y5Zp6ag-Ogw` · **5:28–9:38** and **21:46–25:32** (the word stacks in hooks 1 and 2)

## Look
One or two words at a time, snapped in with **Pop up**, each word with a thin **white rim** and a
**black shadow** under it. The words sit on the subject, not under them, and each line replaces the
last on the beat.

## Style spec
| Property | Value |
|---|---|
| Font | one display font + one italic body font; rounded font (`Public Sans`) for pills |
| Casing | **Title case** for accent words, sentence case for the rest |
| Letter spacing | **−1** (author calls this the premium setting) |
| Rim | `Shadow`: **white**, low blur, **angle ≈ 125**, **distance ≈ 4** |
| Depth | duplicate → `Shadow`: **black**, bigger distance + blur, **opacity down** |
| Entry | `Animations → In → **Pop up**`, duration trimmed to the beat |
| Exit | `Out → Fade out` (short) |
| Behind subject | duplicate footage + `Cutout → Auto removal`, muted |

## Build
1. `Text → +` → `Alt`+drag once per word → write the words.
2. Select all → **Align** horizontal and vertical → one block.
3. Accent word → **Title case** → **letter spacing −1**.
4. Shadow → **white**, blur low, angle ≈ 125, distance 4 → the rim.
5. `Alt`+drag that word → shadow **black** → more distance, more blur, lower opacity → the depth.
6. Optional pill: `Text → Background` → white → grow radius → recolour the text.
7. Every word → `Animations → In → Pop up` → set duration so the word lands on the syllable.
8. Each group → `Create compound clip` → `Mask → Rectangle` → **feather** → soft card edges.
9. Put the words **behind the head**: duplicate the clip → `Auto removal` → mute audio.
10. Cut with **Q** at the syllable changes; `Out → Fade out` on the group tail.

## Sound design
- **Pop / click** on each Pop up landing — one per word, not per caption block.
- **Typewriter tick** if the words arrive fast; drop the pop so they do not fight.
- **Whoosh** only when the whole block moves, never on a single word.
- Keep every hit 3–6 dB under the voice so the words stay readable.

## Traps
- White shadow plus white text = invisible word (the author's own mistake). Check the rim on a light
  frame before you duplicate the style.
- More than one easing per block looks broken; use the same preset on every layer.
- Feather above ~20 on small text blurs the letters themselves.
