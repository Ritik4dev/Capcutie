# Cinematic Rotating Photo Intro

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/js4IWYPnJjw · **1:06** |
| **Files** | `_raw/js4IWYPnJjw.*` · `_frames/js4IWYPnJjw/sheet_1.jpg` · `_meta/ocr/js4IWYPnJjw.txt` |

## What it does
A photo fades in rotated and slightly oversized, holds, then fades out — the "opening title"
beat for a cinematic reel. Built with **Split → Rotate → Cover → Opacity keyframes**.

## Burned-in captions from the recording
> FIRST DO A · SECONDS THEN FRAME · ONE AT THE · TO THE BEGINNING · ROTATE THE PHOTO · MAKE ·
> BIG ENOUGH TO HAVE · COVER THEN FRAME · MIDDLE OF THE · THE FIRST AND · MAKE THE OPACITY ·
> BEAUTIFULLY FEED IN · AND FEED OUT · IDEA, SO I · TOOK THE PICTURE · PLACED IN THE

## Steps
1. Photo clip of ~5–6 s on the main track ("first do a … seconds").
2. **Split** off the opening frame (**"then frame one at the… to the beginning"**) so the
   still exists on its own at the start.
3. **Rotate the photo** slightly (5–15°).
4. **Make it big enough** so the rotated frame still covers the canvas → **Cover**.
5. Put a **black frame / background** behind it (**middle of the…**), so the rotation edges
   never show.
6. **Make the opacity feed in and out** — keyframe **Opacity 0 → 100 → 0** at the start and
   end of the intro.
7. The picture is then **placed in the** timeline as an overlay so the rest of the edit
   continues under it.

## Numbers
| Setting | Value |
|---|---|
| Rotation | 5–15° |
| Scale | large enough for **Cover** |
| Opacity | 0 → 100 → 0 |
| Intro length | 1–2 s |

## Traps
- Rotating a non-covered photo shows black corners; use **Cover** and scale up.
- Opacity fade without rotation looks like a plain dissolve — both together is the look.
