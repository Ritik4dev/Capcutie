# Caption Preset — Word-by-Word Slide Captions (aligned 5-layer sentence)

**Source:** `P3JOrFOSPS0` · **10:16–12:02**

## Look
A sentence assembled from separate word clips that slides in as a unit, each word a couple of frames
behind the previous one. Clean, editorial, the "premium" caption.

## Style spec
| Property | Value |
|---|---|
| Layers | 1 text clip per word (5 max per sentence) |
| Alignment | element-align buttons → one line, even spacing |
| Keyframes | **all on the same frame** |
| Easing | **Quad Out**, per layer |
| Entry | `Animations → In → Fade in` |
| Stagger | 2–3 frames between words |

## Build
1. Build the words as separate layers; align; check spacing.
2. Add **transform keyframes on all five at the same frame**.
3. Step back → move them off-frame together.
4. **Quad Out** on *each* keyframe (right-click → Show all presets).
5. Trim each clip's start 2–3 frames apart → the stagger.
6. Fade in all five.

## Sound design
- One short **swish** for the whole line (not per word).
- For hooks only: a soft **click** per word, same sample, same level.

## Traps
- Keyframes on different frames = wobble.
- Easing only on the first layer = one smooth word, four snapping ones.
