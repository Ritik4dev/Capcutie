# Effect 32 — Shine Sweep Across Text (film-strip mask)

**Source:** `P3JOrFOSPS0` · **12:40–13:37**

## Result
A highlight runs across a word like light off a metal surface — the "shine" text effect, done with a
duplicated text layer and one moving mask.

## Where
Text ×2 · **Blend/Opacity** · **Compound clip** · `Mask → **Film strip**` + **Feather** ·
keyframes + **Cubic Out**.

## Build
1. `Text` → the word → size it.
2. **Alt+drag** to duplicate the text → **right-click → Create compound clip** on the *first* copy.
3. Select the first layer → **Blend/Opacity → 30 %** (this is the dull base).
4. Select the second layer → `Video → Mask → **Film strip**` → size it to a narrow band → place it
   at the **left** edge of the word → **Feather ↑**.
5. Keyframe the mask position at the start frame.
6. Move ahead → drag the mask across the word to the right edge.
7. **Right-click keyframe → Show presets → Cubic Out** → then shorten the keyframe gap (it's too
   slow by default).
8. Optional: raise the shine layer's **glow** so the band reads brighter than the text.

## Sound
A *ting / shimmer* on the pass; a soft one, low in the mix.

## Traps
- Feather too low shows a hard rectangle travelling across the letters.
- Sweep duration above ~0.6 s stops reading as light and starts reading as a wipe.
