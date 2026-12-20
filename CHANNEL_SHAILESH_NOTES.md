# SHAILESH TUTORIALS — channel notes (CapCut tutorials)

Channel: [https://www.youtube.com/@ShaileshTutorials](https://www.youtube.com/@ShaileshTutorials) · Analysis date: 2026-12-17 · Companion files: `SHAILESH_CAPCUT_TUTORIALS.md`, `shailesh_tutorials.json`

All 569 channel videos (including non-CapCut titles) are scored and analysed in `SHAILESH_ALL_VIDEOS_ANALYSIS.md` and `shailesh_all_videos_analysis.json`.

## 0. Short version

- SHAILESH TUTORIALS is an Indian Hindi/Hinglish YouTube channel with **569 videos**, **39,222,269 views** and about **187K subscribers**, joined **2020-10-04**.
- **211 videos have "CapCut" in the title** (date range 2021-06-30 to 2026-12-14). All 211 are mapped here to **14 tutorial families**; **T0 Core beat sync** is the shared base method, so 15 tutorials total.
- Biggest families: **Trend/celebrity edits 37**, **Smooth transitions 34**, **Lyrics reels 26**, **Bike/car VFX 21**, **Template edits 18**, **Velocity/speed ramp 15**, **Glow/color/quality 13**.
- Content is almost all **vertical 9:16 reels** made on **CapCut mobile**, with Hindi songs/lyrics, slow-motion beat cuts, cutout overlays, glow/HDR and CapCut Templates. Extra tools seen: PicsArt, Chrome, Play Store fonts, VPN, Google Flow AI.
- Data covers **210/211 auto-caption transcripts** (1 video has no auto captions; transcribed locally with Whisper when available). No frame-by-frame visual analysis was done, so visual-only settings can be missing.
- Every video's exact spoken numbers and step plan are in `SHAILESH_CAPCUT_TUTORIALS.md`; machine-readable JSON in `shailesh_tutorials.json`.

## 1. Channel facts and method

| Item | Value |
|---|---|
| Channel name | SHAILESH TUTORIALS |
| Handle / URL | @ShaileshTutorials — https://www.youtube.com/@ShaileshTutorials |
| Country / joined | India / 2020-10-04 |
| Subscribers (display) | ~187K |
| Total videos on channel | 569 (plus 0 Shorts-tab items in the videos/playlists scan) |
| Total channel views | 39,222,269 |
| Playlists | 18 |
| Videos with "CapCut" in title | 211 |
| Language | Hindi / Hinglish (Devanagari auto-captions) |
| Format | Vertical 9:16 Instagram/YouTube Reels, 1080p / 2K / 4K, 30 / 60 fps |

**Method (how this was built):**

1. Listed the channel videos tab with `yt-dlp` flat playlist → 569 rows. Only titles were scanned for the remaining 358 videos.
2. Selected every video whose title contains "CapCut" (case-insensitive) → 211 videos. Downloaded per-video metadata (upload date, duration, views, likes, description).
3. Downloaded YouTube auto-captions (Hindi `hi-orig` mostly, 4 English `en-orig`) for 210/211 videos, converted VTT to timestamped text, and transcribed the one uncaptioned video with local faster-whisper (`base`).
4. Read exemplar transcripts in full/part, extracted numeric snippets from every transcript, and grouped all 211 videos into 14 families by title + transcript terms.
5. Wrote 15 tutorials (T0 + 14) with exact values, steps, machine plans, checks and mistakes. All 211 IDs appear exactly once in `videos[]` of the JSON.

**Source tags used in tutorials:**

- `S:<id>` — value/step was spoken or shown in that video's transcript.
- `C:<id>` — CapCut UI name read from auto-captions; spelling may be garbled.
- `R` — recommended starting value from this analysis, not from the video.
- `V` — verify the label in your CapCut version/region.

## 2. All 211 CapCut-titled videos

Sorted by upload date (oldest first). "Tutorial" links to the section anchor in `SHAILESH_CAPCUT_TUTORIALS.md`. Transcript column: `auto` = YouTube auto-captions, `whisper` = local Whisper, `none` = no transcript.

| # | Date | Len | Views | Tutorial | Transcript | Title (video ID) |
|---:|---|---:|---:|---|---|---|
| 1 | 2021-06-30 | 7:59 | 128 | [T3](#t3) | auto | [How To Make 3D Photo Zoom Effect Reels \| 3D Zoom Effect Capcut Tutorial \| Reel New Trend](https://www.youtube.com/watch?v=4Jn5gHiG4Lw) `4Jn5gHiG4Lw` |
| 2 | 2022-02-19 | 3:36 | 407 | [T3](#t3) | auto | [Face Off Song Trending Reels Editing \| Capcut 3D Zoom Pro Effect Reels Video Editing Tutorial](https://www.youtube.com/watch?v=snLl-zFjc1g) `snLl-zFjc1g` |
| 3 | 2022-06-12 | 3:22 | 9,358 | [T9](#t9) | auto | [3D Camera SHAKE EFFECT Tutorial \| Capcut Letest Video Editing \| Instagram Reels Trending Tutorial](https://www.youtube.com/watch?v=IZ0-9Zw_FHw) `IZ0-9Zw_FHw` |
| 4 | 2022-07-27 | 3:31 | 1,032 | [T13](#t13) | auto | [VIDEO BACKGROUND BLUR KAISE KARE!! \| HOW TO BLUR VIDEO BACKGROUND IN ANDROID \| Capcut App Editing](https://www.youtube.com/watch?v=5nn6_t032IE) `5nn6_t032IE` |
| 5 | 2022-10-02 | 6:22 | 4,193 | [T1](#t1) | auto | [KADDU KATEGA TRENDING REELS TUTORIAL🔥 \| HOW TO MAKE AUTO VELOCITY VIDEO EDITING IN CAPCUT APP](https://www.youtube.com/watch?v=WaJMO_mcWNw) `WaJMO_mcWNw` |
| 6 | 2022-10-12 | 5:46 | 2,910 | [T12](#t12) | auto | [HELLO DARLING TRENDING REELS VIDEO EDITING \| zahidkhann__ Viral Reels Video Editing \| Capcut 🔥](https://www.youtube.com/watch?v=KOubJi44EDM) `KOubJi44EDM` |
| 7 | 2022-10-20 | 5:06 | 1,671 | [T7](#t7) | auto | [HOW TO ADD TEXT BEHIND THE PERSON IN CAPCUT [HINDI] \| Capcut Tutorial](https://www.youtube.com/watch?v=QDTipCSteY0) `QDTipCSteY0` |
| 8 | 2022-11-06 | 6:50 | 1,793 | [T12](#t12) | auto | [Bota a Mao No Chao New Trending Reels Editing \| xxxtantacion Viral Reels Video Editing \| Capcut App](https://www.youtube.com/watch?v=hiBKlOyvFY8) `hiBKlOyvFY8` |
| 9 | 2022-11-09 | 6:17 | 5,756 | [T9](#t9) | auto | [Trending VFX Reels Video Editing Tutorial \| CAPCUT 🔥](https://www.youtube.com/watch?v=1JsAyBbakgM) `1JsAyBbakgM` |
| 10 | 2022-11-12 | 8:34 | 411,468 | [T14](#t14) | auto | [Trending Car Reels Video Editing Tutorial \| Capcut Editing Tutorial 🔥](https://www.youtube.com/watch?v=hWIkZ55BZ1w) `hWIkZ55BZ1w` |
| 11 | 2022-11-26 | 3:21 | 81,883 | [T2](#t2) | auto | [FLASH LIGHT TRANSLATION EFFECT REELS TUTORIAL \| FLASH LEAKS TRANSITION EFFECT ~ CAPCUT 🔥](https://www.youtube.com/watch?v=gGMHkAQLbh4) `gGMHkAQLbh4` |
| 12 | 2022-11-30 | 5:16 | 10,499 | [T9](#t9) | auto | [LASER EYES EFFECT TRENDING REELS VIDEO EDITING \| ELECTRIC EYES VIDEO EDITING - CAPCUT \| REELS TREND](https://www.youtube.com/watch?v=EhjbTDJh6JY) `EhjbTDJh6JY` |
| 13 | 2022-12-15 | 6:26 | 12,608 | [T12](#t12) | auto | [CHAMAK CHAMAK TERI PAU JU SONG TRENDING REELS TUTORIAL \| TRENDING GUITAR TUNE REELS EDITING ~ CAPCUT](https://www.youtube.com/watch?v=MhbGTuS_UFo) `MhbGTuS_UFo` |
| 14 | 2022-12-29 | 8:30 | 35,596 | [T14](#t14) | auto | [TRENDING SUPER CAR REELS VIDEO EDITING🔥\| villakyy CARS REELS TUTORIAL \| Capcut Editing](https://www.youtube.com/watch?v=L4yl3bYqU1k) `L4yl3bYqU1k` |
| 15 | 2022-12-31 | 5:13 | 3,177 | [T8](#t8) | auto | [How To Convert Normal Video Clips To 4K IN EASY WAY \| Capcut 4K Quality Tutorial 2023 🔥 #capcut](https://www.youtube.com/watch?v=mnrRmZbo9Iw) `mnrRmZbo9Iw` |
| 16 | 2023-01-07 | 7:27 | 18,034 | [T2](#t2) | auto | [BHOJPURI EVX Transitions Reels Editing ~ Capcut🔥](https://www.youtube.com/watch?v=CD-JZSuMksk) `CD-JZSuMksk` |
| 17 | 2023-01-24 | 9:48 | 180,139 | [T6](#t6) | auto | [AESTHETIC LYRICS VIDEO EDITING IN CAPCUT \| INSTAGRAM REELS LYRICS VIDEO EDITING \| CAPCUT LYRICS](https://www.youtube.com/watch?v=ZWsWx6aMTyI) `ZWsWx6aMTyI` |
| 18 | 2023-02-05 | 5:03 | 124,447 | [T5](#t5) | auto | [HOW TO PERFECT CHROMA IN CAPCUT \| MOON VIDEO EDITING \| SKY CHANGE TRENDING REELS VIDEO EDITING](https://www.youtube.com/watch?v=-RmDIn-yUwY) `-RmDIn-yUwY` |
| 19 | 2023-02-28 | 3:11 | 14,843 | [T11](#t11) | auto | [THUG LOVE SONG TRENDING REELS VIDEO EDITING \| TERE LAYI RAKHIYA SONG REELS EDITING \| CAPCUT TEMPLATE](https://www.youtube.com/watch?v=SbioAUoKLoA) `SbioAUoKLoA` |
| 20 | 2023-03-13 | 6:09 | 25,365 | [T14](#t14) | auto | [RATATATATA TRENDING SUPERCAR REELS VIDEO EDITING TUTORIAL \| Capcut Tutorial 🔥](https://www.youtube.com/watch?v=s4cZv_KP19s) `s4cZv_KP19s` |
| 21 | 2023-03-15 | 7:54 | 1,074,971 | [T6](#t6) | auto | [Glowing Text Lyrics Editing ~ Capcut \| Instagram Reels Glow Lyrics Video Editing Tutorial](https://www.youtube.com/watch?v=SDVYfyTVdJU) `SDVYfyTVdJU` |
| 22 | 2023-03-18 | 6:49 | 25,577 | [T6](#t6) | auto | [LYRICS + IMAGE TRENDING REELS VIDEO EDITING \| CAPCUT \| INSTAGRAM VIRAL REELS VIDEO EDITING IN CAPCUT](https://www.youtube.com/watch?v=MavTEuYdpK4) `MavTEuYdpK4` |
| 23 | 2023-03-19 | 12:17 | 882,468 | [T1](#t1) | auto | [Smooth Speed Ramp TRANSITION Effects CAR Reels Tutorial\|Edit Super Car's Reels Like frzeditz ~Capcut](https://www.youtube.com/watch?v=i6aJwaDhk_8) `i6aJwaDhk_8` |
| 24 | 2023-03-21 | 10:48 | 14,204 | [T6](#t6) | auto | [WHITE FLASH EFFECT + LYRICS EDITING IN CAPCUT \| INSTAGRAM TRENDING LYRICS REELS VIDEO EDITING](https://www.youtube.com/watch?v=X5VmGR2lfZQ) `X5VmGR2lfZQ` |
| 25 | 2023-03-24 | 2:03 | 10,433 | [T8](#t8) | auto | [Trending HDR Sharpen Reels Video Editing ~ Capcut In Just One Click ✨](https://www.youtube.com/watch?v=aXVeXPoUowQ) `aXVeXPoUowQ` |
| 26 | 2023-04-05 | 10:40 | 32,932 | [T6](#t6) | auto | [Trending Glowing Quotes Reels Video Editing ~ Capcut \| Instagram Glow Quotes Reels Video Tutorial](https://www.youtube.com/watch?v=4aVC1NpHkpo) `4aVC1NpHkpo` |
| 27 | 2023-04-08 | 4:56 | 3,361 | [T12](#t12) | auto | [When I Am Gone Baby Trending Reels Video Editing \| Instagram Trending Reels Tutorial\|Capcut Tutorial](https://www.youtube.com/watch?v=2R4o1-6Slr8) `2R4o1-6Slr8` |
| 28 | 2023-04-16 | 6:39 | 26,236 | [T9](#t9) | auto | [Car LOGO Flip Transition Effects Reels Tutorial \| Super Car's Reels Video Editing In Capcut ✨](https://www.youtube.com/watch?v=I4T-UEtpLnA) `I4T-UEtpLnA` |
| 29 | 2023-04-17 | 4:19 | 465,821 | [T8](#t8) | auto | [TRENDING TEXTURE EDIT \| INSTAGRAM TRENDING TEXTURE REELS VIDEO EDITING \| New Capcut Template ✨](https://www.youtube.com/watch?v=_gOSToYx48g) `_gOSToYx48g` |
| 30 | 2023-04-28 | 4:16 | 21,225 | [T12](#t12) | auto | [Attitude Walk Trending Reels Video Editing \| Youssefesawy - Original Audio Reels Editing \| Capcut](https://www.youtube.com/watch?v=P8p6zGKJ950) `P8p6zGKJ950` |
| 31 | 2023-05-05 | 5:16 | 4,887 | [T11](#t11) | auto | [ZARA MUKHDA DIKHA DO TRENDING REELS VIDEO EDITING \| INSTAGRAM TRENDING REELS VIDEO EDITING ~ CAPCUT](https://www.youtube.com/watch?v=44Qj5mAxPPQ) `44Qj5mAxPPQ` |
| 32 | 2023-05-07 | 9:50 | 94,511 | [T6](#t6) | auto | [Wide Angle CURVE Lyrics Video Editing ~ Capcut \|Instagram Trending Aesthetic Curve Lyrics Video Edit](https://www.youtube.com/watch?v=ZifepXfmZUw) `ZifepXfmZUw` |
| 33 | 2023-05-14 | 5:30 | 101,611 | [T7](#t7) | auto | [TRENDING BEHIND THE PERSON TEXT REELS VIDEO EDITING \| TEXT BEHIND THE CHARACTER ~ CAPCUT TUTORIAL](https://www.youtube.com/watch?v=0Q3vEX65Tqo) `0Q3vEX65Tqo` |
| 34 | 2023-05-22 | 6:08 | 13,522 | [T2](#t2) | auto | [CAPCUT SMOOTH TRANSITION TUTORIAL ~ Part 1](https://www.youtube.com/watch?v=40-LPZ75BRI) `40-LPZ75BRI` |
| 35 | 2023-05-23 | 8:28 | 9,939 | [T11](#t11) | auto | [NEW VIRAL REELS VIDEO EDITING \| EDIT REELS LIKE  the_lovetunes_ \|TRENDING REELS VIDEO EDITING~CAPCUT](https://www.youtube.com/watch?v=npG3JMGtKfM) `npG3JMGtKfM` |
| 36 | 2023-05-25 | 4:47 | 10,588 | [T14](#t14) | auto | [TRENDING MOTION BLUR CAR/BIKER REELS VIDEO EDITING \| INSTAGRAM TRENDING CAR REELS TUTORIAL ~ CAPCUT](https://www.youtube.com/watch?v=yKHPYimJ5KQ) `yKHPYimJ5KQ` |
| 37 | 2023-06-01 | 12:39 | 172,418 | [T6](#t6) | auto | [How To Edit Reels Like ~ hr lyricals \| Instagram Trending Transition Reels Tutorial \|Capcut Tutorial](https://www.youtube.com/watch?v=4MT6Ko0kxko) `4MT6Ko0kxko` |
| 38 | 2023-06-02 | 3:53 | 8,294 | [T11](#t11) | auto | [NEW TRENDING BEAT REELS VIDEO EDITING \| INSTAGRAM TRENDING BEAT 5/5 ANH REELS VIDEO EDITING ~ CAPCUT](https://www.youtube.com/watch?v=5fjyTPCSvgw) `5fjyTPCSvgw` |
| 39 | 2023-06-07 | 9:15 | 4,397 | [T7](#t7) | auto | [TRENDING JUNGLE NAME ART REELS VIDEO EDITING \| URBAN JUNGLE FONT NAME REELS EDITING ~CAPCUT TUTORIAL](https://www.youtube.com/watch?v=gIJiJgGZoL0) `gIJiJgGZoL0` |
| 40 | 2023-06-11 | 4:05 | 5,671 | [T3](#t3) | auto | [TRENDING 3D SMOOTH IMAGE CAPCUT TEMPLATE REELS VIDEO EDITING \|INSTAGRAM TRENDING REELS VIDEO EDITING](https://www.youtube.com/watch?v=bHqPADUADQg) `bHqPADUADQg` |
| 41 | 2023-06-16 | 8:55 | 362,327 | [T6](#t6) | auto | [New Trending Paint Brush Transition Effects Lyrics Reels Video Editing ~ Capcut✨](https://www.youtube.com/watch?v=fnMcY8xaiMM) `fnMcY8xaiMM` |
| 42 | 2023-06-24 | 8:35 | 25,067 | [T2](#t2) | auto | [New Trending Capcut TRANSITION Reels Tutorial ~ Part 2](https://www.youtube.com/watch?v=npILatg-N40) `npILatg-N40` |
| 43 | 2023-06-27 | 9:24 | 56,988 | [T9](#t9) | auto | [SHAKE FLASH CAR TRANSITION REELS TUTORIAL ~ CAPCUT TUTORIAL ✨](https://www.youtube.com/watch?v=Xzc_-8KvHww) `Xzc_-8KvHww` |
| 44 | 2023-06-30 | 17:09 | 709,237 | [T6](#t6) | auto | [New Trending Instagram Lyrics Reels Video Editing \| Picture Moving Lyrics Reels Tutorial ~ Capcut](https://www.youtube.com/watch?v=GC_A7ZcB3hg) `GC_A7ZcB3hg` |
| 45 | 2023-07-04 | 16:32 | 194,926 | [T1](#t1) | auto | [Super SMOOTH VELOCITY Editing In Capcut \| Capcut Tutorial](https://www.youtube.com/watch?v=5bMmBx7_pEg) `5bMmBx7_pEg` |
| 46 | 2023-07-07 | 11:13 | 18,810 | [T2](#t2) | auto | [Look At Me Trending TRANSITION Reels TUTORIAL ~ CAPCUT EDIT😍](https://www.youtube.com/watch?v=QZXqGLaqNXY) `QZXqGLaqNXY` |
| 47 | 2023-07-10 | 6:58 | 24,628 | [T5](#t5) | auto | [Photo Changing BEHIND The Person Trending Reels Video Editing Tutorial \| Capcut Tutorial 🔥](https://www.youtube.com/watch?v=JoeYXl0KY20) `JoeYXl0KY20` |
| 48 | 2023-07-14 | 17:47 | 51,156 | [T2](#t2) | auto | [FRAME SLIDE TRENDING REELS TUTORIAL - Capcut Edit 😍](https://www.youtube.com/watch?v=mG5gJLeHuxE) `mG5gJLeHuxE` |
| 49 | 2023-07-16 | 14:13 | 17,194 | [T9](#t9) | auto | [Hate Me Hate Me TRENDING FIRE VFX Reels Video EDITING ~ Capcut Tutorial ✨](https://www.youtube.com/watch?v=4A3YSpNFVmE) `4A3YSpNFVmE` |
| 50 | 2023-07-22 | 21:59 | 12,165 | [T5](#t5) | auto | [Realistic 🤯 SKY CHANGING Viral VFX Reels Video Editing In Mobile \|\| Capcut & Motion Ninja Editing](https://www.youtube.com/watch?v=IHmN08zhfLw) `IHmN08zhfLw` |
| 51 | 2023-07-24 | 2:43 | 111,033 | [T13](#t13) | auto | [Side CURVES / Border Tutorial In Capcut ✨](https://www.youtube.com/watch?v=GQfUA_Hy9hA) `GQfUA_Hy9hA` |
| 52 | 2023-07-25 | 9:03 | 56,292 | [T12](#t12) | whisper | [Trending AI OBJECT CHANGING Reels Video Editing ~ Capcut \| Viral HYPERLAPSE Reels Tutorial](https://www.youtube.com/watch?v=akuwrg0ZdKw) `akuwrg0ZdKw` |
| 53 | 2023-07-28 | 10:08 | 143,201 | [T6](#t6) | auto | [New Trending Instagram Lyrics Reels Video Editing In Capcut \| Romantic Love Lyrics Reels Tutorial 😍](https://www.youtube.com/watch?v=k7kxtyUI51M) `k7kxtyUI51M` |
| 54 | 2023-07-30 | 12:10 | 10,944 | [T9](#t9) | auto | [SMOOTH Shake Transition Tutorial - Capcut⚡](https://www.youtube.com/watch?v=Fi8CMysLqZU) `Fi8CMysLqZU` |
| 55 | 2023-08-13 | 15:37 | 33,533 | [T2](#t2) | auto | [Capcut \| Viral SMOOTH TRANSITION Effects Reels Editing](https://www.youtube.com/watch?v=otM_iH0ucZA) `otM_iH0ucZA` |
| 56 | 2023-09-12 | 10:34 | 90,094 | [T6](#t6) | auto | [New Trending Ink Splash Lyrics Reels Video Editing - Capcut \| Couple Lyrics Reels Video Editing](https://www.youtube.com/watch?v=WZWaA36dSlI) `WZWaA36dSlI` |
| 57 | 2023-09-14 | 6:45 | 10,421 | [T2](#t2) | auto | [Horizontal Blur Transition Tutorial -  Capcut ⚡](https://www.youtube.com/watch?v=J73NdkdlbeY) `J73NdkdlbeY` |
| 58 | 2023-09-17 | 12:21 | 16,858 | [T6](#t6) | auto | [Trending Spotify Card Lyrics Tutorial In Capcut ✨](https://www.youtube.com/watch?v=6J5q92GV_g0) `6J5q92GV_g0` |
| 59 | 2023-09-22 | 11:06 | 17,195 | [T6](#t6) | auto | [New Trending Rendom Trying Lyrics Reels Video Editing In Capcut \| Love Lyrics Reels Video Editing ✨](https://www.youtube.com/watch?v=alXj9IqgN6M) `alXj9IqgN6M` |
| 60 | 2023-10-30 | 8:06 | 779,474 | [T6](#t6) | auto | [Trending Glowing Text Lyrics Reels Editing ~ Capcut Tutorial ✨](https://www.youtube.com/watch?v=7JoebC0OwS8) `7JoebC0OwS8` |
| 61 | 2023-10-31 | 3:41 | 6,428 | [T12](#t12) | auto | [INSTAGRAM TRENDING REELS EFFECTS - CAPCUT TUTORIAL ✨](https://www.youtube.com/watch?v=aJjvCT8VmXw) `aJjvCT8VmXw` |
| 62 | 2023-11-02 | 4:05 | 21,678 | [T9](#t9) | auto | [Trending Biker Glow Heart  Effect Reels Editing \| Biker Reels Video Editing Tutorial ~ Capcut ⚡](https://www.youtube.com/watch?v=DIlFaOXfIrk) `DIlFaOXfIrk` |
| 63 | 2023-11-05 | 15:22 | 12,480 | [T6](#t6) | auto | [Romantic Lyrics Animation Video Editing \| Aesthetic Lyrics Reels Video Editing Tutorial \| Capcut](https://www.youtube.com/watch?v=MKxzr_LoLC4) `MKxzr_LoLC4` |
| 64 | 2023-11-09 | 2:56 | 416,834 | [T13](#t13) | auto | [Black SIDE CURVE Trending Reels Tutorial In Capcut⚡](https://www.youtube.com/watch?v=m7_BksCTCGs) `m7_BksCTCGs` |
| 65 | 2023-11-15 | 8:53 | 11,529 | [T12](#t12) | auto | [Apne To Sirf Ram Hain TRENDING Reels Video Editing Like " Akshay Pal Akku" \| Capcut Edit ⚡](https://www.youtube.com/watch?v=UCnm4X4O0eQ) `UCnm4X4O0eQ` |
| 66 | 2023-11-25 | 9:12 | 12,372 | [T6](#t6) | auto | [TRENDING AESTHETIC LYRICS REELS VIDEO EDITING \| FRAME SLIDING LYRICS VIDEO EDITING \| CAPCUT EDIT](https://www.youtube.com/watch?v=UC3IKyXsV6U) `UC3IKyXsV6U` |
| 67 | 2023-12-03 | 15:54 | 55,843 | [T1](#t1) | auto | [Smooth Zoom VELOCITY Effect Tutorial - Capcut \| Hindi](https://www.youtube.com/watch?v=3ywaNTZyM2Q) `3ywaNTZyM2Q` |
| 68 | 2023-12-04 | 5:38 | 15,808 | [T8](#t8) | auto | [Haze Flare Coloring Tutorial - Capcut \| Hindi ⚡](https://www.youtube.com/watch?v=dNyuZ9n9IXk) `dNyuZ9n9IXk` |
| 69 | 2023-12-07 | 7:33 | 205,885 | [T9](#t9) | auto | [Bike LANDING Effect Tutorial In Capcut ⚡ \| Trending Bike Reels Video Editing](https://www.youtube.com/watch?v=KQ7eyzmrCtY) `KQ7eyzmrCtY` |
| 70 | 2023-12-08 | 2:42 | 60,076 | [T8](#t8) | auto | [Retro BLUE Cinematic Colour Grading In Capcut \|\| Tutorial ✨](https://www.youtube.com/watch?v=yuQc9PmDZrE) `yuQc9PmDZrE` |
| 71 | 2023-12-16 | 15:01 | 35,243 | [T6](#t6) | auto | [Trending Song Cover ANIMATION Template Tutorial In Capcut \|\| Lyrics Video Template Editing](https://www.youtube.com/watch?v=-KtDS84Dsz4) `-KtDS84Dsz4` |
| 72 | 2023-12-18 | 3:04 | 11,381 | [T14](#t14) | auto | [Trending STEWIE DANCE In Car Reels Video Editing \| Stewie Shadow Tutorial in Capcut](https://www.youtube.com/watch?v=o2eF3ofFJFI) `o2eF3ofFJFI` |
| 73 | 2023-12-20 | 7:41 | 740,292 | [T6](#t6) | auto | [BEHIND LYRICS REELS VIDEO EDITING IN CAPCUT \|\| WITH 4K VIDEO QUALITY ⚡](https://www.youtube.com/watch?v=tJy4k6Kz4NQ) `tJy4k6Kz4NQ` |
| 74 | 2023-12-22 | 4:39 | 192,966 | [T13](#t13) | auto | [GLOWING WATERMARK TUTORIAL IN CAPCUT⚡](https://www.youtube.com/watch?v=c6wLS_F3Bdc) `c6wLS_F3Bdc` |
| 75 | 2024-01-02 | 16:34 | 127,997 | [T12](#t12) | auto | [PAISA \|\| TRENDING REELS VIDEO EDITING IN CAPCUT](https://www.youtube.com/watch?v=icc4RDlb8Hw) `icc4RDlb8Hw` |
| 76 | 2024-01-11 | 2:57 | 13,533 | [T6](#t6) | auto | [Trending Behind LYRICS Reels Video Editing \|\| Lyrics Behind Person Video Editing \|\| Capcut Tutorial](https://www.youtube.com/watch?v=veUwcj78xkQ) `veUwcj78xkQ` |
| 77 | 2024-01-12 | 6:33 | 11,939 | [T8](#t8) | auto | [LOW QUALITY TO HIGH QUALITY TRANSITION EDIT \|\| CAPCUT TUTORIAL](https://www.youtube.com/watch?v=psXlzgWG55M) `psXlzgWG55M` |
| 78 | 2024-01-26 | 18:22 | 50,135 | [T12](#t12) | auto | [BANAMI SHARMILI \|\| VIRAL REELS VIDEO EDITING IN CAPCUT ✨](https://www.youtube.com/watch?v=JkC_s4RpHF4) `JkC_s4RpHF4` |
| 79 | 2024-01-28 | 14:36 | 69,386 | [T2](#t2) | auto | [INSTAGRAM VIRAL TRANSITION EDIT IN CAPCUT \|\| HINDI ⚡](https://www.youtube.com/watch?v=qlQBV0deyt4) `qlQBV0deyt4` |
| 80 | 2024-01-30 | 13:39 | 27,658 | [T12](#t12) | auto | [SHRADDHA KAPOOR VIRAL REELS EDIT - CAPCUT ✨](https://www.youtube.com/watch?v=Q6DlzVkZX9o) `Q6DlzVkZX9o` |
| 81 | 2024-02-01 | 3:35 | 13,460 | [T7](#t7) | auto | [TEXT TRACKING VIRAL REELS TUTORIAL - CAPCUT✨](https://www.youtube.com/watch?v=G5FfVaTyRoQ) `G5FfVaTyRoQ` |
| 82 | 2024-02-02 | 5:50 | 7,871 | [T9](#t9) | auto | [AGGRESSIVE SHAKE EFFECT EDIT IN CAPCUT✨](https://www.youtube.com/watch?v=Yd95dmdhgE0) `Yd95dmdhgE0` |
| 83 | 2024-02-05 | 10:40 | 19,432 | [T6](#t6) | auto | [TRENDING SPOTIFY CARD LYRICS REELS TUTORIAL - CAPCUT ⚡](https://www.youtube.com/watch?v=65BsbtG58vk) `65BsbtG58vk` |
| 84 | 2024-02-06 | 5:10 | 17,108 | [T12](#t12) | auto | [PREITY ZINTA VIRAL REELS EDITING - CAPCUT ✨](https://www.youtube.com/watch?v=77_GrKssgQA) `77_GrKssgQA` |
| 85 | 2024-02-08 | 8:54 | 10,125 | [T1](#t1) | auto | [KATCHI SERA \|\| TRENDING VELOCITY REELS VIDEO EDITING - CAPCUT \|\| HINDI ✨](https://www.youtube.com/watch?v=ZEjqsqAwo-U) `ZEjqsqAwo-U` |
| 86 | 2024-02-21 | 4:59 | 7,198 | [T9](#t9) | auto | [TRENDING CAR THUNDER EFFECT TUTORIAL - CAPCUT⚡](https://www.youtube.com/watch?v=c6f9i7f54r4) `c6f9i7f54r4` |
| 87 | 2024-02-24 | 7:56 | 366,108 | [T12](#t12) | auto | [KEIANI VIRAL EDITS TUTORIAL - CAPCUT [HINDI]](https://www.youtube.com/watch?v=XxtrK0IFQ2U) `XxtrK0IFQ2U` |
| 88 | 2024-02-25 | 2:16 | 12,140 | [T11](#t11) | auto | [KATCHI SERA TRENDING CAPCUT TEMPLATE REELS VIDEO EDITING \|\| INSTAGRAM TRENDING REELS TUTORIAL](https://www.youtube.com/watch?v=L-Ou1qobBHg) `L-Ou1qobBHg` |
| 89 | 2024-02-26 | 5:18 | 43,749 | [T8](#t8) | auto | [TRENDING BIKE DARK COLOUR GRADING TUTORIAL - CAPCUT ✨](https://www.youtube.com/watch?v=_n3HRhrGsNw) `_n3HRhrGsNw` |
| 90 | 2024-03-02 | 2:57 | 24,021 | [T8](#t8) | auto | [How To Make AE Like CC On CAPCUT - [HINDI]](https://www.youtube.com/watch?v=WWNRyCEjm98) `WWNRyCEjm98` |
| 91 | 2024-03-05 | 9:51 | 23,072 | [T9](#t9) | auto | [Character AURA EFFECT Tutorial - Capcut✨ [HINDI]](https://www.youtube.com/watch?v=qHxTyfYLV9s) `qHxTyfYLV9s` |
| 92 | 2024-03-07 | 4:35 | 7,797 | [T2](#t2) | auto | [CAPCUT \|\| ADVANCED TRANSITION TUTORIAL LIKE AE✨](https://www.youtube.com/watch?v=sGH3GPNuINM) `sGH3GPNuINM` |
| 93 | 2024-03-11 | 5:49 | 21,148 | [T12](#t12) | auto | [RADHIKA MERCHANT VIRAL REELS VIDEO EDITING - CAPCUT TUTORIAL ✨](https://www.youtube.com/watch?v=8zBtKzfQ_PA) `8zBtKzfQ_PA` |
| 94 | 2024-03-12 | 4:38 | 13,853 | [T12](#t12) | auto | [JENNA ORTEGA - ROTATE OUT VIRAL REELS TUTORIAL \|\| CAPCUT EDIT [HINDI]](https://www.youtube.com/watch?v=oL_sLkbyTGA) `oL_sLkbyTGA` |
| 95 | 2024-03-13 | 2:32 | 10,692 | [T13](#t13) | auto | [TRANSPARENT WATERMARK TUTORIAL ON CAPCUT✨](https://www.youtube.com/watch?v=F74GEsmgFJc) `F74GEsmgFJc` |
| 96 | 2024-03-18 | 7:25 | 16,184 | [T12](#t12) | auto | [SMRITI MANDHANA \|\| TADOW TRENDING REELS VIDEO EDITING IN CAPCUT ✨](https://www.youtube.com/watch?v=dvIZ_RlsJrA) `dvIZ_RlsJrA` |
| 97 | 2024-03-21 | 10:57 | 24,685 | [T12](#t12) | auto | [HARNAAZ SANDHU \|\| VIRAL REELS VIDEO EDIT - CAPCUT ✨](https://www.youtube.com/watch?v=uGYDUCCfiTI) `uGYDUCCfiTI` |
| 98 | 2024-03-24 | 9:22 | 26,921 | [T12](#t12) | auto | [SONAM BHAJWA VIRAL REELS VIDEO EDITING - CAPCUT✨](https://www.youtube.com/watch?v=r6cisrFg4GE) `r6cisrFg4GE` |
| 99 | 2024-04-02 | 10:53 | 46,267 | [T12](#t12) | auto | [TRENDING POOKIE REELS EDIT - CAPCUT✨](https://www.youtube.com/watch?v=0tSwLDtdjZY) `0tSwLDtdjZY` |
| 100 | 2024-04-03 | 10:22 | 43,059 | [T9](#t9) | auto | [TRENDING EARTH QUAKE EFFECT BIKE REELS EDITING - CAPCUT ✨](https://www.youtube.com/watch?v=lZd3N6hx8Hc) `lZd3N6hx8Hc` |
| 101 | 2024-04-06 | 3:12 | 82,709 | [T9](#t9) | auto | [BODY GLOW Effect Tutorial - Like Editing Edition In Capcut🔥](https://www.youtube.com/watch?v=9dWRmvqf-KQ) `9dWRmvqf-KQ` |
| 102 | 2024-04-09 | 12:36 | 102,629 | [T9](#t9) | auto | [ROCKET EXPLOSION EFFECT BIKE REELS TUTORIAL - CAPCUT 🔥](https://www.youtube.com/watch?v=skp7tkoNdXg) `skp7tkoNdXg` |
| 103 | 2024-04-11 | 5:18 | 16,011 | [T12](#t12) | auto | [LISA VIRAL EDITS TUTORIAL - CAPCUT [HINDI]](https://www.youtube.com/watch?v=MHA1ozAFHcQ) `MHA1ozAFHcQ` |
| 104 | 2024-04-27 | 9:51 | 10,474 | [T9](#t9) | auto | [TRENDING BLAST EFFECT BIKE TUTORIAL - CAPCUT🔥](https://www.youtube.com/watch?v=jei0ruoxYk8) `jei0ruoxYk8` |
| 105 | 2024-05-17 | 16:48 | 82,283 | [T12](#t12) | auto | [SUBHASHREE SAHU \|\| VIRAL REELS VIDEO EDIT CAPCUT✨](https://www.youtube.com/watch?v=eepnm5IaDsY) `eepnm5IaDsY` |
| 106 | 2024-05-19 | 13:21 | 24,867 | [T12](#t12) | auto | [SHRAVANI CUTE EDITS \|\| VIRAL REELS VIDEO EDIT IN CAPCUT✨](https://www.youtube.com/watch?v=BkvY8O4hQ8A) `BkvY8O4hQ8A` |
| 107 | 2024-05-21 | 11:22 | 36,976 | [T12](#t12) | auto | [RADHA KRISHNA VIRAL REELS EDIT - CAPCUT🌼](https://www.youtube.com/watch?v=9E39D2LDdX0) `9E39D2LDdX0` |
| 108 | 2024-06-07 | 11:58 | 23,793 | [T12](#t12) | auto | [MRUNAL THAKUR VIRAL EDITS \|\| VIRAL REELS VIDEO EDIT CAPCUT ✨](https://www.youtube.com/watch?v=X1oSLNvKfkk) `X1oSLNvKfkk` |
| 109 | 2024-06-08 | 6:34 | 49,182 | [T1](#t1) | auto | [SMOOTH WALK SLOW MOTION REELS EDITING - CAPCUT 🔥](https://www.youtube.com/watch?v=sBpJUYN6qb8) `sBpJUYN6qb8` |
| 110 | 2024-06-16 | 16:26 | 46,387 | [T12](#t12) | auto | [PRATIBHA RANTA VIRAL EDITS \|\| VIRAL REELS VIDEO EDITING - CAPCUT 🔥](https://www.youtube.com/watch?v=Nqty0slzsW4) `Nqty0slzsW4` |
| 111 | 2024-06-18 | 13:54 | 20,029 | [T5](#t5) | auto | [EYES EDIT IN MOBILE \|\| TRENDING EYE TRANSITION EFFECT EDIT IN CAPCUT✨](https://www.youtube.com/watch?v=YnBDujIvWGU) `YnBDujIvWGU` |
| 112 | 2024-06-28 | 4:11 | 38,297 | [T8](#t8) | auto | [Cinematic Colour Grading In Capcut ( For Beginners🔥)](https://www.youtube.com/watch?v=mjSkJotXs-c) `mjSkJotXs-c` |
| 113 | 2024-07-01 | 12:58 | 23,990 | [T10](#t10) | auto | [Viral Gym Edit Tutorial \| Capcut🔥](https://www.youtube.com/watch?v=Efcy0EA5rBM) `Efcy0EA5rBM` |
| 114 | 2024-07-07 | 7:48 | 19,286 | [T12](#t12) | auto | [AASA KOODA TRENDING DANCE VIDEO EDIT - CAPCUT TUTORIAL🔥](https://www.youtube.com/watch?v=4c8iSWBSFCM) `4c8iSWBSFCM` |
| 115 | 2024-07-14 | 14:46 | 125,648 | [T1](#t1) | auto | [Capcut \| Smooth Velocity Tutorial🔥](https://www.youtube.com/watch?v=KSsTU6xpeO4) `KSsTU6xpeO4` |
| 116 | 2024-07-17 | 4:57 | 7,251 | [T9](#t9) | auto | [3D CAR FLYING REELS VIDEO EDITING - CAPCUT🔥](https://www.youtube.com/watch?v=0TdacY_3f-Y) `0TdacY_3f-Y` |
| 117 | 2024-07-27 | 12:01 | 339,959 | [T4](#t4) | auto | [TRENDING GIRLS CUTOUT SMOOTH TRANSITION REELS EDIT - CAPCUT🔥](https://www.youtube.com/watch?v=zgk2WkbOG_A) `zgk2WkbOG_A` |
| 118 | 2024-08-01 | 4:34 | 10,536 | [T8](#t8) | auto | [NOISE BACKGROUND OVERLAY REELS TUTORIAL - CAPCUT✨](https://www.youtube.com/watch?v=P0AmigpRG3U) `P0AmigpRG3U` |
| 119 | 2024-08-02 | 4:59 | 11,360 | [T12](#t12) | auto | [TRENDING TROLL FACE REELS EDIT - CAPCUT 🔥](https://www.youtube.com/watch?v=Z_jONQcfads) `Z_jONQcfads` |
| 120 | 2024-08-05 | 13:23 | 35,171 | [T12](#t12) | auto | [DR DOOM VIRAL REELS EDITS TUTORIAL - CAPCUT🔥](https://www.youtube.com/watch?v=xZHFMinIDng) `xZHFMinIDng` |
| 121 | 2024-08-06 | 5:43 | 104,802 | [T8](#t8) | auto | [HAZE FLARE GLOW EFFECT TUTORIAL - CAPCUT [Hindi]](https://www.youtube.com/watch?v=cQHvfYNcH5A) `cQHvfYNcH5A` |
| 122 | 2024-08-09 | 11:06 | 653,480 | [T4](#t4) | auto | [VIRAL CUTOUT SMOOTH TRANSITION REELS TUTORIAL - CAPCUT ✨](https://www.youtube.com/watch?v=trw7sBRNi8s) `trw7sBRNi8s` |
| 123 | 2024-08-24 | 15:40 | 6,641 | [T12](#t12) | auto | [Capcut \| Olympic CHAMPIONS Reels Edit🔥](https://www.youtube.com/watch?v=d1-MaQInQQ0) `d1-MaQInQQ0` |
| 124 | 2024-08-25 | 4:50 | 17,928 | [T12](#t12) | auto | [TRENDING RONALDO SIGMA EDITS TUTORIAL 💀 - CAPCUT](https://www.youtube.com/watch?v=qxSGCuPy9KU) `qxSGCuPy9KU` |
| 125 | 2024-08-29 | 7:20 | 16,279 | [T12](#t12) | auto | [Instagram Viral TRADITIONAL Outfit Reels Video Editing \| Capcut Video Editing](https://www.youtube.com/watch?v=p0hPCsq3wJY) `p0hPCsq3wJY` |
| 126 | 2024-09-03 | 8:40 | 23,519 | [T12](#t12) | auto | [SHRADDHA KAPOOR Viral Reels Edits Tutorial - Capcut 🔥](https://www.youtube.com/watch?v=YsdJep6euYI) `YsdJep6euYI` |
| 127 | 2024-09-04 | 1:59 | 23,278 | [T8](#t8) | auto | [HORIZONTAL GLOW EFFECT TUTORIAL - CAPCUT [Hindi]](https://www.youtube.com/watch?v=BwEKKYR8KRk) `BwEKKYR8KRk` |
| 128 | 2024-09-08 | 6:29 | 12,951 | [T2](#t2) | auto | [Viral CINEMATIC Reels Video Editing - Capcut Video Editing](https://www.youtube.com/watch?v=adz5dYo-EcI) `adz5dYo-EcI` |
| 129 | 2024-09-10 | 5:30 | 31,249 | [T2](#t2) | auto | ["Tera Phool Sa Hai Ang ' Trending TRANSITION Reels Edit - Capcut 🌼](https://www.youtube.com/watch?v=UQYgvNQrw4A) `UQYgvNQrw4A` |
| 130 | 2024-09-19 | 17:30 | 39,261 | [T1](#t1) | auto | [INSTAGRAM VIRAL VELOCITY EDIT - CAPCUT [Hindi]🔥](https://www.youtube.com/watch?v=QjcHJzsBY-Y) `QjcHJzsBY-Y` |
| 131 | 2024-09-28 | 23:57 | 266,484 | [T1](#t1) | auto | [Instagram Trending VELOCITY Reels Edit \| Capcut Zoom Velocity Editing Tutorial \| Hindi Tutorial](https://www.youtube.com/watch?v=DHr-n18sXWs) `DHr-n18sXWs` |
| 132 | 2024-10-20 | 3:20 | 37,009 | [T8](#t8) | auto | [INSTAGRAM SOFT GLOW EFFECT TUTORIAL \| CINEMATIC GLOW \| CAPCUT EDITING 🌼](https://www.youtube.com/watch?v=xapsATSNK2A) `xapsATSNK2A` |
| 133 | 2024-10-21 | 3:41 | 86,242 | [T13](#t13) | auto | [MICROWAVE REELS TREND EDIT TUTORIAL - CAPCUT 🔥](https://www.youtube.com/watch?v=8TkOnh9WPMA) `8TkOnh9WPMA` |
| 134 | 2024-10-24 | 27:02 | 112,641 | [T2](#t2) | auto | [Instagram Trending ADVANCE TRANSITION Reels Tutorial Like Ae In Mobile \| Capcut Video Editing \| 🌸](https://www.youtube.com/watch?v=q3wcrixu_Mg) `q3wcrixu_Mg` |
| 135 | 2024-11-14 | 21:50 | 777,245 | [T2](#t2) | auto | [Instagram SMOOTH Reels Transition Editing in Mobile \| Capcut Video Editing \| Full Tutorial🌸](https://www.youtube.com/watch?v=Tk5XqZ3alTg) `Tk5XqZ3alTg` |
| 136 | 2024-11-30 | 7:29 | 53,502 | [T7](#t7) | auto | [Instagram DIALOGUE TEXT Video Editing In Mobile \| Capcut Text Video Editing \| A Complete Tutorial](https://www.youtube.com/watch?v=a_g5flqVR-M) `a_g5flqVR-M` |
| 137 | 2024-12-05 | 16:20 | 1,247,946 | [T2](#t2) | auto | [Instagram Trending TRANSITION Reels Video Editing In Mobile \| Capcut Video Editing \| Full Tutorial 🌸](https://www.youtube.com/watch?v=d3BfFaW8_Hk) `d3BfFaW8_Hk` |
| 138 | 2024-12-15 | 7:21 | 104,838 | [T13](#t13) | auto | [Instagram Trending STUCK FRAME Reels Video Editing \| Capcut Video Editing \| Stuck Frame Effect Edit](https://www.youtube.com/watch?v=O-jELn_sA8s) `O-jELn_sA8s` |
| 139 | 2024-12-19 | 14:53 | 51,981 | [T1](#t1) | auto | [Instagram Trending VELOCITY Reels Editing in Mobile \| Capcut Video Editing \| Complete Tutorial 🌼](https://www.youtube.com/watch?v=SRjxOYGpSco) `SRjxOYGpSco` |
| 140 | 2024-12-21 | 6:11 | 146,163 | [T7](#t7) | auto | [Instagram Trending CINEMATIC TEXT Video Editing In Mobile \| Aesthetic Video Editing \| Capcut Edit](https://www.youtube.com/watch?v=8pQ5cHMuy_U) `8pQ5cHMuy_U` |
| 141 | 2024-12-26 | 12:19 | 117,203 | [T4](#t4) | auto | [BLUE BY YOUNG KAI SONG TRENDING REELS TUTORIAL IN CAPCUT \| CUTOUT ANIMATION REELS EDITING - CAPCUT 🌼](https://www.youtube.com/watch?v=VxlUyNbvOjQ) `VxlUyNbvOjQ` |
| 142 | 2024-12-27 | 2:40 | 44,970 | [T11](#t11) | auto | [Ha Ha Ha - Instagram Trending CAPCUT TEMPLATE Tutorial🔥 - (For Beginners)](https://www.youtube.com/watch?v=_WDnhvPJkSA) `_WDnhvPJkSA` |
| 143 | 2024-12-30 | 11:42 | 107,773 | [T11](#t11) | auto | [Jalebi Baby🌸 -  Instagram Trending Transition Reels Tutorial \| Capcut Video Editing \| Full Tutorial](https://www.youtube.com/watch?v=5tCrUFaDwu0) `5tCrUFaDwu0` |
| 144 | 2025-01-04 | 13:17 | 124,374 | [T12](#t12) | auto | [Instagram Trending LIFE FORCE Reels Video Editing In Mobile \| Capcut Video Editing \| Life Force Edit](https://www.youtube.com/watch?v=rnJV3oMGiAI) `rnJV3oMGiAI` |
| 145 | 2025-01-05 | 9:04 | 1,036,128 | [T4](#t4) | auto | [Instagram Trending CUTOUT Transition Reels Tutorial in Capcut \| Biker Reels Editing \| Full Tutorial](https://www.youtube.com/watch?v=QJg-w-PoMU8) `QJg-w-PoMU8` |
| 146 | 2025-01-11 | 17:04 | 225,990 | [T2](#t2) | auto | [Instagram Trending SMOOTH SLIDE TRANSITION Reels Video Editing in Mobile \| Capcut Video Editing](https://www.youtube.com/watch?v=3nVtVx5byFk) `3nVtVx5byFk` |
| 147 | 2025-01-22 | 6:09 | 95,163 | [T11](#t11) | auto | [Ahista Ahista🌸 - Instagram Trending Reels Tutorial in Capcut \| Full Tutorial ( Template )](https://www.youtube.com/watch?v=VYPFTuEcmwg) `VYPFTuEcmwg` |
| 148 | 2025-01-25 | 19:37 | 1,011,056 | [T4](#t4) | auto | [Trending Cutout Transition Reels Video Editing In Mobile \| Capcut Video Editing \| Complete Tutorial🔥](https://www.youtube.com/watch?v=8dg-_ScQOn8) `8dg-_ScQOn8` |
| 149 | 2025-01-28 | 11:54 | 191,658 | [T2](#t2) | auto | [Instagram Viral Squid Game SMOOTH TRANSITION Reels Video Editing \| Quality CC \| Capcut Edit](https://www.youtube.com/watch?v=0MGydCt8WV4) `0MGydCt8WV4` |
| 150 | 2025-02-01 | 12:30 | 54,239 | [T2](#t2) | auto | [KULO SA 🌸 - Instagram Trending Transition Reels Tutorial In Capcut \| SFX Smooth Transition Edit](https://www.youtube.com/watch?v=ahZEHleqS7I) `ahZEHleqS7I` |
| 151 | 2025-03-03 | 10:47 | 115,378 | [T6](#t6) | auto | [Instagram Trending Couple Lyrics Reels Video Editing In Capcut \| Picture Moving Lyrics Video Editing](https://www.youtube.com/watch?v=78ELkXs9RgY) `78ELkXs9RgY` |
| 152 | 2025-03-07 | 9:56 | 74,406 | [T14](#t14) | auto | [Red Bull Gives You Wings Trending Reels Edit \| Viral Reels Video Editing - Capcut ✨](https://www.youtube.com/watch?v=0oU71ekZLK0) `0oU71ekZLK0` |
| 153 | 2025-03-10 | 18:26 | 208,989 | [T6](#t6) | auto | [Instagram Trending Lyrics Reels Video Editing In Capcut \| Star Lyrics Reels Edit \|Complete Tutorial✨](https://www.youtube.com/watch?v=IhU_3rjdn_E) `IhU_3rjdn_E` |
| 154 | 2025-03-11 | 2:35 | 28,687 | [T11](#t11) | auto | [PULL UP✨ - Instagram Trending Reels Tutorial in Capcut \| Viral Capcut Template Editing](https://www.youtube.com/watch?v=2zzkODVU9kc) `2zzkODVU9kc` |
| 155 | 2025-03-19 | 6:45 | 22,302 | [T6](#t6) | auto | [Instagram Trending AESTHETIC Lyrics Reels Video Editing \| Soft Glow Effect \| Capcut Video Editing✨](https://www.youtube.com/watch?v=5LA5QpEuJNY) `5LA5QpEuJNY` |
| 156 | 2025-03-25 | 10:22 | 91,259 | [T12](#t12) | auto | [Trending Paper Cut IPL Reels Video Editing In Capcut 🤯 \| CSK IPL  Edits \| Complete Tutorial ✨](https://www.youtube.com/watch?v=RHsr4PEL6ao) `RHsr4PEL6ao` |
| 157 | 2025-04-04 | 18:08 | 25,254 | [T14](#t14) | auto | [Once In A Generation Trending Reels Video Editing In Mobile \| Bikers Reels Video Editing\|Capcut Edit](https://www.youtube.com/watch?v=u2lrnQ7A6RY) `u2lrnQ7A6RY` |
| 158 | 2025-04-11 | 7:51 | 57,195 | [T10](#t10) | auto | [How To Edit GYM Reels Video In Mobile \| Capcut Video Editing \| Complete Tutorial](https://www.youtube.com/watch?v=8JpQAVLzcv4) `8JpQAVLzcv4` |
| 159 | 2025-04-28 | 13:46 | 38,226 | [T2](#t2) | auto | [Instagram SMOOTH SFX Reels Transition in Capcut🔥✨](https://www.youtube.com/watch?v=SHPVwAxP2mY) `SHPVwAxP2mY` |
| 160 | 2025-04-29 | 2:10 | 42,858 | [T14](#t14) | auto | [How To Edit Smooth Motion Biker Reels Video In Capcut 🤯✨](https://www.youtube.com/watch?v=kXLRcsTvGEc) `kXLRcsTvGEc` |
| 161 | 2025-05-14 | 22:57 | 20,820 | [T2](#t2) | auto | [Advance EFX TRANSITION Reels Video Editing \| Complete Tutorial In Capcut](https://www.youtube.com/watch?v=1cgn1un8fGA) `1cgn1un8fGA` |
| 162 | 2025-05-15 | 5:50 | 1,214,497 | [T2](#t2) | auto | [How To Make Viral SMOOTH Transition in CAPCUT !!✨](https://www.youtube.com/watch?v=e8n4Z5eq_9A) `e8n4Z5eq_9A` |
| 163 | 2025-07-01 | 9:02 | 182,444 | [T2](#t2) | auto | [Trending Aesthetic SMOOTH TRANSITION Reels Tutorial \| Instagram Trending Edits \| Capcut Tutorial ⚡](https://www.youtube.com/watch?v=zLSa8NMYrzo) `zLSa8NMYrzo` |
| 164 | 2025-07-02 | 8:32 | 242,776 | [T11](#t11) | auto | [Sahiba Song🌼 - Instagram Trending Reels Tutorial In Capcut \| Full Tutorial ( Template)](https://www.youtube.com/watch?v=GeIxKcuxRNc) `GeIxKcuxRNc` |
| 165 | 2025-07-06 | 39:38 | 41,880 | [T2](#t2) | auto | [How To Edit SMOOTH TRANSITION Reels Video In Mobile \| Capcut Edit \| Complete Tutorial 🔥](https://www.youtube.com/watch?v=SHhCN0XyLgM) `SHhCN0XyLgM` |
| 166 | 2025-07-08 | 18:23 | 346,525 | [T2](#t2) | auto | [New Instagram Trending Transition Reels Tutorial \| Capcut Video Editing \| Complete Tutorial ✨](https://www.youtube.com/watch?v=6jLo_1NFJQs) `6jLo_1NFJQs` |
| 167 | 2025-07-10 | 4:24 | 71,181 | [T9](#t9) | auto | [Trending Bike Glow Effect And High Quality Tutorial \| Capcut 🔥](https://www.youtube.com/watch?v=6FNHRUOq22M) `6FNHRUOq22M` |
| 168 | 2025-07-16 | 4:22 | 39,959 | [T13](#t13) | auto | [How To Add HINDI Fonts In Capcut \| Capcut Hindi Fonts Problem Solve \| Capcut Hindi Text Problem Fix](https://www.youtube.com/watch?v=fBpSx98c9Yc) `fBpSx98c9Yc` |
| 169 | 2025-07-17 | 11:40 | 303,337 | [T1](#t1) | auto | [How To Edit REVERSE Speed Ramp Transition in Mobile \| Capcut Video Editing \| Full Tutorial ✨](https://www.youtube.com/watch?v=agpMTCKXYGk) `agpMTCKXYGk` |
| 170 | 2025-07-19 | 9:45 | 49,738 | [T2](#t2) | auto | [Teri Nazron Ka🌼 - Instagram Trending Transition Reels Tutorial In Capcut \| Viral Girls Reels Edits](https://www.youtube.com/watch?v=KWwrot36oWc) `KWwrot36oWc` |
| 171 | 2025-07-23 | 12:27 | 15,389 | [T3](#t3) | auto | [Trending Pooja Hegde Edits Tutorial🔥 \| 3D Smooth Transition Edit In Capcut 🌸](https://www.youtube.com/watch?v=6FDqZ_4t6xU) `6FDqZ_4t6xU` |
| 172 | 2025-07-28 | 10:14 | 1,027,335 | [T1](#t1) | auto | [Trending Smooth Slow Reverse Car Edit Tutorial In Capcut \| Car Reels Editing \| Complete Tutorial ✨](https://www.youtube.com/watch?v=N9j46zUiN8Y) `N9j46zUiN8Y` |
| 173 | 2025-07-31 | 11:00 | 12,650 | [T2](#t2) | auto | [How To Edit Smooth SFX Transition Reels Video In Capcut  \| Blurred Transition Edit \| Instagram Reels](https://www.youtube.com/watch?v=iVLkqVhpmlo) `iVLkqVhpmlo` |
| 174 | 2025-08-09 | 22:32 | 737,262 | [T6](#t6) | auto | [Instagram Trending Small Ratio Lyrics Reels Video Editing In Capcut \| Complete Tutorial ✨](https://www.youtube.com/watch?v=uR7IZemvWzc) `uR7IZemvWzc` |
| 175 | 2025-08-14 | 2:29 | 58,695 | [T13](#t13) | auto | [Trending SLOW SHUTTER SPEED Effect Reels Tutorial In Capcut ✨](https://www.youtube.com/watch?v=KsYhDIwRLHg) `KsYhDIwRLHg` |
| 176 | 2025-08-16 | 6:40 | 53,689 | [T12](#t12) | auto | [Trending Blue Emoji Troll Face Video Editing In Capcut \| Capcut Troll Face Edit \| Complete Tutorial](https://www.youtube.com/watch?v=aYbJbUVnEjc) `aYbJbUVnEjc` |
| 177 | 2025-08-18 | 17:40 | 21,323 | [T1](#t1) | auto | [Trending 500 Rupees Effect Transition Reels Video Editing In Mobile \| Capcut Video Editing🔥](https://www.youtube.com/watch?v=p02G0JjrjHw) `p02G0JjrjHw` |
| 178 | 2025-08-19 | 10:34 | 43,371 | [T9](#t9) | auto | [Car AGGRESSIVE SHAKE Reels Tutorial In Capcut ✨ \| Easy Beginners Tutorial.!!](https://www.youtube.com/watch?v=pY5FP9mVWkQ) `pY5FP9mVWkQ` |
| 179 | 2025-08-20 | 12:05 | 144,780 | [T11](#t11) | auto | [Pardesiya Song🌼 - Instagram Trending Reels Tutorial In Capcut \| Complete Tutorial (Template )](https://www.youtube.com/watch?v=eFxB2WKfS_E) `eFxB2WKfS_E` |
| 180 | 2025-08-21 | 10:52 | 23,718 | [T6](#t6) | auto | [Instagram Trending Double Lyrics Reels Video Editing In Capcut \| Lyrics Video Editing ✨](https://www.youtube.com/watch?v=jdcorfsor9Y) `jdcorfsor9Y` |
| 181 | 2025-08-23 | 2:33 | 45,840 | [T11](#t11) | auto | [Ek Sharir Hai Do Manushya Trending Reels Editing \| Instagram Trending Capcut Template Edit ✨](https://www.youtube.com/watch?v=cfoGxCgyrSw) `cfoGxCgyrSw` |
| 182 | 2025-08-24 | 10:00 | 11,779 | [T11](#t11) | auto | [Love'u Love'u Love'u Trending Reels Tutorial \| Capcut Video Editing \| Instagram Viral Reels Editing](https://www.youtube.com/watch?v=v9iVxpjzueY) `v9iVxpjzueY` |
| 183 | 2025-08-28 | 8:17 | 31,965 | [T10](#t10) | auto | [Instagram Trending GYM Reels Video Editing In Capcut \| Gym Edits Tutorial \| Complete Tutorial 🔥](https://www.youtube.com/watch?v=k7hewsoa6AU) `k7hewsoa6AU` |
| 184 | 2025-08-30 | 5:48 | 46,667 | [T1](#t1) | auto | [Instagram Trending SMOOTH VELOCITY Reels Tutorial In Mobile \| Capcut Video Editing \| Full Tutorial](https://www.youtube.com/watch?v=DyD8JCL1uG0) `DyD8JCL1uG0` |
| 185 | 2025-08-31 | 2:11 | 21,499 | [T11](#t11) | auto | [Obhodro Prem🌼 -  Instagram Trending Reels Tutorial In Capcut \| Kache Asho Na Trending Reels Editing](https://www.youtube.com/watch?v=Fv2BNcTuQBc) `Fv2BNcTuQBc` |
| 186 | 2025-09-11 | 7:23 | 57,727 | [T2](#t2) | auto | [New Trending South BGM Transition Reels Tutorial In Capcut \| Smooth Transition Edit \| Full Tutorial✨](https://www.youtube.com/watch?v=OiOByEgkFdE) `OiOByEgkFdE` |
| 187 | 2025-09-21 | 9:41 | 51,864 | [T5](#t5) | auto | [Instagram Trending Masking Overlay Reels Video Editing In Mobile \| Capcut Video Editing \| Cinematic](https://www.youtube.com/watch?v=fpsl86iz-pQ) `fpsl86iz-pQ` |
| 188 | 2025-09-25 | 1:27 | 16,760 | [T13](#t13) | auto | [Instagram Trending Small Ratio Cinematic Reels Tutorial In Capcut ✨](https://www.youtube.com/watch?v=zQeLPz9SvGY) `zQeLPz9SvGY` |
| 189 | 2025-10-12 | 2:30 | 267,192 | [T6](#t6) | auto | [Mai Tera Song 🌼 - Instagram Trending Aesthetic Lyrics Reels Tutorial In Capcut \| Hindi Lyrics](https://www.youtube.com/watch?v=4R5UQsWAyjg) `4R5UQsWAyjg` |
| 190 | 2025-10-16 | 14:13 | 51,641 | [T10](#t10) | auto | [Instagram Trending GYM CUTOUT Transition Video Editing In Mobile \| Capcut Video Editing \| Gym Edit](https://www.youtube.com/watch?v=9nF923GTQ-g) `9nF923GTQ-g` |
| 191 | 2025-10-18 | 2:47 | 109,689 | [T11](#t11) | auto | [Vekhegi Mainu Song 🌼 - Trending Reels Tutorial In Capcut \| Instagram Trending Reels Template Edit](https://www.youtube.com/watch?v=XiUziiJ50So) `XiUziiJ50So` |
| 192 | 2025-11-07 | 12:31 | 47,488 | [T2](#t2) | auto | [Trending SMOOTH TRANSITION Reels Tutorial In Capcut \| Easy Mobile Tutorial ( Step By Step) ✨](https://www.youtube.com/watch?v=Yn_H2CoNf0w) `Yn_H2CoNf0w` |
| 193 | 2025-11-12 | 1:16 | 11,903 | [T11](#t11) | auto | [Pal Pal Song🌼 - Trending Reels Video Tutorial In Capcut \| Instagram Trending Reels Template Edit](https://www.youtube.com/watch?v=s-BhWWamjkA) `s-BhWWamjkA` |
| 194 | 2025-11-19 | 6:52 | 23,848 | [T4](#t4) | auto | [How To Edit CUTOUT LAGGING Reels In CAPCUT ✨ \| Cute Girl Reels Edit ( Complete Tutorial )](https://www.youtube.com/watch?v=x6F0QKZoxgg) `x6F0QKZoxgg` |
| 195 | 2025-11-19 | 4:21 | 25,026 | [T2](#t2) | auto | ["Run To Me Conf" Trending Transition Reels Tutorial \| Instagram Trending Video Editing In Capcut](https://www.youtube.com/watch?v=yHw5cCEidbY) `yHw5cCEidbY` |
| 196 | 2025-11-22 | 27:37 | 580,466 | [T5](#t5) | auto | [Instagram Trending Masking Cutout Reels Editing Tutorial \| Spider-Man Edit \| Capcut Video Editing](https://www.youtube.com/watch?v=W37_LTMgTQk) `W37_LTMgTQk` |
| 197 | 2025-12-04 | 3:42 | 17,163 | [T12](#t12) | auto | [Trending Knock knock Song✨ - CINEMATIC REVERSE Reels Tutorial In Capcut !](https://www.youtube.com/watch?v=OImZOs_dpvM) `OImZOs_dpvM` |
| 198 | 2025-12-13 | 1:45 | 55,952 | [T9](#t9) | auto | [Instagram Trending Dust Explosion Body Effect Reels Editing \| Into Stardust Effect Capcut Tutorial](https://www.youtube.com/watch?v=-RWdP5SbKpM) `-RWdP5SbKpM` |
| 199 | 2025-12-23 | 22:10 | 22,845 | [T4](#t4) | auto | [Trending Split Cutout Transition Reels Video Editing In Capcut \| Viral Instagram Reels Edit 2026🔥](https://www.youtube.com/watch?v=4POjVPZmvTY) `4POjVPZmvTY` |
| 200 | 2025-12-30 | 2:29 | 26,524 | [T2](#t2) | auto | [First Kiss Song Reels Editing 🌼 - Instagram Trending Loading Transition Reels Tutorial In Capcut](https://www.youtube.com/watch?v=_Bu07hZcnHo) `_Bu07hZcnHo` |
| 201 | 2026-02-23 | 6:27 | 22,439 | [T2](#t2) | auto | [Dupattawali🌼 - Instagram Trending Transition Reels Tutorial In Capcut \| Full Tutorial In Mobile ✨](https://www.youtube.com/watch?v=McN54nhwYSc) `McN54nhwYSc` |
| 202 | 2026-02-25 | 7:45 | 66,045 | [T4](#t4) | auto | [How To Make Viral Smooth CUTOUT Transition Edit In Capcut 🔥 \| Capcut Trending Edit Tutorial 2026](https://www.youtube.com/watch?v=2XuCz_jBKN8) `2XuCz_jBKN8` |
| 203 | 2026-03-11 | 6:08 | 9,126 | [T12](#t12) | auto | [How To Edit Movie Romantic Reels In CapCut ✨ \| Instagram Viral Reel Editing Tutorial 2026](https://www.youtube.com/watch?v=DyxbrTA4r7g) `DyxbrTA4r7g` |
| 204 | 2026-03-17 | 6:02 | 56,407 | [T11](#t11) | auto | [Trending Dass Da Da Da Reels Tutorial \| Instagram Most Viral Reels Video Editing Tutorial In Capcut](https://www.youtube.com/watch?v=-9qTGVfpLko) `-9qTGVfpLko` |
| 205 | 2026-05-26 | 14:23 | 120,182 | [T2](#t2) | auto | [Trending Sullu Luu Luu Zoom In Transition Bike Reels Edit Tutorial In Mobile \| CapCut Video Editing✨](https://www.youtube.com/watch?v=XOFfCI3Sgxs) `XOFfCI3Sgxs` |
| 206 | 2026-08-04 | 12:17 | 9,951 | [T2](#t2) | auto | [Instagram Trending ZOOM IN SMOOTH Transition Reels Tutorial In Capcut !!](https://www.youtube.com/watch?v=qLfBWHZQDRk) `qLfBWHZQDRk` |
| 207 | 2026-09-09 | 6:27 | 8,257 | [T2](#t2) | auto | [How to Make ' FAST CUT ' Trending Transition in CapCut \| Instagram Reels Editing Tutorial 🔥](https://www.youtube.com/watch?v=xM5WgXXH8UM) `xM5WgXXH8UM` |
| 208 | 2026-10-08 | 2:23 | 7,647 | [T11](#t11) | auto | [Trending Banga Chada Lo Kudiyon Reels Template Edit In CapCut \| Viral Instagram Reels Editing 🔥](https://www.youtube.com/watch?v=qgD-qiKOsRw) `qgD-qiKOsRw` |
| 209 | 2026-12-04 | 7:34 | 2,390 | [T9](#t9) | auto | [Invisible Car Reveal Transition Edit In Capcut Mobile ✨](https://www.youtube.com/watch?v=zTg1PuNN9Go) `zTg1PuNN9Go` |
| 210 | 2026-12-09 | 16:08 | 14,696 | [T1](#t1) | auto | [Trending Car Cutout Speed Ramp Editing Tutorial In CapCut \| Car Reels Editing \| Complete Tutorial 🔥](https://www.youtube.com/watch?v=UT4jPMZHNEM) `UT4jPMZHNEM` |
| 211 | 2026-12-14 | 8:33 | 1,167 | [T10](#t10) | auto | [How To Edit Gym Reels in CapCut 🔥 \| Gym Video Editing Tutorial \| CapCut Complete Tutorial](https://www.youtube.com/watch?v=oULgaUtSAg8) `oULgaUtSAg8` |

## 3. Tutorial families (summary)

| # | Family / tutorial | Videos | Core exact values |
|---|---|---:|---|
| [T0](#t0) | Core beat sync | 211 | 9:16, 1080p/2K/4K, 30/60 fps; Auto beats Medium/Full; 0.5x-0.8x + Smooth Slow Motion Better Quality; KFs + Flow 2; 0.3-0.5 s cuts |
| [T1](#t1) | Velocity / speed ramp | 15 | Hero 3.1 s; Curve > Custom valley; smoother Better Quality; Graph Cubic/Ease Out; cutout 0.5 s on 2nd beat; 2 beats per clip; speed 6x-10x then 0.4 s |
| [T2](#t2) | Smooth transitions | 34 | Curve middle to bottom, sides up; KFs + Flow 2; White Flash 0.1 s; Blurry Focus/Oblique Blur all videos + KFs blur 0→50%→0, 0.6 s; Horizontal Blur 50% |
| [T3](#t3) | 3D photo zoom | 4 | 4 photos, 0.5x-0.7x + Better Quality; 3D Zoom all; HDR size 25, amount 12, intensity 23-30, filter 54, glow 100, range 28; Scale 125% + Flow 2; Fade Out |
| [T4](#t4) | Cutout transitions | 8 | 0.5x + Better Quality all; Freeze > Overlay 1 s; Remove BG Auto; KFs Flow 2; SWOOSH In 0.5-0.67 s; Vertical Blur all except first |
| [T5](#t5) | Masking / compositing | 6 | 15-20 photos 4:3 × 0.1 s; hero 2 s 0.4x; black layer > Mask Rectangle > round corners > Invert; KFs per beat; chroma green |
| [T6](#t6) | Lyrics reels | 26 | 2048x642 bg; manual beats per lyric line, ≥3 at voice change; Type 2 full length; Zoom In on voice change; shadow black opacity 10 blur 5; cutout stroke Luminous black |
| [T7](#t7) | Text effects | 6 | Rubik font, word per beat; Mask Rectangle frame; word red + white Glow; Type 2 + Fade Out; Tracking subject; text behind person via export + cutout overlay |
| [T8](#t8) | Glow / color / quality | 13 | Soft glow Adjust (+4-5/-3 to -4/+5/+10/+10/+10), Green Yellow ~30, Soft 60, Edge Glow 13; Delicate Rays 70/90/100/70/100/100/0; sunlight Adjust +10/+7-8/80/80; Ultra HD; dark grade HSL/Curve/Vignette/Grain |
| [T9](#t9) | Bike / car VFX | 21 | Sunlight Blend Filter/Screen + Adjust; White Flash shortest speed +50%; Night Club shake KFs 0→full→0; Oblique Blur same length; Jitter; Black Flash 2 twist 0 size/intensity <20; AI invisible car |
| [T10](#t10) | Gym reels | 5 | Photos 1.6/2.0/2.7 s; B&W Saturation 0, Brilliance +10, Sharpen 30-50, Clarity 40, Blacks -5, Vignette 20; Rising Blur In + Fade Out; red words; Black Flash speed 80 |
| [T11](#t11) | Template edits | 18 | VPN ON; Templates > Stretch Template > Stretch Filter > delete template music > Add Audio Extracted > filter Pixel Stretch; Unfold 0.5 s; 1080p/60 fps |
| [T12](#t12) | Trend / celebrity edits | 37 | 9 clips slow-mo; clip 3 Freeze > Overlay 0.3 s Remove BG; KFs Flow 2; Jitter; Mix transition; Fade Out 0.5 s all; noise overlay Blend Filter; HDR 25/12/10-15/range 20; side border mask Invert |
| [T13](#t13) | Layout / utility | 10 | Kruti Dev 0010 + converter; PicsArt transparent PNG > Blend Overlay; black side curves Mask Rectangle Invert; Old Footage speed 30-35 density 80-90; Stuck Frame speed 65-70 size 25-30; microwave 2.6 s + Reverse |
| [T14](#t14) | Car reels | 8 | Manual beats on waveform peaks; Speed > Motion Blur Blur 80% Blend 50%; mute clips + extracted song; overlay cutout blend ~80%; 9:16 1080p |

## 4. Shared channel method (the "Shailesh formula")

Almost every CapCut tutorial on this channel follows the same skeleton. Learn this once, then add the family-specific layer from the tutorial.

1. **Song first.** Extract audio from a reel/song (`Add Audio > Extracted`), mute the camera clips.
2. **Beat markers.** `Auto Generate` beats at Medium (photo/text cuts) or Full (exact music sync); delete early/weak beats; add manual beats on waveform peaks when needed.
3. **Cut on beats.** Trim/split clips to markers: 0.3-0.5 s for trend/lyrics cuts, 1.0-2.7 s for calm/gym/template cuts.
4. **Slow and smooth.** `Speed 0.5x-0.8x` + `Smooth Slow Motion > Better Quality`; for speed ramps use `Speed > Curve > Custom` with the slow valley.
5. **Motion.** Start/end keyframes with `Graph > Flow 2`; pinch zoom 100% → 125-130%; rotate/move slightly; add cutouts via Freeze > Overlay + Remove Background.
6. **Bridge and hit.** Short transitions (White Flash 0.1 s, Vertical Blur, Mix, Movement drop, Blurry/Oblique Blur) and short SFX (0.1-0.3 s) on the beat.
7. **Look.** One of: soft glow (Adjust + Green Yellow + Soft/Edge Glow), HDR (size 25, amount 12), B&W gym grade, dark bike/car grade, sunlight overlay, Delicate Rays horizontal glow.
8. **Text.** 1-3 short lines, bold font, key word in accent color (red), black shadow, Type 2 / Rising Blur In / Fade Out; Type 2 lyric lines on each beat.
9. **Export.** 1080p (2K/4K when possible), 60 fps for smooth motion; Ultra HD image quality setting if present.

**Exact-value cheat sheet (most reused numbers):**

| Setting | Value |
|---|---|
| Reels project | 9:16, 1080x1920, 1080p (2K/4K optional), 30 fps normal / 60 fps slow-mo & speed ramps |
| Smooth slow motion | Speed 0.4x-0.8x + Smooth Slow Motion > Better Quality |
| Zoom keyframes | KF start/end, Scale 125-130%, Graph > Flow 2 |
| Cut lengths | 0.3-0.5 s fast; 1.0-2.7 s calm; 2.4 s stuck-frame clip |
| Transition lengths | 0.1 s flash; 0.2-0.4 s motion; 0.5-0.6 s blur/unfold |
| SFX / whoosh | 0.1-0.3 s at speed/shot change |
| HDR | size 25, amount 12, intensity 10-15 or 23-30, filter 54, glow 100 or lower, range 20-28 |
| Soft glow | Adjust Brightness +4-5, Contrast -3 to -4, Saturation +5, Sharpness +10, Highlights +10, Shadows +10; Green Yellow ~30; Lens Soft softness 60; Edge Glow ~13 |
| Delicate Rays | glow 70, range 90, size 100, soft light 70, saturation 100, atmosphere 100, filter 0 |
| Bike/car sunlight | Contrast +10, Saturation +7-8, Sharpness 80, Clarity 80; Blend Filter/Screen; Ultra HD |
| Gym B&W | Saturation 0, Brilliance +10, Sharpen 30-50, Clarity 40, Blacks -5, Vignette 20; Black Flash speed 80 |
| Dark bike grade | Exposure/Brightness slightly down, Contrast slightly up, Saturation down; HSL red sat up & luminance +30, yellow/green/blue desaturate; Curve highs up, mids/shadows down, blacks slight up; Vignette + Grain + Sharpness up |
| Car reel Motion Blur | Blur 80%, Blend 50% (50-60 acceptable) |
| Old Footage | speed 30-35, filter 0, atmosphere lower, density 80-90, All Videos |
| Stuck Frame | speed 65-70, size 25-30; copy per matching section; Black Flash 2 twist 0, size/intensity low |
| Microwave | first clip 2.6 s; Curve > Flash In per clip; duplicate + Reverse |

## 5. Top 15 videos by views (among the 211)

| Rank | Views | Date | Len | Tutorial | Title |
|---:|---:|---|---:|---|---|
| 1 | 1,247,946 | 2024-12-05 | 16:20 | [T2](#t2) | [Instagram Trending TRANSITION Reels Video Editing In Mobile \| Capcut Video Editing \| Full Tutorial 🌸](https://www.youtube.com/watch?v=d3BfFaW8_Hk) `d3BfFaW8_Hk` |
| 2 | 1,214,497 | 2025-05-15 | 5:50 | [T2](#t2) | [How To Make Viral SMOOTH Transition in CAPCUT !!✨](https://www.youtube.com/watch?v=e8n4Z5eq_9A) `e8n4Z5eq_9A` |
| 3 | 1,074,971 | 2023-03-15 | 7:54 | [T6](#t6) | [Glowing Text Lyrics Editing ~ Capcut \| Instagram Reels Glow Lyrics Video Editing Tutorial](https://www.youtube.com/watch?v=SDVYfyTVdJU) `SDVYfyTVdJU` |
| 4 | 1,036,128 | 2025-01-05 | 9:04 | [T4](#t4) | [Instagram Trending CUTOUT Transition Reels Tutorial in Capcut \| Biker Reels Editing \| Full Tutorial](https://www.youtube.com/watch?v=QJg-w-PoMU8) `QJg-w-PoMU8` |
| 5 | 1,027,335 | 2025-07-28 | 10:14 | [T1](#t1) | [Trending Smooth Slow Reverse Car Edit Tutorial In Capcut \| Car Reels Editing \| Complete Tutorial ✨](https://www.youtube.com/watch?v=N9j46zUiN8Y) `N9j46zUiN8Y` |
| 6 | 1,011,056 | 2025-01-25 | 19:37 | [T4](#t4) | [Trending Cutout Transition Reels Video Editing In Mobile \| Capcut Video Editing \| Complete Tutorial🔥](https://www.youtube.com/watch?v=8dg-_ScQOn8) `8dg-_ScQOn8` |
| 7 | 882,468 | 2023-03-19 | 12:17 | [T1](#t1) | [Smooth Speed Ramp TRANSITION Effects CAR Reels Tutorial\|Edit Super Car's Reels Like frzeditz ~Capcut](https://www.youtube.com/watch?v=i6aJwaDhk_8) `i6aJwaDhk_8` |
| 8 | 779,474 | 2023-10-30 | 8:06 | [T6](#t6) | [Trending Glowing Text Lyrics Reels Editing ~ Capcut Tutorial ✨](https://www.youtube.com/watch?v=7JoebC0OwS8) `7JoebC0OwS8` |
| 9 | 777,245 | 2024-11-14 | 21:50 | [T2](#t2) | [Instagram SMOOTH Reels Transition Editing in Mobile \| Capcut Video Editing \| Full Tutorial🌸](https://www.youtube.com/watch?v=Tk5XqZ3alTg) `Tk5XqZ3alTg` |
| 10 | 740,292 | 2023-12-20 | 7:41 | [T6](#t6) | [BEHIND LYRICS REELS VIDEO EDITING IN CAPCUT \|\| WITH 4K VIDEO QUALITY ⚡](https://www.youtube.com/watch?v=tJy4k6Kz4NQ) `tJy4k6Kz4NQ` |
| 11 | 737,262 | 2025-08-09 | 22:32 | [T6](#t6) | [Instagram Trending Small Ratio Lyrics Reels Video Editing In Capcut \| Complete Tutorial ✨](https://www.youtube.com/watch?v=uR7IZemvWzc) `uR7IZemvWzc` |
| 12 | 709,237 | 2023-06-30 | 17:09 | [T6](#t6) | [New Trending Instagram Lyrics Reels Video Editing \| Picture Moving Lyrics Reels Tutorial ~ Capcut](https://www.youtube.com/watch?v=GC_A7ZcB3hg) `GC_A7ZcB3hg` |
| 13 | 653,480 | 2024-08-09 | 11:06 | [T4](#t4) | [VIRAL CUTOUT SMOOTH TRANSITION REELS TUTORIAL - CAPCUT ✨](https://www.youtube.com/watch?v=trw7sBRNi8s) `trw7sBRNi8s` |
| 14 | 580,466 | 2025-11-22 | 27:37 | [T5](#t5) | [Instagram Trending Masking Cutout Reels Editing Tutorial \| Spider-Man Edit \| Capcut Video Editing](https://www.youtube.com/watch?v=W37_LTMgTQk) `W37_LTMgTQk` |
| 15 | 465,821 | 2023-04-17 | 4:19 | [T8](#t8) | [TRENDING TEXTURE EDIT \| INSTAGRAM TRENDING TEXTURE REELS VIDEO EDITING \| New Capcut Template ✨](https://www.youtube.com/watch?v=_gOSToYx48g) `_gOSToYx48g` |

## 6. Gaps, guesses and unverified items

- **No visual frame check.** Everything was extracted from titles, descriptions, metadata and auto-captions. Effects that only appear visually (no spoken number) can be missing.
- **Garbled auto-caption names.** CapCut UI names in captions are often wrong: e.g. "Blurry Focus" (likely Blurry Focus / Oblique Blur), "Sec" (shake effect), "Spire" font (likely elegant serif), "Sec Down/Drop" (Movement transition), "Flow 2/Flow Two", "Real Sense" font, "Black Flash To/Two", "Jitter/Camera Shake". These are tagged `C` or `V` in the tutorials.
- **One video without auto captions:** `akuwrg0ZdKw`; Whisper transcript status: available (local faster-whisper `base`) but noisy/code-mixed, so details for this video are limited; title, description and metadata were used as the main source.
- **358 other channel videos** without "CapCut" in the title were only title-scanned. Some of them probably use CapCut too (e.g. general editing, Instagram tricks). They are not in these 211.
- **Cross-family values.** A few values in the "other values seen" rows come from transcripts mapped to other families (e.g. glow % on a car/lyric video); they are examples, not a required part of this tutorial's recipe.
- **App version.** Slider names and ranges differ between CapCut versions and regions; labels marked `V` must be checked in your app.
- **Local files.** No repo file was changed. Reminder: `cookies.txt` (if present) must never be committed to git.
