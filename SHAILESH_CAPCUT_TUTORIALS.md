# SHAILESH TUTORIALS — CapCut tutorials (step-by-step, exact values, machine plans)

Channel: [https://www.youtube.com/@ShaileshTutorials](https://www.youtube.com/@ShaileshTutorials) · Analysis date: 2026-12-17 · Companion files: `CHANNEL_SHAILESH_NOTES.md`, `shailesh_tutorials.json`

## How to use this file

Every CapCut-titled video on the channel (211 videos) is grouped into **14 tutorial families**, plus **T0 Core beat sync** which is the shared method behind all of them. Each tutorial has:

- **Goal and level** — what you make and who it is for.
- **Exact values** — numbers exactly as spoken in the videos, with the video ID.
- **Steps** — UI path, values and expected result.
- **Machine plan** — a compact text plan a machine or AI can follow. The same plan is inside `shailesh_tutorials.json` as structured JSON (`tutorials[].machine_plan.steps[]` with `op`, `ui`, `params`, `expect`, `evidence`).
- **Checks** and **common mistakes**.

**Source tags:** `S:<video_id>` = spoken/shown in that video's captions. `C:<video_id>` = name taken from auto-captions, spelling may be wrong. `R` = recommended starting value added by this analysis (not spoken in the video). `V` = verify the label in your CapCut version. Values in brackets like `[R]` are recommendations.

**Important limits:** These notes come from titles, descriptions, metadata and auto-captions (Hindi/Hinglish). Auto-captions sometimes garble CapCut UI names (e.g. "Blurry Focus", "Sec", "Spire"). No frame-by-frame visual check was done, so visual-only settings may be missing. Always check the named effect in your own CapCut app. Full video table and gaps: `CHANNEL_SHAILESH_NOTES.md`.

## Tutorial index

| # | Tutorial | Level | Videos |
|---|---|---|---|
| T0 | [Core: beat sync any CapCut edit (the channel's base method)](#t0) | Beginner | 211 |
| T1 | [Velocity edit: speed ramp with a freeze/cutout pop on the beat](#t1) | Intermediate | 15 |
| T2 | [Smooth transitions: speed curve, zoom keyframes and blur/flash bridges](#t2) | Intermediate | 34 |
| T3 | [3D photo zoom: turn still photos into moving 3D beats](#t3) | Beginner | 4 |
| T4 | [Cutout transitions: freeze, remove background, Swoosh in](#t4) | Intermediate | 8 |
| T5 | [Masking and compositing: rounded frame mask and cutout layers](#t5) | Advanced | 6 |
| T6 | [Lyrics reels: beat-cut background, typed lyric lines and cutout decoration](#t6) | Intermediate | 26 |
| T7 | [Text effects: cinematic words, word colors, text behind subject and tracking](#t7) | Intermediate | 6 |
| T8 | [Glow, color and quality: soft glow, HDR sharpen, cinematic grade, dark bike grade](#t8) | Beginner | 13 |
| T9 | [Bike and car VFX: sunlight overlay, shake, blast and invisible-car reveal](#t9) | Intermediate | 21 |
| T10 | [Gym reels: photo clips + slow-motion cuts + bold dialogue text](#t10) | Beginner | 5 |
| T11 | [Template edits: use a CapCut template and replace music/clips](#t11) | Beginner | 18 |
| T12 | [Trend and celebrity edits: slow-mo clips, cutout overlay, HDR, flash and mix transitions](#t12) | Intermediate | 37 |
| T13 | [Layout and utility edits: fonts, watermarks, curved frames, Old Footage, Stuck Frame, microwave, covers](#t13) | Beginner to intermediate | 10 |
| T14 | [Car reels: beat-cut car montage with Motion Blur and mix overlay](#t14) | Beginner | 8 |

---

<a id="t0"></a>

## T0. Core: beat sync any CapCut edit (the channel's base method)

**Level:** Beginner  
**Goal:** Build the common base used by almost all Shailesh Tutorials edits: song beats, clips cut to beats, smooth slow motion, zoom keyframes and export.  
**Source videos:** 211

**What you learn:**
- Make a 9:16 project and set resolution and frame rate.
- Extract audio and generate beats automatically or by hand.
- Fit clips to beats with Speed, Curve and Smooth Slow Motion.
- Use start/end keyframes with Graph Flow 2 for smooth zoom.
- Export at the highest quality the phone supports.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Project ratio / size | 9:16, 1080x1920 (2K or 4K if the phone exports it) | R; high quality seen as 1080p/2K/4K in S:SHhCN0XyLgM, S:mnrRmZbo9Iw, S:Yn_H2CoNf0w |
| Frame rate | 30 fps normal; 60 fps for speed ramps, slow motion and car/bike clips | S:SHhCN0XyLgM (60 fps), S:O-jELn_sA8s (60 fps); R for others |
| Beat intensity | "Medium" for fast photo/text cuts, "Full" (highest) for exact music sync | S:oULgaUtSAg8 (medium), S:e8n4Z5eq_9A (full), S:pY5FP9mVWkQ (full) |
| Main clip slow speed | 0.5x to 0.8x (seen: 0.4x, 0.5x, 0.6x, 0.7x, 0.8x) | S:UT4jPMZHNEM 0.8x; S:2XuCz_jBKN8 0.5x; S:6FDqZ_4t6xU 0.5x-0.7x; S:W37_LTMgTQk 0.4x |
| Smooth slow motion | Speed > Smooth Slow Motion (Smooth) > Better Quality > Done | S:UT4jPMZHNEM, S:e8n4Z5eq_9A, S:oULgaUtSAg8, S:2XuCz_jBKN8 |
| Zoom keyframes | Start KF scale 100%, end KF scale 125%-130%, Graph > Flow 2 | S:oULgaUtSAg8, S:YsdJep6euYI, S:6FDqZ_4t6xU (125%) |
| Cut length on beat | 0.3 s to 0.5 s for photo/trend cuts; 1.0 s to 2.7 s for calm or gym edits | S:xapsATSNK2A 0.3 s; S:O-jELn_sA8s 2.4 s; S:oULgaUtSAg8 1.6/2.0/2.7 s |
| Export | 1080p (or 2K/4K), 60 fps when smoothness matters; leave advanced settings on default | S:SHhCN0XyLgM (2K, 60 fps), S:GeIxKcuxRNc (1080p), S:BwEKKYR8KRk (export and post) |
| Audio level | Mute original clips (Volume 0) when you add a song; size sound effects small (0.1 s to 0.3 s) | S:pY5FP9mVWkQ (all clips muted), S:KSsTU6xpeO4 (0.1-0.2 s), S:sBpJUYN6qb8 (0.1-0.2 s) |

### Steps

1. **Create the project.** UI: `CapCut Home > New project`. Set: `ratio = 9:16`; `resolution = 1080p (2K/4K optional)`; `fps = 30 (60 for slow motion)`. Result: Empty timeline, preview is vertical 9:16. Evidence: `R`
2. **Add media.** UI: `New project > Photos / Videos > pick files > Add`. Set: `clip_count = 1 to 20`; `order = story order, hook first`. Result: All clips sit on the main track. Evidence: `S:oULgaUtSAg8, S:UT4jPMZHNEM`
3. **Extract the song.** UI: `Timeline > + > Audio > Extract > pick a reel/video > Extract`. Set: `audio_length_sec = match video target length`. Result: Audio waveform appears below the clips. Evidence: `S:e8n4Z5eq_9A, S:6FNHRUOq22M, S:L4yl3bYqU1k`
4. **Find beats.** UI: `Tap audio clip > Beats > Auto Generate > choose intensity > Done`. Set: `intensity = Medium or Full`; `auto_markers = keep only real downbeats`. Result: Beat markers show above the audio waveform. Evidence: `S:e8n4Z5eq_9A, S:oULgaUtSAg8, S:pY5FP9mVWkQ`
5. **Clean and add beats.** UI: `Tap audio > Beats > play > + on strong waveform peaks; tap unwanted marker to delete`. Set: `early_beats = delete intro markers before the drop`; `min_spacing_sec = 0.3`. Result: Every marker lines up with a peak you can hear. Evidence: `S:e8n4Z5eq_9A, S:6FDqZ_4t6xU, S:W37_LTMgTQk`
6. **Cut clips to beats.** UI: `Tap clip > Split (or drag the right edge) > align edge to beat marker`. Set: `clip_length_sec = 0.3 to 1.0 (fast) or 2.4 to 2.7 (calm)`. Result: Each clip starts on a beat marker; last clip ends at song end. Evidence: `S:xapsATSNK2A, S:O-jELn_sA8s, S:oULgaUtSAg8`
7. **Fit speed to the beat.** UI: `Tap clip > Speed > Normal or Curve > Custom`. Set: `normal_speed = 0.5x to 0.8x`; `smooth_slow_motion = ON > Better Quality`; `curve = middle points down (sides up)`. Result: Clip fills the beat gap with no black frame. Evidence: `S:UT4jPMZHNEM, S:e8n4Z5eq_9A, S:O-jELn_sA8s`
8. **Zoom with keyframes.** UI: `Tap clip > Keyframe (diamond) at start and end > pinch to zoom > Graph > Flow 2`. Set: `start_scale_pct = 100`; `end_scale_pct = 125 to 130`; `graph = Flow 2`. Result: Motion eases in and out; no jump at the join. Evidence: `S:oULgaUtSAg8, S:YsdJep6euYI, S:6FDqZ_4t6xU`
9. **Add sound effect.** UI: `Audio > Sound Effects > search (whoosh, boom, riser) > place on the beat > shorten`. Set: `length_sec = 0.1 to 0.3`; `SFX_volume_pct = 50 to 80 [R]`. Result: Effect peak sits exactly on the cut. Evidence: `S:sBpJUYN6qb8, S:KSsTU6xpeO4, S:6FDqZ_4t6xU`
10. **Mute camera audio when music plays.** UI: `Tap each clip > Volume > 0`. Set: `clip_volume = 0 (or 10-20 if you keep live sound) [R]`. Result: Only the song and added SFX are heard. Evidence: `S:pY5FP9mVWkQ, S:L4yl3bYqU1k`
11. **Grade and export.** UI: `Tap clip > Adjust (or main menu > Adjust) > set values > Export`. Set: `resolution = 1080p/2K/4K`; `fps = 30/60`; `format = MP4`. Result: Export finishes with no error and preview matches timeline. Evidence: `S:GeIxKcuxRNc, S:SHhCN0XyLgM, S:mnrRmZbo9Iw`

### Machine plan (copyable)

```text
PLAN core-beat-sync v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=30
STEP 01 | OP Create the project | UI CapCut Home > New project | PARAMS ratio=9:16; resolution=1080p (2K/4K optional); fps=30 (60 for slow motion) | EXPECT Empty timeline, preview is vertical 9:16 | EVIDENCE R
STEP 02 | OP Add media | UI New project > Photos / Videos > pick files > Add | PARAMS clip_count=1 to 20; order=story order, hook first | EXPECT All clips sit on the main track | EVIDENCE S:oULgaUtSAg8, S:UT4jPMZHNEM
STEP 03 | OP Extract the song | UI Timeline > + > Audio > Extract > pick a reel/video > Extract | PARAMS audio_length_sec=match video target length | EXPECT Audio waveform appears below the clips | EVIDENCE S:e8n4Z5eq_9A, S:6FNHRUOq22M, S:L4yl3bYqU1k
STEP 04 | OP Find beats | UI Tap audio clip > Beats > Auto Generate > choose intensity > Done | PARAMS intensity=Medium or Full; auto_markers=keep only real downbeats | EXPECT Beat markers show above the audio waveform | EVIDENCE S:e8n4Z5eq_9A, S:oULgaUtSAg8, S:pY5FP9mVWkQ
STEP 05 | OP Clean and add beats | UI Tap audio > Beats > play > + on strong waveform peaks; tap unwanted marker to delete | PARAMS early_beats=delete intro markers before the drop; min_spacing_sec=0.3 | EXPECT Every marker lines up with a peak you can hear | EVIDENCE S:e8n4Z5eq_9A, S:6FDqZ_4t6xU, S:W37_LTMgTQk
STEP 06 | OP Cut clips to beats | UI Tap clip > Split (or drag the right edge) > align edge to beat marker | PARAMS clip_length_sec=0.3 to 1.0 (fast) or 2.4 to 2.7 (calm) | EXPECT Each clip starts on a beat marker; last clip ends at song end | EVIDENCE S:xapsATSNK2A, S:O-jELn_sA8s, S:oULgaUtSAg8
STEP 07 | OP Fit speed to the beat | UI Tap clip > Speed > Normal or Curve > Custom | PARAMS normal_speed=0.5x to 0.8x; smooth_slow_motion=ON > Better Quality; curve=middle points down (sides up) | EXPECT Clip fills the beat gap with no black frame | EVIDENCE S:UT4jPMZHNEM, S:e8n4Z5eq_9A, S:O-jELn_sA8s
STEP 08 | OP Zoom with keyframes | UI Tap clip > Keyframe (diamond) at start and end > pinch to zoom > Graph > Flow 2 | PARAMS start_scale_pct=100; end_scale_pct=125 to 130; graph=Flow 2 | EXPECT Motion eases in and out; no jump at the join | EVIDENCE S:oULgaUtSAg8, S:YsdJep6euYI, S:6FDqZ_4t6xU
STEP 09 | OP Add sound effect | UI Audio > Sound Effects > search (whoosh, boom, riser) > place on the beat > shorten | PARAMS length_sec=0.1 to 0.3; SFX_volume_pct=50 to 80 [R] | EXPECT Effect peak sits exactly on the cut | EVIDENCE S:sBpJUYN6qb8, S:KSsTU6xpeO4, S:6FDqZ_4t6xU
STEP 10 | OP Mute camera audio when music plays | UI Tap each clip > Volume > 0 | PARAMS clip_volume=0 (or 10-20 if you keep live sound) [R] | EXPECT Only the song and added SFX are heard | EVIDENCE S:pY5FP9mVWkQ, S:L4yl3bYqU1k
STEP 11 | OP Grade and export | UI Tap clip > Adjust (or main menu > Adjust) > set values > Export | PARAMS resolution=1080p/2K/4K; fps=30/60; format=MP4 | EXPECT Export finishes with no error and preview matches timeline | EVIDENCE S:GeIxKcuxRNc, S:SHhCN0XyLgM, S:mnrRmZbo9Iw
ASSERT Every clip edge sits on a beat marker (zoom timeline to max to check).
ASSERT No black frames at joins: last frame of clip A and first frame of clip B both fill 9:16.
ASSERT Background music starts at 0.0 s unless the intro is part of the edit.
ASSERT Speed curve clip keeps the same total length after you close the Curve editor.
ASSERT Exported video plays with sound and is not cropped or letterboxed.
AVOID Do not cut on every auto beat. Delete beats that are not real hits (intro noise, speech).
AVOID Do not slow a clip without Smooth Slow Motion > Better Quality; it looks stuttery.
AVOID Do not leave camera audio on under a loud song; you hear two songs at once.
AVOID Do not export at 480p/720p when the final is 1080p or higher.
AVOID Curve editing changes clip length only if you keep the total length equal to the original (or to the beat gap).
```

### Checks before export
- [ ] Every clip edge sits on a beat marker (zoom timeline to max to check).
- [ ] No black frames at joins: last frame of clip A and first frame of clip B both fill 9:16.
- [ ] Background music starts at 0.0 s unless the intro is part of the edit.
- [ ] Speed curve clip keeps the same total length after you close the Curve editor.
- [ ] Exported video plays with sound and is not cropped or letterboxed.

### Common mistakes
- Do not cut on every auto beat. Delete beats that are not real hits (intro noise, speech).
- Do not slow a clip without Smooth Slow Motion > Better Quality; it looks stuttery.
- Do not leave camera audio on under a loud song; you hear two songs at once.
- Do not export at 480p/720p when the final is 1080p or higher.
- Curve editing changes clip length only if you keep the total length equal to the original (or to the beat gap).

<details><summary><b>Source videos in this tutorial</b></summary>

This is the shared base method used by all 211 videos. Main evidence examples:

- `oULgaUtSAg8` — How To Edit Gym Reels in CapCut 🔥 | Gym Video Editing Tutorial | CapCut Complete Tutorial (2026-12-14, 1,167 views)
- `e8n4Z5eq_9A` — How To Make Viral SMOOTH Transition in CAPCUT !!✨ (2025-05-15, 1,214,497 views)
- `UT4jPMZHNEM` — Trending Car Cutout Speed Ramp Editing Tutorial In CapCut | Car Reels Editing | Complete Tutorial 🔥 (2026-12-09, 14,696 views)
- `pY5FP9mVWkQ` — Car AGGRESSIVE SHAKE Reels Tutorial In Capcut ✨ | Easy Beginners Tutorial.!! (2025-08-19, 43,371 views)
- `YsdJep6euYI` — SHRADDHA KAPOOR Viral Reels Edits Tutorial - Capcut 🔥 (2024-09-03, 23,519 views)
- `6FDqZ_4t6xU` — Trending Pooja Hegde Edits Tutorial🔥 | 3D Smooth Transition Edit In Capcut 🌸 (2025-07-23, 15,389 views)

The JSON `tutorials[0].source_video_ids` lists all 211 IDs.

</details>

---

<a id="t1"></a>

## T1. Velocity edit: speed ramp with a freeze/cutout pop on the beat

**Level:** Intermediate  
**Goal:** Make one hero clip speed up, snap to slow motion at the drop, and pop a moving cutout of the subject on the next beat.  
**Source videos:** 15

**What you learn:**
- Build a custom speed curve with a slow valley.
- Split a clip on beats and keep all parts the same total length.
- Make a cutout overlay with Remove Background and Chroma Key.
- Sync speed jumps to beats and add speed whoosh SFX.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Hero clip length | 3.1 s (kept exact after curve edit); other examples: 2.4 s -> 0.6 s, 7.4 s -> 0.9 s, 13 s -> 5.9-6 s, 2.5-2.6 s, 7 s, 2.2 s | S:UT4jPMZHNEM, S:ZEjqsqAwo-U, S:i6aJwaDhk_8, S:SRjxOYGpSco, S:WaJMO_mcWNw, S:p02G0JjrjHw |
| Speed curve | Custom: side points high, middle points low (valley) | S:UT4jPMZHNEM (middle points raised then pulled; smooth ramp), S:DyD8JCL1uG0, S:QjcHJzsBY-Y |
| Smooth slow motion | ON > Better Quality > Done | S:UT4jPMZHNEM |
| Keyframe graph | Cubic Out or Ease Out (eases out of the fast move) | S:UT4jPMZHNEM |
| Beats per cut | 2 beats per clip (hero split across 2-beat blocks) | S:UT4jPMZHNEM |
| Cutout layer length | 0.5 s, starts on the 2nd beat; same speed curve; Remove BG | S:UT4jPMZHNEM |
| Fast/slow jump example | 6x to 10x fast, then 0.4 s at normal speed / slow motion | S:N9j46zUiN8Y |
| Other speed pairs seen | 220% then 50%; 0.4x then 2x; 3x then 2x then 1.5x; 0.4x; 0.4-0.5 s; 0.1-0.2 s SFX | S:agpMTCKXYGk, S:DHr-n18sXWs, S:sBpJUYN6qb8, S:3ywaNTZyM2Q, S:5bMmBx7_pEg, S:KSsTU6xpeO4 |
| Other part lengths | 0.4 s; 0.3 s; 0.2 s; 1.5 s; 0.9 s; 0.5 s | S:WaJMO_mcWNw, S:KSsTU6xpeO4, S:i6aJwaDhk_8 |
| Speed whoosh SFX | Place a speed/whoosh SFX at the ramp point; shorten to 0.1-0.2 s | S:sBpJUYN6qb8 |
| Overlay blend | Chroma Key on green screen; Remove BG otherwise | S:UT4jPMZHNEM |

### Steps

1. **Import and preview.** UI: `CapCut > New project > add hero clip and B-roll`. Set: `hero_clip_count = 1`; `broll_clip_count = 3 to 8`; `ratio = 9:16`; `resolution = 1080p`; `fps = 60`. Result: Timeline has the hero clip first or at the drop. Evidence: `S:UT4jPMZHNEM`
2. **Extract audio and mark beats.** UI: `Audio > Extract > Beats > Auto Generate`. Set: `beat_intensity = Medium/Full`; `early_beats = delete`; `beats_per_hero_cut = 2`. Result: Markers show on the waveform; drop beat is clear. Evidence: `S:UT4jPMZHNEM, S:e8n4Z5eq_9A`
3. **Set hero length and curve.** UI: `Tap hero clip > Speed > Curve > Custom > Edit`. Set: `clip_length_sec = 3.1`; `points = raise side points; add 2-3 middle points and pull them down`; `end_length_sec = 3.1`. Result: Total clip length stays 3.1 s and the middle plays slowly. Evidence: `S:UT4jPMZHNEM`
4. **Add keyframe easing.** UI: `Timeline keyframes > Graph > Cubic Out (or Ease Out)`. Set: `graph = Cubic Out`; `keyframes = start + end zoom/pan`. Result: Zoom move slows down at the end, no hard stop. Evidence: `S:UT4jPMZHNEM`
5. **Smooth the slow part.** UI: `Speed > Smooth Slow Motion > Better Quality > Done`. Set: `smooth_slow_motion = ON`; `quality = Better Quality`. Result: Slow-motion section is fluid, no duplicated frames. Evidence: `S:UT4jPMZHNEM`
6. **Split on the beat.** UI: `Move playhead to beat > tap clip > Split; repeat`. Set: `block_length_beats = 2`; `part_length_sec = 0.5 to 1.0 [R]`. Result: Hero clip is now 2-4 blocks, all starting on beats. Evidence: `S:UT4jPMZHNEM`
7. **Build the cutout pop.** UI: `Duplicate hero block on the 2nd beat > Overlay track > Remove BG > Auto removal (or Chroma Key > pick green > intensity up)`. Set: `overlay_start_beat = 2`; `length_sec = 0.5`; `remove_bg = Auto removal / Chroma Key`. Result: Person or car is isolated with transparent background. Evidence: `S:UT4jPMZHNEM`
8. **Match cutout speed.** UI: `Tap cutout > Speed > Curve > Custom > same valley curve > Smooth > Better Quality`. Set: `curve = same as hero`; `length_sec = 0.5`. Result: Cutout moves in sync with the hero clip behind it. Evidence: `S:UT4jPMZHNEM`
9. **Place B-roll on other beats.** UI: `Tap each B-roll clip > trim/split to beat markers`. Set: `clip_speed = 0.5x-1.0x, or curve`; `length_sec = 0.4-1.5`. Result: No gap and no overlap between clips. Evidence: `S:UT4jPMZHNEM, S:WaJMO_mcWNw`
10. **Add speed SFX.** UI: `Audio > Sound Effects > search whoosh/speed > place at ramp start > shorten`. Set: `length_sec = 0.1-0.2`; `SFX_volume_pct = 60-80 [R]`. Result: Whoosh peaks exactly at the speed drop. Evidence: `S:sBpJUYN6qb8`
11. **Grade and export.** UI: `Adjust > apply grade; Export`. Set: `resolution = 1080p or 2K`; `fps = 60`. Result: Export done, hero and cutout still aligned. Evidence: `S:UT4jPMZHNEM, S:SHhCN0XyLgM`

### Machine plan (copyable)

```text
PLAN velocity-speed-ramp v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=60
STEP 01 | OP Import and preview | UI CapCut > New project > add hero clip and B-roll | PARAMS hero_clip_count=1; broll_clip_count=3 to 8; ratio=9:16; resolution=1080p; fps=60 | EXPECT Timeline has the hero clip first or at the drop | EVIDENCE S:UT4jPMZHNEM
STEP 02 | OP Extract audio and mark beats | UI Audio > Extract > Beats > Auto Generate | PARAMS beat_intensity=Medium/Full; early_beats=delete; beats_per_hero_cut=2 | EXPECT Markers show on the waveform; drop beat is clear | EVIDENCE S:UT4jPMZHNEM, S:e8n4Z5eq_9A
STEP 03 | OP Set hero length and curve | UI Tap hero clip > Speed > Curve > Custom > Edit | PARAMS clip_length_sec=3.1; points=raise side points; add 2-3 middle points and pull them down; end_length_sec=3.1 | EXPECT Total clip length stays 3.1 s and the middle plays slowly | EVIDENCE S:UT4jPMZHNEM
STEP 04 | OP Add keyframe easing | UI Timeline keyframes > Graph > Cubic Out (or Ease Out) | PARAMS graph=Cubic Out; keyframes=start + end zoom/pan | EXPECT Zoom move slows down at the end, no hard stop | EVIDENCE S:UT4jPMZHNEM
STEP 05 | OP Smooth the slow part | UI Speed > Smooth Slow Motion > Better Quality > Done | PARAMS smooth_slow_motion=ON; quality=Better Quality | EXPECT Slow-motion section is fluid, no duplicated frames | EVIDENCE S:UT4jPMZHNEM
STEP 06 | OP Split on the beat | UI Move playhead to beat > tap clip > Split; repeat | PARAMS block_length_beats=2; part_length_sec=0.5 to 1.0 [R] | EXPECT Hero clip is now 2-4 blocks, all starting on beats | EVIDENCE S:UT4jPMZHNEM
STEP 07 | OP Build the cutout pop | UI Duplicate hero block on the 2nd beat > Overlay track > Remove BG > Auto removal (or Chroma Key > pick green > intensity up) | PARAMS overlay_start_beat=2; length_sec=0.5; remove_bg=Auto removal / Chroma Key | EXPECT Person or car is isolated with transparent background | EVIDENCE S:UT4jPMZHNEM
STEP 08 | OP Match cutout speed | UI Tap cutout > Speed > Curve > Custom > same valley curve > Smooth > Better Quality | PARAMS curve=same as hero; length_sec=0.5 | EXPECT Cutout moves in sync with the hero clip behind it | EVIDENCE S:UT4jPMZHNEM
STEP 09 | OP Place B-roll on other beats | UI Tap each B-roll clip > trim/split to beat markers | PARAMS clip_speed=0.5x-1.0x, or curve; length_sec=0.4-1.5 | EXPECT No gap and no overlap between clips | EVIDENCE S:UT4jPMZHNEM, S:WaJMO_mcWNw
STEP 10 | OP Add speed SFX | UI Audio > Sound Effects > search whoosh/speed > place at ramp start > shorten | PARAMS length_sec=0.1-0.2; SFX_volume_pct=60-80 [R] | EXPECT Whoosh peaks exactly at the speed drop | EVIDENCE S:sBpJUYN6qb8
STEP 11 | OP Grade and export | UI Adjust > apply grade; Export | PARAMS resolution=1080p or 2K; fps=60 | EXPECT Export done, hero and cutout still aligned | EVIDENCE S:UT4jPMZHNEM, S:SHhCN0XyLgM
ASSERT Hero length after curve = 3.1 s (or your chosen original length), not shorter.
ASSERT Cutout layer starts at beat 2 and ends 0.5 s later.
ASSERT No frame where the cutout is visible against the wrong background.
ASSERT Speed whoosh peak sits on the curve valley start.
AVOID Turning Smooth Slow Motion off makes the slow section look like a slideshow.
AVOID Cutout with a green edge: raise Chroma Key intensity or pick a different key color.
AVOID Wrong cutout speed breaks sync with the main clip.
AVOID Do not pull the curve middle down without raising the sides back up; total length changes.
```

### Checks before export
- [ ] Hero length after curve = 3.1 s (or your chosen original length), not shorter.
- [ ] Cutout layer starts at beat 2 and ends 0.5 s later.
- [ ] No frame where the cutout is visible against the wrong background.
- [ ] Speed whoosh peak sits on the curve valley start.

### Common mistakes
- Turning Smooth Slow Motion off makes the slow section look like a slideshow.
- Cutout with a green edge: raise Chroma Key intensity or pick a different key color.
- Wrong cutout speed breaks sync with the main clip.
- Do not pull the curve middle down without raising the sides back up; total length changes.

<details><summary><b>Source videos in this tutorial</b></summary>

- `WaJMO_mcWNw` — KADDU KATEGA TRENDING REELS TUTORIAL🔥 | HOW TO MAKE AUTO VELOCITY VIDEO EDITING IN CAPCUT APP (2022-10-02, 4,193 views)
- `i6aJwaDhk_8` — Smooth Speed Ramp TRANSITION Effects CAR Reels Tutorial|Edit Super Car's Reels Like frzeditz ~Capcut (2023-03-19, 882,468 views)
- `5bMmBx7_pEg` — Super SMOOTH VELOCITY Editing In Capcut | Capcut Tutorial (2023-07-04, 194,926 views)
- `3ywaNTZyM2Q` — Smooth Zoom VELOCITY Effect Tutorial - Capcut | Hindi (2023-12-03, 55,843 views)
- `ZEjqsqAwo-U` — KATCHI SERA || TRENDING VELOCITY REELS VIDEO EDITING - CAPCUT || HINDI ✨ (2024-02-08, 10,125 views)
- `sBpJUYN6qb8` — SMOOTH WALK SLOW MOTION REELS EDITING - CAPCUT 🔥 (2024-06-08, 49,182 views)
- `KSsTU6xpeO4` — Capcut | Smooth Velocity Tutorial🔥 (2024-07-14, 125,648 views)
- `QjcHJzsBY-Y` — INSTAGRAM VIRAL VELOCITY EDIT - CAPCUT [Hindi]🔥 (2024-09-19, 39,261 views)
- `DHr-n18sXWs` — Instagram Trending VELOCITY Reels Edit | Capcut Zoom Velocity Editing Tutorial | Hindi Tutorial (2024-09-28, 266,484 views)
- `SRjxOYGpSco` — Instagram Trending VELOCITY Reels Editing in Mobile | Capcut Video Editing | Complete Tutorial 🌼 (2024-12-19, 51,981 views)
- `agpMTCKXYGk` — How To Edit REVERSE Speed Ramp Transition in Mobile | Capcut Video Editing | Full Tutorial ✨ (2025-07-17, 303,337 views)
- `N9j46zUiN8Y` — Trending Smooth Slow Reverse Car Edit Tutorial In Capcut | Car Reels Editing | Complete Tutorial ✨ (2025-07-28, 1,027,335 views)
- `p02G0JjrjHw` — Trending 500 Rupees Effect Transition Reels Video Editing In Mobile | Capcut Video Editing🔥 (2025-08-18, 21,323 views)
- `DyD8JCL1uG0` — Instagram Trending SMOOTH VELOCITY Reels Tutorial In Mobile | Capcut Video Editing | Full Tutorial (2025-08-30, 46,667 views)
- `UT4jPMZHNEM` — Trending Car Cutout Speed Ramp Editing Tutorial In CapCut | Car Reels Editing | Complete Tutorial 🔥 (2026-12-09, 14,696 views)

</details>

---

<a id="t2"></a>

## T2. Smooth transitions: speed curve, zoom keyframes and blur/flash bridges

**Level:** Intermediate  
**Goal:** Join clips with a seamless slow-motion bridge: curve speed, zoom keyframes with Flow 2, then a short white flash or blur effect.  
**Source videos:** 34

**What you learn:**
- Use Speed > Curve > Custom to get a slow-in/slow-out bridge.
- Match zoom keyframes to the Graph Flow 2 curve.
- Apply on-screen blur or flash transitions with keyframes.
- Choose correct transition length for the beat.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Speed curve | Custom: middle points pulled to the bottom, side points up; total length unchanged | S:e8n4Z5eq_9A |
| Smooth slow motion | Speed > Smooth Slow Motion > Better Quality > Done | S:e8n4Z5eq_9A, S:iVLkqVhpmlo |
| Zoom keyframes | One KF at start, one at end; pinch zoom at the end; Basic > Scale increase; Graph > Flow 2 | S:e8n4Z5eq_9A, S:iVLkqVhpmlo |
| White flash transition | Transitions > Basic > White Flash > length 0.1 s | S:e8n4Z5eq_9A |
| Blur bridge effect | Video Effects > Opening and Closing > Blurry Focus (or Oblique Blur) > apply to all videos | S:iVLkqVhpmlo (caption: "Blurry Focus"), S:e8n4Z5eq_9A |
| Blur keyframes | KF at start blur 0%; KF at middle blur 50%; KF at end blur 0%; intensity adjust | S:iVLkqVhpmlo |
| Horizontal blur transition | Video Effects > Basic? > Horizontal Blur; blur 50% (40%-50% also spoken) | S:J73NdkdlbeY |
| Transition length examples | 0.1 s; 0.2 s; 0.3-0.4 s; 0.4 s; 0.5 s; 0.6 s; 0.7-1.0 s; 2 s | S:e8n4Z5eq_9A, S:SHPVwAxP2mY, S:KWwrot36oWc, S:xM5WgXXH8UM, S:CD-JZSuMksk, S:mG5gJLeHuxE, S:q3wcrixu_Mg, S:McN54nhwYSc, S:_Bu07hZcnHo |
| Speed stack examples | 1.4x -> 3.5 s -> 2.8 s -> 0.8 s; 0.5x-0.6x; 0.8 s -> 0.5 s; 4x/6x -> 50% | S:qlQBV0deyt4, S:McN54nhwYSc, S:qLfBWHZQDRk, S:SHhCN0XyLgM |
| Frame rate / resolution | 60 fps, 2K (or 4K for crisp zoom) | S:SHhCN0XyLgM (2K, 60 fps), S:Yn_H2CoNf0w (4K) |

### Steps

1. **Add clips and song.** UI: `New project > add 2-8 clips > Audio > Extract > Beats > Auto Generate`. Set: `beat_intensity = Full`; `skip_intro_beats = delete markers before the first hit`. Result: All clips on timeline; beat markers ready. Evidence: `S:e8n4Z5eq_9A`
2. **Curve the speed.** UI: `Tap clip > Speed > Curve > Custom > Edit`. Set: `curve_shape = sides up, middle down to bottom`; `length_change = 0 s (keep original length)`. Result: Clip plays slow around the middle, full speed at edges. Evidence: `S:e8n4Z5eq_9A`
3. **Smooth the slow motion.** UI: `Speed > Smooth Slow Motion > Better Quality > Done`. Set: `smooth_slow_motion = ON`; `quality = Better Quality`. Result: No stutter in the slow bridge. Evidence: `S:e8n4Z5eq_9A`
4. **Zoom keyframes.** UI: `At clip start add KF (default scale); at clip end add KF > pinch zoom in > Basic > Scale (seen 100% -> 125%-130%); Graph > Flow 2`. Set: `start_scale_pct = 100`; `end_scale_pct = 110-130`; `graph = Flow 2`. Result: End frame is closer but subject still in frame. Evidence: `S:e8n4Z5eq_9A, S:iVLkqVhpmlo`
5. **Add bridge effect.** UI: `Main menu > Effects > Video Effects > Opening and Closing > Blurry Focus (or Oblique Blur) > apply to all`. Set: `effect_scope = All videos`; `effect_track_length = match clip`. Result: Effect bar covers every clip on its own track. Evidence: `S:iVLkqVhpmlo`
6. **Keyframe the blur.** UI: `Tap effect > Keyframe at start, middle, end`. Set: `start_blur_pct = 0`; `middle_blur_pct = 50`; `end_blur_pct = 0`; `intensity = adjust to taste [R]`. Result: Preview goes sharp -> soft -> sharp over each bridge. Evidence: `S:iVLkqVhpmlo`
7. **Or add flash transition.** UI: `Between clips tap the white square > Transitions > Basic > White Flash (or Movement > Sec Down/Drop) > shorten`. Set: `transition = White Flash`; `length_sec = 0.1`; `whoosh_SFX_sec = 0.1-0.3`. Result: A short white hit lands on the beat, no long fade. Evidence: `S:e8n4Z5eq_9A, S:6FDqZ_4t6xU`
8. **Scale motion blur for static video.** UI: `Tap video > Tools > Motion Blur`. Set: `blur_pct = 80`; `blend_pct = 50`. Result: Motion looks smoother without smearing the whole clip. Evidence: `S:kXLRcsTvGEc`
9. **Match transition length to beat.** UI: `Drag transition edges`. Set: `length_sec = 0.1-0.6 (never longer than beat gap)`. Result: Clip total length still equals audio length. Evidence: `S:iVLkqVhpmlo (0.6 s), S:e8n4Z5eq_9A (0.1 s)`
10. **Add whoosh and export.** UI: `Audio > Sound Effects > whoosh > place on each bridge; Export`. Set: `SFX_length_sec = 0.1-0.3`; `resolution = 2K/4K if available`; `fps = 60`. Result: Whoosh and flash hit together; export completes. Evidence: `S:iVLkqVhpmlo, S:SHhCN0XyLgM, S:Yn_H2CoNf0w`

### Machine plan (copyable)

```text
PLAN smooth-transitions v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=60
STEP 01 | OP Add clips and song | UI New project > add 2-8 clips > Audio > Extract > Beats > Auto Generate | PARAMS beat_intensity=Full; skip_intro_beats=delete markers before the first hit | EXPECT All clips on timeline; beat markers ready | EVIDENCE S:e8n4Z5eq_9A
STEP 02 | OP Curve the speed | UI Tap clip > Speed > Curve > Custom > Edit | PARAMS curve_shape=sides up, middle down to bottom; length_change=0 s (keep original length) | EXPECT Clip plays slow around the middle, full speed at edges | EVIDENCE S:e8n4Z5eq_9A
STEP 03 | OP Smooth the slow motion | UI Speed > Smooth Slow Motion > Better Quality > Done | PARAMS smooth_slow_motion=ON; quality=Better Quality | EXPECT No stutter in the slow bridge | EVIDENCE S:e8n4Z5eq_9A
STEP 04 | OP Zoom keyframes | UI At clip start add KF (default scale); at clip end add KF > pinch zoom in > Basic > Scale (seen 100% -> 125%-130%); Graph > Flow 2 | PARAMS start_scale_pct=100; end_scale_pct=110-130; graph=Flow 2 | EXPECT End frame is closer but subject still in frame | EVIDENCE S:e8n4Z5eq_9A, S:iVLkqVhpmlo
STEP 05 | OP Add bridge effect | UI Main menu > Effects > Video Effects > Opening and Closing > Blurry Focus (or Oblique Blur) > apply to all | PARAMS effect_scope=All videos; effect_track_length=match clip | EXPECT Effect bar covers every clip on its own track | EVIDENCE S:iVLkqVhpmlo
STEP 06 | OP Keyframe the blur | UI Tap effect > Keyframe at start, middle, end | PARAMS start_blur_pct=0; middle_blur_pct=50; end_blur_pct=0; intensity=adjust to taste [R] | EXPECT Preview goes sharp -> soft -> sharp over each bridge | EVIDENCE S:iVLkqVhpmlo
STEP 07 | OP Or add flash transition | UI Between clips tap the white square > Transitions > Basic > White Flash (or Movement > Sec Down/Drop) > shorten | PARAMS transition=White Flash; length_sec=0.1; whoosh_SFX_sec=0.1-0.3 | EXPECT A short white hit lands on the beat, no long fade | EVIDENCE S:e8n4Z5eq_9A, S:6FDqZ_4t6xU
STEP 08 | OP Scale motion blur for static video | UI Tap video > Tools > Motion Blur | PARAMS blur_pct=80; blend_pct=50 | EXPECT Motion looks smoother without smearing the whole clip | EVIDENCE S:kXLRcsTvGEc
STEP 09 | OP Match transition length to beat | UI Drag transition edges | PARAMS length_sec=0.1-0.6 (never longer than beat gap) | EXPECT Clip total length still equals audio length | EVIDENCE S:iVLkqVhpmlo (0.6 s), S:e8n4Z5eq_9A (0.1 s)
STEP 10 | OP Add whoosh and export | UI Audio > Sound Effects > whoosh > place on each bridge; Export | PARAMS SFX_length_sec=0.1-0.3; resolution=2K/4K if available; fps=60 | EXPECT Whoosh and flash hit together; export completes | EVIDENCE S:iVLkqVhpmlo, S:SHhCN0XyLgM, S:Yn_H2CoNf0w
ASSERT The bridge clip length is the same before and after the curve edit.
ASSERT Blur keyframe at the midpoint covers the cut, not the middle of the clip.
ASSERT Transition does not eat more than one beat; audio stays in sync.
ASSERT Flow 2 is set on the zoom keyframes, not Linear.
AVOID Blur effect added to only one clip leaves a sharp cut on the next one; use All Videos.
AVOID Lengthening the blur transition shifts later clips off the beat.
AVOID Zooming past 130% crops the subject's head or wheels.
AVOID Using the same bridge on every cut gets tiring; alternate flash, blur and plain beat cut.
```

### Checks before export
- [ ] The bridge clip length is the same before and after the curve edit.
- [ ] Blur keyframe at the midpoint covers the cut, not the middle of the clip.
- [ ] Transition does not eat more than one beat; audio stays in sync.
- [ ] Flow 2 is set on the zoom keyframes, not Linear.

### Common mistakes
- Blur effect added to only one clip leaves a sharp cut on the next one; use All Videos.
- Lengthening the blur transition shifts later clips off the beat.
- Zooming past 130% crops the subject's head or wheels.
- Using the same bridge on every cut gets tiring; alternate flash, blur and plain beat cut.

<details><summary><b>Source videos in this tutorial</b></summary>

- `gGMHkAQLbh4` — FLASH LIGHT TRANSLATION EFFECT REELS TUTORIAL | FLASH LEAKS TRANSITION EFFECT ~ CAPCUT 🔥 (2022-11-26, 81,883 views)
- `CD-JZSuMksk` — BHOJPURI EVX Transitions Reels Editing ~ Capcut🔥 (2023-01-07, 18,034 views)
- `40-LPZ75BRI` — CAPCUT SMOOTH TRANSITION TUTORIAL ~ Part 1 (2023-05-22, 13,522 views)
- `npILatg-N40` — New Trending Capcut TRANSITION Reels Tutorial ~ Part 2 (2023-06-24, 25,067 views)
- `QZXqGLaqNXY` — Look At Me Trending TRANSITION Reels TUTORIAL ~ CAPCUT EDIT😍 (2023-07-07, 18,810 views)
- `mG5gJLeHuxE` — FRAME SLIDE TRENDING REELS TUTORIAL - Capcut Edit 😍 (2023-07-14, 51,156 views)
- `otM_iH0ucZA` — Capcut | Viral SMOOTH TRANSITION Effects Reels Editing (2023-08-13, 33,533 views)
- `J73NdkdlbeY` — Horizontal Blur Transition Tutorial -  Capcut ⚡ (2023-09-14, 10,421 views)
- `qlQBV0deyt4` — INSTAGRAM VIRAL TRANSITION EDIT IN CAPCUT || HINDI ⚡ (2024-01-28, 69,386 views)
- `sGH3GPNuINM` — CAPCUT || ADVANCED TRANSITION TUTORIAL LIKE AE✨ (2024-03-07, 7,797 views)
- `adz5dYo-EcI` — Viral CINEMATIC Reels Video Editing - Capcut Video Editing (2024-09-08, 12,951 views)
- `UQYgvNQrw4A` — "Tera Phool Sa Hai Ang ' Trending TRANSITION Reels Edit - Capcut 🌼 (2024-09-10, 31,249 views)
- `q3wcrixu_Mg` — Instagram Trending ADVANCE TRANSITION Reels Tutorial Like Ae In Mobile | Capcut Video Editing | 🌸 (2024-10-24, 112,641 views)
- `Tk5XqZ3alTg` — Instagram SMOOTH Reels Transition Editing in Mobile | Capcut Video Editing | Full Tutorial🌸 (2024-11-14, 777,245 views)
- `d3BfFaW8_Hk` — Instagram Trending TRANSITION Reels Video Editing In Mobile | Capcut Video Editing | Full Tutorial 🌸 (2024-12-05, 1,247,946 views)
- `3nVtVx5byFk` — Instagram Trending SMOOTH SLIDE TRANSITION Reels Video Editing in Mobile | Capcut Video Editing (2025-01-11, 225,990 views)
- `0MGydCt8WV4` — Instagram Viral Squid Game SMOOTH TRANSITION Reels Video Editing | Quality CC | Capcut Edit (2025-01-28, 191,658 views)
- `ahZEHleqS7I` — KULO SA 🌸 - Instagram Trending Transition Reels Tutorial In Capcut | SFX Smooth Transition Edit (2025-02-01, 54,239 views)
- `SHPVwAxP2mY` — Instagram SMOOTH SFX Reels Transition in Capcut🔥✨ (2025-04-28, 38,226 views)
- `1cgn1un8fGA` — Advance EFX TRANSITION Reels Video Editing | Complete Tutorial In Capcut (2025-05-14, 20,820 views)
- `e8n4Z5eq_9A` — How To Make Viral SMOOTH Transition in CAPCUT !!✨ (2025-05-15, 1,214,497 views)
- `zLSa8NMYrzo` — Trending Aesthetic SMOOTH TRANSITION Reels Tutorial | Instagram Trending Edits | Capcut Tutorial ⚡ (2025-07-01, 182,444 views)
- `SHhCN0XyLgM` — How To Edit SMOOTH TRANSITION Reels Video In Mobile | Capcut Edit | Complete Tutorial 🔥 (2025-07-06, 41,880 views)
- `6jLo_1NFJQs` — New Instagram Trending Transition Reels Tutorial | Capcut Video Editing | Complete Tutorial ✨ (2025-07-08, 346,525 views)
- `KWwrot36oWc` — Teri Nazron Ka🌼 - Instagram Trending Transition Reels Tutorial In Capcut | Viral Girls Reels Edits (2025-07-19, 49,738 views)
- `iVLkqVhpmlo` — How To Edit Smooth SFX Transition Reels Video In Capcut  | Blurred Transition Edit | Instagram Reels (2025-07-31, 12,650 views)
- `OiOByEgkFdE` — New Trending South BGM Transition Reels Tutorial In Capcut | Smooth Transition Edit | Full Tutorial✨ (2025-09-11, 57,727 views)
- `Yn_H2CoNf0w` — Trending SMOOTH TRANSITION Reels Tutorial In Capcut | Easy Mobile Tutorial ( Step By Step) ✨ (2025-11-07, 47,488 views)
- `yHw5cCEidbY` — "Run To Me Conf" Trending Transition Reels Tutorial | Instagram Trending Video Editing In Capcut (2025-11-19, 25,026 views)
- `_Bu07hZcnHo` — First Kiss Song Reels Editing 🌼 - Instagram Trending Loading Transition Reels Tutorial In Capcut (2025-12-30, 26,524 views)
- `McN54nhwYSc` — Dupattawali🌼 - Instagram Trending Transition Reels Tutorial In Capcut | Full Tutorial In Mobile ✨ (2026-02-23, 22,439 views)
- `XOFfCI3Sgxs` — Trending Sullu Luu Luu Zoom In Transition Bike Reels Edit Tutorial In Mobile | CapCut Video Editing✨ (2026-05-26, 120,182 views)
- `qLfBWHZQDRk` — Instagram Trending ZOOM IN SMOOTH Transition Reels Tutorial In Capcut !! (2026-08-04, 9,951 views)
- `xM5WgXXH8UM` — How to Make ' FAST CUT ' Trending Transition in CapCut | Instagram Reels Editing Tutorial 🔥 (2026-09-09, 8,257 views)

</details>

---

<a id="t3"></a>

## T3. 3D photo zoom: turn still photos into moving 3D beats

**Level:** Beginner  
**Goal:** Turn 4 still photos into a 3D zoom beat edit with HDR glow, smooth slow motion and a fading last photo.  
**Source videos:** 4

**What you learn:**
- Place one photo per beat and slow it with Smooth Slow Motion.
- Apply the 3D Zoom style effect to all photos.
- Use HDR effect values for glow and sharpness.
- Close the edit with Fade Out.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Photo count | 4 photos, one photo per beat | S:6FDqZ_4t6xU |
| Beat detection | Auto beats > intensity low/medium > delete 2 early beats | S:6FDqZ_4t6xU |
| Photo speed | Normal 0.5x to 0.7x + Smooth Slow Motion > Better Quality | S:6FDqZ_4t6xU |
| 3D effect | Effects > Style > Motion > 3D Zoom (one of two options) > apply to all photos | S:6FDqZ_4t6xU |
| Opening animation | First clip > Animation > Ripple (In) | S:6FDqZ_4t6xU |
| Zoom keyframes | KF start and end; Scale 125% at end; Graph > Flow 2 | S:6FDqZ_4t6xU |
| Transition | Movement > "Sec Down" / drop-style transition, shorter speed | S:6FDqZ_4t6xU (caption garbled; pick a short Movement drop in your app) |
| HDR values | Effects > Lens? > HDR: size 25, amount 12, intensity 23-30, filter 54, glow 100 (or lower), range 28 | S:6FDqZ_4t6xU (caption: HDR) |
| Adjust | Saturation slight, sharpen 40, clarity slight | S:6FDqZ_4t6xU |
| Ending animation | Last clip > Animation > Out > Fade Out | S:6FDqZ_4t6xU |

### Steps

1. **Create project and add photos.** UI: `CapCut > New project > Photos > select 4 > Add`. Set: `photo_count = 4`; `ratio = 9:16`; `resolution = 1080p`. Result: 4 photo clips on the timeline. Evidence: `S:6FDqZ_4t6xU`
2. **Add audio and beats.** UI: `Audio > Extract (song) > tap audio > Beats > Auto Generate`. Set: `intensity = low/medium`; `delete_early_beats = 2`; `beats_used = one per photo`. Result: 4 beat markers after deleting the early 2. Evidence: `S:6FDqZ_4t6xU`
3. **Fit each photo to a beat.** UI: `Drag each photo edge to a beat marker`. Set: `photo_index_per_beat = 1:1`; `min_photo_len_sec = 0.4 [R]`. Result: Each photo starts on a beat. Evidence: `S:6FDqZ_4t6xU`
4. **Slow and smooth each photo.** UI: `Tap photo > Speed > Normal > set 0.5x-0.7x > Smooth Slow Motion > Better Quality > Done`. Set: `speed = 0.5x to 0.7x`; `smooth_slow_motion = ON`; `quality = Better Quality`. Result: Photos fill their beat slot with no black gap. Evidence: `S:6FDqZ_4t6xU`
5. **Apply 3D Zoom.** UI: `Main menu > Effects > Video Effects > Style > Motion > 3D Zoom > apply to all`. Set: `effect = 3D Zoom (first or second option)`; `apply_to = all photos`; `effect_length = cover full timeline`. Result: Every photo has a subtle 3D push. Evidence: `S:6FDqZ_4t6xU`
6. **Animate photo 1 in.** UI: `Tap first photo > Animation > In > Ripple`. Set: `animation = Ripple`; `length_sec = default [R]`. Result: First photo enters with ripple motion. Evidence: `S:6FDqZ_4t6xU`
7. **Zoom keyframes.** UI: `KF at start > KF at end > pinch/Settings Scale to 125% > Graph > Flow 2`. Set: `start_scale_pct = 100`; `end_scale_pct = 125`; `graph = Flow 2`. Result: Slow push-in eases out at the end. Evidence: `S:6FDqZ_4t6xU`
8. **Add transition.** UI: `Tap square between photos > Transitions > Movement > drop-style ("Sec Down") > shorten`. Set: `length_sec = 0.2-0.4 [R]`; `apply_to = all photo joins`. Result: Photos enter with a short downward drop. Evidence: `S:6FDqZ_4t6xU`
9. **Add HDR glow.** UI: `Main menu > Effects > Video Effects > search HDR > set sliders`. Set: `size = 25`; `amount = 12`; `intensity = 23-30`; `filter = 54`; `glow = 100`; `range = 28`; `apply_to = all`. Result: Highlights bloom, shadows stay clean. Evidence: `S:6FDqZ_4t6xU`
10. **Tune clarity.** UI: `Tap a photo > Adjust (or effect) > set saturation, sharpness, clarity`. Set: `saturation = +2 to +5 [R]`; `sharpness = 40`; `clarity = +5 to +10 [R]`. Result: Photo looks crisp but not over-sharpened. Evidence: `S:6FDqZ_4t6xU`
11. **Fade out and export.** UI: `Last photo > Animation > Out > Fade Out; Export`. Set: `fade_out_sec = 0.5 [R]`; `resolution = 1080p`; `fps = 0.5`. Result: Last photo fades to black smoothly. Evidence: `S:6FDqZ_4t6xU`

### Machine plan (copyable)

```text
PLAN 3d-photo-zoom v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=30
STEP 01 | OP Create project and add photos | UI CapCut > New project > Photos > select 4 > Add | PARAMS photo_count=4; ratio=9:16; resolution=1080p | EXPECT 4 photo clips on the timeline | EVIDENCE S:6FDqZ_4t6xU
STEP 02 | OP Add audio and beats | UI Audio > Extract (song) > tap audio > Beats > Auto Generate | PARAMS intensity=low/medium; delete_early_beats=2; beats_used=one per photo | EXPECT 4 beat markers after deleting the early 2 | EVIDENCE S:6FDqZ_4t6xU
STEP 03 | OP Fit each photo to a beat | UI Drag each photo edge to a beat marker | PARAMS photo_index_per_beat=1:1; min_photo_len_sec=0.4 [R] | EXPECT Each photo starts on a beat | EVIDENCE S:6FDqZ_4t6xU
STEP 04 | OP Slow and smooth each photo | UI Tap photo > Speed > Normal > set 0.5x-0.7x > Smooth Slow Motion > Better Quality > Done | PARAMS speed=0.5x to 0.7x; smooth_slow_motion=ON; quality=Better Quality | EXPECT Photos fill their beat slot with no black gap | EVIDENCE S:6FDqZ_4t6xU
STEP 05 | OP Apply 3D Zoom | UI Main menu > Effects > Video Effects > Style > Motion > 3D Zoom > apply to all | PARAMS effect=3D Zoom (first or second option); apply_to=all photos; effect_length=cover full timeline | EXPECT Every photo has a subtle 3D push | EVIDENCE S:6FDqZ_4t6xU
STEP 06 | OP Animate photo 1 in | UI Tap first photo > Animation > In > Ripple | PARAMS animation=Ripple; length_sec=default [R] | EXPECT First photo enters with ripple motion | EVIDENCE S:6FDqZ_4t6xU
STEP 07 | OP Zoom keyframes | UI KF at start > KF at end > pinch/Settings Scale to 125% > Graph > Flow 2 | PARAMS start_scale_pct=100; end_scale_pct=125; graph=Flow 2 | EXPECT Slow push-in eases out at the end | EVIDENCE S:6FDqZ_4t6xU
STEP 08 | OP Add transition | UI Tap square between photos > Transitions > Movement > drop-style ("Sec Down") > shorten | PARAMS length_sec=0.2-0.4 [R]; apply_to=all photo joins | EXPECT Photos enter with a short downward drop | EVIDENCE S:6FDqZ_4t6xU
STEP 09 | OP Add HDR glow | UI Main menu > Effects > Video Effects > search HDR > set sliders | PARAMS size=25; amount=12; intensity=23-30; filter=54; glow=100; range=28; apply_to=all | EXPECT Highlights bloom, shadows stay clean | EVIDENCE S:6FDqZ_4t6xU
STEP 10 | OP Tune clarity | UI Tap a photo > Adjust (or effect) > set saturation, sharpness, clarity | PARAMS saturation=+2 to +5 [R]; sharpness=40; clarity=+5 to +10 [R] | EXPECT Photo looks crisp but not over-sharpened | EVIDENCE S:6FDqZ_4t6xU
STEP 11 | OP Fade out and export | UI Last photo > Animation > Out > Fade Out; Export | PARAMS fade_out_sec=0.5 [R]; resolution=1080p; fps=0.5 | EXPECT Last photo fades to black smoothly | EVIDENCE S:6FDqZ_4t6xU
ASSERT HDR effect length covers the whole timeline, not one photo.
ASSERT Scale at the end KF = 125%, not 100%.
ASSERT Every photo still fills 9:16 after zoom; no exposed border.
ASSERT Transition length is shorter than the photo slot.
AVOID 3D Zoom applied to one clip only makes the others look flat.
AVOID HDR glow at 100 on white skies can blow out detail; lower glow if needed.
AVOID Deleting too many beats leaves photos shorter than 0.4 s and choppy.
```

### Checks before export
- [ ] HDR effect length covers the whole timeline, not one photo.
- [ ] Scale at the end KF = 125%, not 100%.
- [ ] Every photo still fills 9:16 after zoom; no exposed border.
- [ ] Transition length is shorter than the photo slot.

### Common mistakes
- 3D Zoom applied to one clip only makes the others look flat.
- HDR glow at 100 on white skies can blow out detail; lower glow if needed.
- Deleting too many beats leaves photos shorter than 0.4 s and choppy.

<details><summary><b>Source videos in this tutorial</b></summary>

- `4Jn5gHiG4Lw` — How To Make 3D Photo Zoom Effect Reels | 3D Zoom Effect Capcut Tutorial | Reel New Trend (2021-06-30, 128 views)
- `snLl-zFjc1g` — Face Off Song Trending Reels Editing | Capcut 3D Zoom Pro Effect Reels Video Editing Tutorial (2022-02-19, 407 views)
- `bHqPADUADQg` — TRENDING 3D SMOOTH IMAGE CAPCUT TEMPLATE REELS VIDEO EDITING |INSTAGRAM TRENDING REELS VIDEO EDITING (2023-06-11, 5,671 views)
- `6FDqZ_4t6xU` — Trending Pooja Hegde Edits Tutorial🔥 | 3D Smooth Transition Edit In Capcut 🌸 (2025-07-23, 15,389 views)

</details>

---

<a id="t4"></a>

## T4. Cutout transitions: freeze, remove background, Swoosh in

**Level:** Intermediate  
**Goal:** Freeze a frame, cut the subject out, slide it in on the beat with Swoosh animation and connect clips with Vertical Blur.  
**Source videos:** 8

**What you learn:**
- Freeze a frame and turn it into an overlay.
- Use Remove BG > Auto removal on a still or clip.
- Animate cutout with keyframes and Graph Flow 2.
- Use Swoosh animation and Vertical Blur transitions.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Clip slow speed | 0.5x + Smooth Slow Motion > Better Quality on every clip | S:2XuCz_jBKN8 |
| Freeze overlay | 2nd clip > Freeze > Overlay > cut to ~1 s | S:2XuCz_jBKN8 |
| Remove background | Remove BG > Auto removal | S:2XuCz_jBKN8, S:8dg-_ScQOn8 |
| Cutout keyframes | KF start and end; at start move image down; Graph > Flow 2 | S:2XuCz_jBKN8 |
| Next clip In animation | Animation > In > search "SWOOSH" > length 0.5-0.67 s | S:2XuCz_jBKN8 |
| Motion blur | Add Motion Blur effect / tool | S:2XuCz_jBKN8 (caption: Mahi blur) |
| Transitions | Blur > Vertical Blur > Apply to All (except first join) | S:2XuCz_jBKN8 |
| Other values seen | Fade In 0.5 s; Cross Sec 0.5 s; 0.9-1.0 s clip; 0.5 s Unfold; 0.3 s; 0.2-0.3 s; 0.25x; 4.9 s; 6 beats / 12 s audio; 3.5 s; blur 50% | S:8dg-_ScQOn8, S:4POjVPZmvTY, S:QJg-w-PoMU8, S:zgk2WkbOG_A, S:x6F0QKZoxgg, S:VxlUyNbvOjQ, S:trw7sBRNi8s |
| Heart/star overlay | Blend > Filter; green paint overlay Remove BG > Chroma Key > green; Astral effect | S:8dg-_ScQOn8 |

### Steps

1. **Create project and add 3-6 clips.** UI: `New project > Videos > pick clips > Add`. Set: `ratio = 9:16`; `fps = 60`; `resolution = 1080p`. Result: Clips on main track. Evidence: `S:2XuCz_jBKN8`
2. **Slow every clip smoothly.** UI: `Tap clip > Speed > Normal 0.5x > Smooth Slow Motion > Better Quality > Done`. Set: `speed = 0.5`; `smooth_slow_motion = ON`; `quality = Better Quality`; `apply_to = every clip`. Result: All clips have a smooth slowed look and stay beat-locked. Evidence: `S:2XuCz_jBKN8`
3. **Freeze the 2nd clip.** UI: `Playhead on a sharp frame > tap clip > Tools/Freeze > Freeze > choose Overlay`. Set: `clip_index = 2`; `freeze_output = Overlay`; `length_sec = 1.0`. Result: A still overlay sits on the track above clip 2. Evidence: `S:2XuCz_jBKN8`
4. **Cut the subject out.** UI: `Tap freeze overlay > Remove BG > Auto removal`. Set: `remove_bg = Auto removal`; `wait_sec = 5-30 [R]`. Result: Background disappears, subject has clean edges. Evidence: `S:2XuCz_jBKN8`
5. **Keyframe the cutout slide.** UI: `KF at start > drag subject down/out > KF at end > Graph > Flow 2`. Set: `start_offset_pct = -30 to -50 down [R]`; `end_offset_pct = 0`; `graph = Flow 2`; `duration_sec = 1.0`. Result: Subject rises into place smoothly. Evidence: `S:2XuCz_jBKN8`
6. **Swoosh the next clip in.** UI: `Tap clip 3 > Animation > In > search "SWOOSH" > set length`. Set: `animation = SWOOSH`; `length_sec = 0.5 to 0.67`. Result: Clip 3 swings in right on the beat. Evidence: `S:2XuCz_jBKN8`
7. **Add motion blur.** UI: `Main menu > Effects > search Motion Blur > apply to all or clip`. Set: `motion_blur = ON`; `intensity = default; lower if smeary [R]`. Result: Fast moves get slight blur, no ghosting on faces. Evidence: `S:2XuCz_jBKN8`
8. **Add transitions.** UI: `Tap joins > Transitions > Blur > Vertical Blur > Apply to All (skip first join)`. Set: `transition = Vertical Blur`; `apply_to = all joins except first`; `length_sec = 0.3-0.5 [R]`. Result: Each join slides vertically with blur. Evidence: `S:2XuCz_jBKN8`
9. **Optional overlay decoration.** UI: `Add heart/paint/star overlay > Remove BG > Chroma Key (green) > Blend > Filter; add Astral effect`. Set: `blend = Filter`; `opacity_pct = 40-70 [R]`; `chroma_intensity = raise until green edge disappears`. Result: Decoration blends into the scene, no green box. Evidence: `S:8dg-_ScQOn8`
10. **Check beats and export.** UI: `Play through; trim to audio; Export`. Set: `resolution = 1080p`; `fps = 60`. Result: Cutout lands on the beat; export completes. Evidence: `S:2XuCz_jBKN8, S:8dg-_ScQOn8`

### Machine plan (copyable)

```text
PLAN cutout-transitions v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=60
STEP 01 | OP Create project and add 3-6 clips | UI New project > Videos > pick clips > Add | PARAMS ratio=9:16; fps=60; resolution=1080p | EXPECT Clips on main track | EVIDENCE S:2XuCz_jBKN8
STEP 02 | OP Slow every clip smoothly | UI Tap clip > Speed > Normal 0.5x > Smooth Slow Motion > Better Quality > Done | PARAMS speed=0.5; smooth_slow_motion=ON; quality=Better Quality; apply_to=every clip | EXPECT All clips have a smooth slowed look and stay beat-locked | EVIDENCE S:2XuCz_jBKN8
STEP 03 | OP Freeze the 2nd clip | UI Playhead on a sharp frame > tap clip > Tools/Freeze > Freeze > choose Overlay | PARAMS clip_index=2; freeze_output=Overlay; length_sec=1.0 | EXPECT A still overlay sits on the track above clip 2 | EVIDENCE S:2XuCz_jBKN8
STEP 04 | OP Cut the subject out | UI Tap freeze overlay > Remove BG > Auto removal | PARAMS remove_bg=Auto removal; wait_sec=5-30 [R] | EXPECT Background disappears, subject has clean edges | EVIDENCE S:2XuCz_jBKN8
STEP 05 | OP Keyframe the cutout slide | UI KF at start > drag subject down/out > KF at end > Graph > Flow 2 | PARAMS start_offset_pct=-30 to -50 down [R]; end_offset_pct=0; graph=Flow 2; duration_sec=1.0 | EXPECT Subject rises into place smoothly | EVIDENCE S:2XuCz_jBKN8
STEP 06 | OP Swoosh the next clip in | UI Tap clip 3 > Animation > In > search "SWOOSH" > set length | PARAMS animation=SWOOSH; length_sec=0.5 to 0.67 | EXPECT Clip 3 swings in right on the beat | EVIDENCE S:2XuCz_jBKN8
STEP 07 | OP Add motion blur | UI Main menu > Effects > search Motion Blur > apply to all or clip | PARAMS motion_blur=ON; intensity=default; lower if smeary [R] | EXPECT Fast moves get slight blur, no ghosting on faces | EVIDENCE S:2XuCz_jBKN8
STEP 08 | OP Add transitions | UI Tap joins > Transitions > Blur > Vertical Blur > Apply to All (skip first join) | PARAMS transition=Vertical Blur; apply_to=all joins except first; length_sec=0.3-0.5 [R] | EXPECT Each join slides vertically with blur | EVIDENCE S:2XuCz_jBKN8
STEP 09 | OP Optional overlay decoration | UI Add heart/paint/star overlay > Remove BG > Chroma Key (green) > Blend > Filter; add Astral effect | PARAMS blend=Filter; opacity_pct=40-70 [R]; chroma_intensity=raise until green edge disappears | EXPECT Decoration blends into the scene, no green box | EVIDENCE S:8dg-_ScQOn8
STEP 10 | OP Check beats and export | UI Play through; trim to audio; Export | PARAMS resolution=1080p; fps=60 | EXPECT Cutout lands on the beat; export completes | EVIDENCE S:2XuCz_jBKN8, S:8dg-_ScQOn8
ASSERT Freeze overlay length is ~1 s and does not cover the next clip's start.
ASSERT Cutout edges have no leftover background line.
ASSERT Swoosh animation ends before the next cut; total clip length stays on beat.
ASSERT Vertical Blur is not applied to the very first join.
AVOID Freezing a blurry frame gives a blurry cutout; pick the sharpest frame.
AVOID Using Auto removal when the subject overlaps another person; use manual brush or Chroma Key.
AVOID Forgetting to shorten the freeze overlay leaves a static image over the next clip.
```

### Checks before export
- [ ] Freeze overlay length is ~1 s and does not cover the next clip's start.
- [ ] Cutout edges have no leftover background line.
- [ ] Swoosh animation ends before the next cut; total clip length stays on beat.
- [ ] Vertical Blur is not applied to the very first join.

### Common mistakes
- Freezing a blurry frame gives a blurry cutout; pick the sharpest frame.
- Using Auto removal when the subject overlaps another person; use manual brush or Chroma Key.
- Forgetting to shorten the freeze overlay leaves a static image over the next clip.

<details><summary><b>Source videos in this tutorial</b></summary>

- `zgk2WkbOG_A` — TRENDING GIRLS CUTOUT SMOOTH TRANSITION REELS EDIT - CAPCUT🔥 (2024-07-27, 339,959 views)
- `trw7sBRNi8s` — VIRAL CUTOUT SMOOTH TRANSITION REELS TUTORIAL - CAPCUT ✨ (2024-08-09, 653,480 views)
- `VxlUyNbvOjQ` — BLUE BY YOUNG KAI SONG TRENDING REELS TUTORIAL IN CAPCUT | CUTOUT ANIMATION REELS EDITING - CAPCUT 🌼 (2024-12-26, 117,203 views)
- `QJg-w-PoMU8` — Instagram Trending CUTOUT Transition Reels Tutorial in Capcut | Biker Reels Editing | Full Tutorial (2025-01-05, 1,036,128 views)
- `8dg-_ScQOn8` — Trending Cutout Transition Reels Video Editing In Mobile | Capcut Video Editing | Complete Tutorial🔥 (2025-01-25, 1,011,056 views)
- `x6F0QKZoxgg` — How To Edit CUTOUT LAGGING Reels In CAPCUT ✨ | Cute Girl Reels Edit ( Complete Tutorial ) (2025-11-19, 23,848 views)
- `4POjVPZmvTY` — Trending Split Cutout Transition Reels Video Editing In Capcut | Viral Instagram Reels Edit 2026🔥 (2025-12-23, 22,845 views)
- `2XuCz_jBKN8` — How To Make Viral Smooth CUTOUT Transition Edit In Capcut 🔥 | Capcut Trending Edit Tutorial 2026 (2026-02-25, 66,045 views)

</details>

---

<a id="t5"></a>

## T5. Masking and compositing: rounded frame mask and cutout layers

**Level:** Advanced  
**Goal:** Cut a video out on every beat with masked black layers, and build rounded-corner frames and mirrored layers with Mask and keyframes.  
**Source videos:** 6

**What you learn:**
- Make a black overlay and cut a window with Mask > Rectangle and Invert.
- Round corners and rotate a rectangular mask.
- Repeat a cutout reveal on each beat.
- Keyframe mask size or position from 0 to full.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Photo sequence | 15-20 photos, ratio 4:3 (as spoken), each ~0.1 s, exported once | S:W37_LTMgTQk |
| Re-import and duplicate | Import the exported photo sequence, duplicate it 2-3 times | S:W37_LTMgTQk |
| Beats | Manual beats placed where the photo lines curve (3 beats, then 4 beats, ...) | S:W37_LTMgTQk |
| Hero clip | Overlay track, trim to 2 s, Normal 0.4x + Smooth Slow Motion > Better Quality, split at 1st beat, Remove BG > Auto | S:W37_LTMgTQk |
| Black mask layer | Black background image > Overlay > Mask > Rectangle > adjust size > round corner pull > Invert | S:W37_LTMgTQk, S:m7_BksCTCGs, S:GQfUA_Hy9hA |
| Mask rotation | Rotation set to 0 (straight frame) | S:W37_LTMgTQk |
| Mask keyframes | KF start mask size 0 -> KF at beat full size; repeat per beat | S:W37_LTMgTQk |
| Clip lengths seen | 0.4 s; 0.5 s; 0.8x; 0.3x; 6 s; 10-20 s; 15 s | S:fpsl86iz-pQ, S:JoeYXl0KY20, S:IHmN08zhfLw |
| Chroma key | Remove BG > Chroma Key > green; raise intensity; layer Send to Back | S:-RmDIn-yUwY (and S:uR7IZemvWzc) |

### Steps

1. **Build the photo underlay (optional).** UI: `New project > Photos (15-20, 4:3) > set each clip ~0.1 s > Export`. Set: `photo_count = 15-20`; `photo_ratio = 4:3`; `clip_length_sec = 0.1`; `fps = 30`. Result: Exported photo sequence plays in quick flashes. Evidence: `S:W37_LTMgTQk`
2. **Start the mask project.** UI: `New project > add hero clip + exported sequence/audio`. Set: `ratio = 9:16`; `resolution = 1080p`. Result: Hero clip and background layers are on the timeline. Evidence: `S:W37_LTMgTQk`
3. **Extract audio and mark beats.** UI: `Audio > Extract > Beats > tap + manually at each important hit`. Set: `beat_mode = manual`; `beats_per_phrase = 3 or 4`; `min_spacing_sec = 0.3`. Result: Beat markers match the musical phrases. Evidence: `S:W37_LTMgTQk`
4. **Prepare the hero clip.** UI: `Tap hero clip > trim to 2 s > Speed 0.4x > Smooth Slow Motion > Better Quality > Split at 1st beat > Remove BG > Auto`. Set: `hero_trim_sec = 2.0`; `speed = 0.4`; `smooth = Better Quality`; `split_at_beat = 1`; `remove_bg = Auto`. Result: Hero cutout is clean, split parts line up with beats. Evidence: `S:W37_LTMgTQk`
5. **Add the black mask layer.** UI: `Overlay > + > Stock media? > black background (or black image) > stretch to full screen > Mask > Rectangle`. Set: `layer = above hero`; `mask = Rectangle`; `mask_size_pct = 60-80 [R]`; `corner_round_pct = 15-25 [R]`; `invert = ON`. Result: Video shows only through a rounded rectangle window. Evidence: `S:m7_BksCTCGs, S:GQfUA_Hy9hA`
6. **Straighten and keyframe the mask.** UI: `Tap mask layer > Rotation 0 > KF at start (mask window small/hidden) > KF at beat (window full)`. Set: `rotation_deg = 0`; `start_scale_pct = 0-20`; `end_scale_pct = 100`; `kf_per_beat = one reveal per beat`. Result: Window opens on each beat, then holds. Evidence: `S:W37_LTMgTQk`
7. **Layer the cutout in front.** UI: `Keep hero cutout layer above the black mask layer; repeat reveal for each split part`. Set: `layer_order = hero cutout > black mask > background`; `repeats = one pair per beat`. Result: Subject pops out in front of the opening window. Evidence: `S:W37_LTMgTQk`
8. **Optional chroma elements.** UI: `Add green-screen element > Remove BG > Chroma Key > green > raise intensity > Send to Back`. Set: `chroma_key = green`; `intensity = high enough to remove green fringe`; `layer_order = Send to Back`. Result: Element sits behind the subject with no green edge. Evidence: `S:-RmDIn-yUwY`
9. **Preview and export.** UI: `Play full timeline; check each beat reveal; Export`. Set: `resolution = 1080p`; `fps = 0.5`. Result: Each beat has one clean reveal; export completes. Evidence: `S:W37_LTMgTQk`

### Machine plan (copyable)

```text
PLAN masking-compositing v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p (4K where the phone allows) fps=30
STEP 01 | OP Build the photo underlay (optional) | UI New project > Photos (15-20, 4:3) > set each clip ~0.1 s > Export | PARAMS photo_count=15-20; photo_ratio=4:3; clip_length_sec=0.1; fps=30 | EXPECT Exported photo sequence plays in quick flashes | EVIDENCE S:W37_LTMgTQk
STEP 02 | OP Start the mask project | UI New project > add hero clip + exported sequence/audio | PARAMS ratio=9:16; resolution=1080p | EXPECT Hero clip and background layers are on the timeline | EVIDENCE S:W37_LTMgTQk
STEP 03 | OP Extract audio and mark beats | UI Audio > Extract > Beats > tap + manually at each important hit | PARAMS beat_mode=manual; beats_per_phrase=3 or 4; min_spacing_sec=0.3 | EXPECT Beat markers match the musical phrases | EVIDENCE S:W37_LTMgTQk
STEP 04 | OP Prepare the hero clip | UI Tap hero clip > trim to 2 s > Speed 0.4x > Smooth Slow Motion > Better Quality > Split at 1st beat > Remove BG > Auto | PARAMS hero_trim_sec=2.0; speed=0.4; smooth=Better Quality; split_at_beat=1; remove_bg=Auto | EXPECT Hero cutout is clean, split parts line up with beats | EVIDENCE S:W37_LTMgTQk
STEP 05 | OP Add the black mask layer | UI Overlay > + > Stock media? > black background (or black image) > stretch to full screen > Mask > Rectangle | PARAMS layer=above hero; mask=Rectangle; mask_size_pct=60-80 [R]; corner_round_pct=15-25 [R]; invert=ON | EXPECT Video shows only through a rounded rectangle window | EVIDENCE S:m7_BksCTCGs, S:GQfUA_Hy9hA
STEP 06 | OP Straighten and keyframe the mask | UI Tap mask layer > Rotation 0 > KF at start (mask window small/hidden) > KF at beat (window full) | PARAMS rotation_deg=0; start_scale_pct=0-20; end_scale_pct=100; kf_per_beat=one reveal per beat | EXPECT Window opens on each beat, then holds | EVIDENCE S:W37_LTMgTQk
STEP 07 | OP Layer the cutout in front | UI Keep hero cutout layer above the black mask layer; repeat reveal for each split part | PARAMS layer_order=hero cutout > black mask > background; repeats=one pair per beat | EXPECT Subject pops out in front of the opening window | EVIDENCE S:W37_LTMgTQk
STEP 08 | OP Optional chroma elements | UI Add green-screen element > Remove BG > Chroma Key > green > raise intensity > Send to Back | PARAMS chroma_key=green; intensity=high enough to remove green fringe; layer_order=Send to Back | EXPECT Element sits behind the subject with no green edge | EVIDENCE S:-RmDIn-yUwY
STEP 09 | OP Preview and export | UI Play full timeline; check each beat reveal; Export | PARAMS resolution=1080p; fps=0.5 | EXPECT Each beat has one clean reveal; export completes | EVIDENCE S:W37_LTMgTQk
ASSERT Black mask covers full screen; only the rounded rectangle is transparent.
ASSERT Invert is ON; without it you see only the black border.
ASSERT Cutout layer stays above the mask layer.
ASSERT Each reveal keyframe ends before the next beat.
AVOID Mask on the hero clip instead of the black layer hides the wrong thing.
AVOID Leaving corner radius at 0 gives a hard rectangle, not the curved frame.
AVOID If the cutout has a black rim, enable feather/edge adjustment or redo Auto removal.
AVOID More than 20 photos at 0.1 s makes the project heavy; export the underlay first.
```

### Checks before export
- [ ] Black mask covers full screen; only the rounded rectangle is transparent.
- [ ] Invert is ON; without it you see only the black border.
- [ ] Cutout layer stays above the mask layer.
- [ ] Each reveal keyframe ends before the next beat.

### Common mistakes
- Mask on the hero clip instead of the black layer hides the wrong thing.
- Leaving corner radius at 0 gives a hard rectangle, not the curved frame.
- If the cutout has a black rim, enable feather/edge adjustment or redo Auto removal.
- More than 20 photos at 0.1 s makes the project heavy; export the underlay first.

<details><summary><b>Source videos in this tutorial</b></summary>

- `-RmDIn-yUwY` — HOW TO PERFECT CHROMA IN CAPCUT | MOON VIDEO EDITING | SKY CHANGE TRENDING REELS VIDEO EDITING (2023-02-05, 124,447 views)
- `JoeYXl0KY20` — Photo Changing BEHIND The Person Trending Reels Video Editing Tutorial | Capcut Tutorial 🔥 (2023-07-10, 24,628 views)
- `IHmN08zhfLw` — Realistic 🤯 SKY CHANGING Viral VFX Reels Video Editing In Mobile || Capcut & Motion Ninja Editing (2023-07-22, 12,165 views)
- `YnBDujIvWGU` — EYES EDIT IN MOBILE || TRENDING EYE TRANSITION EFFECT EDIT IN CAPCUT✨ (2024-06-18, 20,029 views)
- `fpsl86iz-pQ` — Instagram Trending Masking Overlay Reels Video Editing In Mobile | Capcut Video Editing | Cinematic (2025-09-21, 51,864 views)
- `W37_LTMgTQk` — Instagram Trending Masking Cutout Reels Editing Tutorial | Spider-Man Edit | Capcut Video Editing (2025-11-22, 580,466 views)

</details>

---

<a id="t6"></a>

## T6. Lyrics reels: beat-cut background, typed lyric lines and cutout decoration

**Level:** Intermediate  
**Goal:** Make a lyrics video where background clips cut on lyric beats, lyric text types on line by line, and cutout art or cover images sit on top.  
**Source videos:** 26

**What you learn:**
- Set up a 2048x642 or 4:3/9:16 background canvas for lyrics.
- Place manual beats at each lyric line.
- Use Type 2 text animation and Zoom In on a voice change.
- Combine text stroke, shadow, keyframes and cutout overlays.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Background image size | 2048x642 px (wide letterbox strip) or normal 9:16 background | S:uR7IZemvWzc |
| Audio | Extract the song/vocal clip; place manual beats at every lyric line | S:uR7IZemvWzc |
| Voice-change beats | At least 3 beats at each voice/artist change | S:uR7IZemvWzc |
| Background cuts | Each background clip cut to one beat | S:uR7IZemvWzc |
| Lyric font | Legant / "Spire" elegant serif font (caption: Spire; pick the elegant serif shown in the video) | S:uR7IZemvWzc |
| Text shadow | Black shadow, opacity ~10, blur ~5 | S:uR7IZemvWzc |
| Main text animation | In > Type 2, full clip length; alternate text clips | S:uR7IZemvWzc |
| Voice-change animation | Zoom In | S:uR7IZemvWzc |
| Decoration cutout | Remove BG > Auto; Stroke > Luminous black | S:uR7IZemvWzc |
| Text/decoration keyframes | Start KF -> end KF move down; Graph > Linear | S:uR7IZemvWzc |
| Other timings seen | 3 s and 1.7 s cover template; paint brush green screen 20 s; 4.9 s; 1.8 s; 0.2-0.3 s clips; 5-15 s | S:-KtDS84Dsz4, S:5LA5QpEuJNY, S:UQYgvNQrw4A? (other family), S:65BsbtG58vk, S:SDVYfyTVdJU |
| Blend opacity examples | 40%, 70%, 30%, 45%, 20% | S:65BsbtG58vk, S:gIJiJgGZoL0, S:2R4o1-6Slr8, S:yKHPYimJ5KQ (cross-family values) |

### Steps

1. **Create canvas.** UI: `New project > Photos > pick background image(s) > set ratio 9:16 (or use 2048x642 wide strip if you copy the exact layout)`. Set: `ratio = 9:16`; `background_size_px = 2048x642 optional`; `resolution = 1080p`. Result: Background fills the frame. Evidence: `S:uR7IZemvWzc`
2. **Add audio and lyric beats.** UI: `Audio > Extract > play > tap audio > Beats > add marker at start of every lyric line`. Set: `beats = one per lyric line`; `extra_beats_at_voice_change = >= 3`. Result: Beat markers sit at every line change. Evidence: `S:uR7IZemvWzc`
3. **Cut backgrounds on beats.** UI: `Split each background clip at beat markers`. Set: `clip_per_beat = 1`; `min_clip_sec = 0.3`. Result: Background changes once per lyric line. Evidence: `S:uR7IZemvWzc`
4. **Add first lyric text.** UI: `Tap timeline > Text > Add Text > type line 1`. Set: `font = elegant serif (Legant / "Spire")`; `size_pct = 55-75 [R]`; `position = center-left or center`. Result: Line 1 is readable and inside safe margins. Evidence: `S:uR7IZemvWzc`
5. **Style text.** UI: `Text > Style > Shadow > black, opacity 10, blur 5`. Set: `shadow_color = black`; `shadow_opacity = 10`; `shadow_blur = 5`. Result: Text separates from the background without a hard shadow. Evidence: `S:uR7IZemvWzc`
6. **Animate lyric text.** UI: `Text > Animation > In > Type 2 > drag to full duration; add outro if wanted`. Set: `in_animation = Type 2`; `duration = full text clip`; `alternate = swap alignment/position on next line`. Result: Text types on letter by letter. Evidence: `S:uR7IZemvWzc`
7. **Do not over-animate.** UI: `Leave 2 out of 3 lines with Type 2 only; use Zoom In only at voice change`. Set: `zoom_in_on = voice/artist change only`; `type2_on = most lines`. Result: Views stay readable; no animation on every single line. Evidence: `S:uR7IZemvWzc`
8. **Cutout decoration.** UI: `Overlay > add cutout image/person > Remove BG > Auto > Stroke > Luminous black`. Set: `remove_bg = Auto`; `stroke = Luminous black`; `stroke_px = 3-6 [R]`. Result: Decoration has transparent background and dark outline. Evidence: `S:uR7IZemvWzc`
9. **Move decoration with keyframes.** UI: `KF at start > KF at end > move down slightly > Graph > Linear; mirror a flower/art layer`. Set: `kf_move_pct = 5-15 down [R]`; `graph = Linear`; `flower_layer = duplicate + mirror`. Result: Decoration drifts slowly with the lyric. Evidence: `S:uR7IZemvWzc`
10. **Ink/brush overlay (green screen).** UI: `Add green-screen paint/ink clip > Remove BG > Chroma Key > green > raise intensity > Send to Back or behind text`. Set: `chroma = green`; `intensity = raise until clean`; `layer = behind text above background`. Result: Paint appears behind the text with no green box. Evidence: `S:uR7IZemvWzc, S:-KtDS84Dsz4? (cover template: 3 s / 1.7 s)`
11. **Export.** UI: `Play from start; check every line starts on its beat; Export`. Set: `resolution = 1080p or 4K`; `fps = 0.5`. Result: Lyrics match audio; export completes. Evidence: `S:uR7IZemvWzc, S:SHhCN0XyLgM`

### Machine plan (copyable)

```text
PLAN lyrics-reels v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=30
STEP 01 | OP Create canvas | UI New project > Photos > pick background image(s) > set ratio 9:16 (or use 2048x642 wide strip if you copy the exact layout) | PARAMS ratio=9:16; background_size_px=2048x642 optional; resolution=1080p | EXPECT Background fills the frame | EVIDENCE S:uR7IZemvWzc
STEP 02 | OP Add audio and lyric beats | UI Audio > Extract > play > tap audio > Beats > add marker at start of every lyric line | PARAMS beats=one per lyric line; extra_beats_at_voice_change=>= 3 | EXPECT Beat markers sit at every line change | EVIDENCE S:uR7IZemvWzc
STEP 03 | OP Cut backgrounds on beats | UI Split each background clip at beat markers | PARAMS clip_per_beat=1; min_clip_sec=0.3 | EXPECT Background changes once per lyric line | EVIDENCE S:uR7IZemvWzc
STEP 04 | OP Add first lyric text | UI Tap timeline > Text > Add Text > type line 1 | PARAMS font=elegant serif (Legant / "Spire"); size_pct=55-75 [R]; position=center-left or center | EXPECT Line 1 is readable and inside safe margins | EVIDENCE S:uR7IZemvWzc
STEP 05 | OP Style text | UI Text > Style > Shadow > black, opacity 10, blur 5 | PARAMS shadow_color=black; shadow_opacity=10; shadow_blur=5 | EXPECT Text separates from the background without a hard shadow | EVIDENCE S:uR7IZemvWzc
STEP 06 | OP Animate lyric text | UI Text > Animation > In > Type 2 > drag to full duration; add outro if wanted | PARAMS in_animation=Type 2; duration=full text clip; alternate=swap alignment/position on next line | EXPECT Text types on letter by letter | EVIDENCE S:uR7IZemvWzc
STEP 07 | OP Do not over-animate | UI Leave 2 out of 3 lines with Type 2 only; use Zoom In only at voice change | PARAMS zoom_in_on=voice/artist change only; type2_on=most lines | EXPECT Views stay readable; no animation on every single line | EVIDENCE S:uR7IZemvWzc
STEP 08 | OP Cutout decoration | UI Overlay > add cutout image/person > Remove BG > Auto > Stroke > Luminous black | PARAMS remove_bg=Auto; stroke=Luminous black; stroke_px=3-6 [R] | EXPECT Decoration has transparent background and dark outline | EVIDENCE S:uR7IZemvWzc
STEP 09 | OP Move decoration with keyframes | UI KF at start > KF at end > move down slightly > Graph > Linear; mirror a flower/art layer | PARAMS kf_move_pct=5-15 down [R]; graph=Linear; flower_layer=duplicate + mirror | EXPECT Decoration drifts slowly with the lyric | EVIDENCE S:uR7IZemvWzc
STEP 10 | OP Ink/brush overlay (green screen) | UI Add green-screen paint/ink clip > Remove BG > Chroma Key > green > raise intensity > Send to Back or behind text | PARAMS chroma=green; intensity=raise until clean; layer=behind text above background | EXPECT Paint appears behind the text with no green box | EVIDENCE S:uR7IZemvWzc, S:-KtDS84Dsz4? (cover template: 3 s / 1.7 s)
STEP 11 | OP Export | UI Play from start; check every line starts on its beat; Export | PARAMS resolution=1080p or 4K; fps=0.5 | EXPECT Lyrics match audio; export completes | EVIDENCE S:uR7IZemvWzc, S:SHhCN0XyLgM
ASSERT Every lyric line appears at its beat marker (no early/late text).
ASSERT Type 2 animation duration equals the text clip duration.
ASSERT Shadow opacity is low (~10) so text stays clean.
ASSERT Cutout layers sit above the background and behind the text.
AVOID Animating every line with a different effect makes it hard to read.
AVOID Too many font sizes; keep one or two.
AVOID Chroma key without raising intensity leaves green edges on paint.
AVOID Pushing background cuts faster than the vocal makes lyrics look out of sync.
```

### Checks before export
- [ ] Every lyric line appears at its beat marker (no early/late text).
- [ ] Type 2 animation duration equals the text clip duration.
- [ ] Shadow opacity is low (~10) so text stays clean.
- [ ] Cutout layers sit above the background and behind the text.

### Common mistakes
- Animating every line with a different effect makes it hard to read.
- Too many font sizes; keep one or two.
- Chroma key without raising intensity leaves green edges on paint.
- Pushing background cuts faster than the vocal makes lyrics look out of sync.

<details><summary><b>Source videos in this tutorial</b></summary>

- `ZWsWx6aMTyI` — AESTHETIC LYRICS VIDEO EDITING IN CAPCUT | INSTAGRAM REELS LYRICS VIDEO EDITING | CAPCUT LYRICS (2023-01-24, 180,139 views)
- `SDVYfyTVdJU` — Glowing Text Lyrics Editing ~ Capcut | Instagram Reels Glow Lyrics Video Editing Tutorial (2023-03-15, 1,074,971 views)
- `MavTEuYdpK4` — LYRICS + IMAGE TRENDING REELS VIDEO EDITING | CAPCUT | INSTAGRAM VIRAL REELS VIDEO EDITING IN CAPCUT (2023-03-18, 25,577 views)
- `X5VmGR2lfZQ` — WHITE FLASH EFFECT + LYRICS EDITING IN CAPCUT | INSTAGRAM TRENDING LYRICS REELS VIDEO EDITING (2023-03-21, 14,204 views)
- `4aVC1NpHkpo` — Trending Glowing Quotes Reels Video Editing ~ Capcut | Instagram Glow Quotes Reels Video Tutorial (2023-04-05, 32,932 views)
- `ZifepXfmZUw` — Wide Angle CURVE Lyrics Video Editing ~ Capcut |Instagram Trending Aesthetic Curve Lyrics Video Edit (2023-05-07, 94,511 views)
- `4MT6Ko0kxko` — How To Edit Reels Like ~ hr lyricals | Instagram Trending Transition Reels Tutorial |Capcut Tutorial (2023-06-01, 172,418 views)
- `fnMcY8xaiMM` — New Trending Paint Brush Transition Effects Lyrics Reels Video Editing ~ Capcut✨ (2023-06-16, 362,327 views)
- `GC_A7ZcB3hg` — New Trending Instagram Lyrics Reels Video Editing | Picture Moving Lyrics Reels Tutorial ~ Capcut (2023-06-30, 709,237 views)
- `k7kxtyUI51M` — New Trending Instagram Lyrics Reels Video Editing In Capcut | Romantic Love Lyrics Reels Tutorial 😍 (2023-07-28, 143,201 views)
- `WZWaA36dSlI` — New Trending Ink Splash Lyrics Reels Video Editing - Capcut | Couple Lyrics Reels Video Editing (2023-09-12, 90,094 views)
- `6J5q92GV_g0` — Trending Spotify Card Lyrics Tutorial In Capcut ✨ (2023-09-17, 16,858 views)
- `alXj9IqgN6M` — New Trending Rendom Trying Lyrics Reels Video Editing In Capcut | Love Lyrics Reels Video Editing ✨ (2023-09-22, 17,195 views)
- `7JoebC0OwS8` — Trending Glowing Text Lyrics Reels Editing ~ Capcut Tutorial ✨ (2023-10-30, 779,474 views)
- `MKxzr_LoLC4` — Romantic Lyrics Animation Video Editing | Aesthetic Lyrics Reels Video Editing Tutorial | Capcut (2023-11-05, 12,480 views)
- `UC3IKyXsV6U` — TRENDING AESTHETIC LYRICS REELS VIDEO EDITING | FRAME SLIDING LYRICS VIDEO EDITING | CAPCUT EDIT (2023-11-25, 12,372 views)
- `-KtDS84Dsz4` — Trending Song Cover ANIMATION Template Tutorial In Capcut || Lyrics Video Template Editing (2023-12-16, 35,243 views)
- `tJy4k6Kz4NQ` — BEHIND LYRICS REELS VIDEO EDITING IN CAPCUT || WITH 4K VIDEO QUALITY ⚡ (2023-12-20, 740,292 views)
- `veUwcj78xkQ` — Trending Behind LYRICS Reels Video Editing || Lyrics Behind Person Video Editing || Capcut Tutorial (2024-01-11, 13,533 views)
- `65BsbtG58vk` — TRENDING SPOTIFY CARD LYRICS REELS TUTORIAL - CAPCUT ⚡ (2024-02-05, 19,432 views)
- `78ELkXs9RgY` — Instagram Trending Couple Lyrics Reels Video Editing In Capcut | Picture Moving Lyrics Video Editing (2025-03-03, 115,378 views)
- `IhU_3rjdn_E` — Instagram Trending Lyrics Reels Video Editing In Capcut | Star Lyrics Reels Edit |Complete Tutorial✨ (2025-03-10, 208,989 views)
- `5LA5QpEuJNY` — Instagram Trending AESTHETIC Lyrics Reels Video Editing | Soft Glow Effect | Capcut Video Editing✨ (2025-03-19, 22,302 views)
- `uR7IZemvWzc` — Instagram Trending Small Ratio Lyrics Reels Video Editing In Capcut | Complete Tutorial ✨ (2025-08-09, 737,262 views)
- `jdcorfsor9Y` — Instagram Trending Double Lyrics Reels Video Editing In Capcut | Lyrics Video Editing ✨ (2025-08-21, 23,718 views)
- `4R5UQsWAyjg` — Mai Tera Song 🌼 - Instagram Trending Aesthetic Lyrics Reels Tutorial In Capcut | Hindi Lyrics (2025-10-12, 267,192 views)

</details>

---

<a id="t7"></a>

## T7. Text effects: cinematic words, word colors, text behind subject and tracking

**Level:** Intermediate  
**Goal:** Promote a clip with cinematic word-by-word text, colored key words, glowing text, text behind a person and tracked text that follows a subject.  
**Source videos:** 6

**What you learn:**
- Frame a video inside a rounded black mask and add words on the waveform.
- Color key words and add white glow.
- Put text behind a person with exported text plus cutout overlay.
- Use Tracking to lock text on a moving subject.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Cinematic text font | Rubik (bold, uppercase) | S:8pQ5cHMuy_U |
| Text entry timing | One word per beat/waveform peak; first word zoomed/positioned by hand | S:8pQ5cHMuy_U |
| Cinematic framing | Overlay black background image > Mask > Rectangle > resize > round corners > Invert | S:8pQ5cHMuy_U |
| Word colors | Change color of selected words (red used in gym edit; accent color per word here) | S:G5FfVaTyRoQ, S:oULgaUtSAg8 |
| Glow | Style > Glow > choose white/second glow > adjust intensity | S:G5FfVaTyRoQ |
| Text animation | In > Type 2; Out > Fade Out; duration to end of dialogue | S:G5FfVaTyRoQ |
| Tracking | Text > Tracking > tap subject box > Start Tracking | S:G5FfVaTyRoQ |
| Text behind subject | Export text-only video first, re-import, add original video as overlay, Remove BG/cutout, zoom/speed to align | S:QDTipCSteY0 |
| Background music level | 50% or lower under dialogue text | S:8pQ5cHMuy_U |
| Other text styles | Urban Jungle font for urban/art titles; dialogue-based text lines | S:gIJiJgGZoL0, S:a_g5flqVR-M |

### Steps

1. **Import hero clip and audio.** UI: `New project > add video > Audio > Extract song/dialogue`. Set: `ratio = 9:16`; `resolution = 1080p`. Result: Clip and audio on timeline. Evidence: `S:8pQ5cHMuy_U`
2. **Frame the video.** UI: `Overlay > add black background image > stretch full screen > Mask > Rectangle > shrink width/height > round corners > Invert`. Set: `mask = Rectangle`; `corner_radius_pct = 8-15 [R]`; `margin_pct = 5-10 [R]`; `invert = ON`. Result: Video sits inside a rounded rectangle with black border. Evidence: `S:8pQ5cHMuy_U`
3. **Set music level.** UI: `Tap audio > Volume`. Set: `volume_pct = 50 or lower`. Result: Dialogue stays louder than music. Evidence: `S:8pQ5cHMuy_U`
4. **Add the first word.** UI: `At playhead > Text > Add Text > type word 1`. Set: `font = Rubik`; `case = UPPERCASE`; `color = white`; `size_pct = 60-80 [R]`. Result: Word 1 appears large inside the frame. Evidence: `S:8pQ5cHMuy_U`
5. **Place each word on the waveform.** UI: `Split text or duplicate for each word; start each at a peak`. Set: `words_per_beat = 1`; `line_breaks = after 2-3 words [R]`. Result: Words appear one at a time with the beat. Evidence: `S:8pQ5cHMuy_U`
6. **Zoom and position first word.** UI: `Tap word 1 > pinch/rotate or Scale; drag to position`. Set: `first_word_scale_pct = 110-130 [R]`; `rotation_deg = 0 to -3 [R]`. Result: First word has more energy than the rest. Evidence: `S:8pQ5cHMuy_U`
7. **Shadow and animation.** UI: `Text > Style > Shadow > black; Animation > In > choose type/fade; Out > Fade Out`. Set: `shadow = black`; `in = Type/zoom/fade [R]`; `out = Fade Out`. Result: Text is readable on the video and exits cleanly. Evidence: `S:8pQ5cHMuy_U`
8. **Colored words + glow (second style variation).** UI: `Select word > Style > Color > accent color; Glow > white > intensity; Animation In > Type 2 > Out > Fade Out`. Set: `accent_color = #FF2A2A [R] (red used)`; `glow_color = white`; `glow_intensity = low-medium [R]`; `clip_length = to dialogue end`. Result: Key words pop in color with a soft white glow. Evidence: `S:G5FfVaTyRoQ`
9. **Tracking variation.** UI: `Text > Tracking > drag box over subject > Start Tracking`. Set: `track_box = cover the moving subject`; `text_layer = above subject`. Result: Text follows the subject without drifting. Evidence: `S:G5FfVaTyRoQ`
10. **Text behind subject variation.** UI: `Export the text-only clip; new project > add exported text clip > add original video above it as overlay > Remove BG/cutout > zoom/speed to match`. Set: `export_step = text-only MP4`; `overlay = original video`; `remove_bg = cutout ON`; `align = match zoom and speed`. Result: Text passes behind the person's shoulder/head. Evidence: `S:QDTipCSteY0`
11. **Export.** UI: `Check text safe margins; Export`. Set: `resolution = 1080p`; `fps = 30`. Result: All words readable; export completes. Evidence: `S:8pQ5cHMuy_U, S:G5FfVaTyRoQ`

### Machine plan (copyable)

```text
PLAN text-effects v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p (4K where the phone allows) fps=30
STEP 01 | OP Import hero clip and audio | UI New project > add video > Audio > Extract song/dialogue | PARAMS ratio=9:16; resolution=1080p | EXPECT Clip and audio on timeline | EVIDENCE S:8pQ5cHMuy_U
STEP 02 | OP Frame the video | UI Overlay > add black background image > stretch full screen > Mask > Rectangle > shrink width/height > round corners > Invert | PARAMS mask=Rectangle; corner_radius_pct=8-15 [R]; margin_pct=5-10 [R]; invert=ON | EXPECT Video sits inside a rounded rectangle with black border | EVIDENCE S:8pQ5cHMuy_U
STEP 03 | OP Set music level | UI Tap audio > Volume | PARAMS volume_pct=50 or lower | EXPECT Dialogue stays louder than music | EVIDENCE S:8pQ5cHMuy_U
STEP 04 | OP Add the first word | UI At playhead > Text > Add Text > type word 1 | PARAMS font=Rubik; case=UPPERCASE; color=white; size_pct=60-80 [R] | EXPECT Word 1 appears large inside the frame | EVIDENCE S:8pQ5cHMuy_U
STEP 05 | OP Place each word on the waveform | UI Split text or duplicate for each word; start each at a peak | PARAMS words_per_beat=1; line_breaks=after 2-3 words [R] | EXPECT Words appear one at a time with the beat | EVIDENCE S:8pQ5cHMuy_U
STEP 06 | OP Zoom and position first word | UI Tap word 1 > pinch/rotate or Scale; drag to position | PARAMS first_word_scale_pct=110-130 [R]; rotation_deg=0 to -3 [R] | EXPECT First word has more energy than the rest | EVIDENCE S:8pQ5cHMuy_U
STEP 07 | OP Shadow and animation | UI Text > Style > Shadow > black; Animation > In > choose type/fade; Out > Fade Out | PARAMS shadow=black; in=Type/zoom/fade [R]; out=Fade Out | EXPECT Text is readable on the video and exits cleanly | EVIDENCE S:8pQ5cHMuy_U
STEP 08 | OP Colored words + glow (second style variation) | UI Select word > Style > Color > accent color; Glow > white > intensity; Animation In > Type 2 > Out > Fade Out | PARAMS accent_color=#FF2A2A [R] (red used); glow_color=white; glow_intensity=low-medium [R]; clip_length=to dialogue end | EXPECT Key words pop in color with a soft white glow | EVIDENCE S:G5FfVaTyRoQ
STEP 09 | OP Tracking variation | UI Text > Tracking > drag box over subject > Start Tracking | PARAMS track_box=cover the moving subject; text_layer=above subject | EXPECT Text follows the subject without drifting | EVIDENCE S:G5FfVaTyRoQ
STEP 10 | OP Text behind subject variation | UI Export the text-only clip; new project > add exported text clip > add original video above it as overlay > Remove BG/cutout > zoom/speed to match | PARAMS export_step=text-only MP4; overlay=original video; remove_bg=cutout ON; align=match zoom and speed | EXPECT Text passes behind the person's shoulder/head | EVIDENCE S:QDTipCSteY0
STEP 11 | OP Export | UI Check text safe margins; Export | PARAMS resolution=1080p; fps=30 | EXPECT All words readable; export completes | EVIDENCE S:8pQ5cHMuy_U, S:G5FfVaTyRoQ
ASSERT Text does not touch the screen edge; safe margin >= 5% on all sides.
ASSERT Every word's start time matches a waveform peak.
ASSERT Glow does not wash out the letters; drop intensity if needed.
ASSERT Tracking is started after the subject box is set; watch for drift at fast moves.
AVOID Putting too many words in one text clip; split them so each word appears on its own beat.
AVOID Full-size background music hides dialogue; lower it.
AVOID Text behind person cutout on the wrong layer hides the text; put original video overlay above the text.
AVOID Type 2 animation on a 0.2 s word finishes before it is read; make text clips at least 0.6 s [R].
```

### Checks before export
- [ ] Text does not touch the screen edge; safe margin >= 5% on all sides.
- [ ] Every word's start time matches a waveform peak.
- [ ] Glow does not wash out the letters; drop intensity if needed.
- [ ] Tracking is started after the subject box is set; watch for drift at fast moves.

### Common mistakes
- Putting too many words in one text clip; split them so each word appears on its own beat.
- Full-size background music hides dialogue; lower it.
- Text behind person cutout on the wrong layer hides the text; put original video overlay above the text.
- Type 2 animation on a 0.2 s word finishes before it is read; make text clips at least 0.6 s [R].

<details><summary><b>Source videos in this tutorial</b></summary>

- `QDTipCSteY0` — HOW TO ADD TEXT BEHIND THE PERSON IN CAPCUT [HINDI] | Capcut Tutorial (2022-10-20, 1,671 views)
- `0Q3vEX65Tqo` — TRENDING BEHIND THE PERSON TEXT REELS VIDEO EDITING | TEXT BEHIND THE CHARACTER ~ CAPCUT TUTORIAL (2023-05-14, 101,611 views)
- `gIJiJgGZoL0` — TRENDING JUNGLE NAME ART REELS VIDEO EDITING | URBAN JUNGLE FONT NAME REELS EDITING ~CAPCUT TUTORIAL (2023-06-07, 4,397 views)
- `G5FfVaTyRoQ` — TEXT TRACKING VIRAL REELS TUTORIAL - CAPCUT✨ (2024-02-01, 13,460 views)
- `a_g5flqVR-M` — Instagram DIALOGUE TEXT Video Editing In Mobile | Capcut Text Video Editing | A Complete Tutorial (2024-11-30, 53,502 views)
- `8pQ5cHMuy_U` — Instagram Trending CINEMATIC TEXT Video Editing In Mobile | Aesthetic Video Editing | Capcut Edit (2024-12-21, 146,163 views)

</details>

---

<a id="t8"></a>

## T8. Glow, color and quality: soft glow, HDR sharpen, cinematic grade, dark bike grade

**Level:** Beginner  
**Goal:** Make footage look premium with exact Adjust values, glow/haze effects, one-click HDR, and a dark cinematic color grade.  
**Source videos:** 13

**What you learn:**
- Apply a clean soft glow with Adjust + Green Yellow filter + Lens effects.
- Add horizontal glow with Delicate Rays exact sliders.
- Use HDR / sharpen effects for quality.
- Grade with HSL, Curves, Vignette and Grain.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Soft glow Adjust | Brightness +4 to +5, Contrast -3 to -4 (never below -10), Saturation +5, Sharpness +10, Highlights +10, Shadows +10 | S:xapsATSNK2A |
| Soft glow filter | Filters > Movies > Green Yellow > ~30 | S:xapsATSNK2A |
| Soft glow effects | Lens > Soft > softness 60; Lens > Edge Glow > ~13 | S:xapsATSNK2A |
| Delicate Rays values | Video Effects > Light > Delicate Rays: glow ~70, range ~90, size full (100), soft light ~70, saturation 100, atmosphere 100, filter 0 | S:BwEKKYR8KRk (caption: Delicate Rays; "new in CapCut") |
| Sunlight overlay Adjust | Contrast +10, Saturation +7 to +8, Sharpness ~80, Clarity ~80 | S:6FNHRUOq22M |
| Export quality | Video quality > Image quality > Ultra HD; set export 4K where available | S:6FNHRUOq22M, S:mnrRmZbo9Iw |
| Dark bike grade | Brightness slightly down, Contrast slightly up, Saturation down, Exposure slightly down; HSL: red saturation up + red luminance ~+30, yellow/green/blue saturation down | S:_n3HRhrGsNw |
| Curve grade (5 points) | White leave; Highlights slight up; Midtones slight down; Shadows slight down; Blacks slight up (cinematic) | S:_n3HRhrGsNw |
| Finishing | Vignette up; Grain up; Sharpness up; avoid white side fade | S:_n3HRhrGsNw |
| HDR one-click | Main menu > Effects > HDR (new version) > lower filter/blur sliders to taste | S:aXVeXPoUowQ |

### Steps

1. **Add clip.** UI: `New project > add clip > keep 9:16 or original ratio`. Set: `ratio = 9:16`; `resolution = 1080p`; `fps = 0.5`. Result: Clip fills frame. Evidence: `S:xapsATSNK2A`
2. **Soft glow Adjust.** UI: `Tap clip > Adjust > set sliders`. Set: `brightness = +4 to +5`; `contrast = -3 to -4`; `saturation = +5`; `sharpness = +10`; `highlights = +10`; `shadows = +10`. Result: Skin/face glows softly; contrast is not flat (keep > -10). Evidence: `S:xapsATSNK2A`
3. **Soft glow filter.** UI: `Filters > Movies > Green Yellow > drag slider`. Set: `filter = Green Yellow`; `intensity = 30`. Result: Warm green-yellow tint appears. Evidence: `S:xapsATSNK2A`
4. **Soft glow effects.** UI: `Main menu > Effects > Video Effects > Lens > Soft > softness 60; add Lens > Edge Glow ~13`. Set: `soft_softness = 60`; `edge_glow = 13`; `effect_length = full clip`. Result: Edges bloom, image is dreamy but sharp. Evidence: `S:xapsATSNK2A`
5. **Horizontal glow (one-click variation).** UI: `Effects > Video Effects > Light > Delicate Rays`. Set: `glow = 70`; `range = 90`; `size = 100`; `soft_light = 70`; `saturation = 100`; `atmosphere = 100`; `filter = 0`. Result: Horizontal light streaks glow across highlights. Evidence: `S:BwEKKYR8KRk`
6. **Sunlight overlay variation.** UI: `Overlay > add sunlight clip > Blend > Filter (or Screen) > Adjust`. Set: `blend = Filter (caption; Screen if Filter looks wrong)`; `contrast = +10`; `saturation = +7 to +8`; `sharpness = 80`; `clarity = 80`; `overlay_length = trim per clip`. Result: Sun streaks fall naturally over the subject. Evidence: `S:6FNHRUOq22M`
7. **Quality boost.** UI: `Export > Video quality > Image quality > Ultra HD (or 4K export)`. Set: `image_quality = Ultra HD`; `resolution = 1080p/4K`; `fps = 60 (if source is 60)`. Result: Export is sharper than default. Evidence: `S:6FNHRUOq22M, S:mnrRmZbo9Iw`
8. **Dark cinematic grade (bike/car).** UI: `Tap clip > Adjust > Brightness slight -, Contrast slight +, Saturation -, Exposure slight -; open HSL`. Set: `brightness = -5 to -10 [R]`; `contrast = +5 to +10 [R]`; `saturation = -10 [R]`; `exposure = -3 to -5 [R]`. Result: Image is darker before color work. Evidence: `S:_n3HRhrGsNw`
9. **HSL color focus.** UI: `Adjust > HSL > Red > Saturation up, Luminance +30; Yellow/Green/Blue > Saturation down (and hue down for yellow/green)`. Set: `red_saturation = +30 to +50 [R]`; `red_luminance = +30`; `yellow_saturation = down (max)`; `green_saturation = down (max)`; `blue_saturation = down`. Result: Red bike stands out against muted surroundings. Evidence: `S:_n3HRhrGsNw`
10. **Curve, vignette, grain.** UI: `Adjust > Curve > 5 points; Vignette up; Grain up; Sharpness up`. Set: `curve_white = 0`; `curve_highlights = slight +`; `curve_midtones = slight -`; `curve_shadows = slight -`; `curve_blacks = slight +`; `vignette = 15-25 [R]`; `grain = 8-15 [R]`; `sharpness = +30 to +80`. Result: Cinematic contrast with dark edges and film grain. Evidence: `S:_n3HRhrGsNw`
11. **HDR one-click variation.** UI: `New project > add clip > Effects > search HDR > apply > lower filter and blur sliders`. Set: `effect = HDR`; `filter = reduce from default`; `blur = reduce from default`. Result: Instant sharp HDR look; adjust so skin is not oversharpened. Evidence: `S:aXVeXPoUowQ`
12. **Export and compare.** UI: `Export > compare before/after`. Set: `resolution = 1080p/4K`; `fps = 0.5`. Result: Grade looks consistent across all clips. Evidence: `S:xapsATSNK2A, S:BwEKKYR8KRk`

### Machine plan (copyable)

```text
PLAN glow-color-quality v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p (4K where the phone allows) fps=30
STEP 01 | OP Add clip | UI New project > add clip > keep 9:16 or original ratio | PARAMS ratio=9:16; resolution=1080p; fps=0.5 | EXPECT Clip fills frame | EVIDENCE S:xapsATSNK2A
STEP 02 | OP Soft glow Adjust | UI Tap clip > Adjust > set sliders | PARAMS brightness=+4 to +5; contrast=-3 to -4; saturation=+5; sharpness=+10; highlights=+10; shadows=+10 | EXPECT Skin/face glows softly; contrast is not flat (keep > -10) | EVIDENCE S:xapsATSNK2A
STEP 03 | OP Soft glow filter | UI Filters > Movies > Green Yellow > drag slider | PARAMS filter=Green Yellow; intensity=30 | EXPECT Warm green-yellow tint appears | EVIDENCE S:xapsATSNK2A
STEP 04 | OP Soft glow effects | UI Main menu > Effects > Video Effects > Lens > Soft > softness 60; add Lens > Edge Glow ~13 | PARAMS soft_softness=60; edge_glow=13; effect_length=full clip | EXPECT Edges bloom, image is dreamy but sharp | EVIDENCE S:xapsATSNK2A
STEP 05 | OP Horizontal glow (one-click variation) | UI Effects > Video Effects > Light > Delicate Rays | PARAMS glow=70; range=90; size=100; soft_light=70; saturation=100; atmosphere=100; filter=0 | EXPECT Horizontal light streaks glow across highlights | EVIDENCE S:BwEKKYR8KRk
STEP 06 | OP Sunlight overlay variation | UI Overlay > add sunlight clip > Blend > Filter (or Screen) > Adjust | PARAMS blend=Filter (caption; Screen if Filter looks wrong); contrast=+10; saturation=+7 to +8; sharpness=80; clarity=80; overlay_length=trim per clip | EXPECT Sun streaks fall naturally over the subject | EVIDENCE S:6FNHRUOq22M
STEP 07 | OP Quality boost | UI Export > Video quality > Image quality > Ultra HD (or 4K export) | PARAMS image_quality=Ultra HD; resolution=1080p/4K; fps=60 (if source is 60) | EXPECT Export is sharper than default | EVIDENCE S:6FNHRUOq22M, S:mnrRmZbo9Iw
STEP 08 | OP Dark cinematic grade (bike/car) | UI Tap clip > Adjust > Brightness slight -, Contrast slight +, Saturation -, Exposure slight -; open HSL | PARAMS brightness=-5 to -10 [R]; contrast=+5 to +10 [R]; saturation=-10 [R]; exposure=-3 to -5 [R] | EXPECT Image is darker before color work | EVIDENCE S:_n3HRhrGsNw
STEP 09 | OP HSL color focus | UI Adjust > HSL > Red > Saturation up, Luminance +30; Yellow/Green/Blue > Saturation down (and hue down for yellow/green) | PARAMS red_saturation=+30 to +50 [R]; red_luminance=+30; yellow_saturation=down (max); green_saturation=down (max); blue_saturation=down | EXPECT Red bike stands out against muted surroundings | EVIDENCE S:_n3HRhrGsNw
STEP 10 | OP Curve, vignette, grain | UI Adjust > Curve > 5 points; Vignette up; Grain up; Sharpness up | PARAMS curve_white=0; curve_highlights=slight +; curve_midtones=slight -; curve_shadows=slight -; curve_blacks=slight +; vignette=15-25 [R]; grain=8-15 [R]; sharpness=+30 to +80 | EXPECT Cinematic contrast with dark edges and film grain | EVIDENCE S:_n3HRhrGsNw
STEP 11 | OP HDR one-click variation | UI New project > add clip > Effects > search HDR > apply > lower filter and blur sliders | PARAMS effect=HDR; filter=reduce from default; blur=reduce from default | EXPECT Instant sharp HDR look; adjust so skin is not oversharpened | EVIDENCE S:aXVeXPoUowQ
STEP 12 | OP Export and compare | UI Export > compare before/after | PARAMS resolution=1080p/4K; fps=0.5 | EXPECT Grade looks consistent across all clips | EVIDENCE S:xapsATSNK2A, S:BwEKKYR8KRk
ASSERT Contrast stays above -10 (xaps: -3 to -4).
ASSERT Skin tones are not orange/green after filter; reduce filter intensity if they are.
ASSERT Delicate Rays filter slider is 0 unless you want extra color.
ASSERT Curve does not crush blacks to pure black if you want a cinematic look.
AVOID Over-sharpening (100 everywhere) creates halos; sharpness 80 only in the bike sunlight recipe.
AVOID Soft glow + HDR + filter all at once gets muddy; use one glow method per clip.
AVOID HDR one-click adds blur/filter by default; lower both.
AVOID HSL desaturation of all colors makes the subject gray; keep the hero color saturated.
```

### Checks before export
- [ ] Contrast stays above -10 (xaps: -3 to -4).
- [ ] Skin tones are not orange/green after filter; reduce filter intensity if they are.
- [ ] Delicate Rays filter slider is 0 unless you want extra color.
- [ ] Curve does not crush blacks to pure black if you want a cinematic look.

### Common mistakes
- Over-sharpening (100 everywhere) creates halos; sharpness 80 only in the bike sunlight recipe.
- Soft glow + HDR + filter all at once gets muddy; use one glow method per clip.
- HDR one-click adds blur/filter by default; lower both.
- HSL desaturation of all colors makes the subject gray; keep the hero color saturated.

<details><summary><b>Source videos in this tutorial</b></summary>

- `mnrRmZbo9Iw` — How To Convert Normal Video Clips To 4K IN EASY WAY | Capcut 4K Quality Tutorial 2023 🔥 #capcut (2022-12-31, 3,177 views)
- `aXVeXPoUowQ` — Trending HDR Sharpen Reels Video Editing ~ Capcut In Just One Click ✨ (2023-03-24, 10,433 views)
- `_gOSToYx48g` — TRENDING TEXTURE EDIT | INSTAGRAM TRENDING TEXTURE REELS VIDEO EDITING | New Capcut Template ✨ (2023-04-17, 465,821 views)
- `dNyuZ9n9IXk` — Haze Flare Coloring Tutorial - Capcut | Hindi ⚡ (2023-12-04, 15,808 views)
- `yuQc9PmDZrE` — Retro BLUE Cinematic Colour Grading In Capcut || Tutorial ✨ (2023-12-08, 60,076 views)
- `psXlzgWG55M` — LOW QUALITY TO HIGH QUALITY TRANSITION EDIT || CAPCUT TUTORIAL (2024-01-12, 11,939 views)
- `_n3HRhrGsNw` — TRENDING BIKE DARK COLOUR GRADING TUTORIAL - CAPCUT ✨ (2024-02-26, 43,749 views)
- `WWNRyCEjm98` — How To Make AE Like CC On CAPCUT - [HINDI] (2024-03-02, 24,021 views)
- `mjSkJotXs-c` — Cinematic Colour Grading In Capcut ( For Beginners🔥) (2024-06-28, 38,297 views)
- `P0AmigpRG3U` — NOISE BACKGROUND OVERLAY REELS TUTORIAL - CAPCUT✨ (2024-08-01, 10,536 views)
- `cQHvfYNcH5A` — HAZE FLARE GLOW EFFECT TUTORIAL - CAPCUT [Hindi] (2024-08-06, 104,802 views)
- `BwEKKYR8KRk` — HORIZONTAL GLOW EFFECT TUTORIAL - CAPCUT [Hindi] (2024-09-04, 23,278 views)
- `xapsATSNK2A` — INSTAGRAM SOFT GLOW EFFECT TUTORIAL | CINEMATIC GLOW | CAPCUT EDITING 🌼 (2024-10-20, 37,009 views)

</details>

---

<a id="t9"></a>

## T9. Bike and car VFX: sunlight overlay, shake, blast and invisible-car reveal

**Level:** Intermediate  
**Goal:** Add punch to bike/car shots with sunlight overlays, beat-synced camera shake and flash effects, green-screen blasts, and an AI-generated reveal.  
**Source videos:** 21

**What you learn:**
- Blend sunlight clips and grade bike shots to Ultra HD quality.
- Build a short camera shake from White Flash, shake effect, Oblique Blur and Black Flash 2.
- Key an explosion/smoke element and time it to the beat.
- Generate an invisible-car reveal with an image-to-video tool and mask the transition with Delicate Rays.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Sunlight overlay blend | Blend > Filter (caption; use Screen/Filter) + Adjust Contrast +10, Saturation +7-8, Sharpness ~80, Clarity ~80 | S:6FNHRUOq22M |
| Sunlight clip work | Add sunlight clip as overlay; resize and rotate to match each shot; trim to clip | S:6FNHRUOq22M |
| Quality setting | Video quality > Image quality > Ultra HD | S:6FNHRUOq22M |
| Mute clips | Tap every clip > Volume > 0 | S:pY5FP9mVWkQ |
| Beats for shake | Auto Generate > Full; delete extra beats; add beats on white flash spots | S:pY5FP9mVWkQ |
| White Flash | Night Club > White Flash, shortest length (~0.03-0.1 s), speed +50%; duplicate on each blink beat | S:pY5FP9mVWkQ |
| Shake effect | Night Club > "Sec" (shake) effect, shortest length, Object > All Videos, KFs: middle speed + intensity full, start/end 0 | S:pY5FP9mVWkQ |
| Oblique Blur | Opening/Closing > Oblique Blur, same length as shake, KFs blur 0 -> peak -> 0 | S:pY5FP9mVWkQ |
| Extra shake layer | Jitter / Camera Shake effect on top | S:pY5FP9mVWkQ (caption: Jitter/Camera Shake) |
| Black Flash 2 | Night Club > Black Flash Two, full length, Twist 0, size and intensity < 20 | S:pY5FP9mVWkQ |
| Invisible car setup | Screenshot car at start > crop top/bottom > image-to-video tool (Google Flow / Flow AI) > upload screenshot > Video mode > paste prompt > pick best of 2 > download | S:zTg1PuNN9Go |
| Invisible car edit | Add generated clip > mute > extract reel audio > beats Auto medium > trim/speed to beat > Speed > Curve > Custom > Smooth Slow Motion > Better Quality > Delicate Rays KFs glow/range 0 -> peak | S:zTg1PuNN9Go |
| Other exact times | 7 s; 0.9 s; 0.2 s; 2.5 s; 0.5 s; 4K export | S:-RWdP5SbKpM, S:Yd95dmdhgE0, S:KQ7eyzmrCtY, S:IZ0-9Zw_FHw, S:Xzc_-8KvHww, S:Fi8CMysLqZU |

### Steps

1. **Create project.** UI: `New project > add bike/car clips > order by beat`. Set: `ratio = 9:16`; `resolution = 1080p`; `fps = 60`. Result: Clips ready on timeline. Evidence: `S:6FNHRUOq22M`
2. **Extract audio and beats.** UI: `Audio > Extract > Beats > Auto Generate`. Set: `intensity = Medium/Full`; `delete_early = yes`. Result: Beat markers line up with the drop. Evidence: `S:pY5FP9mVWkQ, S:zTg1PuNN9Go`
3. **Mute camera audio.** UI: `Tap each clip > Volume > 0`. Set: `volume = 0`. Result: Only music/SFX plays. Evidence: `S:pY5FP9mVWkQ`
4. **Add sunlight overlay.** UI: `Overlay > add sunlight clip > Blend > Filter/Screen > resize/rotate > trim per clip > Adjust`. Set: `blend = Filter (Screen if needed)`; `contrast = +10`; `saturation = +7 to +8`; `sharpness = 80`; `clarity = 80`. Result: Light streaks move naturally across the bike/car. Evidence: `S:6FNHRUOq22M`
5. **Build White Flash hits.** UI: `Effects > Video Effects > Night Club > White Flash > set shortest length > speed +50% > apply to all > duplicate on each blink beat`. Set: `white_flash_length_sec = 0.03-0.1 [R]`; `speed_pct = +50`; `copies = one per blink beat`. Result: Quick white pops on the beat. Evidence: `S:pY5FP9mVWkQ`
6. **Add shake with keyframes.** UI: `Night Club > shake effect (caption: "Sec") > shortest length > Object > All Videos > KF start 0, KF middle full, KF end 0`. Set: `speed_kf = [0, 100, 0]`; `intensity_kf = [0, 100, 0]`; `length = shortest`. Result: Scene kicks on the beat, not constant wobble. Evidence: `S:pY5FP9mVWkQ`
7. **Blur the hit.** UI: `Opening and Closing > Oblique Blur > same start/end/length as shake > KFs 0 -> peak -> 0`. Set: `blur_kf = [0, 100, 0]`; `length = = shake length`; `intensity = adjust [R]`. Result: Blur peaks with the shake and clears. Evidence: `S:pY5FP9mVWkQ`
8. **Add extra shake and black flash.** UI: `Jitter / Camera Shake effect; Night Club > Black Flash Two full length`. Set: `black_flash_twist = 0`; `black_flash_size = <20`; `black_flash_intensity = <20`; `black_flash_length = 35-60 s; keep full`. Result: Edit feels heavy and cinematic; no constant blackout. Evidence: `S:pY5FP9mVWkQ`
9. **Add explosion/dust/earthquake overlay (other videos).** UI: `Overlay > green-screen/dust clip > Remove BG > Chroma Key (green) > scale/place > trim to beat > Blend Screen/Filter if black bg`. Set: `overlay_length_sec = 0.2-2.5`; `chroma = green`; `blend = Screen/Filter for black-bg dust`. Result: Element blends into the scene at the right scale. Evidence: `S:-RWdP5SbKpM, S:Yd95dmdhgE0, S:KQ7eyzmrCtY, S:IZ0-9Zw_FHw, S:Xzc_-8KvHww`
10. **Invisible car: get the source frame.** UI: `Play clip > screenshot the car full screen at the start frame > crop top/bottom black bars`. Set: `frame = first frame showing the car`; `crop = remove status bar and bottom bar`. Result: Clean 9:16 car photo ready. Evidence: `S:zTg1PuNN9Go`
11. **Invisible car: generate.** UI: `Open Google Flow / Flow AI in Chrome > upload screenshot > Video mode > paste prompt (make car invisible/empty seat, same camera) > generate 2 > download best`. Set: `tool = Google Flow / Flow AI`; `mode = Video (image-to-video)`; `prompt = same shot, car becomes invisible, background and camera stay fixed`; `outputs = 2`. Result: Downloaded AI clip keeps the same framing. Evidence: `S:zTg1PuNN9Go`
12. **Invisible car: edit to beat.** UI: `Add AI clip to timeline > mute > Extract audio from reel > Beats Auto Medium > trim and Speed > Curve > Custom > Smooth Slow Motion > Better Quality`. Set: `beat_intensity = Medium`; `speed_curve = valley`; `smooth = Better Quality`. Result: Reveal lands on the beat; AI clip length matches beat. Evidence: `S:zTg1PuNN9Go`
13. **Invisible car: glow reveal.** UI: `Effects > Light > Delicate Rays (caption: Duplicate Rays) > KFs glow/range from 0 to peak at reveal`. Set: `glow_kf = [0, 'peak [R]']`; `range_kf = [0, 'peak [R]']`; `peak_at = reveal beat`. Result: Light burst hides the AI cut and reveals the car. Evidence: `S:zTg1PuNN9Go`
14. **Grade and export.** UI: `Adjust bike/car keys; Export at 4K if available`. Set: `contrast = +10`; `saturation = +7 to +8`; `sharpness = 80`; `clarity = 80`; `resolution = 1080p/4K`; `fps = 60`. Result: Final looks sharp and cinematic; export completes. Evidence: `S:6FNHRUOq22M, S:Fi8CMysLqZU`

### Machine plan (copyable)

```text
PLAN bike-car-vfx v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p (4K where the phone allows) fps=30
STEP 01 | OP Create project | UI New project > add bike/car clips > order by beat | PARAMS ratio=9:16; resolution=1080p; fps=60 | EXPECT Clips ready on timeline | EVIDENCE S:6FNHRUOq22M
STEP 02 | OP Extract audio and beats | UI Audio > Extract > Beats > Auto Generate | PARAMS intensity=Medium/Full; delete_early=yes | EXPECT Beat markers line up with the drop | EVIDENCE S:pY5FP9mVWkQ, S:zTg1PuNN9Go
STEP 03 | OP Mute camera audio | UI Tap each clip > Volume > 0 | PARAMS volume=0 | EXPECT Only music/SFX plays | EVIDENCE S:pY5FP9mVWkQ
STEP 04 | OP Add sunlight overlay | UI Overlay > add sunlight clip > Blend > Filter/Screen > resize/rotate > trim per clip > Adjust | PARAMS blend=Filter (Screen if needed); contrast=+10; saturation=+7 to +8; sharpness=80; clarity=80 | EXPECT Light streaks move naturally across the bike/car | EVIDENCE S:6FNHRUOq22M
STEP 05 | OP Build White Flash hits | UI Effects > Video Effects > Night Club > White Flash > set shortest length > speed +50% > apply to all > duplicate on each blink beat | PARAMS white_flash_length_sec=0.03-0.1 [R]; speed_pct=+50; copies=one per blink beat | EXPECT Quick white pops on the beat | EVIDENCE S:pY5FP9mVWkQ
STEP 06 | OP Add shake with keyframes | UI Night Club > shake effect (caption: "Sec") > shortest length > Object > All Videos > KF start 0, KF middle full, KF end 0 | PARAMS speed_kf=[0, 100, 0]; intensity_kf=[0, 100, 0]; length=shortest | EXPECT Scene kicks on the beat, not constant wobble | EVIDENCE S:pY5FP9mVWkQ
STEP 07 | OP Blur the hit | UI Opening and Closing > Oblique Blur > same start/end/length as shake > KFs 0 -> peak -> 0 | PARAMS blur_kf=[0, 100, 0]; length== shake length; intensity=adjust [R] | EXPECT Blur peaks with the shake and clears | EVIDENCE S:pY5FP9mVWkQ
STEP 08 | OP Add extra shake and black flash | UI Jitter / Camera Shake effect; Night Club > Black Flash Two full length | PARAMS black_flash_twist=0; black_flash_size=<20; black_flash_intensity=<20; black_flash_length=35-60 s; keep full | EXPECT Edit feels heavy and cinematic; no constant blackout | EVIDENCE S:pY5FP9mVWkQ
STEP 09 | OP Add explosion/dust/earthquake overlay (other videos) | UI Overlay > green-screen/dust clip > Remove BG > Chroma Key (green) > scale/place > trim to beat > Blend Screen/Filter if black bg | PARAMS overlay_length_sec=0.2-2.5; chroma=green; blend=Screen/Filter for black-bg dust | EXPECT Element blends into the scene at the right scale | EVIDENCE S:-RWdP5SbKpM, S:Yd95dmdhgE0, S:KQ7eyzmrCtY, S:IZ0-9Zw_FHw, S:Xzc_-8KvHww
STEP 10 | OP Invisible car: get the source frame | UI Play clip > screenshot the car full screen at the start frame > crop top/bottom black bars | PARAMS frame=first frame showing the car; crop=remove status bar and bottom bar | EXPECT Clean 9:16 car photo ready | EVIDENCE S:zTg1PuNN9Go
STEP 11 | OP Invisible car: generate | UI Open Google Flow / Flow AI in Chrome > upload screenshot > Video mode > paste prompt (make car invisible/empty seat, same camera) > generate 2 > download best | PARAMS tool=Google Flow / Flow AI; mode=Video (image-to-video); prompt=same shot, car becomes invisible, background and camera stay fixed; outputs=2 | EXPECT Downloaded AI clip keeps the same framing | EVIDENCE S:zTg1PuNN9Go
STEP 12 | OP Invisible car: edit to beat | UI Add AI clip to timeline > mute > Extract audio from reel > Beats Auto Medium > trim and Speed > Curve > Custom > Smooth Slow Motion > Better Quality | PARAMS beat_intensity=Medium; speed_curve=valley; smooth=Better Quality | EXPECT Reveal lands on the beat; AI clip length matches beat | EVIDENCE S:zTg1PuNN9Go
STEP 13 | OP Invisible car: glow reveal | UI Effects > Light > Delicate Rays (caption: Duplicate Rays) > KFs glow/range from 0 to peak at reveal | PARAMS glow_kf=[0, 'peak [R]']; range_kf=[0, 'peak [R]']; peak_at=reveal beat | EXPECT Light burst hides the AI cut and reveals the car | EVIDENCE S:zTg1PuNN9Go
STEP 14 | OP Grade and export | UI Adjust bike/car keys; Export at 4K if available | PARAMS contrast=+10; saturation=+7 to +8; sharpness=80; clarity=80; resolution=1080p/4K; fps=60 | EXPECT Final looks sharp and cinematic; export completes | EVIDENCE S:6FNHRUOq22M, S:Fi8CMysLqZU
ASSERT Shake keyframes read 0 at start, full at middle, 0 at end.
ASSERT Oblique Blur length equals shake length.
ASSERT Sunlight overlay is on an overlay track and does not replace the main clip.
ASSERT White Flash copies sit on blink beats only; total flash length < 0.5 s.
ASSERT AI clip has no visible logo/watermark; crop if needed [R].
AVOID Black Flash 2 at full size/intensity turns the whole edit black; keep both under 20.
AVOID Applying shake to only one clip looks like a glitch; use Object > All Videos.
AVOID Sunlight clip left full length and untrimmed floats over unrelated shots.
AVOID AI reveal without glow/light cover shows a jump cut.
```

### Checks before export
- [ ] Shake keyframes read 0 at start, full at middle, 0 at end.
- [ ] Oblique Blur length equals shake length.
- [ ] Sunlight overlay is on an overlay track and does not replace the main clip.
- [ ] White Flash copies sit on blink beats only; total flash length < 0.5 s.
- [ ] AI clip has no visible logo/watermark; crop if needed [R].

### Common mistakes
- Black Flash 2 at full size/intensity turns the whole edit black; keep both under 20.
- Applying shake to only one clip looks like a glitch; use Object > All Videos.
- Sunlight clip left full length and untrimmed floats over unrelated shots.
- AI reveal without glow/light cover shows a jump cut.

<details><summary><b>Source videos in this tutorial</b></summary>

- `IZ0-9Zw_FHw` — 3D Camera SHAKE EFFECT Tutorial | Capcut Letest Video Editing | Instagram Reels Trending Tutorial (2022-06-12, 9,358 views)
- `1JsAyBbakgM` — Trending VFX Reels Video Editing Tutorial | CAPCUT 🔥 (2022-11-09, 5,756 views)
- `EhjbTDJh6JY` — LASER EYES EFFECT TRENDING REELS VIDEO EDITING | ELECTRIC EYES VIDEO EDITING - CAPCUT | REELS TREND (2022-11-30, 10,499 views)
- `I4T-UEtpLnA` — Car LOGO Flip Transition Effects Reels Tutorial | Super Car's Reels Video Editing In Capcut ✨ (2023-04-16, 26,236 views)
- `Xzc_-8KvHww` — SHAKE FLASH CAR TRANSITION REELS TUTORIAL ~ CAPCUT TUTORIAL ✨ (2023-06-27, 56,988 views)
- `4A3YSpNFVmE` — Hate Me Hate Me TRENDING FIRE VFX Reels Video EDITING ~ Capcut Tutorial ✨ (2023-07-16, 17,194 views)
- `Fi8CMysLqZU` — SMOOTH Shake Transition Tutorial - Capcut⚡ (2023-07-30, 10,944 views)
- `DIlFaOXfIrk` — Trending Biker Glow Heart  Effect Reels Editing | Biker Reels Video Editing Tutorial ~ Capcut ⚡ (2023-11-02, 21,678 views)
- `KQ7eyzmrCtY` — Bike LANDING Effect Tutorial In Capcut ⚡ | Trending Bike Reels Video Editing (2023-12-07, 205,885 views)
- `Yd95dmdhgE0` — AGGRESSIVE SHAKE EFFECT EDIT IN CAPCUT✨ (2024-02-02, 7,871 views)
- `c6f9i7f54r4` — TRENDING CAR THUNDER EFFECT TUTORIAL - CAPCUT⚡ (2024-02-21, 7,198 views)
- `qHxTyfYLV9s` — Character AURA EFFECT Tutorial - Capcut✨ [HINDI] (2024-03-05, 23,072 views)
- `lZd3N6hx8Hc` — TRENDING EARTH QUAKE EFFECT BIKE REELS EDITING - CAPCUT ✨ (2024-04-03, 43,059 views)
- `9dWRmvqf-KQ` — BODY GLOW Effect Tutorial - Like Editing Edition In Capcut🔥 (2024-04-06, 82,709 views)
- `skp7tkoNdXg` — ROCKET EXPLOSION EFFECT BIKE REELS TUTORIAL - CAPCUT 🔥 (2024-04-09, 102,629 views)
- `jei0ruoxYk8` — TRENDING BLAST EFFECT BIKE TUTORIAL - CAPCUT🔥 (2024-04-27, 10,474 views)
- `0TdacY_3f-Y` — 3D CAR FLYING REELS VIDEO EDITING - CAPCUT🔥 (2024-07-17, 7,251 views)
- `6FNHRUOq22M` — Trending Bike Glow Effect And High Quality Tutorial | Capcut 🔥 (2025-07-10, 71,181 views)
- `pY5FP9mVWkQ` — Car AGGRESSIVE SHAKE Reels Tutorial In Capcut ✨ | Easy Beginners Tutorial.!! (2025-08-19, 43,371 views)
- `-RWdP5SbKpM` — Instagram Trending Dust Explosion Body Effect Reels Editing | Into Stardust Effect Capcut Tutorial (2025-12-13, 55,952 views)
- `zTg1PuNN9Go` — Invisible Car Reveal Transition Edit In Capcut Mobile ✨ (2026-12-04, 2,390 views)

</details>

---

<a id="t10"></a>

## T10. Gym reels: photo clips + slow-motion cuts + bold dialogue text

**Level:** Beginner  
**Goal:** Make a motivational gym reel with photo/video beat cuts, black-and-white grade, red key words and punchy dialogue text.  
**Source videos:** 5

**What you learn:**
- Mix childhood photos and gym clips on medium beats.
- Build a black-and-white look with exact Adjust values.
- Animate dialogue text with Rising Blur In and Fade Out.
- Add slide transitions on the beat.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Photo slots | 3 photos: 1.6 s, 2.0 s, 2.7 s | S:oULgaUtSAg8 |
| Beat intensity | Auto beats > Medium; delete early beats | S:oULgaUtSAg8 |
| Text font | Real Sense-style clean font (caption: "Real Sense"; pick a similar bold font) | S:oULgaUtSAg8 |
| Highlight words | Selected words red; black shadow, blur increased | S:oULgaUtSAg8 |
| Text animation | In > Rising Blur In; Out > Fade Out | S:oULgaUtSAg8 |
| B&W Adjust | Saturation 0, Brightness keep, Contrast keep, Brilliance +10, Sharpen 30-50, Clarity ~40, Highlights slight up, Blacks -5, Vignette 20 | S:oULgaUtSAg8 |
| Video effect | Video Effects > Black Flash (speed ~80; intensity adjust to taste) | S:oULgaUtSAg8 |
| Photo zoom | KF at start and end, pinch zoom, Graph > Flow 2; drag black-and-white photo to the end | S:oULgaUtSAg8 |
| Slide transitions | Slide Left/Slide Right transitions: 0.1 s; 0.4 s lengths seen | S:9nF923GTQ-g |
| Other values seen | 0.4-0.5 s clip lengths; 40% blur/effect; 0.3 s; speed 10%; 2.5-2.9 s; 1.5 s | S:k7hewsoa6AU, S:8JpQAVLzcv4, S:Efcy0EA5rBM |

### Steps

1. **Create project and add photos.** UI: `New project > Photos (3) > also add gym video clips`. Set: `photo_lengths_sec = [1.6, 2.0, 2.7]`; `ratio = 9:16`; `resolution = 1080p`; `fps = 30`. Result: 3 photo slots and gym clips on timeline. Evidence: `S:oULgaUtSAg8`
2. **Extract audio and make beats.** UI: `Audio > Extract > Beats > Auto Generate`. Set: `intensity = Medium`; `delete_early_beats = yes`. Result: Beat markers at music hits; photo slots land on beats. Evidence: `S:oULgaUtSAg8`
3. **Fit photo slots.** UI: `Drag photo edges to markers`. Set: `photo1_sec = 1.6`; `photo2_sec = 2.0`; `photo3_sec = 2.7`. Result: Photos fill their beat slots. Evidence: `S:oULgaUtSAg8`
4. **Slow gym clips smoothly.** UI: `Tap each gym clip > Speed > Normal 0.7x-0.8x > Smooth Slow Motion > Better Quality > Done`. Set: `speed = 0.7x-0.8x`; `smooth = Better Quality`. Result: Slow clips stay full and smooth. Evidence: `S:oULgaUtSAg8`
5. **Black-and-white grade.** UI: `Tap clip > Adjust`. Set: `saturation = 0`; `brilliance = +10`; `sharpen = 30-50`; `clarity = 40`; `highlights = +5 to +10 [R]`; `blacks = -5`; `vignette = 20`. Result: Clip turns monochrome with contrast and dark edges. Evidence: `S:oULgaUtSAg8`
6. **Add Black Flash.** UI: `Main menu > Effects > Video Effects > Black Flash > set speed ~80, intensity to taste > apply to gym clips`. Set: `effect = Black Flash`; `speed_pct = 80`; `intensity = adjust [R]`. Result: Subtle pulse on cuts without hiding the subject. Evidence: `S:oULgaUtSAg8`
7. **Zoom and animate photo.** UI: `Tap each photo > KF start and end > pinch zoom > Graph > Flow 2`. Set: `start_scale_pct = 100`; `end_scale_pct = 110-125 [R]`; `graph = Flow 2`. Result: Childhood photos slowly push in. Evidence: `S:oULgaUtSAg8`
8. **Add dialogue text.** UI: `Timeline > Text > Add Text > type 1-2 short lines`. Set: `font = clean bold ("Real Sense")`; `words_per_clip = 3-7`; `clip_length_sec = 0.8-1.5 [R]`. Result: Text fits on two lines inside safe area. Evidence: `S:oULgaUtSAg8`
9. **Color key words and add shadow.** UI: `Double-tap text > select word > Style > Color red; Style > Shadow > black, blur higher`. Set: `key_word_color = red`; `shadow_color = black`; `shadow_blur = 10-15 [R]`. Result: Key words are red, white words have soft shadow. Evidence: `S:oULgaUtSAg8`
10. **Animate text.** UI: `Text > Animation > In > Rising Blur In; Out > Fade Out`. Set: `in = Rising Blur In`; `out = Fade Out`; `length = default [R]`. Result: Text rises in with blur, fades out. Evidence: `S:oULgaUtSAg8`
11. **Add slide transitions.** UI: `Tap joins > Transitions > Slide > Slide Left/Right`. Set: `length_sec = 0.1-0.4`; `apply_to = dialogue/photo joins`. Result: Photos snap sideways on the beat. Evidence: `S:9nF923GTQ-g`
12. **Add beats and export.** UI: `Check photo 3 is moved to the end of the edit; Export`. Set: `resolution = 1080p`; `fps = 30`. Result: Last frame holds long enough to read; export completes. Evidence: `S:oULgaUtSAg8`

### Machine plan (copyable)

```text
PLAN gym-reels v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=30
STEP 01 | OP Create project and add photos | UI New project > Photos (3) > also add gym video clips | PARAMS photo_lengths_sec=[1.6, 2.0, 2.7]; ratio=9:16; resolution=1080p; fps=30 | EXPECT 3 photo slots and gym clips on timeline | EVIDENCE S:oULgaUtSAg8
STEP 02 | OP Extract audio and make beats | UI Audio > Extract > Beats > Auto Generate | PARAMS intensity=Medium; delete_early_beats=yes | EXPECT Beat markers at music hits; photo slots land on beats | EVIDENCE S:oULgaUtSAg8
STEP 03 | OP Fit photo slots | UI Drag photo edges to markers | PARAMS photo1_sec=1.6; photo2_sec=2.0; photo3_sec=2.7 | EXPECT Photos fill their beat slots | EVIDENCE S:oULgaUtSAg8
STEP 04 | OP Slow gym clips smoothly | UI Tap each gym clip > Speed > Normal 0.7x-0.8x > Smooth Slow Motion > Better Quality > Done | PARAMS speed=0.7x-0.8x; smooth=Better Quality | EXPECT Slow clips stay full and smooth | EVIDENCE S:oULgaUtSAg8
STEP 05 | OP Black-and-white grade | UI Tap clip > Adjust | PARAMS saturation=0; brilliance=+10; sharpen=30-50; clarity=40; highlights=+5 to +10 [R]; blacks=-5; vignette=20 | EXPECT Clip turns monochrome with contrast and dark edges | EVIDENCE S:oULgaUtSAg8
STEP 06 | OP Add Black Flash | UI Main menu > Effects > Video Effects > Black Flash > set speed ~80, intensity to taste > apply to gym clips | PARAMS effect=Black Flash; speed_pct=80; intensity=adjust [R] | EXPECT Subtle pulse on cuts without hiding the subject | EVIDENCE S:oULgaUtSAg8
STEP 07 | OP Zoom and animate photo | UI Tap each photo > KF start and end > pinch zoom > Graph > Flow 2 | PARAMS start_scale_pct=100; end_scale_pct=110-125 [R]; graph=Flow 2 | EXPECT Childhood photos slowly push in | EVIDENCE S:oULgaUtSAg8
STEP 08 | OP Add dialogue text | UI Timeline > Text > Add Text > type 1-2 short lines | PARAMS font=clean bold ("Real Sense"); words_per_clip=3-7; clip_length_sec=0.8-1.5 [R] | EXPECT Text fits on two lines inside safe area | EVIDENCE S:oULgaUtSAg8
STEP 09 | OP Color key words and add shadow | UI Double-tap text > select word > Style > Color red; Style > Shadow > black, blur higher | PARAMS key_word_color=red; shadow_color=black; shadow_blur=10-15 [R] | EXPECT Key words are red, white words have soft shadow | EVIDENCE S:oULgaUtSAg8
STEP 10 | OP Animate text | UI Text > Animation > In > Rising Blur In; Out > Fade Out | PARAMS in=Rising Blur In; out=Fade Out; length=default [R] | EXPECT Text rises in with blur, fades out | EVIDENCE S:oULgaUtSAg8
STEP 11 | OP Add slide transitions | UI Tap joins > Transitions > Slide > Slide Left/Right | PARAMS length_sec=0.1-0.4; apply_to=dialogue/photo joins | EXPECT Photos snap sideways on the beat | EVIDENCE S:9nF923GTQ-g
STEP 12 | OP Add beats and export | UI Check photo 3 is moved to the end of the edit; Export | PARAMS resolution=1080p; fps=30 | EXPECT Last frame holds long enough to read; export completes | EVIDENCE S:oULgaUtSAg8
ASSERT Saturation is exactly 0 for B&W clips; no random colors remain.
ASSERT Each text line stays at least 0.8 s on screen.
ASSERT Black Flash intensity is low enough to read the clip.
ASSERT Transitions 0.1-0.4 s do not shift audio sync.
AVOID Making every word red removes the highlight; color 1-2 words per line.
AVOID Slow motion without Better Quality looks choppy.
AVOID Vignette too high darkens the face; keep 20.
```

### Checks before export
- [ ] Saturation is exactly 0 for B&W clips; no random colors remain.
- [ ] Each text line stays at least 0.8 s on screen.
- [ ] Black Flash intensity is low enough to read the clip.
- [ ] Transitions 0.1-0.4 s do not shift audio sync.

### Common mistakes
- Making every word red removes the highlight; color 1-2 words per line.
- Slow motion without Better Quality looks choppy.
- Vignette too high darkens the face; keep 20.

<details><summary><b>Source videos in this tutorial</b></summary>

- `Efcy0EA5rBM` — Viral Gym Edit Tutorial | Capcut🔥 (2024-07-01, 23,990 views)
- `8JpQAVLzcv4` — How To Edit GYM Reels Video In Mobile | Capcut Video Editing | Complete Tutorial (2025-04-11, 57,195 views)
- `k7hewsoa6AU` — Instagram Trending GYM Reels Video Editing In Capcut | Gym Edits Tutorial | Complete Tutorial 🔥 (2025-08-28, 31,965 views)
- `9nF923GTQ-g` — Instagram Trending GYM CUTOUT Transition Video Editing In Mobile | Capcut Video Editing | Gym Edit (2025-10-16, 51,641 views)
- `oULgaUtSAg8` — How To Edit Gym Reels in CapCut 🔥 | Gym Video Editing Tutorial | CapCut Complete Tutorial (2026-12-14, 1,167 views)

</details>

---

<a id="t11"></a>

## T11. Template edits: use a CapCut template and replace music/clips

**Level:** Beginner  
**Goal:** Use CapCut templates (like Stretch Filter) for fast edits, replace template music with the reel's extracted audio, and keep clip lengths on beat.  
**Source videos:** 18

**What you learn:**
- Find and open a region-locked template with VPN.
- Swap template photos/videos and delete template music.
- Extract audio from the reference reel and add it.
- Add the template's filter (Pixel Stretch) and export.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| VPN | ON before opening CapCut if the template is region-locked | S:qgD-qiKOsRw |
| Template search | CapCut > Templates > search "Stretch Template" > first result "Stretch Filter" | S:qgD-qiKOsRw (names from caption; pick matching template in your app) |
| Use template | Use Template > add photos/videos > Next > Edit | S:qgD-qiKOsRw |
| Template audio | Delete template music from timeline > Add Audio > Extracted > pick your reel | S:qgD-qiKOsRw |
| Filter | Filter name "Pixel Stretch" | S:qgD-qiKOsRw |
| Other exact values seen | 1080p export; 720p; clip lengths 2.0-2.7 s, 2.8-3.2 s, 0.8 s; Unfold animation 0.5 s; 0.4 s; 3-3.5 s; 14 s; 11.8 s -> 9.6 s; 10 s; 6.8 s | S:v9iVxpjzueY, S:GeIxKcuxRNc, S:2zzkODVU9kc, S:5tCrUFaDwu0, S:cfoGxCgyrSw, S:eFxB2WKfS_E, S:SbioAUoKLoA, S:_WDnhvPJkSA, S:L-Ou1qobBHg |
| Frame rate | 60 fps when template uses speed ramps | S:GeIxKcuxRNc, S:5tCrUFaDwu0 |

### Steps

1. **Turn on VPN (if needed).** UI: `Phone Settings > VPN > connect`. Set: `vpn = ON`. Result: CapCut templates load without region error. Evidence: `S:qgD-qiKOsRw`
2. **Find template.** UI: `CapCut > Templates > search "Stretch Template" > open "Stretch Filter"`. Set: `search = Stretch Template`; `template = Stretch Filter`. Result: Template preview plays; Use Template button visible. Evidence: `S:qgD-qiKOsRw`
3. **Add your media.** UI: `Use Template > select photos/videos > Next`. Set: `media_count = match template slots (e.g. 4-9)`; `ratio = template ratio 9:16`. Result: Template fills with your clips. Evidence: `S:qgD-qiKOsRw`
4. **Open editor and remove template music.** UI: `Next > Edit > tap template audio bar > Delete`. Set: `audio_deleted = template song`. Result: No template music remains. Evidence: `S:qgD-qiKOsRw`
5. **Add extracted reel audio.** UI: `Timeline + > Audio > Extracted > choose downloaded reel > Extract`. Set: `source = reference reel video`; `trim = to edit length`. Result: Your reference audio waveform is on the timeline. Evidence: `S:qgD-qiKOsRw`
6. **Align clips to new audio.** UI: `Move/trim template clips to beat markers; adjust speed if needed`. Set: `clip_speed = 0.5x-1.0x`; `cut_on_beat = yes`. Result: Every cut lands near a beat of the new song. Evidence: `S:qgD-qiKOsRw`
7. **Apply template filter/effects.** UI: `Tap clip > Filters > search "Pixel Stretch" (or Effects if template uses effects) > apply`. Set: `filter = Pixel Stretch`; `intensity = default; lower to 60-80 if too strong [R]`. Result: Stretched pixel look matches the reference reel. Evidence: `S:qgD-qiKOsRw`
8. **From-scratch template variation.** UI: `New project > add photos > trim to beat lengths > Animation > In > Unfold 0.5 s > apply to all`. Set: `clip_lengths_sec = 2.0-2.7 (or 0.8)`; `unfold_sec = 0.5`; `fps = 60`. Result: Photos unfold into place on each beat. Evidence: `S:v9iVxpjzueY, S:5tCrUFaDwu0`
9. **Speed and length trims.** UI: `If the edit feels long: trim total length (seen 11.8 s -> 9.6 s) and speed-ramp clips`. Set: `target_length_sec = 9.6-14`; `fps = 60`; `resolution = 1080p`. Result: Edit ends exactly on the last beat. Evidence: `S:GeIxKcuxRNc, S:SbioAUoKLoA`
10. **Export.** UI: `Export > 1080p (720p only if template is low-res source)`. Set: `resolution = 1080p`; `fps = 30/60`. Result: Exported MP4 matches template style and new audio. Evidence: `S:GeIxKcuxRNc, S:_WDnhvPJkSA`

### Machine plan (copyable)

```text
PLAN template-edits v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=30
STEP 01 | OP Turn on VPN (if needed) | UI Phone Settings > VPN > connect | PARAMS vpn=ON | EXPECT CapCut templates load without region error | EVIDENCE S:qgD-qiKOsRw
STEP 02 | OP Find template | UI CapCut > Templates > search "Stretch Template" > open "Stretch Filter" | PARAMS search=Stretch Template; template=Stretch Filter | EXPECT Template preview plays; Use Template button visible | EVIDENCE S:qgD-qiKOsRw
STEP 03 | OP Add your media | UI Use Template > select photos/videos > Next | PARAMS media_count=match template slots (e.g. 4-9); ratio=template ratio 9:16 | EXPECT Template fills with your clips | EVIDENCE S:qgD-qiKOsRw
STEP 04 | OP Open editor and remove template music | UI Next > Edit > tap template audio bar > Delete | PARAMS audio_deleted=template song | EXPECT No template music remains | EVIDENCE S:qgD-qiKOsRw
STEP 05 | OP Add extracted reel audio | UI Timeline + > Audio > Extracted > choose downloaded reel > Extract | PARAMS source=reference reel video; trim=to edit length | EXPECT Your reference audio waveform is on the timeline | EVIDENCE S:qgD-qiKOsRw
STEP 06 | OP Align clips to new audio | UI Move/trim template clips to beat markers; adjust speed if needed | PARAMS clip_speed=0.5x-1.0x; cut_on_beat=yes | EXPECT Every cut lands near a beat of the new song | EVIDENCE S:qgD-qiKOsRw
STEP 07 | OP Apply template filter/effects | UI Tap clip > Filters > search "Pixel Stretch" (or Effects if template uses effects) > apply | PARAMS filter=Pixel Stretch; intensity=default; lower to 60-80 if too strong [R] | EXPECT Stretched pixel look matches the reference reel | EVIDENCE S:qgD-qiKOsRw
STEP 08 | OP From-scratch template variation | UI New project > add photos > trim to beat lengths > Animation > In > Unfold 0.5 s > apply to all | PARAMS clip_lengths_sec=2.0-2.7 (or 0.8); unfold_sec=0.5; fps=60 | EXPECT Photos unfold into place on each beat | EVIDENCE S:v9iVxpjzueY, S:5tCrUFaDwu0
STEP 09 | OP Speed and length trims | UI If the edit feels long: trim total length (seen 11.8 s -> 9.6 s) and speed-ramp clips | PARAMS target_length_sec=9.6-14; fps=60; resolution=1080p | EXPECT Edit ends exactly on the last beat | EVIDENCE S:GeIxKcuxRNc, S:SbioAUoKLoA
STEP 10 | OP Export | UI Export > 1080p (720p only if template is low-res source) | PARAMS resolution=1080p; fps=30/60 | EXPECT Exported MP4 matches template style and new audio | EVIDENCE S:GeIxKcuxRNc, S:_WDnhvPJkSA
ASSERT No template music is left under your extracted audio.
ASSERT Template music deletion does not delete video clips.
ASSERT Filter/effect is applied to all clips that need it.
ASSERT Template slots all filled; no black placeholder frames.
AVOID Skipping VPN when the template says not available in your country.
AVOID Forgetting to trim your audio to the last clip.
AVOID Replacing media after deleting audio resets template alignment; add audio last.
```

### Checks before export
- [ ] No template music is left under your extracted audio.
- [ ] Template music deletion does not delete video clips.
- [ ] Filter/effect is applied to all clips that need it.
- [ ] Template slots all filled; no black placeholder frames.

### Common mistakes
- Skipping VPN when the template says not available in your country.
- Forgetting to trim your audio to the last clip.
- Replacing media after deleting audio resets template alignment; add audio last.

<details><summary><b>Source videos in this tutorial</b></summary>

- `SbioAUoKLoA` — THUG LOVE SONG TRENDING REELS VIDEO EDITING | TERE LAYI RAKHIYA SONG REELS EDITING | CAPCUT TEMPLATE (2023-02-28, 14,843 views)
- `44Qj5mAxPPQ` — ZARA MUKHDA DIKHA DO TRENDING REELS VIDEO EDITING | INSTAGRAM TRENDING REELS VIDEO EDITING ~ CAPCUT (2023-05-05, 4,887 views)
- `npG3JMGtKfM` — NEW VIRAL REELS VIDEO EDITING | EDIT REELS LIKE  the_lovetunes_ |TRENDING REELS VIDEO EDITING~CAPCUT (2023-05-23, 9,939 views)
- `5fjyTPCSvgw` — NEW TRENDING BEAT REELS VIDEO EDITING | INSTAGRAM TRENDING BEAT 5/5 ANH REELS VIDEO EDITING ~ CAPCUT (2023-06-02, 8,294 views)
- `L-Ou1qobBHg` — KATCHI SERA TRENDING CAPCUT TEMPLATE REELS VIDEO EDITING || INSTAGRAM TRENDING REELS TUTORIAL (2024-02-25, 12,140 views)
- `_WDnhvPJkSA` — Ha Ha Ha - Instagram Trending CAPCUT TEMPLATE Tutorial🔥 - (For Beginners) (2024-12-27, 44,970 views)
- `5tCrUFaDwu0` — Jalebi Baby🌸 -  Instagram Trending Transition Reels Tutorial | Capcut Video Editing | Full Tutorial (2024-12-30, 107,773 views)
- `VYPFTuEcmwg` — Ahista Ahista🌸 - Instagram Trending Reels Tutorial in Capcut | Full Tutorial ( Template ) (2025-01-22, 95,163 views)
- `2zzkODVU9kc` — PULL UP✨ - Instagram Trending Reels Tutorial in Capcut | Viral Capcut Template Editing (2025-03-11, 28,687 views)
- `GeIxKcuxRNc` — Sahiba Song🌼 - Instagram Trending Reels Tutorial In Capcut | Full Tutorial ( Template) (2025-07-02, 242,776 views)
- `eFxB2WKfS_E` — Pardesiya Song🌼 - Instagram Trending Reels Tutorial In Capcut | Complete Tutorial (Template ) (2025-08-20, 144,780 views)
- `cfoGxCgyrSw` — Ek Sharir Hai Do Manushya Trending Reels Editing | Instagram Trending Capcut Template Edit ✨ (2025-08-23, 45,840 views)
- `v9iVxpjzueY` — Love'u Love'u Love'u Trending Reels Tutorial | Capcut Video Editing | Instagram Viral Reels Editing (2025-08-24, 11,779 views)
- `Fv2BNcTuQBc` — Obhodro Prem🌼 -  Instagram Trending Reels Tutorial In Capcut | Kache Asho Na Trending Reels Editing (2025-08-31, 21,499 views)
- `XiUziiJ50So` — Vekhegi Mainu Song 🌼 - Trending Reels Tutorial In Capcut | Instagram Trending Reels Template Edit (2025-10-18, 109,689 views)
- `s-BhWWamjkA` — Pal Pal Song🌼 - Trending Reels Video Tutorial In Capcut | Instagram Trending Reels Template Edit (2025-11-12, 11,903 views)
- `-9qTGVfpLko` — Trending Dass Da Da Da Reels Tutorial | Instagram Most Viral Reels Video Editing Tutorial In Capcut (2026-03-17, 56,407 views)
- `qgD-qiKOsRw` — Trending Banga Chada Lo Kudiyon Reels Template Edit In CapCut | Viral Instagram Reels Editing 🔥 (2026-10-08, 7,647 views)

</details>

---

<a id="t12"></a>

## T12. Trend and celebrity edits: slow-mo clips, cutout overlay, HDR, flash and mix transitions

**Level:** Intermediate  
**Goal:** Copy the channel's most repeated format: 9 slow-motion clips on beats with a freeze/cutout pop, Jitter and HDR effects, Fade Out and Mix transitions.  
**Source videos:** 37

**What you learn:**
- Build a 9-clip slow-motion timeline with beat cuts.
- Freeze one clip into a cutout overlay with Flow 2 keyframes.
- Set HDR, Jitter, Blend Filter overlay and mask side borders.
- Use Mix transitions and Fade Out on every clip.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Clip count and look | 9 clips; slow motion + Smooth Slow Motion > Better Quality | S:YsdJep6euYI |
| Freeze/cutout pop | 3rd clip > Freeze > Overlay > cut to ~0.3 s > Cutout > Remove Background; KFs front/back; Graph > Flow 2 | S:YsdJep6euYI |
| Jitter effect | Video Effects > Night Club > Jitter (caption) range and intensity 0 (as shown; add only if it looks right) | S:YsdJep6euYI |
| Transition | Mix transition between clips | S:YsdJep6euYI |
| Out animation | All clips > Animation > Out > Fade Out, 0.5 s | S:YsdJep6euYI |
| Noise overlay | Add noise/grain clip on overlay > Blend > Filter > lower opacity | S:YsdJep6euYI |
| HDR | Video Effects > Lens > HDR: size 25, amount 12 (10-15), intensity 10-15 (caption here), glow lower, range 20 | S:YsdJep6euYI (same HDR family as T3/T8) |
| Side border overlay | Black side-border overlay image > Mask > Rectangle > curve corners > Invert | S:YsdJep6euYI |
| Common timeline values | Fade In 0.5-0.7 s; 0.1 s transitions; 0.1-0.3 s cutout; 0.2 s; 0.4 s; 0.6 s; 1.2-1.5 s clips; 0.8x speed; 1080p | S:X1oSLNvKfkk, S:xZHFMinIDng, S:oImZOs_dpvM? (see dataset), S:uGYDUCCfiTI, S:rnJV3oMGiAI, S:DyxbrTA4r7g, S:XxtrK0IFQ2U, S:Rhsr4PEL6ao |

### Steps

1. **Add 9 clips.** UI: `New project > Videos > pick 9 clips > Add`. Set: `clip_count = 9`; `ratio = 9:16`; `resolution = 1080p`; `fps = 60 if source is 60`. Result: 9 clips in order; strongest clip first. Evidence: `S:YsdJep6euYI`
2. **Extract audio and beats.** UI: `Audio > Extract > Beats > Auto Generate`. Set: `intensity = Full/Medium`; `delete_extra_beats = yes`. Result: Beat markers line up with the drop. Evidence: `S:YsdJep6euYI`
3. **Slow every clip smoothly.** UI: `Tap clip > Speed > Normal 0.6x-0.8x > Smooth Slow Motion > Better Quality > Done`. Set: `speed = 0.6x-0.8x`; `smooth = Better Quality`. Result: Every clip glides, no stutter. Evidence: `S:YsdJep6euYI, S:BkvY8O4hQ8A (0.6x)`
4. **Freeze clip 3 into overlay cutout.** UI: `Playhead on clip 3 > Freeze > Overlay > shorten to ~0.3 s > Remove Background`. Set: `clip_index = 3`; `freeze_output = Overlay`; `length_sec = 0.3`; `remove_bg = ON`. Result: Cutout pop sits above clip 3. Evidence: `S:YsdJep6euYI`
5. **Keyframe the cutout.** UI: `KF at front and back of overlay > move/zoom slightly > Graph > Flow 2`. Set: `kf_count = 2`; `graph = Flow 2`; `zoom_pct = 100 -> 105-115 [R]`. Result: Cutout drifts/zooms smoothly and exits. Evidence: `S:YsdJep6euYI`
6. **Jitter + transitions.** UI: `Night Club > Jitter (range 0, intensity 0 as shown, test before keeping); Transitions > Mix`. Set: `jitter_range = 0`; `jitter_intensity = 0`; `transition = Mix`; `length_sec = 0.1-0.3`. Result: Clips swap with a soft mix, no hard jump. Evidence: `S:YsdJep6euYI`
7. **Fade Out all clips.** UI: `Tap each clip > Animation > Out > Fade Out`. Set: `out = Fade Out`; `length_sec = 0.5`. Result: Each clip fades before the next appears. Evidence: `S:YsdJep6euYI, S:X1oSLNvKfkk (0.7/0.5 s seen)`
8. **Add noise overlay.** UI: `Overlay > add noise/grain video > stretch full timeline > Blend > Filter > lower opacity`. Set: `blend = Filter`; `opacity_pct = 15-30 [R]`; `layer = top overlay`. Result: Fine film grain over the whole edit. Evidence: `S:YsdJep6euYI`
9. **Add HDR.** UI: `Effects > Video Effects > Lens > HDR > sliders`. Set: `size = 25`; `amount = 12`; `intensity = 10-15`; `glow = lower than default`; `range = 20`. Result: HDR glow and sharpness lift the subject. Evidence: `S:YsdJep6euYI`
10. **Add side border frame.** UI: `Overlay > black side-border image > Mask > Rectangle > curve corners > Invert > full length`. Set: `mask = Rectangle`; `corner_curve = moderate`; `invert = ON`; `layer = top overlay`. Result: Video sits inside a curved black side frame. Evidence: `S:YsdJep6euYI`
11. **Check and export.** UI: `Play whole edit; check cutout layer order; Export`. Set: `resolution = 1080p`; `fps = 0.5`. Result: No black frames and no overlay covers faces; export completes. Evidence: `S:YsdJep6euYI, S:DyxbrTA4r7g`

### Machine plan (copyable)

```text
PLAN trend-celebrity-edits v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=60
STEP 01 | OP Add 9 clips | UI New project > Videos > pick 9 clips > Add | PARAMS clip_count=9; ratio=9:16; resolution=1080p; fps=60 if source is 60 | EXPECT 9 clips in order; strongest clip first | EVIDENCE S:YsdJep6euYI
STEP 02 | OP Extract audio and beats | UI Audio > Extract > Beats > Auto Generate | PARAMS intensity=Full/Medium; delete_extra_beats=yes | EXPECT Beat markers line up with the drop | EVIDENCE S:YsdJep6euYI
STEP 03 | OP Slow every clip smoothly | UI Tap clip > Speed > Normal 0.6x-0.8x > Smooth Slow Motion > Better Quality > Done | PARAMS speed=0.6x-0.8x; smooth=Better Quality | EXPECT Every clip glides, no stutter | EVIDENCE S:YsdJep6euYI, S:BkvY8O4hQ8A (0.6x)
STEP 04 | OP Freeze clip 3 into overlay cutout | UI Playhead on clip 3 > Freeze > Overlay > shorten to ~0.3 s > Remove Background | PARAMS clip_index=3; freeze_output=Overlay; length_sec=0.3; remove_bg=ON | EXPECT Cutout pop sits above clip 3 | EVIDENCE S:YsdJep6euYI
STEP 05 | OP Keyframe the cutout | UI KF at front and back of overlay > move/zoom slightly > Graph > Flow 2 | PARAMS kf_count=2; graph=Flow 2; zoom_pct=100 -> 105-115 [R] | EXPECT Cutout drifts/zooms smoothly and exits | EVIDENCE S:YsdJep6euYI
STEP 06 | OP Jitter + transitions | UI Night Club > Jitter (range 0, intensity 0 as shown, test before keeping); Transitions > Mix | PARAMS jitter_range=0; jitter_intensity=0; transition=Mix; length_sec=0.1-0.3 | EXPECT Clips swap with a soft mix, no hard jump | EVIDENCE S:YsdJep6euYI
STEP 07 | OP Fade Out all clips | UI Tap each clip > Animation > Out > Fade Out | PARAMS out=Fade Out; length_sec=0.5 | EXPECT Each clip fades before the next appears | EVIDENCE S:YsdJep6euYI, S:X1oSLNvKfkk (0.7/0.5 s seen)
STEP 08 | OP Add noise overlay | UI Overlay > add noise/grain video > stretch full timeline > Blend > Filter > lower opacity | PARAMS blend=Filter; opacity_pct=15-30 [R]; layer=top overlay | EXPECT Fine film grain over the whole edit | EVIDENCE S:YsdJep6euYI
STEP 09 | OP Add HDR | UI Effects > Video Effects > Lens > HDR > sliders | PARAMS size=25; amount=12; intensity=10-15; glow=lower than default; range=20 | EXPECT HDR glow and sharpness lift the subject | EVIDENCE S:YsdJep6euYI
STEP 10 | OP Add side border frame | UI Overlay > black side-border image > Mask > Rectangle > curve corners > Invert > full length | PARAMS mask=Rectangle; corner_curve=moderate; invert=ON; layer=top overlay | EXPECT Video sits inside a curved black side frame | EVIDENCE S:YsdJep6euYI
STEP 11 | OP Check and export | UI Play whole edit; check cutout layer order; Export | PARAMS resolution=1080p; fps=0.5 | EXPECT No black frames and no overlay covers faces; export completes | EVIDENCE S:YsdJep6euYI, S:DyxbrTA4r7g
ASSERT HDR glow is lower than default; intensity 10-15 keeps skin clean.
ASSERT Noise overlay does not block text or faces; keep opacity low.
ASSERT Side border layer is above all clips, cutout stays visible inside the frame.
ASSERT Every clip is 0.3 s or longer (except tiny cutout overlay).
AVOID Freezing the wrong clip breaks the beat story; pick the clip with the clearest subject.
AVOID Copying Jitter range/intensity 0 literally may show no visible shake; check preview before keeping [R].
AVOID Side border mask without Invert hides the video.
AVOID Using Fade Out 0.5 s on a clip shorter than 0.5 s cuts it short.
```

### Checks before export
- [ ] HDR glow is lower than default; intensity 10-15 keeps skin clean.
- [ ] Noise overlay does not block text or faces; keep opacity low.
- [ ] Side border layer is above all clips, cutout stays visible inside the frame.
- [ ] Every clip is 0.3 s or longer (except tiny cutout overlay).

### Common mistakes
- Freezing the wrong clip breaks the beat story; pick the clip with the clearest subject.
- Copying Jitter range/intensity 0 literally may show no visible shake; check preview before keeping [R].
- Side border mask without Invert hides the video.
- Using Fade Out 0.5 s on a clip shorter than 0.5 s cuts it short.

<details><summary><b>Source videos in this tutorial</b></summary>

- `KOubJi44EDM` — HELLO DARLING TRENDING REELS VIDEO EDITING | zahidkhann__ Viral Reels Video Editing | Capcut 🔥 (2022-10-12, 2,910 views)
- `hiBKlOyvFY8` — Bota a Mao No Chao New Trending Reels Editing | xxxtantacion Viral Reels Video Editing | Capcut App (2022-11-06, 1,793 views)
- `MhbGTuS_UFo` — CHAMAK CHAMAK TERI PAU JU SONG TRENDING REELS TUTORIAL | TRENDING GUITAR TUNE REELS EDITING ~ CAPCUT (2022-12-15, 12,608 views)
- `2R4o1-6Slr8` — When I Am Gone Baby Trending Reels Video Editing | Instagram Trending Reels Tutorial|Capcut Tutorial (2023-04-08, 3,361 views)
- `P8p6zGKJ950` — Attitude Walk Trending Reels Video Editing | Youssefesawy - Original Audio Reels Editing | Capcut (2023-04-28, 21,225 views)
- `akuwrg0ZdKw` — Trending AI OBJECT CHANGING Reels Video Editing ~ Capcut | Viral HYPERLAPSE Reels Tutorial (2023-07-25, 56,292 views)
- `aJjvCT8VmXw` — INSTAGRAM TRENDING REELS EFFECTS - CAPCUT TUTORIAL ✨ (2023-10-31, 6,428 views)
- `UCnm4X4O0eQ` — Apne To Sirf Ram Hain TRENDING Reels Video Editing Like " Akshay Pal Akku" | Capcut Edit ⚡ (2023-11-15, 11,529 views)
- `icc4RDlb8Hw` — PAISA || TRENDING REELS VIDEO EDITING IN CAPCUT (2024-01-02, 127,997 views)
- `JkC_s4RpHF4` — BANAMI SHARMILI || VIRAL REELS VIDEO EDITING IN CAPCUT ✨ (2024-01-26, 50,135 views)
- `Q6DlzVkZX9o` — SHRADDHA KAPOOR VIRAL REELS EDIT - CAPCUT ✨ (2024-01-30, 27,658 views)
- `77_GrKssgQA` — PREITY ZINTA VIRAL REELS EDITING - CAPCUT ✨ (2024-02-06, 17,108 views)
- `XxtrK0IFQ2U` — KEIANI VIRAL EDITS TUTORIAL - CAPCUT [HINDI] (2024-02-24, 366,108 views)
- `8zBtKzfQ_PA` — RADHIKA MERCHANT VIRAL REELS VIDEO EDITING - CAPCUT TUTORIAL ✨ (2024-03-11, 21,148 views)
- `oL_sLkbyTGA` — JENNA ORTEGA - ROTATE OUT VIRAL REELS TUTORIAL || CAPCUT EDIT [HINDI] (2024-03-12, 13,853 views)
- `dvIZ_RlsJrA` — SMRITI MANDHANA || TADOW TRENDING REELS VIDEO EDITING IN CAPCUT ✨ (2024-03-18, 16,184 views)
- `uGYDUCCfiTI` — HARNAAZ SANDHU || VIRAL REELS VIDEO EDIT - CAPCUT ✨ (2024-03-21, 24,685 views)
- `r6cisrFg4GE` — SONAM BHAJWA VIRAL REELS VIDEO EDITING - CAPCUT✨ (2024-03-24, 26,921 views)
- `0tSwLDtdjZY` — TRENDING POOKIE REELS EDIT - CAPCUT✨ (2024-04-02, 46,267 views)
- `MHA1ozAFHcQ` — LISA VIRAL EDITS TUTORIAL - CAPCUT [HINDI] (2024-04-11, 16,011 views)
- `eepnm5IaDsY` — SUBHASHREE SAHU || VIRAL REELS VIDEO EDIT CAPCUT✨ (2024-05-17, 82,283 views)
- `BkvY8O4hQ8A` — SHRAVANI CUTE EDITS || VIRAL REELS VIDEO EDIT IN CAPCUT✨ (2024-05-19, 24,867 views)
- `9E39D2LDdX0` — RADHA KRISHNA VIRAL REELS EDIT - CAPCUT🌼 (2024-05-21, 36,976 views)
- `X1oSLNvKfkk` — MRUNAL THAKUR VIRAL EDITS || VIRAL REELS VIDEO EDIT CAPCUT ✨ (2024-06-07, 23,793 views)
- `Nqty0slzsW4` — PRATIBHA RANTA VIRAL EDITS || VIRAL REELS VIDEO EDITING - CAPCUT 🔥 (2024-06-16, 46,387 views)
- `4c8iSWBSFCM` — AASA KOODA TRENDING DANCE VIDEO EDIT - CAPCUT TUTORIAL🔥 (2024-07-07, 19,286 views)
- `Z_jONQcfads` — TRENDING TROLL FACE REELS EDIT - CAPCUT 🔥 (2024-08-02, 11,360 views)
- `xZHFMinIDng` — DR DOOM VIRAL REELS EDITS TUTORIAL - CAPCUT🔥 (2024-08-05, 35,171 views)
- `d1-MaQInQQ0` — Capcut | Olympic CHAMPIONS Reels Edit🔥 (2024-08-24, 6,641 views)
- `qxSGCuPy9KU` — TRENDING RONALDO SIGMA EDITS TUTORIAL 💀 - CAPCUT (2024-08-25, 17,928 views)
- `p0hPCsq3wJY` — Instagram Viral TRADITIONAL Outfit Reels Video Editing | Capcut Video Editing (2024-08-29, 16,279 views)
- `YsdJep6euYI` — SHRADDHA KAPOOR Viral Reels Edits Tutorial - Capcut 🔥 (2024-09-03, 23,519 views)
- `rnJV3oMGiAI` — Instagram Trending LIFE FORCE Reels Video Editing In Mobile | Capcut Video Editing | Life Force Edit (2025-01-04, 124,374 views)
- `RHsr4PEL6ao` — Trending Paper Cut IPL Reels Video Editing In Capcut 🤯 | CSK IPL  Edits | Complete Tutorial ✨ (2025-03-25, 91,259 views)
- `aYbJbUVnEjc` — Trending Blue Emoji Troll Face Video Editing In Capcut | Capcut Troll Face Edit | Complete Tutorial (2025-08-16, 53,689 views)
- `OImZOs_dpvM` — Trending Knock knock Song✨ - CINEMATIC REVERSE Reels Tutorial In Capcut ! (2025-12-04, 17,163 views)
- `DyxbrTA4r7g` — How To Edit Movie Romantic Reels In CapCut ✨ | Instagram Viral Reel Editing Tutorial 2026 (2026-03-11, 9,126 views)

</details>

---

<a id="t13"></a>

## T13. Layout and utility edits: fonts, watermarks, curved frames, Old Footage, Stuck Frame, microwave, covers

**Level:** Beginner to intermediate  
**Goal:** Handle the channel's utility tutorials: install Hindi fonts, make transparent watermarks, cut curved border frames, add Old Footage slow shutter, Stuck Frame beat effect and microwave forward-reverse loops.  
**Source videos:** 10

**What you learn:**
- Install Kruti Dev Hindi font and convert Unicode to Kruti Dev.
- Make a transparent PNG watermark in PicsArt and blend it in CapCut.
- Make curved black side frames with Mask > Rectangle > Invert.
- Apply Old Footage settings for a slow-shutter look.
- Use Stuck Frame effect and forward+reverse microwave loops.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Hindi font file | Kruti Dev 0010 Regular (.TTF), extracted from ZIP | S:fBpSx98c9Yc |
| Font converter app | Play Store > "Kruti Dev Font Converter" | S:fBpSx98c9Yc |
| Hindi text style | Increase size, yellow color, glow | S:fBpSx98c9Yc |
| Transparent watermark | PicsArt Edit Photo > Background > Transparent > add text > save PNG > CapCut Overlay > Blend > Overlay, full length | S:F74GEsmgFJc |
| Glowing text watermark (no app) | Black overlay full length > Add Text > screenshot > remove text/black > add screenshot as overlay > Cutout > Chroma Key > pick black | S:c6wLS_F3Bdc |
| Side curves | Black background overlay > Mask > Rectangle > corner curve > Invert | S:m7_BksCTCGs, S:GQfUA_Hy9hA |
| Background blur | Duplicate clip > Video Effects > Basic > Blur > apply to duplicate > original clip overlay > Remove BG (caption reconstruction, verify in app) | S:5nn6_t032IE (auto-caption is badly garbled) |
| Small-ratio cover | Add small-ratio cinematic reel > delete its end part > add your clip > rotate slightly > zoom to cover > delete reference reel > export | S:zQeLPz9SvGY |
| Old Footage | Effects > Video Effects > Retro > Old Footage: speed 30-35, filter 0 (B&W optional), texture/noise optional, atmosphere lower, density 80-90, Object > All Videos | S:KsYhDIwRLHg |
| Stuck Frame | Effects > Night Club > Stuck Frame, length to end of that clip; speed ~65-70, size ~25-30; copy to matching song sections | S:O-jELn_sA8s |
| Microwave | First clip 2.6 s; each clip Speed > Curve > Flash In; duplicate every clip and Reverse it | S:8TkOnh9WPMA |
| Stuck frame extras | 18 cuts in that edit; clip 3 = 2.4 s; Enter animations Fade In on first 3 clips, Cross Sec on rest; Black Flash 2 from clip 3 to end (speed full, size/intensity low, twist 0) | S:O-jELn_sA8s |

### Steps

1. **Install Hindi font (font variant).** UI: `Chrome > search "Hindi fonts" > open site > download "Kruti Dev 0010 Regular" ZIP > extract .TTF > Play Store install "Kruti Dev Font Converter"`. Set: `font_file = Kruti Dev 0010 Regular`; `converter_app = Kruti Dev Font Converter`. Result: Font file is on phone; converter app opens. Evidence: `S:fBpSx98c9Yc`
2. **Add font to CapCut.** UI: `CapCut > project > Text > Add Text > Font > My Fonts > + > pick downloaded Kruti Dev font`. Set: `font_source = My Fonts`; `added_font = Kruti Dev 0010`. Result: Kruti Dev appears in My Fonts. Evidence: `S:fBpSx98c9Yc`
3. **Convert and style Hindi text.** UI: `Open converter > type Hindi > press ON/convert > Copy > paste code in CapCut text > select Kruti Dev font > size larger, yellow, Glow`. Set: `converter_step = Unicode -> Kruti Dev`; `color = yellow`; `glow = ON`; `size = larger than default`. Result: Pasted code renders as readable Hindi in Kruti Dev. Evidence: `S:fBpSx98c9Yc`
4. **Make transparent watermark (PicsArt variant).** UI: `PicsArt > Edit Photo > pick background image > Background > Transparent > add text > color/shadow > Save as PNG`. Set: `background = Transparent`; `format = PNG`; `shadow = white for glow [R]`. Result: Saved PNG has transparent background (checkerboard). Evidence: `S:F74GEsmgFJc`
5. **Blend watermark in CapCut.** UI: `New project > add video > Overlay > add PNG > stretch to full length > Blend > Overlay > lower opacity`. Set: `blend = Overlay`; `opacity_pct = 40-70 [R]`; `length = full video`. Result: Watermark sits on video without a rectangle. Evidence: `S:F74GEsmgFJc`
6. **Text-only cutout watermark (no app).** UI: `Overlay > add black background > full length > Add Text > type handle > screenshot > edit screenshot: remove text/black layers and crop > add screenshot as overlay > full length > Cutout > Chroma Key > pick black`. Set: `screenshot = text on black, cropped`; `remove_bg = Chroma Key`; `key_color = black`; `chroma_intensity = raise until black disappears`. Result: Only the letters stay, clean alpha edges. Evidence: `S:c6wLS_F3Bdc`
7. **Curved side frames.** UI: `Overlay > black background (or black image) > stretch full length > Mask > Rectangle > resize/move > drag corner for curve > Invert`. Set: `mask = Rectangle`; `size_pct = 60-85 [R]`; `corner_curve = 20-40% [R]`; `invert = ON`. Result: Video shows through a curved rectangle window. Evidence: `S:m7_BksCTCGs, S:GQfUA_Hy9hA`
8. **Background blur.** UI: `Duplicate video clip > Effects > Basic > Blur > apply to duplicate > place original above > Remove BG > Auto`. Set: `blur = Basic Blur`; `blur_intensity = 50-70 [R]`; `remove_bg = Auto`. Result: Subject sharp, background soft and blurred. Evidence: `S:5nn6_t032IE (caption reconstruction; verify)`
9. **Small-ratio cover frame.** UI: `Add reference small-ratio reel > delete its end > add your clip > rotate slightly > pinch zoom so your clip covers the frame > delete reference reel`. Set: `rotation_deg = 3-8 [R]`; `zoom_min_pct = 110`; `reference_deleted = yes`. Result: Your clip fills the small-ratio frame and looks cinematic. Evidence: `S:zQeLPz9SvGY`
10. **Old Footage slow shutter.** UI: `Effects > Video Effects > Retro > Old Footage > sliders > Object > All Videos`. Set: `speed = 30-35`; `filter = 0`; `texture = optional`; `atmosphere = lower`; `density = 80-90`; `apply_to = All Videos`. Result: Footage looks like old film with motion trails. Evidence: `S:KsYhDIwRLHg`
11. **Stuck Frame beat accent.** UI: `Cuts on beats; go to accent section > Effects > Night Club > Stuck Frame > stretch to that clip's end > speed 65-70, size 25-30 > copy effect to matching sections`. Set: `clip3_length_sec = 2.4`; `effect = Stuck Frame`; `speed = 65-70`; `size = 25-30`; `copies = every matching music section`. Result: Frame freezes/stutters on the accent and resumes. Evidence: `S:O-jELn_sA8s`
12. **Bolt-on animations and Black Flash 2.** UI: `First 3 clips Animation > In > Fade In; rest > Cross Sec (or Swing Top); Black Flash 2 from clip 3: speed full, size/intensity low, twist 0, full length`. Set: `fade_in_clips = 1-3`; `other_in_animation = Cross Sec`; `black_flash_2 = {'speed': 'full', 'size': 'low', 'intensity': 'low', 'twist': 0}`. Result: Transitions feel consistent and the edit ends dark. Evidence: `S:O-jELn_sA8s`
13. **Microwave forward-reverse.** UI: `Shoot stable clips from angles > import > add audio > first clip 2.6 s > per clip: Speed > Curve > Flash In > fit beat > duplicate clip > Reverse the duplicate`. Set: `first_clip_sec = 2.6`; `curve = Flash In`; `reverse = duplicate -> Reverse`. Result: Each clip plays forward then backward on the beat. Evidence: `S:8TkOnh9WPMA`
14. **Export.** UI: `Check all; Export`. Set: `resolution = 1080p`; `fps = 0.5`. Result: No leftover template layers; export completes. Evidence: `S:fBpSx98c9Yc, S:KsYhDIwRLHg`

### Machine plan (copyable)

```text
PLAN layout-utility v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=30
STEP 01 | OP Install Hindi font (font variant) | UI Chrome > search "Hindi fonts" > open site > download "Kruti Dev 0010 Regular" ZIP > extract .TTF > Play Store install "Kruti Dev Font Converter" | PARAMS font_file=Kruti Dev 0010 Regular; converter_app=Kruti Dev Font Converter | EXPECT Font file is on phone; converter app opens | EVIDENCE S:fBpSx98c9Yc
STEP 02 | OP Add font to CapCut | UI CapCut > project > Text > Add Text > Font > My Fonts > + > pick downloaded Kruti Dev font | PARAMS font_source=My Fonts; added_font=Kruti Dev 0010 | EXPECT Kruti Dev appears in My Fonts | EVIDENCE S:fBpSx98c9Yc
STEP 03 | OP Convert and style Hindi text | UI Open converter > type Hindi > press ON/convert > Copy > paste code in CapCut text > select Kruti Dev font > size larger, yellow, Glow | PARAMS converter_step=Unicode -> Kruti Dev; color=yellow; glow=ON; size=larger than default | EXPECT Pasted code renders as readable Hindi in Kruti Dev | EVIDENCE S:fBpSx98c9Yc
STEP 04 | OP Make transparent watermark (PicsArt variant) | UI PicsArt > Edit Photo > pick background image > Background > Transparent > add text > color/shadow > Save as PNG | PARAMS background=Transparent; format=PNG; shadow=white for glow [R] | EXPECT Saved PNG has transparent background (checkerboard) | EVIDENCE S:F74GEsmgFJc
STEP 05 | OP Blend watermark in CapCut | UI New project > add video > Overlay > add PNG > stretch to full length > Blend > Overlay > lower opacity | PARAMS blend=Overlay; opacity_pct=40-70 [R]; length=full video | EXPECT Watermark sits on video without a rectangle | EVIDENCE S:F74GEsmgFJc
STEP 06 | OP Text-only cutout watermark (no app) | UI Overlay > add black background > full length > Add Text > type handle > screenshot > edit screenshot: remove text/black layers and crop > add screenshot as overlay > full length > Cutout > Chroma Key > pick black | PARAMS screenshot=text on black, cropped; remove_bg=Chroma Key; key_color=black; chroma_intensity=raise until black disappears | EXPECT Only the letters stay, clean alpha edges | EVIDENCE S:c6wLS_F3Bdc
STEP 07 | OP Curved side frames | UI Overlay > black background (or black image) > stretch full length > Mask > Rectangle > resize/move > drag corner for curve > Invert | PARAMS mask=Rectangle; size_pct=60-85 [R]; corner_curve=20-40% [R]; invert=ON | EXPECT Video shows through a curved rectangle window | EVIDENCE S:m7_BksCTCGs, S:GQfUA_Hy9hA
STEP 08 | OP Background blur | UI Duplicate video clip > Effects > Basic > Blur > apply to duplicate > place original above > Remove BG > Auto | PARAMS blur=Basic Blur; blur_intensity=50-70 [R]; remove_bg=Auto | EXPECT Subject sharp, background soft and blurred | EVIDENCE S:5nn6_t032IE (caption reconstruction; verify)
STEP 09 | OP Small-ratio cover frame | UI Add reference small-ratio reel > delete its end > add your clip > rotate slightly > pinch zoom so your clip covers the frame > delete reference reel | PARAMS rotation_deg=3-8 [R]; zoom_min_pct=110; reference_deleted=yes | EXPECT Your clip fills the small-ratio frame and looks cinematic | EVIDENCE S:zQeLPz9SvGY
STEP 10 | OP Old Footage slow shutter | UI Effects > Video Effects > Retro > Old Footage > sliders > Object > All Videos | PARAMS speed=30-35; filter=0; texture=optional; atmosphere=lower; density=80-90; apply_to=All Videos | EXPECT Footage looks like old film with motion trails | EVIDENCE S:KsYhDIwRLHg
STEP 11 | OP Stuck Frame beat accent | UI Cuts on beats; go to accent section > Effects > Night Club > Stuck Frame > stretch to that clip's end > speed 65-70, size 25-30 > copy effect to matching sections | PARAMS clip3_length_sec=2.4; effect=Stuck Frame; speed=65-70; size=25-30; copies=every matching music section | EXPECT Frame freezes/stutters on the accent and resumes | EVIDENCE S:O-jELn_sA8s
STEP 12 | OP Bolt-on animations and Black Flash 2 | UI First 3 clips Animation > In > Fade In; rest > Cross Sec (or Swing Top); Black Flash 2 from clip 3: speed full, size/intensity low, twist 0, full length | PARAMS fade_in_clips=1-3; other_in_animation=Cross Sec; black_flash_2={'speed': 'full', 'size': 'low', 'intensity': 'low', 'twist': 0} | EXPECT Transitions feel consistent and the edit ends dark | EVIDENCE S:O-jELn_sA8s
STEP 13 | OP Microwave forward-reverse | UI Shoot stable clips from angles > import > add audio > first clip 2.6 s > per clip: Speed > Curve > Flash In > fit beat > duplicate clip > Reverse the duplicate | PARAMS first_clip_sec=2.6; curve=Flash In; reverse=duplicate -> Reverse | EXPECT Each clip plays forward then backward on the beat | EVIDENCE S:8TkOnh9WPMA
STEP 14 | OP Export | UI Check all; Export | PARAMS resolution=1080p; fps=0.5 | EXPECT No leftover template layers; export completes | EVIDENCE S:fBpSx98c9Yc, S:KsYhDIwRLHg
ASSERT Kruti Dev text is readable; if boxes appear, the converter code was not pasted in Kruti Dev mode.
ASSERT Watermark PNG has transparent background before import; Blend set to Overlay or Screen (not Normal with black box).
ASSERT Side frame Invert is ON.
ASSERT Old Footage speed stays 30-35; higher values lose the effect.
ASSERT Microwave duplicate is reversed and ends before the next beat.
AVOID Typing Hindi directly and picking Kruti Dev font gives wrong glyphs; always convert the code first.
AVOID Using a JPEG watermark adds a black box; use PNG with transparency.
AVOID Chroma Key for text picks a color inside a letter by mistake; pick the black background.
AVOID Stuck Frame stretched across the whole song freezes every clip.
```

### Checks before export
- [ ] Kruti Dev text is readable; if boxes appear, the converter code was not pasted in Kruti Dev mode.
- [ ] Watermark PNG has transparent background before import; Blend set to Overlay or Screen (not Normal with black box).
- [ ] Side frame Invert is ON.
- [ ] Old Footage speed stays 30-35; higher values lose the effect.
- [ ] Microwave duplicate is reversed and ends before the next beat.

### Common mistakes
- Typing Hindi directly and picking Kruti Dev font gives wrong glyphs; always convert the code first.
- Using a JPEG watermark adds a black box; use PNG with transparency.
- Chroma Key for text picks a color inside a letter by mistake; pick the black background.
- Stuck Frame stretched across the whole song freezes every clip.

<details><summary><b>Source videos in this tutorial</b></summary>

- `5nn6_t032IE` — VIDEO BACKGROUND BLUR KAISE KARE!! | HOW TO BLUR VIDEO BACKGROUND IN ANDROID | Capcut App Editing (2022-07-27, 1,032 views)
- `GQfUA_Hy9hA` — Side CURVES / Border Tutorial In Capcut ✨ (2023-07-24, 111,033 views)
- `m7_BksCTCGs` — Black SIDE CURVE Trending Reels Tutorial In Capcut⚡ (2023-11-09, 416,834 views)
- `c6wLS_F3Bdc` — GLOWING WATERMARK TUTORIAL IN CAPCUT⚡ (2023-12-22, 192,966 views)
- `F74GEsmgFJc` — TRANSPARENT WATERMARK TUTORIAL ON CAPCUT✨ (2024-03-13, 10,692 views)
- `8TkOnh9WPMA` — MICROWAVE REELS TREND EDIT TUTORIAL - CAPCUT 🔥 (2024-10-21, 86,242 views)
- `O-jELn_sA8s` — Instagram Trending STUCK FRAME Reels Video Editing | Capcut Video Editing | Stuck Frame Effect Edit (2024-12-15, 104,838 views)
- `fBpSx98c9Yc` — How To Add HINDI Fonts In Capcut | Capcut Hindi Fonts Problem Solve | Capcut Hindi Text Problem Fix (2025-07-16, 39,959 views)
- `KsYhDIwRLHg` — Trending SLOW SHUTTER SPEED Effect Reels Tutorial In Capcut ✨ (2025-08-14, 58,695 views)
- `zQeLPz9SvGY` — Instagram Trending Small Ratio Cinematic Reels Tutorial In Capcut ✨ (2025-09-25, 16,760 views)

</details>

---

<a id="t14"></a>

## T14. Car reels: beat-cut car montage with Motion Blur and mix overlay

**Level:** Beginner  
**Goal:** Make a smooth car montage: pick car clips, cut them to manual beats on the waveform, mute camera audio, add Motion Blur and blend overlays.  
**Source videos:** 8

**What you learn:**
- Gather car clips and cut only the good shot sections.
- Create manual beats at waveform peaks and fit clips to them.
- Add Motion Blur at 80% blur and 50% blend for smoothness.
- Overlay a car cutout with Opacity/Blend and export 9:16.

### Exact values

| Setting | Exact value | Source / tag |
|---|---|---|
| Source clips | Download car clips (e.g. YouTube "car edit") > import > trim start/end junk | S:L4yl3bYqU1k |
| Clip trimming to beats | Rough cut at each highlight, then compress/trim to each beat marker | S:L4yl3bYqU1k |
| Original audio | Mute clip audio; Add Audio > Extracted > choose song | S:L4yl3bYqU1k |
| Manual beats | Tap audio > Beats > play > + at each highest waveform peak | S:L4yl3bYqU1k |
| Motion Blur | Tap clip > Tools > Motion Blur: Blur 80%, Blend 50% (50-60 acceptable) | S:kXLRcsTvGEc |
| Speed up | Speed up clips that do not fit their beat slot | S:L4yl3bYqU1k |
| Other exact values | 9:16; 3 s; 7 s; 0.8 s; 0.3 s; 11 s; 80% blend/opacity | S:0oU71ekZLK0, S:o2eF3ofFJFI, S:yKHPYimJ5KQ, S:s4cZv_KP19s, S:u2lrnQ7A6RY, S:hWIkZ55BZ1w |

### Steps

1. **Collect car clips.** UI: `YouTube/stock > download car clips > gallery`. Set: `clip_count = 4-10`; `orientation = 9:16 or crop to 9:16`; `resolution = at least 1080p`. Result: Clips saved on phone. Evidence: `S:L4yl3bYqU1k`
2. **Create project and import.** UI: `New project > Videos > add clips > trim intros/outros`. Set: `ratio = 9:16`; `resolution = 1080p`; `fps = 60 if available`. Result: Only the good car shots remain. Evidence: `S:L4yl3bYqU1k`
3. **Add song and mute clips.** UI: `Add Audio > Extracted > pick song; tap each clip > Volume 0`. Set: `clip_volume = 0`; `audio = Extracted`. Result: Only song plays. Evidence: `S:L4yl3bYqU1k`
4. **Mark beats by hand.** UI: `Tap audio > Beats > play > + on each tall waveform peak`. Set: `mode = manual`; `beats = one per car highlight`; `min_spacing_sec = 0.3`. Result: Markers sit on each hit/peak. Evidence: `S:L4yl3bYqU1k`
5. **Cut and fit clips.** UI: `Split clips on beats; speed up clips longer than their slot`. Set: `clip_per_beat = 1`; `speed = 1x-2x`; `slot_sec = 0.8-3.0`. Result: Each clip starts on a beat and ends at the next. Evidence: `S:L4yl3bYqU1k`
6. **Add Motion Blur.** UI: `Tap clip > Tools > Motion Blur`. Set: `blur_pct = 80`; `blend_pct = 50`; `alt_blend_pct = 50-60`. Result: Fast car moves look smooth, especially panning shots. Evidence: `S:kXLRcsTvGEc`
7. **Add overlay (car cutout / light).** UI: `Overlay > add cutout/light clip > Remove BG or Chroma Key > resize > trim to beat`. Set: `opacity_blend_pct = 80 [R; value seen in car family]`; `remove_bg = Auto/Chroma Key`; `overlay_sec = 0.3-1.0`. Result: Overlay car/light sits in the scene without a box. Evidence: `S:hWIkZ55BZ1w, S:yKHPYimJ5KQ`
8. **Grade.** UI: `Tap clip > Adjust > contrast and saturation small boost; add HDR if the app has it`. Set: `contrast = +5 to +10 [R]`; `saturation = +5 to +10 [R]`; `sharpness = +20 to +40 [R]`. Result: Car paint has punch, blacks stay dark. Evidence: `S:L4yl3bYqU1k`
9. **Preview and export.** UI: `Play from 0; check every cut on beat; Export`. Set: `resolution = 1080p`; `fps = 0.5`. Result: Edit ends with the song; export completes. Evidence: `S:kXLRcsTvGEc, S:u2lrnQ7A6RY`

### Machine plan (copyable)

```text
PLAN car-reels v1
PLATFORM CapCut mobile (Android/iOS)
PROJECT ratio=9:16 resolution=1080p fps=60
STEP 01 | OP Collect car clips | UI YouTube/stock > download car clips > gallery | PARAMS clip_count=4-10; orientation=9:16 or crop to 9:16; resolution=at least 1080p | EXPECT Clips saved on phone | EVIDENCE S:L4yl3bYqU1k
STEP 02 | OP Create project and import | UI New project > Videos > add clips > trim intros/outros | PARAMS ratio=9:16; resolution=1080p; fps=60 if available | EXPECT Only the good car shots remain | EVIDENCE S:L4yl3bYqU1k
STEP 03 | OP Add song and mute clips | UI Add Audio > Extracted > pick song; tap each clip > Volume 0 | PARAMS clip_volume=0; audio=Extracted | EXPECT Only song plays | EVIDENCE S:L4yl3bYqU1k
STEP 04 | OP Mark beats by hand | UI Tap audio > Beats > play > + on each tall waveform peak | PARAMS mode=manual; beats=one per car highlight; min_spacing_sec=0.3 | EXPECT Markers sit on each hit/peak | EVIDENCE S:L4yl3bYqU1k
STEP 05 | OP Cut and fit clips | UI Split clips on beats; speed up clips longer than their slot | PARAMS clip_per_beat=1; speed=1x-2x; slot_sec=0.8-3.0 | EXPECT Each clip starts on a beat and ends at the next | EVIDENCE S:L4yl3bYqU1k
STEP 06 | OP Add Motion Blur | UI Tap clip > Tools > Motion Blur | PARAMS blur_pct=80; blend_pct=50; alt_blend_pct=50-60 | EXPECT Fast car moves look smooth, especially panning shots | EVIDENCE S:kXLRcsTvGEc
STEP 07 | OP Add overlay (car cutout / light) | UI Overlay > add cutout/light clip > Remove BG or Chroma Key > resize > trim to beat | PARAMS opacity_blend_pct=80 [R; value seen in car family]; remove_bg=Auto/Chroma Key; overlay_sec=0.3-1.0 | EXPECT Overlay car/light sits in the scene without a box | EVIDENCE S:hWIkZ55BZ1w, S:yKHPYimJ5KQ
STEP 08 | OP Grade | UI Tap clip > Adjust > contrast and saturation small boost; add HDR if the app has it | PARAMS contrast=+5 to +10 [R]; saturation=+5 to +10 [R]; sharpness=+20 to +40 [R] | EXPECT Car paint has punch, blacks stay dark | EVIDENCE S:L4yl3bYqU1k
STEP 09 | OP Preview and export | UI Play from 0; check every cut on beat; Export | PARAMS resolution=1080p; fps=0.5 | EXPECT Edit ends with the song; export completes | EVIDENCE S:kXLRcsTvGEc, S:u2lrnQ7A6RY
ASSERT All clip audio is muted; only extracted song + SFX play.
ASSERT Every clip edge lands on a manual beat marker.
ASSERT Motion Blur values exactly Blur 80%, Blend 50% (or 50-60).
ASSERT Overlay car has clean edges and does not cover the whole frame for the full clip.
AVOID Auto beats can miss fills; for car montages manual beat placement is safer.
AVOID Motion Blur over 80% makes number plates and rims smear.
AVOID Leaving camera wind noise under the song.
```

### Checks before export
- [ ] All clip audio is muted; only extracted song + SFX play.
- [ ] Every clip edge lands on a manual beat marker.
- [ ] Motion Blur values exactly Blur 80%, Blend 50% (or 50-60).
- [ ] Overlay car has clean edges and does not cover the whole frame for the full clip.

### Common mistakes
- Auto beats can miss fills; for car montages manual beat placement is safer.
- Motion Blur over 80% makes number plates and rims smear.
- Leaving camera wind noise under the song.

<details><summary><b>Source videos in this tutorial</b></summary>

- `hWIkZ55BZ1w` — Trending Car Reels Video Editing Tutorial | Capcut Editing Tutorial 🔥 (2022-11-12, 411,468 views)
- `L4yl3bYqU1k` — TRENDING SUPER CAR REELS VIDEO EDITING🔥| villakyy CARS REELS TUTORIAL | Capcut Editing (2022-12-29, 35,596 views)
- `s4cZv_KP19s` — RATATATATA TRENDING SUPERCAR REELS VIDEO EDITING TUTORIAL | Capcut Tutorial 🔥 (2023-03-13, 25,365 views)
- `yKHPYimJ5KQ` — TRENDING MOTION BLUR CAR/BIKER REELS VIDEO EDITING | INSTAGRAM TRENDING CAR REELS TUTORIAL ~ CAPCUT (2023-05-25, 10,588 views)
- `o2eF3ofFJFI` — Trending STEWIE DANCE In Car Reels Video Editing | Stewie Shadow Tutorial in Capcut (2023-12-18, 11,381 views)
- `0oU71ekZLK0` — Red Bull Gives You Wings Trending Reels Edit | Viral Reels Video Editing - Capcut ✨ (2025-03-07, 74,406 views)
- `u2lrnQ7A6RY` — Once In A Generation Trending Reels Video Editing In Mobile | Bikers Reels Video Editing|Capcut Edit (2025-04-04, 25,254 views)
- `kXLRcsTvGEc` — How To Edit Smooth Motion Biker Reels Video In Capcut 🤯✨ (2025-04-29, 42,858 views)

</details>

---

## Quick exact-value cheat sheet

| Task | Value |
|---|---|
| Vertical reels ratio / resolution | 9:16, 1080x1920; 1080p, 2K or 4K if phone allows |
| Frame rate | 30 fps normal; 60 fps for speed ramps, slow-motion and car/bike |
| Auto beats | Medium for photo/text cuts; Full for exact music sync; delete early beats; add manual + on waveform peaks |
| Slow motion | Speed 0.5x-0.8x + Smooth Slow Motion > Better Quality |
| Zoom keyframes | KF at start & end, scale 100% -> 125-130%, Graph > Flow 2 |
| Transition lengths | 0.1 s white flash; 0.2-0.4 s motion; 0.5-0.6 s blur/unfold; never longer than the beat gap |
| SFX length | 0.1-0.3 s whoosh/speed effects placed on the beat |
| Motion Blur tool | Blur 80%, Blend 50% (car reel) |
| Soft glow | Brightness +4-5, Contrast -3 to -4, Saturation +5, Sharpness +10, Highlights +10, Shadows +10 + Movies > Green Yellow ~30 + Lens Soft softness 60 + Edge Glow ~13 |
| Delicate Rays horizontal glow | glow 70, range 90, size 100, soft light 70, saturation 100, atmosphere 100, filter 0 |
| Sunlight overlay grade | Contrast +10, Saturation +7-8, Sharpness 80, Clarity 80, Image quality Ultra HD; Blend Filter/Screen |
| HDR (3D photo / celebrity) | size 25, amount 12, intensity 10-15 or 23-30, filter 54, glow 100 or lower, range 20-28 |
| Gym B&W | Saturation 0, Brilliance +10, Sharpen 30-50, Clarity 40, Blacks -5, Vignette 20, Black Flash speed ~80 |
| Dark bike grade | Brightness/Exposure slight down, Contrast slight up, Saturation down; HSL red sat + luminance +30; Yellow/Green/Blue sat down; Curve highlights up, mids/shadows down, blacks slight up; Vignette + Grain + Sharpness up |
| Old Footage slow shutter | speed 30-35, filter 0, atmosphere lower, density 80-90, Apply to All Videos |
| Stuck Frame accent | Effects > Night Club > Stuck Frame, speed 65-70, size 25-30; Black Flash 2 twist 0, size/intensity low |
| Microwave loop | first clip 2.6 s, Speed > Curve > Flash In, duplicate + Reverse each clip |
| Cutout freeze | Freeze > Overlay ~0.3-1.0 s, Remove BG Auto, KFs with Flow 2; Swoosh In 0.5-0.67 s |
| Template Stretch | Templates > search "Stretch Template" > Stretch Filter > delete template music > Add Audio > Extracted > filter Pixel Stretch |
| Shake stack | White Flash shortest (~0.03-0.1 s, speed +50%) + Night Club shake (KFs 0 -> 100 -> 0) + Oblique Blur same length + Jitter/Camera Shake + Black Flash 2 (<20 size/intensity, twist 0) |

## Machine-readable data

- `shailesh_tutorials.json` — full data: channel, conventions, stats, 15 `tutorials[]` with structured `machine_plan`, and 211 `videos[]` with mapping + observed numeric caption snippets.
- `CHANNEL_SHAILESH_NOTES.md` — channel facts, complete 211-video table, family summary, shared method, top videos, gaps.
