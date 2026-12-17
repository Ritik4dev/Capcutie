# Effect 06 — Flicker Text (strobe opacity)

**Source:** `rfS9nA2RmJA` · **16:58–19:27**

## Result
Letters strobe on and off for a few frames like a neon sign/broken light, then hold — used on
single words and on hashtags.

## Where
Text clip **split** (shortcut **C**) · `Basic → Opacity` · `Compound clip` · `Mask → Split` +
**Feather**.

## Build
1. Type the word; pick a display font; **Character size −1**; place it.
2. With the playhead on the text clip, use **←/→** to step **one frame**; **split (C)**. Make
   **3–4 cuts**, one frame apart, at the start.
3. Select cut **2** and **4** → **Opacity → ~20–30**. Cuts 1/3 stay at 100 → the strobe.
4. **Right-click → Create compound clip** of the flicker group.
5. On the compound: **Mask → Split** → **Feather ↑** so the strobe edge is soft.
6. Place the *main* text on top; for a hashtag variant, compound it again and increase the split
   feather for a light-leak edge.

## Sound
Anything with a **crackle/electric buzz** under the strobe, muted the instant the word holds.

## Traps
- Cuts must be 1 frame — 2+ frames reads as a blink, not a flicker.
- Opacity 0 kills the shape; 20–30 keeps the letterform legible between flashes.
