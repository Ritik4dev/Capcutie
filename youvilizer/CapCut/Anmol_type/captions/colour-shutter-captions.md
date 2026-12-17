# Caption Preset — Colour Shutter Captions

**Source:** `rfS9nA2RmJA` · **20:51–23:36**

## Result
Karaoke-style captions where a **colour block** sweeps across the word on each syllable, snapped by
a **shutter/click** sound. This is the preset the video builds live.

## Where
`Text → Add text` · **Basic** (font weight, character size, opacity) · **Glow** · **Shadow /
Background** · `Stickers` · audio **Speed** for the SFX.

## Style spec
| Property | Value |
|---|---|
| Font | bold/heavy sans |
| Character size | **−1** (tight) |
| Case | as spoken, short lines |
| Fill | white; accent word filled with the brand colour |
| Glow | low (or none, if the plate is bright) |
| Background | text-sticker **Background** at **Opacity ≈ 20–35** |
| Layout | one or two words per frame, centred, lower-middle |

## Build
1. Type the line; font bold; **Character size −1**; **Size ↑** to fill the safe area.
2. Duplicate the text clip → on the copy **delete the text** and keep the *box* → colour it → this
   is the sweeping colour block.
3. Animate the block: keyframe **Position** so it travels **left → right** across the word on each
   syllable. Cut the block clip per syllable so it "jumps" instead of gliding.
4. Add **Glow** to the text (subtle) and a **Shadow/Background** at low opacity for legibility.
5. Keep the cut rhythm fast: **don't** slow-mo the text — slow the *sound* instead.

## Sound (this is what sells it)
1. Get a **shutter/click** SFX.
2. `Audio → Speed` → change the speed of the SFX clip so it tightens; default-speed shutter sounds
   "weird".
3. **Duplicate** the SFX and place one copy on every colour sweep, one by one.
4. Music bed under it; leave 2–3 dB of headroom for the clicks.

## Traps
- Colour block behind text needs low opacity or the word disappears.
- Clicks must land on the sweep frame, not the word frame.
