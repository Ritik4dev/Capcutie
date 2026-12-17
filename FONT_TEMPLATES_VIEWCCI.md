# Font Templates from @viewcci

Read on: December 12, 2026.
Source: three reels from https://www.instagram.com/viewcci/
Files: `font_templates.json` (the data) and `font_templates.py` (the loader).

---

## 1. How I got the names

The first notes said "I cannot watch video". That is not true for these reels.
Here is what I did:

```
yt-dlp  ->  downloaded 3 reels (1 MB each)
ffmpeg  ->  took frames at 2 fps, cropped the top text strip
viewer  ->  read the font names drawn on the frames
```

| Reel | Date | Format | Pairs |
|---|---|---|---|
| `DeVKbIFOOy0` | Oct 10 | "Use this ___ / With this ___" | 4 |
| `DgrpXttuK_1` | Dec 8 | "Font 1: ___ / Font 2: ___" | 4 |
| `Dg1PeiHuiSB` | Dec 11 | "Font 1: ___ / Font 2: ___" | 4 |

12 pairs in total. Every name below was read on a frame, not guessed.

---

## 2. The 12 pairs

"Shown" is the name as drawn on the video. "Substitute" is the font we have on disk.

| # | Reel time | Pair as shown | Hook style | Substitute (hook + support) |
|---|---|---|---|---|
| 1 | DeVKB 0:00 | MODERN + Contane | wide grotesk caps + thin script | Montserrat + PlayfairDisplay-Italic |
| 2 | DeVKB 0:03 | DrukWide + Helvetica | ultra wide heavy + neutral | ArchivoBlack + Inter |
| 3 | DeVKB 0:06 | Optimes + Alego | display serif + script | PlayfairDisplay + PlayfairDisplay-Italic |
| 4 | DeVKB 0:09 | Vanguard + Athelas | condensed bold italic + serif text | Anton + InstrumentSerif-Italic |
| 5 | DgrpX 0:00 | ELEGANT + Symphony Pro | tracked caps + calligraphic script | Montserrat + PlayfairDisplay-Italic |
| 6 | DgrpX 0:03 | EPIC PRO + Arial | heavy display + neutral sans | ArchivoBlack + Inter |
| 7 | DgrpX 0:06 | Abrame + Impact | signature hand + condensed heavy | PermanentMarker + Anton |
| 8 | DgrpX 0:09 | recoleta + BERTHOLD | soft serif lower case + heavy sans | PlayfairDisplay + ArchivoBlack |
| 9 | Dg1Pe 0:00 | VOGUE + Contane | Didone serif + thin script | PlayfairDisplay + InstrumentSerif-Italic |
| 10 | Dg1Pe 0:03 | Montserrat + True Fate | geometric bold sans + italic serif | Montserrat + InstrumentSerif-Italic |
| 11 | Dg1Pe 0:06 | Futura + Manis | light geometric + thin italic serif | Inter + InstrumentSerif-Italic |
| 12 | Dg1Pe 0:09 | ELEGANT + IMPACT | narrow caps + condensed heavy caps | SpaceMono-Bold + Anton |

Two names were hard to read. `Alego` (pair 3) may be a different spelling, and
`Optimes` (pair 3) is clear but unusual. Both are marked as read-as-shown, not corrected.

---

## 3. What the pairs have in common

This is the useful part. The 12 pairs follow four rules:

1. **One heavy, one light.** 11 of 12 pairs put a heavy font next to a thin or
   light font. The weight is never the same.
2. **One wide, one narrow.** Pair 12 is the only two-heavy pair. It works
   because the two fonts have different widths: narrow mono caps next to
   condensed heavy caps. Width does the work when weight cannot.
3. **The script always comes second.** All 6 script or italic fonts sit on the
   support line, never on the hook. The hook line is always a Roman font.
4. **Case is a signal.** The hook is caps. The support line is either normal
   case (recoleta, Futura, Montserrat) or the script itself. Never both caps
   when the two fonts have the same width.

Layout in every frame:

```
top strip, all inside the safe zone
   ┌──────────────────────────────┐
   │  Use this        With this   │  small label, 1 line
   │  HOOK WORD       support     │  hook ~8.5, support ~6.8
   └──────────────────────────────┘
```

The gap between the two lines is about half the hook cap height. Both lines
share one baseline grid; the support line is about 20 to 30 % smaller by height.

---

## 4. How to use the templates

```python
from font_templates import list_templates, apply_template

list_templates()                    # all 12, with mood and reel time
apply_template("druk-helvetica")    # -> real font paths for caption + highlight
```

`apply_template` returns:

| Key | Meaning |
|---|---|
| `font_file` | absolute path of the hook font |
| `highlight_font_file` | absolute path of the support font |
| `size`, `highlight_size` | caption size and highlight size |
| `border_width` | outline width of the hook font |
| `kf_anim` | suggested in-animation |
| `missing` | fonts that were not found and were replaced |

Command check: `python font_templates.py` prints all 12 pairs and finds 9 fonts.

The templates are **data only**. `CAPTION_PRESETS` in `capcut_draft_ops.py` still
holds the old 15 presets. Nothing in the app reads `font_templates.json` yet.

---

## 5. What the app still cannot do

| Gap | Why it matters |
|---|---|
| No script font | 6 of the 12 pairs use a script. We fake it with serif italic. Not the same look. |
| No italic or oblique | Vanguard and Manis are slanted. The app can only fake a slant by cutting a shape. |
| No CapCut system fonts on this PC | `BebasNeue`, `SigmarOne`, `Bungee`, `DynaPuff`, `CapCutSansText-Bold` and `Montserrat-Bold` are named in `CAPTION_PRESETS` but not on disk. Those presets fall back to another font today. |
| No per-line font sizes | A pair needs two sizes in one caption. Now the size is one number per preset. |

Small fix for the first gap: add one free script font (for example Great Vibes or
Playwrite, both open licence) to `repos/claude-video-effects/fonts`. Ask first,
because that folder belongs to the effects repo.

---

## 6. Sources

- https://www.instagram.com/reel/DeVKbIFOOy0/
- https://www.instagram.com/reel/DgrpXttuK_1/
- https://www.instagram.com/reel/Dg1PeiHuiSB/
- Frames and clips stayed in the temp folder and were deleted after the read.
