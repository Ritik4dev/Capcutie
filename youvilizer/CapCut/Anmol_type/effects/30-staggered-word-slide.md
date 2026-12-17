# Effect 30 — Staggered Word Slide (5 text layers, one sentence)

**Source:** `P3JOrFOSPS0` · **10:16–12:02**

## Result
A sentence built from 5 separate text clips slides in as a block, each word slightly behind the
last — the "smooth caption sentence" everyone struggles with.

## Where
5 text layers · **alignment** buttons · keyframes on every layer **at the same frame** ·
**Show all preset → Quad Out** · `Animations → In → Fade in`.

## Build
1. `Text` → word 1 → **Alt+drag** to duplicate ×4 → type the other words.
2. Select all → **align** them into one line (use the element-align buttons, not the mouse).
3. Fine-tune spacing so the words read as a sentence.
4. On **each** layer add a **transform keyframe at the exact same frame** (all keyframes visible in
   a row).
5. Go **backwards** in the timeline → select all → move them off-frame (the direction you want them
   to arrive from).
6. **Right-click each keyframe → Show all presets → Quad Out** (do it per layer; a single click only
   affects one).
7. They now arrive together — to stagger: trim each clip's start by 2–3 frames, first word first.
8. `Animations → **Fade in**` on all 5 to soften the arrival.

## Sound
One soft swish, or nothing; word-by-word clicks only if it's a hook.

## Traps
- Keyframes must be on the same frame or the sentence wobbles.
- Quad Out on only the first layer = that word arrives smooth, the rest snap.
