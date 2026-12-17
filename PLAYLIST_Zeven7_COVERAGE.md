# Zeven 7 — "Capcut Editing" Playlist: Full Breakdown and App Coverage

**Playlist:** https://www.youtube.com/playlist?list=PL8a24uNCpE_0LgpME24YAA0TdVIGH1-76
**Channel:** Zeven 7 (`@The_Zeven7`)
**Videos:** 18 in the playlist; 16 public, 2 hidden. One public video is a
duplicate of another.
**Written:** 9 December 2026.

**Contents:** Part I (sections 1–7) breaks down the 16 videos and the app
coverage. Part II (sections 8–18) is the layer capability model: every layer
type these tutorials use, its properties, keyframes, masks, effects, and the
write algorithm for it.

**How this was made:** I read the YouTube transcripts (auto-captions) of 13
videos and the existing local breakdown for 1 video. Two videos gave no
transcript (YouTube returned HTTP 429 after the first batch), so their entries
come from the title and the app's existing guide only. Each entry says which.

**Why this document exists:** the architecture guide explains how the app
works. This document explains what these tutorials teach, and exactly which
parts the app can do today, which parts are partial, and which parts are
manual work in CapCut.

---

## 1. Coverage summary

| # | Video | Time | Main techniques | App status |
|---|---|---|---|---|
| 1 | 7 CapCut Effects That Will Instantly Make You Edit Like a Pro! | 10:56 | HSL colour isolation, light sweep, spotlight mask, text match cut, counting, timer, title intro | **PARTIAL** — 3 of 7 effects have recipes |
| 2 | Keyframe Mastery Guide in CapCut | 6:01 | keyframe spacing, easing families, graph editor, colour keys | **PARTIAL** — zoom curves only |
| 3 | Animate Your Own Character and Keyframing | 9:04 | PNG rig, mask-split head/hands, bezier curves, compound clips | **MANUAL** |
| 4 | 3D Screen Movement Effect | 3:01 | Player 3 effect, rotation keyframes, edge cleanup, motion blur | **MANUAL** |
| 5 | 2D Images into 3D (Parallax) | 3:03 | background/character split, two zoom speeds, Play Pendulum | **MANUAL** (close to partial) |
| 6 | Achieve Pro-Level Edits (No After Effects) | 7:01 | gradient text, watermark blur, match cut, glow | **PARTIAL** |
| 7 | *(duplicate of #1)* | 10:56 | — | — |
| 8 | Isaac-Style Edits In-Depth | 10:26 | character pops, auto captions, brush-stroke graphics, Play Pendulum | **PARTIAL** — captions only |
| 9 | CapCut AI Video Maker | 10:05 | CapCut's web AI tool, script → scenes → voice | **OUT OF SCOPE** |
| 10 | AI Video Maker + Seedream 4.0 | 5:11 | AI avatar/dialogue scenes | **OUT OF SCOPE** |
| 11 | Make Your Edits Look Expensive | 5:03 | sound-first editing, colour grade, grain, fonts, transitions | **PARTIAL** — SFX + filters |
| 12 | 5 Effects That Upgrade Your Edits | 8:05 | word bounce, moving border, counter, morph, liquid text | **PARTIAL** — counter only |
| 13 | Viral Minimal Reel Edits | 11:28 | white studio look, shapes, masks, type animations, blur keys | **MANUAL** |
| 14 | Viral Apple-Style UI Animations | 15:33 | glass cards, toggles, sliders, scale keys | **MANUAL** |
| 15 | Master Smooth Text Animations | 16:12 | native text anims + eased keys | **PARTIAL** — captions only |
| 16 | 7 Stupidly Simple CapCut Tricks | 5:36 | unknown (no transcript) | **REFERENCE ONLY** |

**The hard truth:** of 16 public videos, only 1 (`H6nWHe0D36I`) was ever
ingested into the local guide library. It produced 9 guides. Three of those
have a real recipe. The other 15 videos have no guide at all.

---

## 2. What the local library actually contains

| Item | Count | Where |
|---|---|---|
| Effect guides | 44 | `youvilizer/CapCut/Anmol_type/effects` |
| Caption guides | 9 | `youvilizer/CapCut/Anmol_type/captions` |
| Reference guides | 7 | `youvilizer/CapCut/Anmol_type/reference` |
| Tutorial Markdown files | 146 | `youvilizer/CapCut/tutorials` |
| Effect recipes that write to the draft | 10 of 44 | `capcut_effect_library.py` `_SPECS` |
| Tutorial videos with extracted frames | 35 | `youvilizer/CapCut/Anmol_type/_frames` |
| Videos from this playlist with frames | 1 | `_frames/H6nWHe0D36I` |

The library came from **many creators**, not from this playlist. For example,
effect guide 01 cites `rfS9nA2RmJA` ("8 Most Viral Text Effects"). Only the
first video of this playlist is present.

---

## 3. What the app can write, in one table

The recipe engine (`capcut_automator.execute_automation_recipe`, line 719)
supports only these actions:

| Action | What it writes | Cannot do |
|---|---|---|
| `add_effect` | one native CapCut effect segment, optional float params | no custom settings UI, no compound |
| `add_filter` | one native filter + intensity | no adjustment layer |
| `add_mask` | one static mask on one clip | no mask keyframes, no invert-on-copy |
| `add_image_overlay` | image on its own track | no shape layer, no text box |
| `set_keyframe` | keyframes for one property (position, scale, rotation, alpha) | no graph editor, no bezier handles |
| `set_speed` | constant speed | no speed curve, no reverse |
| `add_sfx` | planned sound effects | no beat detection from music |
| `apply_captions` | full caption track from a style sheet | no per-word custom animation |
| `behind_subject_cutout` | MediaPipe cutout overlay | no manual mask rig |
| `zoom` | punch-in keyframes | no 3D camera |
| `add_transition` | one transition on cuts | no custom transition timing curve |

There is **no** action for: adding a text layer, adding a shape, duplicating a
clip, making a compound clip, splitting a clip, setting effect sliders (for
example Play Pendulum strength/twist/speed), or editing keyframe handles.

That single fact explains the coverage table. Most Zeven 7 tutorials are
built from shapes, masks, compound clips and hand-shaped curves. The app writes
captions, zooms, SFX, filters and single masks. It is a **talking-head reel
tool**, not a motion-graphics tool.

---

## 4. Video-by-video breakdown

### 4.1 — "7 CapCut Effects That Will Instantly Make You Edit Like a Pro!" (10:56)

**Source:** transcript + local guides 08–14 + 2 caption guides.

This is the only video from the playlist already in the library. It contains
seven separate effects:

1. **Colour isolation (0:26–1:04).** Adjustment → HSL. Raise saturation on the
   target colour (for example cyan + blue), drop every other colour to minimum.
   No mask, no keyframes.
2. **Light sweep (1:04–2:14).** Duplicate the clip. On the copy, push the
   Curves graph up until the object is white. Add a Mirror mask at about
   −45°, size ~60, feather ~15. Keyframe the mask from one corner to the other
   over ~1 s. Compound both clips. Add Glow and background overlays.
3. **Spotlight mask on text (2:14–3:13).** Type text, compound the text clip.
   Add a Circle mask, size slightly smaller, feather ~15. Keyframe the mask
   position across the text, then a size keyframe near the end. Set the
   position graphs to Cubic Out. Add Glow.
4. **Text match cut (3:13–5:24).** Collect screenshots (for example Wikipedia)
   that show the same word. Scale and centre the word. Add a text layer with
   spaces, background style 2, a highlight colour, lower opacity to line it up,
   cut every 5 frames, then set blend mode to Multiply at full opacity. Add a
   Split mask reveal (rotate 90°, keyframe left to right). Add tick SFX at each
   cut. Add vignette, hazy, chromatic quirk and wide angle. Compound and add
   Motion Blur ~50.
5. **Counting effect (5:17–7:34).** One text layer per digit, each containing
   lines `0`–`9`. A transform keyframe per layer moves the stack so the final
   digit lands in the centre. Stagger the layers. Compound and add Motion Blur.
6. **Timer ring countdown (7:34–9:07).** Per the local guide: ring shape plus
   SRT-generated numbers, so the numbers change on the beat.
7. **Cinematic title intro (9:07–10:24).** Per the local guide: 3D text plus a
   film-strip mask.

**In the app:**

| Effect | Local guide | Status |
|---|---|---|
| 1 Colour isolation | `08-colour-isolation-hsl` | **partial** — adds a B&W filter; HSL stays manual |
| 2 Light sweep | `09-light-sweep-curves-mask` | **partial** — adds Tyndall Light Rays; curves and sweep stay manual |
| 3 Spotlight mask | `10-spotlight-mask-text` | **partial** — adds a static Circle mask to clip 0; text and reveal stay manual |
| 4 Text match cut | `11-documentary-match-cut` | manual |
| 5 Counting | `12-counting-effect` + caption preset `srt-counter-captions` | manual effect, real counter captions |
| 6 Timer | `13-timer-ring-countdown` | manual |
| 7 Title intro | `14-cinematic-title-intro` | manual |

**Verdict:** the app gives you the first click of effects 1–3 and the caption
timing for 4–5. Everything that makes the effect look good (masks, compounds,
blur, curves) is manual.

---

### 4.2 — "Keyframe Mastery Guide in CapCut" (6:01)

**Source:** full transcript.

The clearest beginner lesson in the playlist. It teaches:

- A keyframe marks a property value at a time. CapCut interpolates between.
- **Spacing controls speed.** Keyframes far apart = slow move. Close together =
  fast, dramatic move.
- **Easing families:**
  - In: Ease In, Quad In, Cubic In (start slow, accelerate).
  - Out: Ease Out, Quad Out, Cubic Out (start fast, settle).
  - Ease: Ease, Quad Ease, Cubic Ease, Circular Ease (smooth both ends).
  - Rebound In/Out for bounce.
- **Graph editor:** right-click → Show Keyframe Animation → pick X/Y/scale,
  select points, open presets, then drag the Bezier handles.
- Colour keyframes work on the Adjust panel and on text colour.

**In the app:** `naifu_zoom_port.build_capcut_curved_kf_list()` writes exactly
this kind of keyframe list, with named curve profiles (Ease In-Out, Snap Out,
Slow Start, Whip, Linear). The Naifu tool uses it for zoom and pan. The
automator exposes `set_keyframe` for one property at a time.

**Missing:** no graph editor, no drag handles, no colour keyframes, no UI to
place two arbitrary keys and tune them by eye. If you want to learn
keyframing, this video is still the best source; the app will not teach it.

---

### 4.3 — "How To Animate Your Own Character and Keyframing in CapCut" (9:04)

**Source:** transcript (first half and tail). **Status: MANUAL.**

Three lessons in one video:

1. **Make a character.** Download PNG parts (remove background first), add a
   round avatar in Photoshop/Photopea, place it on the head.
2. **Basic entrance.** Background + character on the timeline. At frame 15
   scale the character to final size. At frame 0, rotate 5–10°, scale down,
   move it below frame. Open the Y graph, enable Bezier handles, shape a curve
   (right handle for key 2, left handle for key 1). Add keys at 1 s and 1.25 s
   for a wiggle. Compound and add Motion Blur ~20.
3. **Magnet head/hands rig.** Duplicate the character layer four times.
   Use Mirror mask at 90° for the left hand, Horizontal mask for the right
   hand, another Horizontal at 180° for the neck, and one for the head.
   Toggle layer visibility, compound the rig, then animate the parts so hands
   and head move like magnets.
4. **Text-centred layout.** White background, huge faint background word at
   ~20 % opacity, main word, supporting words, pen curve, 3D key animation at
   0.4× speed, Cubic Out on scale, Wide Angle ~20.

**In the app:** nothing. The app can write a static image overlay and can
keyframe position/scale on the main video, but it cannot duplicate a layer,
mask parts of it, or compound. `behind_subject_cutout` gives a MediaPipe
cutout, not a hand rig.

**What it would take:** `duplicate_clip`, `add_mask_keyframes`,
`create_compound_clip`, and a layer list in the UI. That is a real feature,
not a small patch.

---

### 4.4 — "3D Screen Movement Effect in CapCut" (3:01)

**Source:** full transcript. **Status: MANUAL.**

Uses CapCut's **Player 3** effect:

1. 16:9 project, clip on the timeline, add Player 3.
2. Set texture and glow to 0 to remove the black frame.
3. Find where the built-in fade ends, duplicate the clip, shorten the copy and
   place it at the start so the fade disappears.
4. Extend the effect to cover all layers, speed 100.
5. Add a detailed keyframe, move ~2 s, rotate ~80°. Move a few frames, scale
   and shift horizontally. Rotate the other way. Reset at the end.
6. Compound, split at the animation end, delete the small part.
7. Add transform keyframes at each rotation to zoom just enough to hide black
   edges. Compound again, add Motion Blur ~30.

**In the app:** `add_effect` can place a native effect by name, and
`set_keyframe` can write rotation/scale. But there is no duplicate, no
compound, no split, no way to set Player 3's texture/glow/speed, and no
per-keyframe edge cleanup. Not reproducible today.

---

### 4.5 — "2D Images into Stunning 3D Animations (Parallax)" (3:03)

**Source:** full transcript. **Status: MANUAL, close to partial.**

1. Generate a 16:9 image (Leonardo AI Flow State).
2. Remove the character (Photoroom object remover) and the background
   (background remover). You now have two PNGs.
3. Import both. Background: transform keyframe at 0, scale to ~115 % at the end.
4. Character: keyframe at 0, scale to ~135 % at the end. Different speeds
   create depth.
5. Add **Play Pendulum** to the background: twist 0, strength 5, speed 10.
   Add the same to the character: strength 10, speed 15.
6. Add Sharpen (the effect softens the image). Add a Spark effect.

**In the app:** you can place both PNGs with `add_image_overlay` and add scale
keyframes. You cannot set Play Pendulum's sliders through a recipe, and there
is no two-layer linked animation UI. A careful user could get 70 % of this by
hand with the app plus CapCut.

---

### 4.6 — "How to Achieve Pro-Level Edits in CapCut (No After Effects!)" (7:01)

**Source:** transcript (second half). **Status: PARTIAL.**

Techniques shown:

- **Gradient text:** two text layers (dark and light), compound the top one,
  Horizontal mask, feather ~15.
- **Watermark blur:** duplicate the clip, add Blur to the copy, Rectangle mask
  over the watermark, feather the edge.
- **Match cut:** two text layers, keyframes at frames 10–20, Bezier handles,
  cut at the midpoint, Motion Blur.
- **Rebound Swing + Glow** on a masked copy.
- **Slide-up animation.**

**In the app:** `add_mask`, `add_filter` and `set_keyframe` cover pieces.
Duplicate, compound and text layers are missing. No single recipe.

---

### 4.7 — duplicate of video 1

The playlist contains the same 10:56 video twice (`nr43NhDIX94`). Nothing new.

---

### 4.8 — "How To Make Isaac-Style Edits Using Only CapCut" (10:26)

**Source:** transcript. **Status: PARTIAL — captions are real, graphics are not.**

Five pillars:

1. **Fast character animation.** Character PNG on the left. Key at 1 s. At 0 s:
   rotate −3°, scale down, move off-screen bottom-left. Keys at 1.15 s and 2 s,
   ending on the right. Shape rotation, Y and X graphs (harder curve on the
   last two keys). Duplicate the clip, replace the PNG, compound, split, add
   Motion Blur.
2. **Pop-up text.** Stroke 40, shadow, keys at 0/10/15 frames, scale minimum at
   key 1, scale graph with a bounce (overshoot).
3. **Auto captions.** Type → Auto captions → language → generate. Clean font,
   stroke, shadow, then Animation → Captions → Spring.
4. **Random Text Writer.** Native In animation.
5. **Brush-stroke graphics and text boxes.** Pen strokes, compound, Curves,
   HSL hue −100/saturation 100, Circle mask invert for a gradient, Split mask
   keyframes, Autoc (auto curve), glow 20–25, Play Pendulum (strength 10,
   twist 0, speed 20, sharpen 10). Text boxes are made from a text layer full
   of spaces with a background colour.

**In the app:** pillar 3 is fully supported. `transcribe_to_srt_cues` +
`apply_captions_to_draft` + native intro/outro/loop + highlight rules cover
auto captions, spring-style animation and pop scale. Pillar 2 is partly
covered by the caption pop keyframes and `highlight_scale_mult`. Pillars 1, 4
and 5 are manual.

---

### 4.9 — "CapCut's AI Video Maker Is a Game Changer" (10:05)

**Source:** transcript. **Status: OUT OF SCOPE.**

This is CapCut's own web AI tool, not an editing technique:

- Open AI Video Maker → pick a topic or type an idea → choose scenes, voice
  and media style → generate.
- Then edit in CapCut: captions (bounce out), transitions (shutter sound),
  music, theme effects, avatar script.

The app does not call any AI video service and should not pretend to. If you
want this, use CapCut's site.

---

### 4.10 — "Leveled Up CapCut AI Video Maker + Seedream 4.0" (5:11)

**Source:** transcript. **Status: OUT OF SCOPE.**

AI dialogue scenes: upload a character photo, type/paste a script, pick a
voice, generate a talking avatar in 1–3 minutes. Generate AI images with
Seedream, import to CapCut for captions, templates, music and effects.

No overlap with this app.

---

### 4.11 — "Make Your Edits Look Expensive" (5:03)

**Source:** transcript. **Status: PARTIAL — and this is the app's real strength.**

The advice, in order:

1. **Sound first.** Add music before editing. Mark the beats. Build cuts around
   them. Use subtle SFX: whooshes, clicks, shutters, zoom hits, typing, risers.
2. **Colour grade.** Brightness, then saturation and contrast, then blacks and
   whites. Use an adjustment layer and masks for local grading. Do not
   overdo it.
3. **Texture.** Film grain, vignette, glow, hazy.
4. **Fonts.** Clean and readable. Flashy fonts make an edit look cheap.
5. **Effects and transitions.** Ask "why this effect?". Prefer light, mask,
   camera and overlay transitions.

**In the app:** the SFX planner is built on exactly this idea — tone profiles
(Tender/Clean/Casual/Bold/Playful), a cap per 30 s, speech ducking, and
`auto_sync_sfx_to_zooms`. Filters can be added by recipe. Font choice exists in
the caption panel. Colour grading and adjustment layers are manual.

This video is the best argument for the app's current design. The app is a
sound-and-caption assistant, not an animation tool.

---

### 4.12 — "5 Effects In CapCut That Instantly Upgrade Your Edits" (8:05)

**Source:** transcript. **Status: PARTIAL — counter only.**

1. **Bouncy slide-up word.** One text layer per word. Transform keyframe at
   the start, Y = −250, Cubic Out, a third key ~5 frames later for bounce,
   Bezier handles.
2. **Moving gradient border.** Black background, fade ~20, Rectangle mask over
   the image, colour overlay made in Photopea, mask rotation keyframe, Glow.
3. **Number counter.** One text clip per number, cut on the beat, compound,
   Motion Blur ~50.
4. **Morph.** Sticker → shape. Transform + Corner Radius keyframes (square →
   circle), then curve the graph.
5. **Liquid text.** Square shape full-screen, Circle mask inverted, bold font
   size 25, blue stroke thickness 10.

**In the app:** the counter exists as SRT-driven caption presets, and
`zoom`/`set_keyframe` can do a clean slide. Corner-radius keyframes, shape
layers and mask rotation are not supported.

---

### 4.13 — "How to Make Viral Minimal Reel Edits" (11:28)

**Source:** transcript. **Status: MANUAL — closest to the app's target style,
but graphics-heavy.**

Three structures: object-centred, character-centred, text-centred.

The build (object scene):

1. Vertical layout. White background scaled to fill.
2. Soft shade: Adjust → White −40; Filmstrip mask, Reverse, Feather ~75.
3. Green-screen object: speed 2×, Chroma Key ~75, Saturation −50, Exposure and
   Contrast +10.
4. Shadow: duplicate, Curves pulled to black, place under, Blur max ×2,
   opacity ~60.
5. Circle shape behind the object, scale 205, dark grey; scale keyframes
   50 → 100 over 1 s with a smooth graph.
6. Dashed text (curves max, size 13), Type 1 animation 1.5 s.
7. Main word: SF Pro Display Bold, size 30, Type 2. A square shape behind it,
   slide-right animation.
8. Decorative small text, pen curves, circle mask reveal, opacity ~50.
9. Chromatic Quirk + blur keyframes 20 → 0 over 20 frames.
10. Final layer: scale 130, rotation 10 at 1 s, Cubic Ease.

**In the app:** captions, SFX and zoom are supported. Every shape, mask,
compound clip and type animation in this tutorial is manual. The Smart Assets
planner can place a prepared PNG, but it cannot draw the white studio scene.

---

### 4.14 — "How to Make Viral Apple-Style UI Animations" (15:33)

**Source:** transcript (extract). **Status: MANUAL.**

Builds a fake app interface inside CapCut:

- Use a screenshot at low opacity as a placement guide.
- Rounded squares: corner radius 40, dark grey.
- Text rows at size 8, duplicated above and below.
- Toggle switch: 200×80 rounded rectangle, white circle knob at scale 90;
  duplicate with green for the "on" state; opacity keyframes to cross-fade.
- Card entrance: scale 90 → 95 → 90 across 4 s, slight downward offset.
- Shadow: duplicate, Curves to black, offset, Blur 100.
- Blurred background: full-screen square, Circle mask at the bottom, maximum
  feather.
- Slider bar: 930×75 track, 870×25 fill, knob moves 0 → 2.2 s → 4 s with
  Cubic Ease on the X graph.

**In the app:** none of this is expressible. There is no shape layer, no
rounded-rectangle primitive, no opacity-keyframe helper for duplicates, and
no compound clips. This is the biggest gap in the playlist.

**What it would take:** a small vector layer writer (rect, rounded rect,
circle, line) plus keyframes for size, radius, colour/opacity, and a
duplicate action. That is a contained feature and would unlock several videos
in this playlist.

---

### 4.15 — "How to Master Smooth Text Animations in CapCut" (16:12)

**Source:** title + app library only. YouTube refused the transcript
(HTTP 429). **Status: PARTIAL — captions only, unverified content.**

From the title and the app's caption features, the likely content is native
text animations (In/Out/Loop), per-word stagger, and eased scale/position
keys.

The app already supports: native intro/outro/loop selection, per-word
expansion, inline word highlights, pop overshoot, and six curve profiles.
It does not support custom per-character animation or the CapCut animation
library beyond the enum names it knows.

---

### 4.16 — "7 Stupidly Simple CapCut Tricks You NEED to Know" (5:36)

**Source:** title only (no transcript, HTTP 429). **Status: REFERENCE ONLY.**

Not analysed. Do not treat the title as evidence of app support.

---

## 5. Cross-cutting gap list

Every tutorial in this playlist depends on at least one of these. The app has
none of them:

| Missing capability | Used by videos | Why it matters |
|---|---|---|
| Duplicate a clip or layer | 3, 4, 5, 6, 8, 12, 13, 14 | Nearly every effect starts with a copy |
| Compound clip | 3, 4, 5, 6, 8, 12, 13, 14 | Groups layers so masks/blur apply once |
| Shape layers (rect, circle, line, pen) | 3, 8, 12, 13, 14 | The Apple UI and minimal reel styles are shapes |
| Mask keyframes (position, size, rotation) | 1, 3, 6, 8, 12, 14 | Reveals, sweeps, spotlights |
| Bezier handle editing / graph presets per key | 2, 3, 4, 8, 13 | The "smooth" in every smooth animation |
| Native effect parameters (Play Pendulum, Player 3) | 4, 5, 8 | Without sliders the effect looks wrong |
| Adjustment layer + colour keyframes | 2, 11 | Colour shift, grade |
| Speed curve (variable speed) | 3, 13 | Character swing, 3D text |
| Text boxes from space-filled text layers | 8 | Fake UI panels |

The app's current actions cover: captions, SFX, zoom, filters, one static
mask, one image overlay, constant speed, transitions, and single-property
keyframes. That is a coherent product, but a different one from this playlist.

---

## 6. What to build, in order, if the goal is to cover this playlist

1. **Text layer writer** (`add_text` action). Unlocks titles, labels and text
   boxes without touching CapCut. The caption code already knows how to build
   text materials; reuse it.
2. **Shape layer writer** (`add_shape`: rect, rounded rect, circle, line).
   Writes an image or a native shape segment with colour, size and radius.
   Unlocks the Apple UI style and half of the minimal reel style.
3. **Duplicate + compound** (`duplicate_clip`, `create_compound`). Needed by
   almost every tutorial. Compounds also make masks and blur behave.
4. **Mask keyframes** (`set_mask_keyframe`: centre, size, rotation, feather).
   This is the single biggest visual upgrade for reveals and sweeps.
5. **Native effect parameters** (`params` already exists in `add_effect`).
   Add friendly presets for Play Pendulum and Player 3.
6. **A keyframe graph helper** (cubic/quad/rebound presets per property).
   `build_capcut_curved_kf_list` already has the maths; expose the presets in
   the recipe language.
7. **A "manual steps" card** in the tutorial panel. For every non-automated
   guide, show the exact CapCut panel path and timing, so the app is still
   useful while the feature is missing.

Items 1–4 are contained changes to `capcut_draft_ops.py` plus new recipe
actions. They would move roughly 8 of the 16 videos from MANUAL to PARTIAL.

---

## 7. Sources and limits

- Transcripts: `work/yt_txt/*.txt` (gitignored), from YouTube auto-captions via
  the repo's `yt-dlp`. 13 of 16 public videos.
- Missing transcripts: `FBhiUxlE2Sw` (Smooth Text Animations) and
  `odxTRtU0HH8` (7 Tricks). YouTube returned HTTP 429.
- Auto-captions contain errors ("Cap Cut", "key frame", "compound clip").
  I corrected the technical terms and kept the steps.
- The existing local guide for `H6nWHe0D36I` was read for effects 5–7, whose
  transcript portion was cut off in my extract.
- App capability claims come from reading `capcut_automator.py`
  (`_dispatch_recipe_step`), `capcut_effect_library.py` (`_SPECS`), and
  `capcut_draft_ops.py` (`apply_captions_to_draft`, `add_overlay_image_to_draft`,
  `add_mask_to_video_clip`).
- I did not run these tutorials inside CapCut. Status labels describe what the
  code can write, not a tested result.
---

# Part II — Layer Capability Model

**What this part is:** a complete list of the layers these tutorials create,
what each layer can do, and the exact draft writes needed to build it.
This is the algorithm to implement one layer at a time.

---

## 8. How to read a "capability"

A capability is one thing a layer can do. Every capability has four parts:

```
  LAYER TYPE        what object exists        text / image / video / shape / ...
  OPERATION         what you do to it         create / duplicate / split / group
  PROPERTY          what value you change     position / scale / opacity / ...
  MODIFIER          what changes its look     mask / effect / blend / animation
```

A tutorial sentence maps like this:

> "Add a text layer, set the size to 30, add a transform keyframe, then
> apply Cubic Out."

```
  layer     = text
  property  = size 30
  operation = add keyframe on transform
  modifier  = easing Cubic Out
```

That is one capability card: **text / keyframe transform / eased**.

### 8.1 Evidence: what the tutorials use most

I counted the feature words in the 13 transcripts. The numbers are mentions,
not importance, but they show where the work is.

| Feature | Mentions | Seen in |
|---|---|---|
| keyframes | 173 | all motion videos |
| easing / graph / bezier | 170 | 2, 3, 4, 6, 8, 12, 13 |
| text layers | 135 | 1, 6, 8, 12, 13, 14 |
| audio / SFX / music | 153 | 1, 9, 11, 13 |
| shapes / stickers / pen | 128 | 8, 12, 13, 14 |
| adjustment / HSL / curves | 105 | 1, 6, 11, 13 |
| masks | 70 | 1, 3, 6, 8, 12, 13, 14 |
| compound clips | 49 | 3, 4, 5, 6, 8, 12, 13 |
| duplicate | 44 | 3, 4, 6, 8, 12, 13, 14 |
| transitions | 31 | 1, 9, 11 |
| image / PNG | 25 | 3, 5, 8 |
| blur | 25 | 1, 6, 8, 12, 13, 14 |
| opacity | 24 | 1, 8, 12, 14 |
| split / trim | 22 | 4, 6, 8, 14 |
| speed / speed curve | 22 | 3, 13 |
| glow | 22 | 1, 6, 8, 12 |
| shadow | 18 | 6, 8, 14 |
| stroke | 14 | 8, 12 |
| 3D / parallax | 13 | 4, 5, 13 |
| chroma / remove BG | 10 | 5, 13 |
| blend mode | 4 | 1, 6 |

Conclusion: this playlist is **keyframe + shape + text + mask** work.
The app today is **caption + zoom + SFX** work. That is the gap in one line.

---

## 9. The layer inventory

Ten layer kinds appear across the 16 videos.

| # | Layer | Created by | Tutorials |
|---|---|---|---|
| 1 | Video clip | import | all |
| 2 | Image / PNG | import | 3, 5, 6, 8, 14 |
| 3 | Text | Text → Add text | 1, 6, 8, 12, 13, 14 |
| 4 | Shape / pen | Stickers → Shapes, Pen | 8, 12, 13, 14 |
| 5 | Adjustment | Adjustment → Adjust | 1, 2, 6, 11, 13 |
| 6 | Effect / filter | Effects, Filters | 1, 3, 4, 5, 8, 11, 12, 13 |
| 7 | Compound clip | right-click → Create compound clip | 3, 4, 5, 6, 8, 12, 13, 14 |
| 8 | Audio | Audio, SFX, voiceover | 1, 9, 11, 13 |
| 9 | Caption | Text → Auto captions | 1, 8, 13 |
| 10 | Guide image | screenshot at low opacity | 1, 14 |

A compound clip is a container. Everything else is content.

---

## 10. Capability cards

Each card is written so you can implement it directly. "Draft path" means the
JSON location inside `draft_content.json`. "Today" means what the app can do
now.

### 10.1 Video clip

**Create inputs:** file path, start, end, source in/out, speed.

**Base properties**

| Property | Draft path | Notes |
|---|---|---|
| time on timeline | `segment.target_timerange` | microseconds |
| source range | `segment.source_timerange` | independent of timeline |
| position | `segment.clip.transform.x/y` | ±1 = half canvas |
| scale | `segment.clip.scale.x/y` | 1.0 = original |
| rotation | `segment.clip.rotation` | degrees, clockwise |
| opacity | `segment.clip.alpha` | 0–1 |
| flip | `segment.clip.flip.horizontal/vertical` | bool |
| speed | `materials.speeds[]` + `segment.speed` | constant |
| volume | `segment.volume` | 0–1 |
| blend | `segment.extra_material_refs` → mix_mode material | 正片叠底 = multiply |
| mask | `extra_material_refs` → mask material | one static mask |
| effects | `materials.video_effects` + refs | list |
| filters | `materials.filters` + refs | list |
| transition | `materials.transitions` + segment field | on the cut |
| fade | `materials.audio_fades` + refs | audio only |
| chroma | `materials.chroma` + refs | green screen |

**Keyframeable:** position X/Y, rotation, scale X/Y/uniform, alpha,
saturation, contrast, brightness, volume.

**Operations:** trim, split, duplicate, replace, speed change, reverse,
freeze, group into compound.

**Today:** create/trim/split/speed/fade/transition/mask (static)/zoom exist.
Duplicate, replace, reverse, freeze and compound do not.

**Minimum implementation**

```
1. read source size and duration
2. VideoSegment(material, target_timerange, source_timerange, speed)
3. set clip settings
4. append material, speed material, segment
5. optional: mask/effect/filter refs before save
6. save once
```

---

### 10.2 Image / PNG layer

**Create inputs:** image path, start, end, x, y, scale, rotation, opacity.

**Capabilities used by the tutorials**

| Capability | Tutorial use | Today |
|---|---|---|
| place at position and scale | all | yes (`add_overlay_image_to_draft`) |
| rotation | 14 | no |
| opacity (static) | 14 (guide screenshot) | no, but `clip.alpha` exists |
| opacity keyframe | 14 (toggle) | no |
| transform keyframes | 3, 5, 8, 13 | no |
| mask (static) | 3, 6, 8 | no |
| mask keyframes | 3, 8 | no |
| blend mode | 1, 6 | no |
| chroma key | 13 | no (only still-image dialog) |
| replace content | 8 (swap character PNG) | no |
| duplicate | 3, 4, 8, 14 | no |
| shadow copy (duplicate + curves + blur) | 3, 13, 14 | no |

**Draft path:** `materials.videos[]` (image counted as video material),
`tracks[type=video].segments[]`, `segment.clip`, `extra_material_refs` for
mask/mix, `common_keyframes` for motion.

**Minimum implementation** — extend the existing writer:

```
add_image_layer(path, start, end,
                x=0, y=0, scale=1, rotation=0, alpha=1,
                blend=None, mask=None, keyframes=[])
```

Steps: same as the existing function, plus `rotation`/`alpha` in ClipSettings,
plus optional mask JSON, plus `build_capcut_curved_kf_list` per property.

---

### 10.3 Text layer

This is the most capable layer in CapCut and the most requested in the
playlist. It covers titles, labels, fake UI text, text boxes and captions.

**Create inputs:** text, start, end, font, size, colour, x, y, alignment.

**Style properties**

| Property | Draft location | Range / note |
|---|---|---|
| font | `materials.texts[].font_path` / font id | file or enum |
| size | `content.styles[].size` | CapCut units (8 ≈ body) |
| bold / italic / underline | style flags | bool |
| colour | `styles[].fill.content.solid.color` | RGB 0–1 |
| opacity | `styles[].fill.content.solid.alpha` | 0–1 |
| alignment | `styles[].align` | 0 left, 1 centre, 2 right |
| letter spacing | `styles[].letter_spacing` | CapCut units |
| line spacing | `styles[].line_spacing` | CapCut units |
| auto wrap | `styles[].auto_wrapping` + max width | bool + 0–1 |
| stroke | `styles[].strokes[]` | colour + width 0–100 |
| shadow | `styles[].shadow` | colour, alpha, diffuse, distance, angle |
| background | `styles[].background` | colour, style 1/2, alpha, round radius |
| glow | not a text field | made with a duplicated blurred layer |
| gradient fill | not native | made with a masked duplicate |
| text on a curve | not native | made with pen shapes |

**Keyframeable:** position X/Y, rotation, scale, alpha.
Tutorials also animate colour; CapCut does that with two text layers and an
opacity cross-fade, not a colour keyframe.

**Animations**

| Type | Example | Source |
|---|---|---|
| Intro | Typewriter, Random Text Writer, Slide Up, Pop | `TextIntro` enum |
| Outro | Bounce Out, Fade Out | `TextOutro` enum |
| Loop | Pulse, Wave | `TextLoopAnim` enum |
| Duration | per intro/outro, microseconds | `add_animation(type, duration)` |

Native animation names are a fixed enum. The tutorial presets (Spring,
Type 2) must be resolved to enum members through `capcut_catalog`.

**Operations:** duplicate (for gradient and shadow), split per word, group in
compound, replace text, convert to image.

**Today:** `apply_captions_to_draft` builds full text segments, styles,
borders, backgrounds, shadows, glows, inline highlights, native animations and
keyframes. There is **no public `add_text` action**. The caption path also
forces a caption track and timing rules, so it cannot make a free-standing
title at an arbitrary time without hacks.

**Minimum implementation** — a thin wrapper over the existing builder:

```
add_text_layer(text, start, end, x=0, y=0, size=8, color=..., font=...,
               stroke=..., shadow=..., background=..., align=...,
               animation={"in": "Pop", "out": None, "loop": None},
               keyframes=[...])
```

Do not reuse `apply_captions_to_draft` directly: it deletes the caption track
and normalises cues. Extract its inner segment builder into
`_build_text_segment()` and call that from both.

**Unlocks:** titles (1, 6), text boxes (8), Apple UI labels (14), minimal reel
typography (13), word bounce (12).

---

### 10.4 Shape / pen layer

CapCut has no general shape object that is easy to write. Tutorials use
`Stickers → Shapes` (rectangle, rounded rectangle, circle, line) and the Pen
tool for curves. In the draft, those are sticker/graphic resources.

**Two implementation routes:**

| Route | How | Pros | Cons |
|---|---|---|---|
| A. Native shape | find the sticker resource id and write it | editable corner radius in CapCut | resource ids are undocumented; may break |
| B. Render to PNG | draw with Pillow at exact pixels, add as image layer | reliable, exact colour/radius/line width | not editable as a shape; radius cannot be keyframed live |

**Recommended:** route B first. It covers 90 % of the tutorials, because they
mostly need a static card or bar that only moves and scales. Corner-radius
animation (video 12's morph) needs route A or a frame sequence.

**Shape properties to support**

| Property | Route B input | Draft effect |
|---|---|---|
| width, height | pixels | PNG size |
| fill colour / gradient | RGB or two stops | pixel fill |
| corner radius | pixels | rounded rectangle |
| stroke width / colour | pixels | drawn outline |
| rotation | degrees | `clip.rotation` |
| opacity | 0–1 | `clip.alpha` |
| position, scale | x, y, scale | `clip.transform`, `clip.scale` |
| mask | any | mask material |
| keyframes | any | `common_keyframes` |

**Today:** none. `add_overlay_image_to_draft` can place a pre-made PNG, but
nothing generates the card.

**Minimum implementation**

```
make_shape_png(kind, w, h, fill, radius, stroke, out_path)
    -> PIL Image with alpha
add_image_layer(out_path, start, end, x, y, scale, rotation, alpha)
```

**Unlocks:** Apple UI cards, toggles, sliders (14); white studio scenes (13);
text boxes and brush panels (8); borders (6).

---

### 10.5 Adjustment layer

**What it does:** changes colour for everything under it, or for one clip when
applied directly. Tutorials use it for HSL isolation (1), colour shift (2),
grading (11), and the white studio shade (13).

**Properties:** brightness, contrast, saturation, exposure, temperature, tint,
highlights, shadows, whites, blacks, HSL per colour, RGB curves.

**Draft reality:** pycapcut exposes saturation, contrast and brightness as
keyframe properties on a video segment. It does **not** expose a separate
adjustment-layer object or HSL. CapCut stores HSL and curves in a material
that is not wrapped by this library.

**Today:** none. Filters can fake a look; HSL and curves cannot.

**Minimum implementation**

1. Support per-clip keyframes for saturation/contrast/brightness (already in
   `KeyframeProperty`) — this is real and cheap.
2. For HSL and curves: capture a real adjustment layer from CapCut, diff the
   JSON, then write the same material shape.
3. Until then, mark HSL steps as manual.

**Unlocks:** colour isolation (1), colour shift (2), expensive grade (11).

---

### 10.6 Effect and filter layer

**What it is:** a native CapCut effect (scene/character) or filter, on its own
track or attached to a clip.

**Properties**

| Property | How | Today |
|---|---|---|
| effect choice | enum resolution | yes (`catalog.resolve_effect`) |
| time range | target timerange | yes |
| intensity (filter) | float 0–1 | yes |
| effect sliders (params) | `params: [float, ...]` | raw only, no friendly names |
| attach to clip | `materials.video_effects` + ref | no (own track only) |
| keyframe effect params | not exposed | no |

**Tutorial effects and their sliders**

| Effect | Sliders used | Used in |
|---|---|---|
| Play Pendulum | strength, twist, speed | 5, 8 |
| Player 3 | texture, glow, speed | 4 |
| Motion Blur | amount | 1, 3, 4, 8, 12 |
| Glow | intensity, size | 1, 6, 8, 12 |
| Blur | amount | 6, 8, 13, 14 |
| Chromatic Quirk | amount | 1, 13 |
| Vignette / Hazy / Grain / Wide Angle | amount | 1, 11, 13 |
| Rebound Swing | strength | 6 |
| Sharpen | amount | 5 |

`_add_any_native_effect(..., params=[...])` already passes a float list to
`EffectSegment`. What is missing is the mapping from a slider name to its
index and range for each effect. That mapping must be captured once per
effect from a real draft.

**Today:** effect placement works, filters work, params are unvalidated.

**Minimum implementation**

```
effect_params = { "Play Pendulum": {"strength": 0, "twist": 1, "speed": 2} }
params = [None]*n; params[index] = value
```

Add a small JSON table per effect: name, param count, names, defaults.

**Unlocks:** 3D screen motion (4), parallax life (5), Isaac look (8),
minimal reel texture (13).

---

### 10.7 Compound clip

**What it is:** a group of layers treated as one clip. Masks, blur, motion
blur and keyframes then apply to the group. Every heavy tutorial uses it.

**Operations:** create from selection, split, duplicate, mask, keyframe,
replace inside.

**Draft reality:** not supported by pycapcut and not written anywhere in the
app. The JSON shape is unknown to me; it is probably a nested timeline
reference. **Do not guess it.**

**How to learn it (one hour):** make a 3-layer compound in CapCut, save, copy
the draft, then diff before/after. The new keys are the schema. Document them,
then write a `create_compound(segment_ids)` function.

**Why it matters:** without compound, masks and blurs hit only one layer, and
multi-layer effects cannot be moved as one object. This blocks videos 3, 4, 5,
6, 8, 12, 13 and 14.

**Minimum implementation (after schema capture)**

```
1. create a nested timeline object with the selected segments
2. replace the originals with one container segment
3. keep child keyframes and relative times
4. place the container on the same track
```

---

### 10.8 Audio layer

**What it is:** voiceover, music, SFX, each on an audio track.

**Properties:** file, start, trim, volume, fade in/out, speed, ducking.

**Tutorial use:** sound-first editing (11), tick hits (1), whooshes and
impacts (9), music beats (9, 13).

**Today:** strong. `add_sfx_cues_to_draft` writes audio segments, trims to the
sync point, ducks under speech, adds fades, and spreads cues over `sfx_N`
tracks. `auto_score_sfx_for_draft` and `plan_sfx_cues` choose sounds by tone.

**Missing:** music beat detection, music ducking under voice, and volume
keyframes on music. `KeyframeProperty.volume` exists, so volume automation is
a small addition.

**Minimum implementation for beats**

```
decode music -> onset detection (librosa-style or the existing
_detect_audio_transients) -> beat times -> snap cuts/zooms to nearest beat
```

The reference analyser already has `_detect_audio_transients`. Reuse it.

---

### 10.9 Caption layer

**What it is:** generated text tied to speech, with per-word timing and
highlight rules. It is a text layer with a workflow.

**Properties:** cue timing, words per line, style preset, highlight keywords,
numbers/caps, scale multiplier, body anchor, native animation.

**Today:** the strongest feature in the app.

| Capability | Function |
|---|---|
| transcribe | `transcribe_to_srt_cues` |
| split lines | `resegment_cues`, `words_to_srt_cues` |
| word-by-word | `_expand_word_by_word` |
| highlight | `_word_matches_highlight`, `_build_inline_content_styles` |
| body tracking | `build_body_tracked_caption_kfs` |
| presets | `CAPTION_PRESETS` |
| native animations | intro/outro/loop names |
| apply | `apply_captions_to_draft` |

**Missing:** per-character animation, Karaoke colour fill, caption-level
motion blur, and a free placement mode that does not delete the track.

---

### 10.10 Guide image

Not a separate type. It is an image layer at low opacity, used as a placement
reference (video 1 around the Wikipedia screenshots, video 14 for the Apple
layout).

**Capability needed:** image layer with `alpha` and no snapping. Covered by
10.2.

---

## 11. Cross-layer operations

These are the verbs that act on any layer. They are the difference between
"can add a clip" and "can build a composition".

| Operation | What it means | Draft mechanics | Today |
|---|---|---|---|
| create | add a layer | material + segment + track | partial (image, captions, effects) |
| duplicate | exact copy, new id | deep-copy segment, new segment id, same material | no |
| replace | swap content, keep motion | point `material_id` at a new material | no |
| split | cut at time T | two segments, adjust `source` and `target` ranges, slice keyframes | yes (auto-editor) |
| trim | change in/out | adjust both ranges | yes |
| reorder | change z-order | track order + `render_index` | manually via render index |
| group | compound | see 10.7 | no |
| hide / show | visibility | segment flag (schema not verified) | no |
| delete | remove layer | remove segment + gc materials | yes (clear functions) |
| time-stretch | constant speed | speed material | yes |
| speed curve | variable speed | speed curve material | no |
| parent | follow another layer | not a CapCut concept; use compound | no |

**Capability rule:** any operation that copies a segment must also copy its
keyframe lists and its `extra_material_refs`. If it does not, the copy loses
its animation. This is the most common bug when adding duplicate support.

---

## 12. Keyframe capability (the core engine)

Almost every tutorial depends on this. Get it right once and reuse it for all
layers.

### 12.1 What can be keyframed

From `pycapcut.keyframe.KeyframeProperty`:

| Property | Key | Units |
|---|---|---|
| position X | `KFTypePositionX` | half canvas width |
| position Y | `KFTypePositionY` | half canvas height |
| rotation | `KFTypeRotation` | degrees |
| scale X / Y | `KFTypeScaleX`, `KFTypeScaleY` | 1.0 = original |
| uniform scale | `UNIFORM_SCALE` | 1.0 = original |
| alpha | `KFTypeAlpha` | 0–1 |
| saturation | `KFTypeSaturation` | −1…1 |
| contrast | `KFTypeContrast` | −1…1 |
| brightness | `KFTypeBrightness` | −1…1 |
| volume | `KFTypeVolume` | 1.0 = original |

Text and image layers use the same transform keys. That is why one keyframe
engine can serve every layer.

**Not available through pycapcut:** mask centre/size/rotation, corner radius,
HSL, effect slider values, colour. These need raw JSON once their schema is
captured.

### 12.2 Keyframe JSON

Each keyframe list is one entry in `segment.common_keyframes`:

```json
{
  "id": "…",
  "material_id": "",
  "property_type": "KFTypeScaleX",
  "keyframe_list": [
    {
      "id": "…",
      "time_offset": 0,
      "values": [1.0],
      "curveType": "FreeCurveInOut",
      "left_control":  {"x": -120000, "y": 0.0},
      "right_control": {"x":  120000, "y": 0.0},
      "graphID": "",
      "string_value": ""
    }
  ]
}
```

Rules:

- `time_offset` is **relative to the segment start**, in microseconds.
- One list per property. Adding a second list with the same property replaces
  the old one (the app does this in `set_clip_transform_keyframe`).
- `left_control.x` and `right_control.x` are handle lengths in microseconds.
  The existing builder sets them as a fraction of the gap to the neighbour.
- `curveType` values in use: `Line`, `FreeCurveIn`, `FreeCurveOut`,
  `FreeCurveInOut`.

### 12.3 Easing presets

The app has five named profiles in `CURVE_PROFILES`:
Ease In-Out, Snap Out (Smooth Settle), Slow Start (Whip In),
Whip (Steep Snappy), Linear.

The tutorials use: Cubic Out, Cubic Ease, Quad Ease, Circular Ease, Rebound,
and custom Bezier handles. Map them into the same table:

| Tutorial name | Closest profile | Custom handles |
|---|---|---|
| Cubic Out | Snap Out | out 0.6–0.8, in 0.0 |
| Cubic Ease | Ease In-Out | 0.5 / 0.5 |
| Quad Ease | Ease In-Out | softer, 0.4 / 0.4 |
| Circular Ease | Ease In-Out | 0.7 / 0.7 |
| Rebound | none | needs a third key with overshoot |
| Custom | `custom_handles` | user values |

The overshoot is not a curve type. It is a **third keyframe** past the target
(for example scale 1.2, then settle at 1.0). That is how the "bounce" in these
videos is built.

### 12.4 Minimum implementation

```
def add_property_keyframes(draft, segment_id, property, points, curve, handles=None):
    load draft
    find segment by id (any track type)
    kf = build_capcut_curved_kf_list(property, points, curve, handles)
    replace any existing list with the same property_type
    save once
```

Acceptance test: a 1 s clip with scale 1.0 → 1.3 → 1.0 at 0 / 0.3 / 0.6 s,
Cubic Out. Open CapCut and confirm the three points and the S-curve.

---

## 13. The build algorithm (what to implement, in order)

This is the order I recommend. Each phase is usable alone and unlocks specific
tutorials.

### Phase 0 — Layer core (no new visible feature)

Refactor the write path into one function used by every layer:

```
create_layer(draft, kind, material, segment, track_name, render_index)
  1. snapshot
  2. load JSON
  3. append material to the right materials list
  4. append extra materials (speed, animation, mask, mix)
  5. build segment JSON, set refs and render_index
  6. find or create track
  7. append segment
  8. gc unused materials
  9. save once
```

Acceptance: existing image overlay and captions still pass
`tests/verify_studio.py`.

### Phase 1 — Text layer (`add_text`)

Extract `_build_text_segment()` from `apply_captions_to_draft`. Add the recipe
action `add_text`. Inputs: text, time, x/y, size, colour, font, stroke,
shadow, background, animation names.

**Unlocks:** titles, text boxes, Apple UI labels, minimal-reel typography.
**Test:** one title with stroke and shadow at 2 s, native Pop intro.

### Phase 2 — Shape layer (`add_shape`)

Pillow renderer + image layer. Kinds: rectangle, rounded rectangle, circle,
line, arrow. Inputs: size, fill, radius, stroke, rotation, opacity.

**Unlocks:** Apple UI (14), white studio scenes (13), panels and borders (6, 8).
**Test:** a 200×80 rounded card at 40 px radius, placed and moved.

### Phase 3 — Keyframes for any layer (`set_layer_keyframe`)

Generalise the existing zoom writer to accept `layer_id`, `property`, points,
curve and handles. Support text, image and shape.

**Unlocks:** parallax zoom (5), character pop (3), sliding cards (14),
slide-up text (12).
**Test:** the card from Phase 2 scales 0.5 → 1.0 with Cubic Out.

### Phase 4 — Masks and mask keyframes (`set_mask`, `set_mask_keyframe`)

Static masks exist for video only. Extend to any layer, and add keyframes for
centre, size, rotation, feather.

**This needs raw JSON research** — pycapcut has no mask keyframes, and the app
has none. Capture a CapCut mask animation and diff it.

**Unlocks:** light sweep (1), spotlight (1), text match cut reveal (1),
watermark blur (6), gradient text (6), brush reveals (8), minimal reel masks
(13), UI background blur (14).

This is the highest-value phase.

### Phase 5 — Effect parameters (`effect_params`)

Add a JSON table: effect name → slider names, count, defaults, ranges. Extend
`add_effect` to accept named values and convert them to the float list.

**Unlocks:** Play Pendulum (5, 8), Player 3 (4), motion blur amounts, glow
strength, blur amounts.

### Phase 6 — Duplicate, replace, compound

- `duplicate_layer(id)`: deep copy, new segment id, keep keyframes and refs.
- `replace_clip(id, new_path)`: new material, same motion.
- `create_compound(ids)`: needs schema capture first.

**Unlocks:** character rigs (3), 3D screen (4), Isaac graphics (8), morphs and
counters (12), Apple shadows and toggles (14).

### Phase 7 — Audio automation

Volume keyframes on music, ducking music under voice, beat markers from the
music, and snapping cuts/zooms to beats.

**Unlocks:** the "sound first" method (11), tick-synced match cuts (1).

### Phase 8 — Adjustment layer (HSL and curves)

Capture the material shape from CapCut, then write HSL per colour band and RGB
curves. Until then, keyframed saturation/contrast/brightness only.

---

## 14. Capability → tutorial matrix

| Tutorial | Needs | Becomes possible after |
|---|---|---|
| 1 Colour isolation | adjustment HSL | Phase 8 |
| 1 Light sweep | duplicate + mask keys + curves | Phase 4 + 6 |
| 1 Spotlight | text + mask keys + easing | Phase 1 + 4 |
| 1 Match cut | text + blend + mask keys + screenshots | Phase 1 + 4 + 6 |
| 1 Counting | text layers + keyframes | Phase 1 + 3 |
| 2 Keyframes (teaching) | keyframes + easing | Phase 0–3 (already mostly) |
| 3 Character rig | duplicate + masks + keys + compound | Phase 4 + 6 |
| 4 3D screen | effect params + duplicate + keys + compound | Phase 5 + 6 |
| 5 Parallax | image keys + effect params | Phase 2 + 3 + 5 |
| 6 Pro edits | text + mask keys + blend + duplicate | Phase 1 + 4 + 6 |
| 8 Isaac | text + shapes + masks + compound + captions | Phase 1–6 |
| 11 Expensive | SFX + filters + grade + fonts | mostly today + Phase 8 |
| 12 Five effects | text + shapes + corner radius + counter | Phase 1 + 2 + 3 |
| 13 Minimal reel | shapes + masks + text + blur keys | Phase 1–5 |
| 14 Apple UI | shapes + keys + opacity keys + compound | Phase 1–3 + 6 |
| 15 Text anims | text + native animations + easing | Phase 1 + 3 (mostly today) |

---

## 15. Data model cheat sheet

Copy this when writing a new layer.

```
draft_content.json
├── canvas_config { width, height, ratio }
├── duration                     (max segment end, microseconds)
├── materials
│   ├── videos[]     { id, path, width, height, duration, type }
│   ├── audios[]     { id, path, duration, type }
│   ├── texts[]      { id, content, font_path, font_size, ... }
│   ├── speeds[]     { id, speed, mode, curve_speed }
│   ├── canvases[]
│   ├── video_effects[]  { id, effect_id, resource_id, params[] }
│   ├── filters[]        { id, effect_id, value }
│   ├── transitions[]    { id, effect_id, duration }
│   ├── audio_fades[]    { id, fade_in, fade_out }
│   ├── material_animations[] { id, animations[] }
│   ├── masks / common_mask   { id, config{centerX,centerY,width,height,
│   │                            rotation,feather,invert,roundCorner} }
│   └── mix_mode[]       { id, effect_id, value }
└── tracks[]
    ├── { id, type: video|audio|text|effect|filter, name, segments[] }
    └── segment
        ├── id
        ├── material_id
        ├── target_timerange { start, duration }
        ├── source_timerange { start, duration }
        ├── clip { alpha, flip, rotation, scale{x,y}, transform{x,y} }
        ├── common_keyframes[]  (see 12.2)
        ├── extra_material_refs[]  (speed, animation, mask, mix, fade)
        ├── render_index
        └── track_render_index
```

**Write order that never breaks references:**

1. material
2. dependent materials (speed, mask, animation, mix, fade)
3. segment with `extra_material_refs`
4. track
5. segment into track
6. keyframes into segment
7. save

---

## 16. Interface I would expose

One layer spec, consumed by one function. This is the algorithm to read and
follow while adding features.

```json
{
  "layer": "text",
  "start": 1.2,
  "end": 3.4,
  "content": { "text": "TOP 5", "font": "SF Pro Display", "size": 30,
               "color": "#111111", "stroke": {"width": 2, "color": "#FFFFFF"},
               "background": {"color": "#FFFFFF", "radius": 0.2, "alpha": 0.9} },
  "transform": { "x": 0.0, "y": -0.2, "scale": 1.0, "rotation": 0 },
  "keyframes": [
    { "property": "scale", "points": [[0, 0.6], [300000, 1.0], [420000, 0.95]],
      "curve": "Snap Out" }
  ],
  "mask": { "type": "circle", "center": [0, 0], "size": 0.5,
            "feather": 0.2, "invert": false,
            "keyframes": [{ "property": "centerX", "points": [[0,-0.4],[500000,0.4]] }] },
  "effect": { "name": "Glow", "params": [20] },
  "blend": "multiply",
  "group": "card-1"
}
```

`add_layer(spec)` resolves this into material + segment + refs + keyframes and
saves once. Every new capability is a new field in this spec, not a new
end-to-end code path.

---

## 17. Tests for each phase

Do not test in CapCut by eye only. Keep one small draft and compare JSON.

| Phase | Test | Pass condition |
|---|---|---|
| 0 | existing overlay + captions | `verify_studio.py` passes |
| 1 | title at 2 s | one text segment, correct material, correct style fields |
| 2 | 200×80 card | PNG exists, image segment at correct time, alpha correct |
| 3 | 3-point scale | 3 keyframes, offsets 0/300000/420000, curve type correct |
| 4 | mask reveal | mask material present, 2 mask keyframes, correct property key |
| 5 | Play Pendulum | params list length matches slider count, values in range |
| 6 | duplicate | copy has same keyframes, new segment id, same material |
| 7 | beat snap | cut times within ±40 ms of detected beats |

The golden-draft test from chapter 29 of the architecture guide applies here:
one draft, run the writer, diff the JSON, fail on unexpected changes.

---

## 18. Honest limits of this model

- **Mask keyframes and compound clips are not verified.** pycapcut does not
  expose them and the app never writes them. Their JSON must be captured from
  a real CapCut draft before implementation. I did not guess the schema.
- **Native shape ids are not documented.** The PNG route is a deliberate
  workaround, not the "real" CapCut shape object.
- **Effect slider order is unknown** for Play Pendulum and Player 3. The float
  list exists, but index 0/1/2 meaning must be measured per effect.
- **Colour and HSL keyframes** are not in `KeyframeProperty`; tutorials do
  colour shifts with duplicate layers and opacity, which the model supports via
  Phase 6.
- **The tutorial steps come from auto-captions**, so small details (exact
  slider values) may be misheard. Verify against the video before shipping a
  recipe.
- **No phase was implemented or run while writing this.** The model is derived
  from the code, the pycapcut data classes, and the transcripts.
