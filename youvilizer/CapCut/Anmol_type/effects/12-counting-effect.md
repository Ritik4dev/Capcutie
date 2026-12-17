# Effect 12 — Counting Effect (digit scroll + timeline scroll)

**Source:** `H6nWHe0D36I` · **5:17–7:34**

## Result
Numbers roll to a value like a slot machine (or a column of words scrolls past a window) — the
After Effects "counter" look, done with keyframes and a mask window.

## Where
One **text layer per digit** · transform keyframes · **Compound clip** · `Mask → Rectangle` +
**Feather** · **Motion blur** · for the word version: **Show variable speed animation**.

## Build — A. Digit scroll
1. Number = 3 digits → **3 text clips**.
2. In each: type **0 1 2 3 4 5 6 7 8 9**, **Enter** after each → 10 lines, vertical column.
3. At clip start: transform keyframe with **0** centred. A few frames later: the **final digit**
   centred. Same for every layer.
4. **Stagger** the second keyframes per layer → each digit scrolls at a different speed.
5. Pick a clean font; select all → **compound clip**.
6. `Mask → **Rectangle**` sized to show one digit → **Feather ≈ 30**.
7. **Motion blur ≈ 30**.

## Build — B. Timeline / word scroll
1. One text clip listing values vertically (Jan → Dec), one per line.
2. Start keyframe: first word centred. **~2 s** later: last word centred.
3. `Right-click → **Show variable speed animation**` → edit the **Y-axis graph** for a smooth,
   non-linear scroll.
4. **Compound clip** → `Mask → Rectangle` isolating the visible row → **Feather ≈ 20** → **Motion
   blur**.

## Sound
A click/tick per digit stop, or a riser into the final number.

## Traps
- Without the mask window the whole column is visible → no illusion.
- Feather under 20 leaves a hard edge on the scroll.

---

## Variant — the SRT route (no typing)

**Source:** `ofbpsatr0Mc` "Create Counting Effect in Capcut" · **0:00–0:53**

Typing every number as a clip is the slow way. The author's shortcut:

1. Ask an AI chat (he uses ChatGPT) for an **SRT** whose cues are `1`, `2`, `3` … up to the target
   number.
2. Download the `.srt`.
3. `Text → **Local captions**` → set the caption track aside, then **drop the SRT on the timeline** →
   CapCut builds one caption clip per number.
4. Set the **font** and the **colour** on the whole set.
5. It plays too **slow**, because one second per number is fixed. Select all the caption clips →
   `Right-click → **Create compound clip**` → `**Speed**` → raise it until the count feels right.

Sound: one tick per number, or a riser into the final value (same as the keyframed version above).

Traps:
- Speed the **compound** clip, not each caption, or the numbers drift out of sync with the audio.
- SRT cues must be single values per line — multi-line cues break the counter look.

---

## Related guide
`captions/srt-counter-captions.md` — the same idea used as a styled caption preset (with sound).
