# Rolling Text / Counter Animation ("2026" odometer)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/ky1Kvi1LDBI |
| **ID** `ky1Kvi1LDBI` · **2:47** · difficulty: medium–hard |
| **Files** `CapCut/_raw/ky1Kvi1LDBI.*` · `CapCut/_frames/ky1Kvi1LDBI/sheet_1.jpg` |

## Effect
A digit strip (`1234567890`) scrolling vertically behind a window, so numbers roll like a
slot machine and land on "2026". Same trick makes rolling words (year counters, lyric
rolls).

## Steps
1. **Canvas** — 1080p, 9:16. Add a black (or fireworks) background clip.
2. **The strip** — **Text → Add text**. Press Enter after every digit so you get one
   vertical column `1 2 3 4 5 6 7 8 9 0` with **Line spacing** tightened.
3. **Font** — **Fonts** tab: *SYSTEM, ELEGANT, WARGO, SPORTSANS, NOSIFER-RO, EVANGEL,
   MODERN, Elliest, CC-MODERN, JOVIRAL, MEMEAPS, Rubik, Worn Print, ETHNOCENTRIC, ZAP,
   HEAVEN, Nicola Cockin, MEDIEVALIC, BANGERS*. Use a heavy grotesque (BANGERS / Rubik).
4. **Size** — drag till one digit is ~35–40 % of frame height. The column is now taller
   than the screen.
5. **Mask window** — **Text → Style → Background** off; instead put the strip inside a
   **Mask** (linear) or place a black strip over the top and bottom so only one digit is
   visible (the short does the strip-behind-crop method).
6. **Keyframes on Position** — 0 s: the strip sits so `3` is in the window; end: the strip
   moves up so `2 0 2 6` lands. Add **2–3 keyframes** with a slight overshoot for the
   "settle" feel.
7. **Multiple digits** — duplicate the text strip 3 times, offset each by one digit width,
   and stagger their keyframe end times slightly so digits land one after another.
8. **Animations** — the panel's **In / Out / Loop / Combo** tabs also offer *Tracking*,
   *Auto split*, *Layers*, *Multi-select* for advanced control.
9. **3D finish (optional)** — the final look uses a tubular 3D font / **Effects → 3D**
   preset, plus **Draw** (Brush: *Basic / Pattern*, Size / Hardness / Opacity) for a
   hand-drawn sparkle.

## Numbers
| Setting | Value |
|---|---|
| Digit height | 35–40 % of frame |
| Keyframe count | 2–3 per strip |
| Strip length | all 10 digits |
| Export | 1080p 30 fps |

## Traps
- Using one text block with real line breaks but normal line spacing → two digits show.
- Keyframing Scale instead of Position → the numbers grow instead of rolling.
- Forgetting to keyframe the strip's **end** position exactly on the beat; the roll must
  stop dead, not ease out for a second.
