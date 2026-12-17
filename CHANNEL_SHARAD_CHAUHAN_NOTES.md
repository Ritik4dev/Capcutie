# Channel Notes — @sharad_chauhann (Sharad Chauhan)

Deep notes on the zoom in / zoom out transitions and the editing tips from
`https://www.instagram.com/sharad_chauhann/`.

Read from **15 real reels** on 16 Dec 2026. Every reel was downloaded, turned into
frame sheets, and its audio was transcribed (Hinglish). Nothing here is guessed
unless the line says "guess" or "not shown".

Companion files: `CHANNEL_EDIT_STYLE_NOTES.md` (matttclipz + preset system),
`edit_presets.json` (13 presets), `ARCHITECTURE_GUIDE.md` §15 (Naifu Zoom).

---

## 0. The short version

1. His zoom reel teaches **four** moves, not one:
   **zoom in / zoom out** on a still clip, **face-tracking zoom** as a pattern
   interrupt, **jump cut on important words + zoom**, and **slow "dynamic" zoom**
   under a serious line.
2. Captions are **white bold caps + black outline, one or two words at a time**.
   The key word sits in **yellow**. Title words are big **yellow** with a black
   outline.
3. The extra editing tips from his other reels: vertical framing (eye line +
   centre line), 4 ways to build typography contrast, 3 masking tricks, a
   tracking-text recipe, colour-meaning grading, paper overlay animation,
   10 shots in one room, a cheap gear set-up, a free Mac editing app, and
   3 ways to edit faster.
4. The reels **show results**, not CapCut menus. So the asset names (like
   `Zoom_Transition` or `Random Typewriter`) are **not** visible. Only the
   method and the look are visible.
5. The app can already do 3 of the 4 zoom moves (`apply_naifu_zooms`,
   `detect_caption_zoom_moments`, `scan_naifu_zooms(track_face=True)`).
   The CapCut-style **tracker on a moving face/hand** is the one piece the app
   does not have (see §6).

---

## 1. What I read, and how

Method (same as the earlier channel notes):

```bash
yt-dlp --cookies cookies.txt -f "mp4/best" https://www.instagram.com/reel/<code>/
ffmpeg -i x.mp4 -vf "fps=1,scale=300:-1,tile=6x5" -frames:v 1 sheet_%d.jpg
# audio -> text (Hinglish): faster-whisper, model tiny for a quick pass, base for the rest
```

The profile list is still blocked (`429`). The codes below came from search
results and from the "More posts from sharad_chauhann" block on a public reel page.

| # | Code | Length | Topic | How it is filmed |
|---|---|---|---|---|
| 1 | `Dg-ZDiMyI24` | 20.9 s | **Zoom in/out + 3 zoom tricks** (the main reel) | talking head, bold yellow titles, word captions |
| 2 | `DghpCZASXjF` | 33.6 s | **Typography hack** ("Build Contrast") | talking head + demo slides on a black and cream grid |
| 3 | `Dfwu2l_SwcU` | 18.9 s | **Rule of thirds is useless for vertical video** | After / Before split screen |
| 4 | `Dgx_gSuS0XP` | 18.5 s | **Face-tracking text overlay** | After / Before + screen recording |
| 5 | `DgP3IkxS4ca` | 25.1 s | **3 masking effects** | After / Before split |
| 6 | `DgR5RXaql_u` | 25.1 s | **Masking breakdown** (same audio as #5) | After / Before split |
| 7 | `Dg9i-32KRTj` | 20.4 s | **Colour grading logic** (Hollywood colour meaning) | talking head + film stills |
| 8 | `DgK1x-ey8r5` | 30.6 s | **Paper animation overlay** | talking head + DaVinci Resolve screen |
| 9 | `DgMltkgKhPo` | 29.6 s | **Paper animation breakdown** (same recipe as #8) | After / Before |
| 10 | `DhAZYC5yLPz` | 11.4 s | **10 different camera shots in one room** | fast-cut talking head |
| 11 | `DeEgPhmPPAN` | 31.4 s | **Before / after: basic gear set-up** | talking head, warm colour |
| 12 | `Dfq39h8vSyH` | 25.9 s | **Instagram's free editing app for Mac** | After / Before split |
| 13 | `DZxC0JIPPuU` | 27.7 s | **AI captions app breakdown** (many languages) | After / Before + phone screen |
| 14 | `DgujOQcq0u5` | 45.4 s | **3 tips to edit faster** | After / Before |
| 15 | `DgjUXSehm1e` | 26.5 s | **Why people don't post** (mindset) | After / Before |

Notes:
- #5 and #6 share the same voice track (caption of #6: "breakdown of my masking video").
- #8 and #9 share the same paper recipe.
- The audio transcripts for #5, #6, #8, #9, #11, #14, #15 are noisy (mixed
  Hinglish/Punjabi). For those I relied mostly on the **on-screen frames**.
- Two more reels came up in search but belong to **another creator** (Premiere Pro
  tips, English): `DU8UScFj1nF`, `DVB66FZkndn`. Not used.

---

## 2. THE ZOOM REEL — `Dg-ZDiMyI24` (20.9 s)

Caption text:
`These are few ways to make your simple Video look more engaging` (posted Nov 2026, 20.9 s).

Spoken line (transcribed, cleaned):
> "Ye jo zoom in, zoom out dekh rahe ho — tricks like these will make your still
> video look more engaging. Like this face tracking effect — video me bas ek baar
> use karna, as a pattern interrupt. Next is jump cut: important words pe cut and
> zoom. For example — JUMP, JUMP, JUMP! Jump mein eye level apna same hi rakhna.
> And the last is the dynamic zoom: kuch bhi important bolte time bas ek slow zoom
> add kar do — and your video will look more serious. Follow for more."

### 2.1 Second-by-second timeline

| Time | On screen (title / caption) | What happens in the picture |
|---|---|---|
| 0.0–0.9 | big yellow **ZOOM IN** | he is still in one shot, the clip is already pushed in |
| 0.9–2.0 | big yellow **ZOOM OUT** | the zoom pulls back on the same shot |
| 2.0–2.6 | **TRICKS** / caption **LIKE THESE** | hard cut to a new, wider shot |
| 2.6–4.6 | caption **WILL MAKE YOUR / STILL VIDEO LOOK / MORE ENGAGING** | word captions, yellow keyword each line |
| 4.6–6.0 | **LIKE THIS**, then **FACE TRACKING EFFECT** | a box/arrow points at the face; the frame pushes to the face |
| 6.0–8.2 | caption **VIDEO MEIN / BAAR USE KARNA**, title **PATTERN INTERRUPT** | title drops in the middle of the frame |
| 8.2–9.0 | **JUMP CUT** | hard cut |
| 9.0–10.8 | caption **IMPORTANT WORDS / AND ZOOM**, then **FOR EXAMPLE** | words shown one at a time |
| 10.8–14.5 | **JUMP** ×4 (yellow, one per beat) then **JUMP MEIN / EYE LEVEL APNA / SAME HI RAKHNA** | every "JUMP" is a new cut; the head stays at the same height in frame |
| 14.5–15.5 | **AND THE LAST / IS THE** | transition line |
| 15.5–16.5 | **DYNAMIC ZOOM** | title |
| 16.5–18.8 | **IMPORTANT / BOLTE TIME / SLOW ZOOM / ADD KAR DO** | a slow push that runs under the whole sentence |
| 18.8–20.2 | caption **AND YOUR VIDEO / WILL LOOK / MORE SERIOUS** | same slow push continues |
| 20.2–20.9 | blurred close-up, lime script **Follow for more** | end card |

Sign-off card is the same in every reel: **blurred extreme close-up of his face,
lime-green script "Follow for more"**.

### 2.2 The four zoom moves, one by one

#### Move 1 — Zoom in / zoom out (the hook move)
- Seen at 0.0–2.0 s on a **single still shot**: first a zoom **in**, then a zoom
  **out**.
- Spoken: "tricks like these will make your **still video** look more engaging".
  The point is: if the clip has no camera movement (or a photo), a zoom in / zoom
  out adds motion for free.
- Shape of the move:
  ```
  scale 100% ──► 110–120%  (zoom in, hold a beat)
                ◄── back to 100%  (zoom out, hold)
  ```
- The reel does **not** show the percentages, the ramp time or the easing curve.
  (Not shown. Starting values are in §6.)
- Rule you can see: the zoom moves **one way at a time**. In = emphasis. Out =
  release. It does not bounce in and out at the same moment.

#### Move 2 — Face-tracking zoom as a "pattern interrupt"
- Seen at 4.6–8.2 s. The frame pushes onto the face and the face stays framed.
- Spoken: "**face tracking effect** — video me bas **ek baar** use karna, as a
  **pattern interrupt**".
- What "pattern interrupt" means here: the viewer gets used to one framing; a
  sudden push to the face breaks that pattern and pulls the eye back.
- Rule you can see: use it **once per reel** (not on every cut), at a point where
  attention could drop.
- The reel does not say which app made the track. The separate reel `Dgx_gSuS0XP`
  shows a tracker tool being used for text overlay (see §4.3).

#### Move 3 — Jump cut on important words + zoom
- Seen at 8.2–14.5 s. The word **JUMP** is repeated 4 times; each repeat is a new
  cut, and each cut has a zoom on it. Caption: "**IMPORTANT WORDS** pe cut and
  zoom."
- Spoken: "**jump mein eye level apna same hi rakhna**" — when you jump-cut
  between takes, keep **your eye height the same** in every take.
- Why: if the eyes jump up and down, the cut feels like a shake. If the eyes stay
  on one line, the cut feels invisible and the zoom feels like one push.
- Rule you can see: **cut only on the word that carries the meaning** (the
  numbers, the verb, the promise) — not on every word. And **zoom on the same
  cut**.

#### Move 4 — Dynamic zoom (slow zoom under the important line)
- Seen at 14.5–20.2 s. Title: **DYNAMIC ZOOM**. Spoken: "kuch bhi **important**
  bolte time bas ek **slow zoom** add kar do — and your video will look more
  **serious**."
- Shape: one long, slow push (creep) that starts before the line and keeps going
  to the end of it. No pull-back shown inside the line.
- Rule you can see: **slow = serious**. Fast punch = energy; slow creep = weight.
  It is the same zoom tool with the opposite speed.

### 2.3 The grammar behind all four (what is shared)

| Question | Answer seen in the reel |
|---|---|
| What does a zoom mark? | the **important** word or line |
| How long is the move? | fast push for the hook/jump cuts; slow creep for a serious line |
| How often? | face push **once**; jump zoom only on the important word |
| What stays fixed? | the **eye level** (and the subject centre) across cuts |
| What does the caption do? | shows **one or two words**, keyword in yellow |
| What does the title do? | huge yellow caps in the middle of the frame |
| What ends the reel? | blurred close-up + "Follow for more" |

---

## 3. The caption and typography system

### 3.1 The zoom reel look (and other talking-head reels)

| Part | What it looks like | App equivalent |
|---|---|---|
| Caption text | ALL CAPS, heavy sans, **white** fill | `TS Pop Bold (White + Black Stroke)` (size 8.5, y −0.52, `pop-in`) or `TS: Nova (Bold High-Contrast)` (8.8, y −0.50, `snap-in`) |
| Caption outline | thick **black** stroke | `border_width` 55–58 in those presets |
| Key word | **yellow** fill, same font, slightly bigger | `highlight_keywords=[...]`, `highlight_color_hex="#FFD60A"` (the default), `inline_word_highlights=True` |
| Chunk size | **1–2 words** per caption | `word_by_word=True` in `apply_captions_to_draft` |
| Caption motion | small snap / pop in | `kf_anim: snap-in` or `pop-in` |
| Title | big **yellow** caps with black outline, centre of frame | separate text segment, e.g. Preset `Hormozi Yellow Punch` (colour 1.0, 0.86, 0.05 = yellow; black border 60; `snap-in`; y −0.45), or a bigger override |
| Highlight marker (in tip reels) | **lime-yellow** box behind the key word, black text on it | `bg_color` / highlight colour |
| Accent colour | lime-yellow `~#CCFF00` family + black + white; red for the contrast demo | guess on the exact hex — the frames are compressed |

### 3.2 The typography hack — `DghpCZASXjF` (33.6 s) "Build Contrast"

Spoken idea: "main sirf font change karke tumhari bakwas typography ko premium
bana dunga — aur koi font dena nahi hai, dhyan se sunna. **Build Contrast.**"

He shows 4 tools on demo slides (cream or black grid background):

| # | Tool (as shown) | What he does | On-screen example |
|---|---|---|---|
| 1 | **Different colour** | same sentence, one or two words in a second colour | "Build **Contrast**" — white serif, one word red / one word blue / one word yellow |
| 2 | **Use different sizes** | **primary words big**, filler words small | diagram "PRIMARY → guides visual attention" / "FILLER"; line: "apne important words ko hamesha bada rakhna as compared to filler words" |
| 3 | **Font pairing** | two fonts together: one display, one plain | slides: `inter + komply` (second name hard to read), `recoleta + berthold`, `avant darde + rogzin` (last names read from compressed frames — spelling not certain); quote: "ye design ko personality dega" |
| 4 | **Play with weights** | same font, same size, same colour — only the **weight** changes | "Follow **sharad_chauhann**": first word light, second word bold |

His own words on #2: the important words "tumhari story ka narrative set karte hain".
On #4: "same font, same size, same colour — but weight change" build contrast.

He ends: "just 3 points are left, I'll make a different video — so follow for next".

### 3.3 How that maps to the app

- The app has **15 caption presets** (`CAPTION_PRESETS` in `capcut_draft_ops.py`).
  `apply_captions_to_draft` accepts `highlight_keywords`, `highlight_numbers`,
  `highlight_caps`, `highlight_color_hex`, `highlight_scale_mult` (default 1.18 =
  the yellow word is 18 % bigger), `inline_word_highlights`, `word_by_word`.
- **Font pairing** is what `font_templates.json` does (12 @viewcci pairs). 9 of the
  fonts resolve; 6 pairs use a fallback (same limit as before).
- **Weights**: the caption presets carry one font file. A true light+bold pair of
  one family needs a template with a light file. Today only `highlight_font_path`
  / `word_font_overrides` can swap a word's font. There is no `weight` switch.

---

## 4. Every editing tip from the other reels

### 4.1 Vertical video framing — `Dfwu2l_SwcU` (18.9 s)
"Rule of thirds is useless for vertical videos. For vertical videos you need two
things: **eye line** and **center line**."

| Guide (yellow line on the frame) | Rule as spoken |
|---|---|
| **Eye line** (horizontal line through the eyes) | "Whenever you jump between cuts, always **match eye line**. Otherwise it is difficult to focus." |
| **Center line** (vertical line down the middle) | "If your subject is in the center in one shot, then it should be in the center for **every other shot**. Otherwise it is difficult to focus." |

The frames show the same reel with a horizontal yellow box on the eyes in each
shot, then a vertical yellow line on the nose/centre. Tie-in: Move 3 in the zoom
reel says the same thing ("eye level apna same hi rakhna").

### 4.2 Text that tracks a moving face / hand — `Dgx_gSuS0XP` (18.5 s)
Problem on screen: "BHAIII … nahi aa raha … kya edit karun". Answer: "Add a
**face tracking effect**." The After/Before frames show the word **BRO** and
words "TRACKING EFFECT / LAGTA HAI KYA" sticking to his moving hand/face.

Steps read from the screen recording and captions:

1. **Drawing open karo** — open the drawing/text you made.
2. **Clip select karke** — select the clip.
3. **Tracker add kar do** — add the tracker (screen shows "Tracker (Tra…").
4. **Tracker ko set karke track karo** — position the tracker on the face and run the track.
5. **Operations → select → Merge mein "Background only"** — merge mode "background only" hides the tracker preview.
6. "Now you are good to go."
7. Last line: "**bas clip ko thoda zoom in kar lena** — and you're all set" — push the clip in a little at the end.

The screen does **not** name the app. Steps 1–6 match CapCut's tracker/merge flow.
The app has **no equivalent tracker**. Its nearest tools: `scan_naifu_zooms(track_face=True)`
(face position from OpenCV Haar) and `body_tracker.track_subject_anchors` /
`build_body_tracked_caption_kfs` (moves captions with the subject box). Those
follow a **face**, not an arbitrary drawn object.

### 4.3 Masking — `DgP3IkxS4ca` (25.1 s) and `DgR5RXaql_u` (25.1 s)
"These 3 masking effects will make your video look awesome." After/Before split,
with a timeline strip (`CLIP-1`, `CLIP-2`, `TEXT`).

| Trick | Steps as spoken / shown | On-screen evidence |
|---|---|---|
| **Flash effect** | Duplicate the clip. Top clip → mask → **invert** → "se white kuru" (turn it white / fill). Adjust the clip to **3 frames**. "And you are good to go." | "make … FLASH EFFECT", top clip turns solid white silhouette for a few frames |
| **Clone effect** | Lock the camera ("FIX CAMERA POSITION"). Shoot **2 takes at different positions**. Top layer → mask → reveal only one half. | "CLONE EFFECT" — two copies of him in the room; strip shows `CLIP-2` over `CLIP-1` |
| **Text behind you** | Duplicate the clip. Top clip → mask → **mask out the subject** (so the subject stays, background is cut). Put the **text between** the two layers. "And you are all done." | word **3 / make / AWESOME** sits behind his head; strip shows `CLIP-2`, `TEXT`, `CLIP-1` |

Transcript words are rough (auto-caption of Hinglish), so treat the spoken quotes
as gist and the frame evidence as the source.

### 4.4 Colour grading logic — `Dg9i-32KRTj` (20.4 s)
Opening (transcribed):
> "Almost in every Hollywood movie, India looked like this, Russia like this, and
> Saudi like this — and it's not random."

| Place / scene | What he says the viewer expects | Colour recipe a grader takes from it |
|---|---|---|
| India | warm, full colour (frame shows a bright Indian street) | warm saturation, warm accents |
| Russia | "white, cold, dark" | cool white, low saturation, dark |
| Saudi | "bright, warm, hot" | warm highlights, sand/orange tint |
| Zombie apocalypse | "dark, greenish, dusty" | lifted dark green cast, dusty low contrast |

Closing line: "This is the same logic Hollywood uses to express all of this using
colours." — i.e. pick the grade from the **meaning** of the scene, not from a LUT
you like.

### 4.5 Paper animation overlay — `DgK1x-ey8r5` (30.6 s) + `DgMltkgKhPo` (29.6 s)
"Overlays ko randomly lagana … Instead try this **paper effect** — thoda organic
aur creative look dega. Here's how to make it."

1. Download the **paper effect** free from the YouTube video he mentions.
2. Install it in **DaVinci Resolve** (this reel is **DaVinci**, not CapCut).
3. Add a **textured background**, then a **text** on top of it.
4. **Effects → Generator → Paper Animator**, drag it on the timeline.
5. Select the animator, drag the **text overlay** into the Inspector.
6. You get the paper effect; with the background it looks organic and creative.
7. CTA: comment "ANIMATION" and he sends the link.

`DgMltkgKhPo` is the same recipe in After/Before form. The app has **no Fusion
generator**; this is a DaVinci workflow. Closest app route: an overlay render from
`repos/claude-video-effects/scripts/fx.py` as a PNG sequence or a pre-rendered
paper clip.

### 4.6 10 shots in one room — `DhAZYC5yLPz` (11.4 s)
Fast cuts, each shot named on screen:

- **Top angle**
- **Bottom angle**
- **Mirror shot**
- **Long shot**
- **Mid shot**
- **Close shot**
- **A-roll**
- **B-roll**
- **POV shot**
- plus the hook line "10 different camera shots / angles in **ONE room**".

Use: swap the camera position, not the room. Gives a montage that looks like a
multi-camera shoot.

### 4.7 Basic gear — `DeEgPhmPPAN` (31.4 s)
Warm "after / before" reel. On-screen: **Basic Setup** with three icons —
**phone, tripod, mic**. Price cards in the frames: tripod **2000 INR**, mic
**3000 INR** (box shown, looks like "DWM 118"), and a line "**max budget 40K**"
(reading of compressed frame). Spoken gist: any phone works, add a stand and a
decent mic; the mic matters most. Frame text for the mic: "**Itna achha mic
khareedna**". (Audio transcript for this reel is too rough to quote exactly.)

### 4.8 Instagram's free Mac editing app — `Dfq39h8vSyH` (25.9 s)
Hook: "Agar tumhare paas ek MacBook hai aur tum phone mein editing karte ho —
congratulations! **Instagram just launched a free editing app for Mac.**"

Features he shows/names (CapCut-like):
- works **like a phone app** — easy, "I have not seen one bit of tutorial and I am still able to use all the features"
- advanced tools: **masking, noise reduction, auto captions**
- audio: **filters, treble / bass / volume / mute**, trending music library
- export / share **directly to Instagram**
- pink UI, dark theme, iPad-style layout ("FOR MAC", "iPhone app UI")

Ask: "What makes it different from DaVinci or Premiere? It's so easy."

### 4.9 AI captions app — `DZxC0JIPPuU` (27.7 s)
Caption: "Video editing breakdown of my most viral video". The After/Before split
shows a phone app doing captions:

- share/paste the video into the app, it "**captures**" the audio
- caption language picker and **auto-detected language**
- templates: "**Trending Templates**" preview strip, "Select style", "**Formats**"
- a "**Translations**" section; spoken: "you can also enhance audio, translate to [another] language, and emojis can be added"
- accuracy step shown; then "**comment 'Kalakar'**" CTA
- the spoken website name is garbled in the transcript (sounds like "calacoid.io") — **unverified**, do not quote it.

### 4.10 Edit faster — `DgujOQcq0u5` (45.4 s)
Hook: "If you want to learn how to edit videos faster, this one is for you."
Three tips:

| # | Tip (on screen / spoken) | What he shows |
|---|---|---|
| 1 | **Create a visual identity** | Pick **font, colour, background** once ("who will use the font, what will be the colour of the background"). Then every reel looks like yours. |
| 2 | **Make a proper structure** | Dedicated folders: **PNG, SFX, BACKGROUND, RAW** files. "So edit ke time you are confused — kaun si cheez kahan rakhi hai — no." |
| 3 | **Remove all the repeatable tasks** | Pre-make: **animations, sound effects, music, zoom in, zoom out**. "You can do this by making a repository or a preset." |

Closing line: "**To keep your decisions as low as possible when you edit a
video.**" — the same idea as this project's one-pick preset.

### 4.11 Mindset — `DgjUXSehm1e` (26.5 s)
"Bahut log video post nahi karte because editing takes a lot of time, or they
think they are not very good at it. There are so many formats — so many videos
that are very easy to make. All you have to do is just **try**."
Spoken gist also: start with the **simplest** video, then try a different form
or style. (Transcript mixes Hindi/Urdu/Punjabi — gist only.)

---

## 5. Master table — tip → reel → what the app has today

| Tip / trick | Reel | App side (real name) | Status |
|---|---|---|---|
| Zoom in then out on a still clip | `Dg-ZDiMyI24` | `apply_naifu_zooms` (ramp up, hold, back to 100 %) | **have** |
| Zoom on a cut | `Dg-ZDiMyI24` | transitions `Zoom_Transition`, `Snap_Zoom`, `Zoom_to_Change`, `Flip_Zoom`, `Zoom_Shake_2` | **have** |
| Face zoom as pattern interrupt | `Dg-ZDiMyI24` | `scan_naifu_zooms(track_face=True)` → `apply_naifu_zooms`; `apply_reframe_keyframes` | **have** (face box only) |
| Jump cut + zoom on important word | `Dg-ZDiMyI24` | `detect_caption_zoom_moments(cues, keywords=…)` → `apply_naifu_zooms`; `apply_captions_to_draft(..., word_by_word=True)` | **have** |
| Slow dynamic zoom on a serious line | `Dg-ZDiMyI24` | `ZoomMoment(..., move_style="creep")` + curve `Ease In-Out` | **have** |
| Keep eye level across cuts | `Dg-ZDiMyI24`, `Dfwu2l_SwcU` | fixed `focus_x` / `focus_y` on all zoom moments; `apply_reframe_keyframes` keeps subject centre | **have** (manual choice) |
| White caps + black outline, 2-word chunks | zoom reel, most reels | `TS Pop Bold (White + Black Stroke)`, `word_by_word=True` | **have** |
| Yellow keyword inside the caption | zoom reel | `highlight_keywords`, `highlight_color_hex="#FFD60A"`, `highlight_scale_mult=1.18` | **have** |
| Huge yellow title w/ black outline | zoom reel | preset `Hormozi Yellow Punch` (yellow 1.0/0.86/0.05, black border 60, `snap-in`) | **have** |
| 4 typography contrast tools | `DghpCZASXjF` | `font_templates.json` (pairs), `highlight_*`, `override_size`; no weight switch | **partly** |
| Tracker text on face / hand | `Dgx_gSuS0XP` | — (`body_tracker` follows a subject box for captions only) | **no** |
| Flash / clone / text-behind masks | `DgP3IkxS4ca`, `DgR5RXaql_u` | — (masks are not written by the app) | **no** |
| Colour grading by meaning | `Dg9i-32KRTj` | manual in CapCut (Adjust layer, `FVmWesn4sf4` note) | manual |
| Paper overlay animation | `DgK1x-ey8r5`, `DgMltkgKhPo` | DaVinci Resolve workflow; app has `repos/claude-video-effects` only | out of scope |
| 10 shots in one room | `DhAZYC5yLPz` | shoot-side tip (no app step) | — |
| Gear set-up | `DeEgPhmPPAN` | shoot-side tip | — |
| Edit faster: identity, folders, presets | `DgujOQcq0u5` | `edit_presets.json` / `edit_presets.py` is exactly tip #3 | **have** |

---

## 6. How to run the zoom tricks with the app today

All of these already exist. I did **not** change `capcut_draft_ops.py` or
`naifu_zoom_port.py` for this document. Signatures below are copied from the
code; I did not run them on a real draft for these notes.

### 6.1 Built-in transitions (per cut, no keyframes)

```python
import capcut_draft_ops as ops
ops.apply_transitions_to_cuts(Path("output/draft"), "Zoom_Transition", 300)
# other zoom-family names: Snap_Zoom, Zoom_to_Change, Flip_Zoom, Zoom_Shake_2
```

### 6.2 Zoom in → hold → zoom out on one clip (Move 1)

```python
from pathlib import Path
from naifu_zoom_port import ZoomMoment
import capcut_draft_ops as ops

draft = Path("output/draft")
moments = [ZoomMoment(start=0.2, end=2.0, peak_db=0.0, words="hook", move_style="whip")]
ops.apply_naifu_zooms(
    draft, moments,
    amount_pct=112,          # push to 112 %
    ramp_sec=0.35,           # push time
    camera_pull=False,       # do not add the intro pull-back
    curve_profile="Snap Out (Smooth Settle)",
)
```
The builder writes `100 % → 112 % → hold → 100 %` with CapCut curves. Curve names
come from `CURVE_PROFILES`: `Ease In-Out`, `Snap Out (Smooth Settle)`,
`Slow Start (Whip In)`, `Whip (Steep Snappy)`, `Linear`.

### 6.3 Dynamic slow zoom (Move 4)

```python
moments = [ZoomMoment(start=14.5, end=18.8, peak_db=0.0, words="serious line", move_style="creep")]
ops.apply_naifu_zooms(draft, moments, amount_pct=107, ramp_sec=0.9,
                      curve_profile="Ease In-Out", camera_pull=False)
```
`move_style="creep"` holds the push across the whole window (a creep), then eases
back to 100 % at the end. A 6–10 % push reads as "serious"; 110 %+ reads as energy.

### 6.4 Jump-cut zoom on important words (Move 3)

```python
from naifu_zoom_port import detect_caption_zoom_moments
cues = ops.parse_srt_file(Path("captions.srt"))
moments = detect_caption_zoom_moments(cues, keywords=["JUMP", "important", "never"])
ops.apply_naifu_zooms(draft, moments, amount_pct=110, ramp_sec=0.25,
                      focus_x=0.0, focus_y=0.12, curve_profile="Whip (Steep Snappy)")
```
Keep `focus_x` / `focus_y` the same for every moment → the eye level does not
jump (his exact rule). The app does not move it per moment unless a face track
is on, so pass the same values.

### 6.5 Face zoom (Move 2)

```python
moments, dur = ops.scan_naifu_zooms(draft, sensitivity="medium", track_face=True)
ops.apply_naifu_zooms(draft, moments, amount_pct=118, camera_pull=False)
```
`track_face=True` samples frames and puts the anchor on the speaker's face
(OpenCV Haar). Same idea as "face tracking effect", but it is **automatic from
audio peaks** and it does not put a tracker box on screen. For "once per reel",
pick the one moment yourself with `ZoomMoment(...)`.

### 6.6 Zoom sounds in the kit

Searched `repos/sfx-kit/sounds.json` (320 sounds). Real ids that fit:
`move-zoom-in` ("Zoom in"), `move-zoom-out` ("Zoom out"),
`whoosh-fast-soft/medium/hard`, `whoosh-slow-soft`, `swish-hard/medium/soft`,
`riser-1s-soft/strong`, `impact-light-hard`, `pop-small-in`.
The channel's reels do **not** show sound names, so this pairing is a
**proposal**, not something seen or heard from him. `sfx_planner.DEFAULT_SFX_MAP`
already maps `zoom_in → move-zoom-in`, `zoom_out → move-zoom-out`.

---

## 7. What is still missing (next step, not done)

1. **No preset entry for zoom yet.** `edit_presets.json` carries captions +
   transition + SFX only. A `sharad-zoom-*` preset that also writes Naifu zoom
   moments needs one new key in the JSON and one new block in `apply_preset`.
   Not added in this pass (the ask was the notes).
2. **Tracker on a drawn object / hand** has no app route. Only face anchors.
3. **Font weight contrast** needs a light+bold pair in `font_templates.json`.
4. **The masking tricks** (flash, clone, text-behind) are not implemented as
   draft ops. CapCut masks are edited by hand.
5. The spoken website in `DZxC0JIPPuU` and some font-pair names in
   `DghpCZASXjF` are unread/garbled — not verified.

---

## 8. What I checked, and what I did not

Checked:
- 15 reels downloaded from the channel (cookies, single reel) and turned into
  frame sheets; 15 transcripts produced (faster-whisper `base`; the zoom reel also
  with `tiny` as a cross-check).
- App facts read from source: 60 transitions (6 zoom-family names), 15 caption
  presets and their params, `apply_naifu_zooms` / `scan_naifu_zooms` /
  `detect_caption_zoom_moments` signatures, `CURVE_PROFILES`, SFX ids
  (`move-zoom-in`, `move-zoom-out`, whoosh/swish/riser/impact/pop list),
  `apply_captions_to_draft` keyword-highlight options.

Not checked:
- No real CapCut draft or render — the zoom code snippets were **not executed**
  for this document, so I did not see them run.
- No sound names from him (his reels show results, not NLE menus).
- Profile list is still `429`, so the 15 reels are what search and "More posts"
  exposed, not the full account.
- Hinglish transcript quality: #5, #6, #8, #9, #11, #14, #15 are rough; frame
  evidence was preferred there.
