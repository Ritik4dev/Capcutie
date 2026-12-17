# Reference breakdown — "Reels vs Carousels vs Stories" (@scalewithhuzaif)

Source: <https://www.instagram.com/reel/DguXJ0qRBkC/> — 42.0 s, 1440×2560 (9:16), 60 fps, AAC stereo.
Local copy: `work/ref_DguXJ0qRBkC.mp4`.

The reel is a talking-head explainer with heavy motion graphics, captions and a dense
sound-effect layer. The style is saved in Coffee as a reference style and as a
studio preset (see the end of this file).

## 1. Beat sheet

| Time | Picture | Caption | Graphic | Sound |
|---|---|---|---|---|
| 0.0–2.4 | Medium shot, head at 28 % height, frame starts zoomed in 1.5× | 2 lines: red "Never Post" / white "Instagram", slam-in 130 ms | iOS "Post" toggle pill with a pink arrow that points at the mic | whoosh-slow-soft |
| 0.58 / 0.92 | Two micro jump cuts on filler words | — | — | none |
| 2.4–6.0 | Slow push in to 1.5×, hold, then pull back to base | — | Three floating glass cards "Reels / Story / Carousel" stack above the head; a white fill wipes across each label | zip-in-soft at each card |
| 6.0–9.6 | Small push in on each badge | "Followers", "Reels", "Carousels" | Two glass badge cards appear left and right of the head: "Reels – Followers", "Carousels – Engagement" | whoosh-medium-soft, swish-soft |
| 9.67 | Hard cut to a full-screen graphic | — | Black grid (thin grey lines, ~4.5 % cells). "Reels" in white 800 weight inside a maroon box with a pink→peach movie icon. Grey arrow below. | whoosh-slow-soft |
| 10.0–17.9 | Static graphic; each bullet pops at 2.1× and settles | — | ":Educational", ":Storytelling", ":Authority" appear one by one, white bold, left aligned | swish-soft, whoosh + pop per bullet |
| 18.08 | White-flash transition, 183 ms, then jump cut at 18.42 | — | — | whoosh-slow-hard |
| 18.4–20.4 | Presenter returns zoomed 1.4×, settles to base by 19.0 | "Secret" (red) / "Weapon" (white), two lines right of the prop | Golden 3D key PNG at chest height, left side | zip-in-soft, one pop per word |
| 20.42 | Hard cut, zoom punch | "It is used for" — one small white line over the chest | — | faller-1s-strong |
| ~25.0 | No cut: a top-half insert panel covers the upper 45 % of the frame. The live shot stays in the lower 55 %. | "Sales focused content" (3 words, pop-in) | Grid panel with three iOS gradient icon tiles: Reels (clapper), Carousels (stack), Story (circle + plus). White titles above, neon green labels "Permanent / Permanent / 24 Hours", grey arrows, white stats "3 - 7 / Week", "2 - 4 / Week", "7 - 14 / Week" | zip-in-soft, faller-1s-strong, snap-in 1.18× |
| 28–40 | Small pushes on every icon; the frame breathes between them | — | Icons build left to right; the stat lines pop after each icon | click-clap-soft, pop-large-out |
| 40.83 | Hard cut to the outro | "That's..." | — | whoosh-medium-soft |
| 41.0–42.0 | Final push in to 1.9×, head at 29 % height | — | — | — |

## 2. How it zooms

Measured with face-width tracking (face width ÷ frame height, 4 samples per second):

- Base size: 0.130. Punch size: 0.198. That is a **1.52× push**.
- Pattern: the frame **pushes in over 0.6–1.5 s, holds, then pulls back over 0.6–1.5 s**.
  It is a breathing zoom, not a hard snap. Example: 0.130 at 2.0 s → 0.198 at 4.0 s → 0.130 at 5.75 s.
- Most pushes start 0–0.3 s after an audio hit. The zoom follows the sound effect.
- Every hard cut lands on a punch-in frame: the new clip opens at ~1.5× and eases out
  (0.199 at 0.0 s, 0.186 at 18.25 s, 0.190 at 41.0 s). This hides the cut.
- Between beats the frame is almost static: 0.130–0.135. There is no slow drift.
- In the graphic sections the zoom is on the artwork, not the camera: the title
  slams in at 2.1× and the icons at 1.18×, then settle with ease-out.
- Ease profile: snap out, smooth settle. No linear moves.

## 3. How the captions work

- 1–3 words per line, at most 2 lines. Median hold about 1.9 s. About 0.66 sound cues per caption.
- Font: heavy geometric sans, white `#FFFFFF`, no outline, soft drop shadow.
  One accent word turns red `#E8402C`.
- Enter animation: slam-in or pop-in, 130–140 ms, overshoot 1.05–1.20×, then settle.
  Section titles use a rise-in over 250 ms.
- Placement: on the chest line of the speaker. When the speaker gestures, the caption
  moves toward the hand (hand_origin). In graphic sections it sits in the empty space.
- The captions never repeat what is already written in the graphic. Short beats:
  "Never Post", "Followers", "Secret Weapon", "It is used for".

## 4. How the graphics engage the speaker

- Props sit in the empty space beside the speaker, at chest height, never over the face.
- The speaker points at the prop (the "Post" toggle at 0–2.4 s, the card stack at 3–6 s),
  and the graphic answers the gesture.
- The three icon tiles are iOS-style gradient squircles with a coloured glow
  (pink, teal, yellow). The green label text carries its own small glow.
- The top-half insert keeps the speaker visible: the graphic takes the empty top area,
  the person keeps the bottom. This is not a split screen of two videos; it is one
  video plus an overlay panel.
- White-flash transition at 18.08 s (183 ms) is the only soft transition in the reel.
  All other changes are hard cuts.

## 5. Sound map

- 51 detected onsets in 42 s: about 1 sound every 0.8 s. Tone is "Playful".
- Cuts: whoosh-slow-hard (white flash), whoosh-slow-soft (graphic entry).
- Cards and icons: zip-in-soft, swish-soft, whoosh-medium-soft, snap.
- Numbers and stats: click-clap-soft, pop-large-out.
- Zoom: move-zoom-in.
- Lock offset: the sound starts about 40 ms before the picture change.
- Every sound is soft and short. No booms, no long risers.
- Speech is never muted. Sounds sit behind the voice at low level.

## 6. Use this style in Coffee

1. **Reference Studio tab → Load** → `Huzaif Reels vs Carousels`.
   The sheet holds 52 observations, 5 caption sub-styles, 21 motion beats and 8 topic slots.
2. **Apply Reference Style to CapCut** writes the captions and the locked SFX to the draft.
   **Apply Master Reel Preset** also writes the zoom beats and the topic slots.
3. **Profile dropdown → "Reels vs Carousels"** loads the same numbers into the panel:
   2 words per caption, 1.6 s max, red highlight `#E8402C`, empty-space placement,
   zoom amount 138 %, snap-out curve, auto pull-back, SFX tone Playful,
   face zoom range 1.05–1.55.

## 7. What Coffee does not make for you

- The grid title card, the floating glass cards, the key PNG and the icon tiles are
  artwork. Coffee writes them as topic slots and can generate a badge PNG
  (`generate_topic_badge_png`), but you still build the layout in CapCut.
- The top-half insert panel and the 3-icon row need manual placement.
- The chair, mic and plant are part of the shoot, not the edit.

## 8. How to test it

```bash
cd C:/Users/ritik_kk99eyc/Downloads/asddf
QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -u tests/verify_studio.py
```

A headless check already applied the style to a throwaway 6 s draft and got
3 captions, 5 sub-styles, 6 zoom beats and 1 SFX. Nothing was checked inside the
Coffee window or inside CapCut.
