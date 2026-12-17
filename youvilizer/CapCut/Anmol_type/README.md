# @Anmol_type — CapCut effect & caption library

Built from the channel's own narration (auto-caption transcripts of every video) rather than from
guessing at silent frames. Each video teaches several effects, so this folder is organised **by
effect and by caption preset**, not by video.

- `effects/` — one file per effect, with the exact panel path, the numbers the author used, sound
  design and the traps he points out.
- `captions/` — one file per reusable caption preset (style spec + timing + sound design).
- `reference/` — capability references (the Shapes tool).
- `_raw/` — downloaded video (480p, for frame sheets).
- `_meta/transcript/<id>.txt` — full timestamped transcript of each video.
- `_frames/<id>/sheet_1.jpg`, `sheet_2.jpg` — contact sheets.
- `_meta/ocr/<id>.txt` — OCR of burned-in captions / panel names.

## Effects

| # | File | Effect | Source (timecode) |
|---|---|---|---|
| 01 | `01-stacked-typography-lockup.md` | 3-font typographic lockup + studio shadow + blur-glow | rfS9nA2RmJA (0:33) |
| 02 | `02-text-behind-person.md` | Text behind subject (2 methods) | rfS9nA2RmJA (4:50) |
| 03 | `03-text-match-cut.md` | Text match cut across a cut | rfS9nA2RmJA (8:12) |
| 04 | `04-slide-up-blur-text.md` | Slide-up/down blur text stack | rfS9nA2RmJA (12:25) |
| 05 | `05-stretch-text-squeeze.md` | Stretch/squeeze text | rfS9nA2RmJA (15:41) |
| 06 | `06-flicker-text.md` | Opacity-strobe flicker text | rfS9nA2RmJA (16:58) |
| 07 | `07-crazy-text-movement-loop.md` | Loop/tremble text movement | rfS9nA2RmJA (19:27) |
| 08 | `08-colour-isolation-hsl.md` | Colour isolation via HSL | H6nWHe0D36I (0:26) |
| 09 | `09-light-sweep-curves-mask.md` | Light sweep (curves + mirror mask) | H6nWHe0D36I (1:04) |
| 10 | `10-spotlight-mask-text.md` | Spotlight mask on text | H6nWHe0D36I (2:14) |
| 11 | `11-documentary-match-cut.md` | Documentary match cut | H6nWHe0D36I (3:13) |
| 12 | `12-counting-effect.md` | Digit scroll + word scroll counter | H6nWHe0D36I (5:17) |
| 13 | `13-timer-ring-countdown.md` | Timer ring countdown | H6nWHe0D36I (7:34) |
| 14 | `14-cinematic-title-intro.md` | Cinematic 3D title + film-strip mask | H6nWHe0D36I (9:07) |
| 15 | `15-object-inside-text.md` | Object inside text (chroma keyed compound) | fYaZjvynq6k (3:50) |
| 16 | `16-fake-drop-shadow-png.md` | Fake drop shadow for a PNG | fYaZjvynq6k (7:05) |
| 17 | `17-morphing-shape.md` | Shape morph (circle → card) | fYaZjvynq6k (9:52) |
| 18 | `18-fake-glass-card.md` | Frosted glass card over footage | fYaZjvynq6k (15:13) |
| 19 | `19-png-slide-voiceover-frame.md` | Voice-over PNG talking-point frame | 4-JVYjTx5Bk (1:00) |
| 20 | `20-layered-outline-text-reveal.md` | Layered outline text + slot reveal | 4-JVYjTx5Bk (10:44) |
| 21 | `21-sliding-card-frame.md` | Whole-layout sliding card frame | 4-JVYjTx5Bk (15:43) |
| 22 | `22-png-match-cut.md` | PNG match cut (object morph) | 4Cg0UMIC-HY (0:55) |
| 23 | `23-srt-number-counter.md` | SRT-generated number counter | 4Cg0UMIC-HY (3:24) |
| 24 | `24-glassy-card-sheen.md` | Glassy card + moving sheen | 4Cg0UMIC-HY (7:19) |
| 25 | `25-three-step-motion-graphic.md` | Three-step pills graphic | 933Byw51Ss4 (18:58) |
| 26 | `26-floating-object.md` | Floating object (pendulum / keyframes) | P3JOrFOSPS0 (1:58) |
| 27 | `27-gradient-multi-colour-text.md` | 2–3 colour gradient text | P3JOrFOSPS0 (3:58) |
| 28 | `28-cinematic-chroma-title.md` | Cinematic chroma-key title | P3JOrFOSPS0 (5:16) |
| 29 | `29-moving-border-frame.md` | Moving border frame | P3JOrFOSPS0 (7:50) |
| 30 | `30-staggered-word-slide.md` | Staggered word-slide sentence | P3JOrFOSPS0 (10:16) |
| 31 | `31-blink-glitch-text.md` | Blink/glitch text (frame cuts) | P3JOrFOSPS0 (12:02) |
| 32 | `32-shine-sweep-text.md` | Shine sweep across text | P3JOrFOSPS0 (12:40) |
| 33 | `33-brain-modes-motion-graphic.md` | Text-as-background + brain motion graphic | hqvqdvU3bjM |

## Caption presets

| File | Preset | Source |
|---|---|---|
| `captions/colour-shutter-captions.md` | Colour block sweeping per syllable, shutter/click SFX | rfS9nA2RmJA (20:51) |
| `captions/highlighter-wipe-captions.md` | White highlighter bar wipe, marker SFX | fYaZjvynq6k (13:09) |
| `captions/documentary-highlight-captions.md` | Yellow highlight over screenshots, tick per cut | H6nWHe0D36I (3:13) |
| `captions/layered-outline-captions.md` | Doubled outline text with slot reveal | 4-JVYjTx5Bk (10:44) |
| `captions/neon-glow-captions.md` | Chroma-keyed plate + scale punch + glow | P3JOrFOSPS0 (5:16) |
| `captions/multicolour-split-captions.md` | 2–3 colour bands in one word | P3JOrFOSPS0 (3:58) |
| `captions/word-by-word-slide-captions.md` | Aligned 5-layer word-by-word sentence | P3JOrFOSPS0 (10:16) |
| `captions/srt-counter-captions.md` | AI-generated SRT → speed-compressed counter | 4Cg0UMIC-HY (3:24) |
| `captions/pop-in-shadow-captions.md` | Pop-in words, white rim + black depth, behind the head | Y5Zp6ag-Ogw (5:28, 21:46) |

## Reference
- `reference/shapes-tool-complete.md` — the Shapes tool (hidden inside Stickers): 8 shapes,
  transform/alignment, fill/gradient/preset swatches, dashed & dotted strokes, corner radius,
  shadow (no blur), texture (≤ 800×800), line caps/arrows, custom pen tool.
- `reference/compound-clip-power.md` — what compound clip really unlocks (blend, speed, animation
  and effects on a whole group, nesting, masks on text, clean timelines; **Alt+G**).
- `reference/capcut-pc-interface.md` — the four columns, player quality and ratio, every timeline
  tool, every inspector section, and the settings that decide whether CapCut runs smoothly
  (linkage off, GPU on, proxy on, auto-update off). From 96BIYLrBEag.
- `reference/three-step-edit-process.md` — attention → relatability → finishing, the framework behind
  the hook effects. From 4Xky5zT_j_w.

## Panels the whole channel relies on
`Stickers → Shapes` · `Text → Basic / Shadow / Glow / Stroke` · **compound clip** (every effect
needs one) · `Mask → Split / Rectangle / Mirror / Circle / Film strip` + Feather + Invert ·
`Cutout → Auto removal / Chroma key` · `Adjust → Curves / HSL / Apply to all` ·
`Effects → Blur / Motion blur / Cinematic 3D / Play Pendulum` · keyframe presets **Cubic Out · Quad
Out · Ease · Circular Ease · Rebound Out · Rewind Out** · `Captions → Local captions` (SRT import) ·
`Animations → In / Out / Loop / Spring / Flicker / Squeeze / Slide Up / Blur fade in` · `Audio →
Sound effects / Beats → Auto-generate`.

## Method & limits
- Narration comes from **YouTube auto-captions** (the channel has no manual subs). Numbers in the
  guides (mask sizes, feather values, curve presets, speeds) are quoted from what the author says
  while doing it, so a few are spoken approximations ("around 15", "-455°").
- Effects were written from the spoken walkthrough, cross-checked against frame sheets where the
  panel is visible. Docs do not claim to reproduce the final look pixel-for-pixel.
- Transcripts, frame sheets and OCR for the whole channel are kept so further guides can be written
  without re-downloading.

## Effects — added from the instructional shorts

| # | File | Effect | Source |
|---|---|---|---|
| 34 | `34-png-shine-sweep.md` | Shine band sweeping across a PNG / logo | z2k3q9WD5d0 |
| 35 | `35-outline-shine-rotate.md` | Shine rotating around a PNG outline | UTbaSiLS1nA |
| 36 | `36-moving-gradient-background.md` | Moving gradient background from oversized text | 0H70oPNHCN8 / DBtPJS0asY0 |
| 37 | `37-crazy-frame-layout-motion-blur.md` | Premium frame layout + motion blur (shapes, SRT, corner PNGs) | bDLg4FnoDjE |
| 38 | `38-intentional-zoom-hook.md` | Aimed, eased zoom hook with matched whoosh | 5dVVEvJe4Oo |
| 39 | `39-shadow-outline-gradient-text.md` | White shadow outline + gradient-filled text | LFERi8_wONk |
| 40 | `40-designer-box-hook-frame.md` | Designer box hook: textures + plant + rimmed words + 3D push | Y5Zp6ag-Ogw (1:59) |
| 41 | `41-full-frame-circle-hook.md` | Full-frame circle hook: rings, rotating PNGs, text behind the head | Y5Zp6ag-Ogw (13:09) |
| 42 | `42-circle-to-logo-morph-hook.md` | Circle-to-logo morph hook (profile card → brand) | Y5Zp6ag-Ogw (29:03) |
| 43 | `43-blur-instead-of-glow.md` | Blur copy instead of Glow when the Glow panel fails | Y5Zp6ag-Ogw (20:29) |
| 44 | `44-360-character-spin.md` | 360° character spin from a PNG turnaround | TILLIn31CHc / EB-I8Ya9-aE (frames + captions) |

Effect 12 (counting) also gained an **SRT variant** from `ofbpsatr0Mc`, and effect 02 covers the
`Q`-trim variant from `JXO4kDBjH8k`.

## Reference — added

- `reference/keyframe-smoothing.md` — how to stop animation looking cheap (stretch + Cubic/Quad Out,
  and why *not* `Show variable speed animation`). From 8sCpDwup4dc, E7ftvRZ5K_8.
- `reference/finishing-checklist.md` — the 50 / 40 / 10 runtime split and the three finishing passes
  (transitions on the right frame, zoom in/out, risers). From 4rHYfFW3Edc.
- `reference/asset-and-sfx-sources.md` — where the elements, free SFX and ideas come from, plus the
  three features the author says he will not edit without. From UrdTCE9GlK4, EgsAWBrAzyM.

## Status
- Videos indexed: **35** (15 long-form + 20 instructional shorts) · media downloaded: **35/35**
  (480p video-only, ~440 MB) · transcripts: **32 of 35** (the other three have no subtitle track) ·
  frame sheets: **35** · OCR: **5** shorts.
- Guides written: **44 effects**, **9 caption presets**, **7 reference**.
- Covered: **14 of 15** long-form videos (rfS9nA2RmJA, H6nWHe0D36I, fYaZjvynq6k, 4-JVYjTx5Bk,
  4Cg0UMIC-HY, P3JOrFOSPS0, 933Byw51Ss4, hqvqdvU3bjM, i3pU95Lr6Io, UrdTCE9GlK4, 4rHYfFW3Edc,
  Y5Zp6ag-Ogw, 96BIYLrBEag, 4Xky5zT_j_w; the 15th, `gv2BoAiQrig`, holds no effects) and **13 shorts** (z2k3q9WD5d0, UTbaSiLS1nA,
  0H70oPNHCN8, DBtPJS0asY0, ofbpsatr0Mc, bDLg4FnoDjE, 5dVVEvJe4Oo, LFERi8_wONk, 8sCpDwup4dc,
  E7ftvRZ5K_8, EgsAWBrAzyM, TILLIn31CHc, EB-I8Ya9-aE).
- **Every video with usable words is now covered.** The three long videos are done: `Y5Zp6ag-Ogw` →
  Effects 40–43 + the pop-in caption preset; `96BIYLrBEag` → `reference/capcut-pc-interface.md`;
  `4Xky5zT_j_w` → `reference/three-step-edit-process.md` (no effects in it).
- **No guide possible, checked twice:** `TILLIn31CHc` and `OXDOtIRZthc` have **no subtitle track at
  all** (yt-dlp: "There are no subtitles for the requested languages"); `W3GMU8VFIis`, `EB-I8Ya9-aE`,
  `GRqdK-Q44JY`, `YJuyeBnuBrM` and `d7XNRM0dSI0` have **one-line or music-only audio** —
  re-downloaded this session, still no speech. Their frame sheets were OCR'd instead: `TILLIn31CHc` and
  `EB-I8Ya9-aE` gave the 360° character technique (Effect 44), `W3GMU8VFIis` gave the SFX name list
  (added to `reference/asset-and-sfx-sources.md`), `OXDOtIRZthc` and `d7XNRM0dSI0` show only title
  cards, so they carry no guide. `oeNuc4tcAZ4` still has an unrelated auto-caption track.
- OCR now exists for this channel in `_meta/ocr/` (5 files). The Reelmastery OCR corpus lives in
  `CapCut/_meta/ocr/` (149 files) and is unaffected.
- `gv2BoAiQrig` contains no effects (a learning-system video) — no guide by design.
