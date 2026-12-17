# Channel Notes — @cutswithmilo (Milo Matthews)

Deep notes on **all 30 posts** of `https://www.instagram.com/cutswithmilo/`.
Every post is a reel. Read on 16 Dec 2026.

Method: the full list came from `gallery-dl --cookies cookies.txt -j "https://www.instagram.com/cutswithmilo/posts/"`
(30 reels). Each mp4 was downloaded with yt-dlp, cut into frame sheets with ffmpeg,
cropped on the text/asset areas to read the small labels, and its audio was
transcribed with faster-whisper (`base`). Nothing here is guessed unless the line
says "guess" or "not shown".

Companion files:
- `CUTSWITHMILO_TUTORIALS.md` — step-by-step beginner tutorials from this channel.
- `edit_presets.json` — 8 new presets `milo-*` (21 presets total).
- `CHANNEL_EDIT_STYLE_NOTES.md` — earlier channels and the preset system.
- `CHANNEL_SHARAD_CHAUHAN_NOTES.md` — zoom + editing tips channel.

---

## 0. The short version

1. Milo posts **"Save for later" combo reels**: "Use this transition / with this sound"
   (or "Use this text animation / with this sound"). Each reel holds 3 to 5 pairs,
   each pair lasts about 2 s, and the demo runs right after the card.
2. The **pair is the product**. He never gives a sound alone or an asset name alone.
   He always pairs one CapCut asset with one CapCut sound from the sound library.
3. The sound picker on screen shows **sound name + maker + length** (for example
   "Explosion", "Apple Phone Typing Sound", "Glitch sound that matches the sound logo").
   The visual picker shows **CapCut transition/effect cards or text animation cards**.
4. Four other reels teach clear things:
   - `Dg_S0ACxw3D` — **safe zone / danger zone** for text, captions and images.
   - `DgzDF0kRgH8` — **CapCut AI Lab Christmas template** in 7 steps.
   - `DgTLXExyzrC` — **clipping**: long video + gameplay split screen + Auto Caption + hook title.
   - `DgYgWDSy5H8` — **AI Roblox-style story**: ChatGPT prompt -> CapCut AI Lab ->
     Seedance 2.0 -> auto captions + face cut-out.
5. Two reels (`Dgy12y7xAr4`, `DgymYy9RDa8`) show **"Use this / For this" photo pairs**
   with no asset name and no sound name. The spoken line is only "Use this for this".
   The exact asset type is **not shown**. See §5.
6. The first 8 reels (Nov 2026) are **memes / skits**, not tutorials. One of them
   (`DgYgWDSy5H8`, 105 s) ends with the AI video workflow above.
7. The app cannot write Milo's exact CapCut names for most pairs. His names come
   from the CapCut mobile/desktop English library, and the app's catalogs
   (pycapcut enums, `capcut_catalog.py`) hold only a few of them. See §11.

---

## 1. How the full list was obtained

Earlier try on other channels failed: Instagram profile list blocked (`429`),
yt-dlp profile "broken", instaloader failed.

What worked on 16 Dec 2026:

```bash
# full list, 30 reels, with date + caption + likes
PYTHONPATH=<temp>/pylib ./.venv/Scripts/python.exe -m gallery_dl --cookies cookies.txt \
    -j "https://www.instagram.com/cutswithmilo/posts/" > milo_gdl.jsonl

# one video
./.venv/Scripts/python.exe -m yt_dlp --cookies cookies.txt -f "mp4/best" \
    "https://www.instagram.com/reel/<code>/"
```

Also seen:
- `read_url` on `https://www.instagram.com/cutswithmilo/` shows the newest 12 posts.
- `read_url` on `https://www.instagram.com/cutswithmilo/reels/?hl=en` shows the
  same 12 reels with **likes, comments, plays** (example: `Dg1gO89xTrR` 76 likes,
  10 comments, 4770 plays).
- `read_url` on `https://www.instagram.com/cutswithmilo/embed/` shows the post
  count ("30 posts").
- `web_profile_info` with cookies still answers `429`.
- `milo_*` helper scripts and temp files were deleted after the job.

Profile text: "Making edits so you can copy them. Follow for daily tips and tricks."
336 followers, 30 posts at read time.

---

## 2. All 30 reels at a glance

Plays are only shown for the 12 newest reels (from the Reels tab). `-` means not seen.

| # | Code | Posted (UTC) | Len | Likes | Plays | Caption | Type |
|---|---|---|---|---|---|---|---|
| 1 | `Dg_gzVQxP4D` | 16 Dec 02:18 | 25.7 s | 25 | 1838 | Game over 👀 | AI Roblox story + AI app screen (meme) |
| 2 | `Dg_S0ACxw3D` | 16 Dec 00:16 | 16.6 s | 74 | 3527 | More tips! Super important. Save for later 😃 | **Tutorial**: safe zone / danger zone |
| 3 | `Dg-wGz5xzXj` | 15 Dec 19:13 | 15.0 s | 32 | 1559 | Don't lose these! Save for later 🙃 | Combos (4 pairs) |
| 4 | `Dg8b1gpRiql` | 14 Dec 21:38 | 15.0 s | 32 | 1807 | Try these out! Save for later 🤘🏼 Which one's your favourite? | Combos (4 pairs) |
| 5 | `Dg71vJbxypz` | 14 Dec 16:04 | 15.0 s | 36 | 1773 | Save for later! 🙃 | Combos (4 pairs) |
| 6 | `Dg6VZqCx8RV` | 14 Dec 02:03 | 15.0 s | 61 | 3430 | These are so useful! Save for later 🙂 | Combos (4 pairs) |
| 7 | `Dg6LPDfRXkV` | 14 Dec 00:34 | 15.0 s | 34 | 1916 | Save for later! 🙂 Follow for more! #videoediting | Combos (4 pairs) — same pairs as #5 |
| 8 | `Dg4Bn45REYx` | 13 Dec 04:31 | 14.7 s | 43 | 2448 | Free game. Save for later 🙂 | Combos (4 pairs) |
| 9 | `Dg3vFrCRE9q` | 13 Dec 01:49 | 14.7 s | 38 | 1729 | Another one! Save for later 🙂 #editoftheday | Combos (4 pairs) |
| 10 | `Dg3jkl1RL9M` | 13 Dec 00:08 | 15.0 s | 89 | 4218 | The best! Save for later 🙂 What's your favourite? | Combos (4 pairs) |
| 11 | `Dg1gO89xTrR` | 12 Dec 05:01 | 14.9 s | 76 | 4770 | Save for later! 🙂 Hope this helps #edits | Combos (4 pairs) |
| 12 | `Dg1PJ0zRONv` | 12 Dec 02:31 | 13.5 s | 66 | 2972 | Save for later. Follow for more 😛 | **Text animation** + sound (3 pairs) |
| 13 | `Dg0-9cgBTy7` | 12 Dec 00:10 | 11.9 s | 76 | - | FREE Game 🙂 Save for later What's your favourite combo? | Combos (3 pairs) |
| 14 | `DgzDF0kRgH8` | 11 Dec 06:08 | 21.5 s | 0* | - | Christmas one! Save for laughs 🙂 Who you making this for?? | **Tutorial**: AI Lab Christmas template |
| 15 | `Dgy12y7xAr4` | 11 Dec 04:12 | 13.8 s | 34 | - | You must try these! 🙂 Save for later Which one is your favourite? | "Use this / For this" photo pairs (5) |
| 16 | `DgymYy9RDa8` | 11 Dec 01:57 | 14.2 s | 268 | - | New ones! Save for later 🙂 | "Use this / For this" photo pairs (5) |
| 17 | `Dgvkf7axgXp` | 9 Dec 21:43 | 15.0 s | 49 | - | Free game. Save for later 🙃 What's your favourite combo? | Combos (4 pairs) |
| 18 | `Dgt2R4dRLxm` | 9 Dec 05:40 | 12.4 s | 33 | - | Free game for everyone 🙂 Save for later What's one your using? | Combos (3 pairs) |
| 19 | `DgtU0C4Rmoc` | 9 Dec 00:48 | 14.7 s | 245 | - | Free game. Save for later 🙃 What's your favourite combo? | Combos (4 pairs) |
| 20 | `Dgqpzq1xOQ7` | 7 Dec 23:53 | 14.9 s | 1274 | - | Free game. Save for later 🙃 What's your favourite transition combo? | Combos (4 pairs) |
| 21 | `Dgob1uPRXOz` | 7 Dec 03:12 | 16.2 s | 54 | - | More FREE GAME 🤝 Save for later! | Combos (4 pairs) |
| 22 | `Dglh7klJIkX` | 6 Dec 00:08 | 16.9 s | 37 | - | FREE GAME 👀🤝 | **Text animation** + sound (4 pairs) |
| 23 | `DgYgWDSy5H8` | 30 Nov 22:44 | 105.5 s | 7 | - | EVERYbody in this town 🙂‍↔️ #ccpartner #toronto | **Tutorial** story + AI video workflow |
| 24 | `DgTLXExyzrC` | 28 Nov 21:06 | 29.8 s | 3 | - | GAME CHANGER 👀‼️ #ccpartner #toronto | **Tutorial**: clipping + split screen |
| 25 | `DgOImzUhlfb` | 26 Nov 22:04 | 5.2 s | 1131 | - | It do be like dat😶 | Meme |
| 26 | `DgMRKqDh9Mc` | 26 Nov 04:40 | 5.2 s | 93 | - | Just can't do it sometimes 🤷‍♂️ | Meme |
| 27 | `DgJqH_aR8pD` | 25 Nov 04:20 | 4.5 s | 5 | - | Anyone relate? 😭 | Meme |
| 28 | `DgGo4ScuQww` | 24 Nov 00:12 | 22.1 s | 6 | - | Save this for later 🙂 #capcutambassador #newyork | **Text animation** + sound (4 pairs) |
| 29 | `Df51szdNgD5` | 19 Nov 00:54 | 5.9 s | 3 | - | It be like that 😭 | Meme |
| 30 | `Df3jXfkO6lb` | 18 Nov 03:35 | 6.0 s | 2 | - | It's worth it trust.. | Meme |

\* `DgzDF0kRgH8` showed likes 0 in the metadata dump at read time (new reel).

> Note: the metadata dump times are the reel `date` field (UTC). Local Indian time
> is +5:30, so a reel dated 11 Dec 06:08 UTC was posted 11 Dec 11:38 IST.

---

## 3. The core format (18 of the 30 reels: 15 effect/transition combos + 3 text-animation reels)

These 18 reels (`#3–#13`, `#17–#22`, `#28`) share one recipe.

**Shot**: camera looks UP at a grey textured ceiling/wall. Milo's hands (and
sometimes his cap) come in from the bottom. The cards and labels are composited
on the wall, so it looks like he points at floating cards.

**Structure of one 15 s reel** (from the frame sheets):

```
0.0  "Use this" (yellow)        card 1   = CapCut transition / effect card
0.5  "For this" / "With this"   sound 1  = CapCut sound chip (name + maker + length)
1.0  DEMO 1 on a real clip -> the transition/effect plays + the sound plays
2.0  "Use this" (yellow)        card 2 ...
     ... repeat for 4 pairs (3 pairs in shorter reels) ...
~13  "Comment EDIT" (serif, in quotes) or "Comment EDIT" (bold sans)
     spoken: "Comment edit and I'll show you where to find these animations
     and sounds and what editor I use."
```

**Header words** (they change slightly):
- "Use this" (yellow) + "**With this**" (white) on most reels (`Dg-wGz5xzXj`,
  `Dg8b1gpRiql`, `Dg6VZqCx8RV`, `Dg3vFrCRE9q`, `Dg3jkl1RL9M`, `Dg1gO89xTrR`,
  `Dg0-9cgBTy7`, `Dgvkf7axgXp`, `Dgt2R4dRLxm`, `DgtU0C4Rmoc`, `Dgqpzq1xOQ7`,
  `Dgob1uPRXOz`).
- "Use this" + "**For this**" on `Dg8b1gpRiql`, `Dg4Bn45REYx`,
  `Dg71vJbxypz`, `Dg6LPDfRXkV`.
- "Use this text animation" + "With this" on the text-animation reels.
- Font: bold serif for "Use this / For this" (two styles: yellow "Use this"
  vs white "For this" visible clearly in #3, #4). On the later text-animation
  reels the header is bold white sans, left aligned.

**Type in the voice-over**: The same 2 sentences repeat four times, one per pair:
1. "Use this transition with this sound." (or "Use this text animation with this sound.")
2. CTA: "Comment edit and I'll show you where to find these animations and sounds
   and what editor I use."

**Sound chip layout** (CapCut sound library result): small black rounded chip
with a music-note icon, sound name (truncated with `...`), maker name below, length
on the right, and a `+` button. The `+` button is the "add to timeline" button.

**The demo**: after each sound chip, the reel shows a ~1 s clip that uses the pair.
Demo clips are different scenes: a boy in a black hoodie, an orange room, a
car, a burger, a city, snow scenes. Each combo demo is one visual beat.

**End card**: `Comment "EDIT"` (serif in quotes, cap-height ~ 10% of frame, blur
vignette over the ceiling) on the transition reels; `Comment EDIT` (bold white
sans with black stroke, on the wall) on the text-animation reels.

**Called it "FREE GAME"**: "Free game. Save for later" means "free tips".

---

## 4. Every combo reel in detail (18 reels, 69 pairs: 58 effect/transition + 11 text-animation)

Reading key: **Visual** = the name on the CapCut card. `(trunc)` = the card label
is cut by the UI (`...` in the middle). **Sound** = the sound chip text (name +
maker in brackets). The "look" column is what the demo clip shows on the sheet.

### 4.1 `Dg-wGz5xzXj` — 15 Dec, "Don't lose these! Save for later 🙃" (4 pairs)

| # | Visual (Use this) | Sound (With this) | Demo look |
|---|---|---|---|
| 1 | Purple Electric | "[For music production] Zap sound 01" (Icy Light) | clip turns blue-purple, electric glow |
| 2 | VHS Snap | "Zuzazaza Movie Noise Glitch" | green noisy VHS frame on a boy |
| 3 | Nova Energy | "Boom! The sound of cutting the wind" (小花) | bright white flash over the clip then back |
| 4 | "Calend…e Flip" (trunc) | "Flip the book" (火花音悦) | page/book flip over a warm scene |

### 4.2 `Dg8b1gpRiql` — 14 Dec, "Try these out! Save for later 🤘🏼" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Cam Shutter | "[Camera] Sound effect 02 to release the shutter" (Rapid Fire) | quick black frame like a camera shutter |
| 2 | Click Flip | "Click Mechanical Keyboard 10" (Hertz Box Music) | card flip on a click |
| 3 | "Quaky…omout" (trunc, guess "Quaky Zoomout") | "Shwin! Sounds that can be used for…" (Lanka) | camera jolt / zoom-out shake |
| 4 | Lightning Flash | "Glitch sound that matches the sound logo" (Y8MD) | white lightning flash then glitch |

### 4.3 `Dg71vJbxypz` — 14 Dec, "Save for later! 🙃" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Cartoon Love | "Boom, explosion sound(1509059)" (MATSU, 00:03) | cartoon burst over the shot |
| 2 | "Digital…hiteout" (trunc, Digital Whiteout) | "Glitch sound that matches the sound logo" (Y8MD) | white digital glitch frame |
| 3 | Bright Flash | "[Camera] Sound effect 02 to release the shutter" (Rapid Fire) | over-exposed flash, like a photo |
| 4 | Distorted Swirl | "Cartoon bouncing sound 1" | swirl distortion + boing |

### 4.4 `Dg6LPDfRXkV` — 14 Dec 00:34, "Save for later! 🙂 Follow for more! #videoediting" (4 pairs)

Same 4 pairs as `Dg71vJbxypz` (Cartoon Love + boom, Digital Whiteout + glitch,
Bright Flash + shutter, Distorted Swirl + bounce). Posted about 15.5 hours
before `Dg71vJbxypz`. Same script, same CTA. Only the demo shots can differ.
(Re-post. The file hashes are different, so it is a re-upload, not the same file.)

### 4.5 `Dg6VZqCx8RV` — 14 Dec, "These are so useful! Save for later 🙂" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Past Revisited | "Record backspin sound (DJ)(215600)" (Y8MD) | retro film rewind effect on a person |
| 2 | Juice | "Heavy Object Splash into Water" | red/pink splash covers the frame, then clears |
| 3 | Push Aside | "swish_whoosh (large)(794558)" (salat) | clip pushed to the side + whoosh |
| 4 | Bokeh Crystal | "Cute Chime/Notice/Rise②(1398218)" (nightbird_bgm) | sparkle crystals + soft chime |

### 4.6 `Dg4Bn45REYx` — 13 Dec, "Free game. Save for later 🙂" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Liquid Splash | "Heavy Object Splash into Water" | thick liquid covers the frame |
| 2 | Film Flare | "Camera shutter sound Kasha" (kodomosite creation) | light-leak film flare + shutter |
| 3 | Cloud | "Explosion" | cloud puffs + boom |
| 4 | Pink Smoke | "Fart sound, short 12" (Hertz Box Music) | pink smoke + short rude sound |

### 4.7 `Dg3vFrCRE9q` — 13 Dec, "Another one! Save for later 🙂 #editoftheday" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Liquid Warp | "Boyon / comical / spring / spring" (MATSU) | wobbly water-like warp + spring |
| 2 | Squeeze Morph | "[Raw recording] Duck toy (No. 2) 1 time" (Icy Light) | clip squeezes and stretches + squeak |
| 3 | Cloud Smoke | "Whoosh, sweep, reverse, zoom(1252586)" (patchen) | smoke sweep across the face |
| 4 | Rose Flash | "Glitch sound that matches the sound logo" (Y8MD) | red/pink flash + glitch |

### 4.8 `Dg3jkl1RL9M` — 13 Dec, "The best! Save for later 🙂 What's your favourite?" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Lateral Glitch | "Glitch sound that matches the sound logo(1123876)" (Y8MD) | sideways digital tear |
| 2 | Flash Zoom | "Shutter Sound of the Camera" (成都潜在人工智能科技有限公司) | flash then zoom-in |
| 3 | Down | "swish_whoosh (large)(794558)" (salat) | frame drops down / falls + whoosh |
| 4 | Cartoon Swirl | "Hitting sound, punch, medium power" (Shintaro Aoki) | cartoon spin + punch |

### 4.9 `Dg1gO89xTrR` — 12 Dec, "Save for later! 🙂 Hope this helps #edits" (4 pairs)

Header: "Use this / **With this**".

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | 9x Grid Swap | "Apple Phone Typing Sound" | 3x3 grid of the clip swaps cells |
| 2 | Spiral Unwind | "SWOOSH | SWOOSH | Transition" (sound panel with `+`) | spiral spin out |
| 3 | Cursor Swipe | "Mouse click 1" | cursor swipes across the frame |
| 4 | Film Erase | "Camera shutter sound Kasha (high…)" (kodomosite creation) | film frame erased away |

### 4.10 `Dg1PJ0zRONv` — 12 Dec, "Save for later. Follow for more 😛" (3 pairs, TEXT animations)

Header: "Use this text animation / With this". Demo word: `TEXT` (it rolls
through the animation: "TEV" → "TEV" → "TEXT").

| # | Text animation | Sound | Demo word |
|---|---|---|---|
| 1 | Scroll View | "KANT app scroll soun…" | TEXT scrolls in |
| 2 | Random Typewriter | "Apple Phone Typing S…" | letters type in random order |
| 3 | Slide Left | "Fuwa: short wind nois…" | TEXT slides in from the right |

### 4.11 `Dg0-9cgBTy7` — 12 Dec, "FREE Game 🙂 Save for later" (3 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Pull in | "swish_whoosh (large)(794558)" (salat) | frame pulls in to the centre |
| 2 | Slide Left | "Woosh" (CapCut editor result, `+` button) | whole frame slides left |
| 3 | Glitch | "Glitch sound that matches the sound logo" (Y8MD) | glitch band |

### 4.12 `Dgvkf7axgXp` — 9 Dec, "Free game. Save for later 🙃" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Golden Portal | "Magic reveal" | gold ring / sparkle reveal |
| 2 | Burger Feast | "The character falls 0…" | burger effect over the shot |
| 3 | Left | "swish_whoosh (large)(794558)" (salat) | clip exits left |
| 4 | Magic Wand | "Fart (short)" | wand sparkle + short rude sound |

> The screenshot on the last row of the crop sheet (`Comment EDIT` section) also
> shows "Sandy Waffle" and "SpongeBob" cards at the bottom — those are part of
> CapCut's "recommended" row, not pairs from Milo. Not counted.

### 4.13 `Dgt2R4dRLxm` — 9 Dec, "Free game for everyone 🙂 Save for later" (3 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Cursor Zoom | "Mouse click 1" | cursor zooms into the frame |
| 2 | Finger Swipe | "Woosh" | finger swipes the clip away |
| 3 | (card is blown out white — name not readable) | "Glitch sound that matches the sound logo" | glitch cut |

### 4.14 `DgtU0C4Rmoc` — 9 Dec, "Free game. Save for later 🙃" (245 likes, 4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Burned Portal | "Explosion" | burning ring + boom |
| 2 | Glitter Spread | "Kirarin glitter star Q" | gold glitter spread over the shot |
| 3 | Cursor Swipe | "swish_whoosh (large)…" | cursor swipe |
| 4 | Powder Splash | "Fart" | coloured powder puff + short rude sound |

### 4.15 `Dgqpzq1xOQ7` — 7 Dec, "Free game. Save for later 🙃" (**1274 likes — the top combo reel**, 4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | Film Erase | "Glitch sound that matches the sound logo" | film strip erased + glitch |
| 2 | Slide Left | "Deep woosh" | frame slides away |
| 3 | Matte Snapshots | "click (camera shutter sound 8 burst shots…)" | photo snapshot pops |
| 4 | Paper Ball | "Paper bag rough 14" | crumpled-paper ball transition |

### 4.16 `Dgob1uPRXOz` — 7 Dec, "More FREE GAME 🤝 Save for later!" (4 pairs)

| # | Visual | Sound | Demo look |
|---|---|---|---|
| 1 | "Blu-ra…anning" (trunc; cut by UI) | "Whoosh sound effect that…" (Nene Field) | blue scan lines over the shot |
| 2 | "BW Inv…Shock" (trunc) | "Whoosh sound effect that…" (Nene Field) | black-and-white inverted flash |
| 3 | Pixel Hole | "It is sound effect such as d…" | pixel dissolve hole |
| 4 | Retro Exposure | "This is a single-lens reflex…" (Low Setto) | retro camera exposure feel |

### 4.17 `Dglh7klJIkX` — 6 Dec, "FREE GAME 👀🤝" (4 pairs, TEXT animations)

Header: "Use this" / "With this". Cards are CapCut **text animation cards**
(purple icon, "ABC123" preview, label at the bottom).

| # | Text animation (label on card) | Sound | Demo word |
|---|---|---|---|
| 1 | "Rand…iter" (trunc = Random Typewriter) | "Apple Phone Typing Sound" | "Tej" → letters fly in |
| 2 | Squeeze | "[Raw recording] The grip o…" (00:03) | text squeezes in |
| 3 | Stretch In | "Monitor character display …" (Riyuko Uchida, 00:02) | text stretches in |
| 4 | Flicker | "Glitch sound that matches…" (Y8MD, 00:01) | text flickers in |

End card: "Comment EDIT" in bold white sans with black stroke.

### 4.18 `DgGo4ScuQww` — 24 Nov, "Save this for later 🙂 #capcutambassador #newyork" (22 s, 4 pairs)

Title card: **ANIMATION & SOUND PAIRINGS** (lime-yellow bold caps on a light-blue
speckled wall). Voice-over: "And remember, when you use this animation with this
sound, you get this." x4. Many text animation demos are fully readable here
(because the demo word is written in the animation's own style).

| # | Text animation | Sound | Demo word |
|---|---|---|---|
| 1 | Scribble (hand-written letters) | "writing sound (pencil)(892020)" (Hertz Box Music) | "Scri" → "Scribble" |
| 2 | Typing (typewriter look, card "ABC1\|") | "Realistic sound effects for typing on keyboards" (shutter speed) | "T" → "Typing" |
| 3 | Shutter | "click (camera shutter sound 8 burst shots)(1111058)" | "SHUTTER" snaps in |
| 4 | card "ABC1234" tilted (name not readable — hand-drawn white "WA VE" demo, guess: a wave/hand-drawn animation) | "Magic reveal" | "WA VE" |

End frame: a coffee cup photo (end card), no CTA text visible.
ASR heard the CTA: "All these animations can be found in CapCut. Comment 'CapCut'
for an extra 7 days of CapCut Pro free and 90% off Pro." (This one is a
CapCut-partner discount CTA; the "#capcutambassador" tag is the same campaign
as in `DgTLXExyzrC`.)

---

## 5. The two "Use this / For this" photo-pair reels

`Dgy12y7xAr4` (11 Dec, 13.8 s, "You must try these!") and
`DgymYy9RDa8` (11 Dec, 14.2 s, "New ones! Save for later", 268 likes).

**What is on screen**: same ceiling set-up, same hands. Each pair is two photos:
- a small rounded **4:5 photo** labelled "Use this" (yellow serif),
- a tall **9:16 photo** labelled "For this" (white serif).

**Spoken line**: only "Use this for this." x5. No animation/sound names, no editor
name, no app UI. CTA is the same "Comment EDIT" (serif, in quotes).

**What the 5 pairs show** (the pairing is a **mood / colour match**):

`Dgy12y7xAr4`:
1. Night tower with teal + red lights -> night city with bridge, teal + orange reflections.
2. Man in a hat (sepia portrait) -> golden grass field under a heavy grey sky.
3. Girl portrait on blue background -> street with red umbrella, grey building.
4. Palm tree at orange-pink sunset -> clean dusk sky with palm silhouettes.
5. Woman in mustard top on blue -> cosy warm room with checkered wall.

`DgymYy9RDa8`:
1. Night tower with teal + red lights -> night city with bridge (same as #1 above).
2. Man in hat (sepia) -> field with blue sky and grass.
3. Golden Gate bridge red/teal -> warm orange bedroom.
4. Woman in yellow top on blue -> green-blue night street with street lamp.
5. Woman in orange top on teal -> sparkling black-and-white water surface.

**What it is**: the reels do not show the tool. The only visible rule is "match
this look to this clip". Treat the asset type as **not shown**. Guess: it is a
CapCut template / effect pairing (the same "free game" CTA), but do not quote
that as fact. There is no sound in the pairs and no second label.

---

## 6. `Dg_S0ACxw3D` — Safe zone / danger zone (16 Dec, 16.6 s, 74 likes, 3527 plays)

The most useful editing-tips reel in the list. One static talking-head framing
(white tee, patterned beanie, shelf behind). Each line of the voice-over gets a
transparent coloured block on the frame.

Voice-over (exact, from ASR):

> "This is your safe zone. This is your danger zone. Your text hook goes here.
> Your eyeline stays here. Your captions go here. Not here, not here. Images go
> here and here. And never put anything up here or down here. And please avoid
> this zone at all costs. Comment the word 'edit' and I'll send you the editor I use."

**The blocks, in order**:

| Time | Block colour | What it shows | Rule |
|---|---|---|---|
| 0.0–1.5 | green, big rounded rect, centre | "this safe zone" | Put your content inside the central rounded box |
| 1.5–3.0 | red, top band + bottom band | "this danger zone" | Top and bottom bands are unsafe |
| 3.0–5.0 | yellow rounded box at top-left / top centre | "Text Hook" | The text hook goes near the top of the safe zone |
| 4.0–5.5 | green horizontal bar across the eyes | "your eyeline" | Keep the eyes on this line; do not cover them |
| 5.5–7.0 | yellow box bottom-left | "captions" | Captions go at the bottom of the safe zone (above the bottom band) |
| 6.5–7.5 | red boxes at the left and right edges | "not here, not here" | Nothing on the edges |
| 8.0–9.5 | yellow boxes at upper-left and upper-right | "images" | Images / stickers go in the top corners inside the safe zone |
| 9.5–11.5 | red full-width band bottom | "never up here or down here" | No text or image at the very top or very bottom |
| 11.5–14.0 | big red panel on the right side (bottom-right area) | "avoid this zone at all costs" | Keep the right-hand UI area free |

**Beginner map** (what the blocks add up to on a 9:16 frame):

```
+--------------------------------------+   <- top band = DANGER (red)
|  [ image ]               [ image ]  |   <- yellow: images in top corners
|                                      |
|   TEXT HOOK  (yellow, top-left)      |
|                                      |
|   ----------- EYES -----------       |   <- green bar: keep eyes on this line
|                                      |
|                                      |
|   (captions, bottom-left, yellow)    |
|                                      |
|                              [ RED ] |   <- right side: avoid at all costs
+--------------------------------------+   <- bottom band = DANGER (red)
        ^ left and right edges = not here
```

The caption style on screen: white bold text with a black outline, placed low
centre, one or two words at a time, word-by-word. End card `comment "EDIT"`
(serif) — same CTA as the combo reels.

App map: `edit_presets.json` already writes captions with a `y` value. The
safe-zone numbers above are a *rule of thumb*, not pixel values. For 9:16, the
safe centre is the middle ~70% of the height and the middle ~80% of the width.
See `CUTSWITHMILO_TUTORIALS.md` §1 for the step-by-step use.

---

## 7. `DgzDF0kRgH8` — CapCut AI Lab Christmas template (11 Dec, 21.5 s)

Caption: "Christmas one! Save for laughs 🙂 Who you making this for??"
ASR (clean):

> "Open this editor, go to AI Lab, and then type in the word Christmas. This is
> going to populate all the Christmas templates. Just scroll through, pick your
> favorite one, and then you're going to click Use AI template, select your
> photo, and then click generate. And in just a few minutes, you're going to
> get a fully finished video just like this. Comment the word 'edit' down below
> for the editor I use and use the word Christmas for this template."

**Timeline on the sheet**:

| Time | What is on screen |
|---|---|
| 0–2 s | Hook: a Santa figure riding a donkey through a snowy Christmas market (the finished output). White bold caption at bottom + big white bold hook text ("How to make this...") |
| 2–5 s | CapCut home screen. Tabs: Templates, AI Lab, ... Big heading "Get creative today?". "editor go to AI Lab" caption |
| 5–8 s | Tools / AI Lab list (AI templates, AI video, ...). Text caption "and then the word Christmas" |
| 8–12 s | Search box in AI Lab: type "Christmas". Keyboard visible (iPhone). Results: "Christmas templates" grid of cards |
| 12–16 s | Scroll the results: names visible on cards include "The Grinch Pet Filter", "You're gonna...", "The Christmas Grinch..."; "favourite one and then" |
| 16–18 s | Tap a template -> button "Use AI template" -> photo picker -> select a photo (Santa photo) -> "generate" |
| 18–21 s | "Loading" (a few minutes) -> result: Santa on a donkey ridding through the Christmas market, same as the hook. Caption "just like this"; end card "comment the word 'edit' down below for the editor I use and use the word Christmas for this template" |

**Steps** (tutorial copy in `CUTSWITHMILO_TUTORIALS.md` §3):
1. Open the editor (CapCut).
2. Go to **AI Lab**.
3. Type **Christmas** in the AI Lab search box.
4. Scroll the **Christmas templates** list.
5. Pick one; tap **Use AI template**.
6. Select your photo.
7. Tap **Generate**; wait a few minutes; the finished video appears.

**App note**: the app has no AI Lab tool. This is a CapCut-app-only tutorial.
The part the app *can* do is the caption look of the result (white bold
captions at the bottom, word-by-word). See §11.

---

## 8. `DgTLXExyzrC` — Clipping tutorial (28 Nov, 29.8 s, #ccpartner #toronto)

Caption: "GAME CHANGER 👀‼️". ASR:

> "You need to put as many clips on TikTok as you can. If you clip, there's money
> in it. There's real money in Clip It. Some of them are like making like 20k a
> month just Clip It. They're talking about me. I turn long videos into short form
> and post them everywhere. Let me show you how. I pick a long video with a moment
> people want to watch. I grab some background gameplay for the bottom half. I drop
> both into CapCut and stack them into split screen. I hit Auto Caption and add a
> hook title. Export and Post it everywhere. Comment CapCut for an extra 7 days of
> CapCut Pro and 90% off Pro."

**Structure**:
1. 0–8 s — Hook: three talking heads (podcast set-up) with bold white word
   captions popping: "Clips on TikTok", "Clipping", "$20,000", "just Clipping".
   Bottom word-by-word white captions. (Clip of two men talking = a long video
   that is being turned into clips.)
2. 8–13 s — Presenter in a white tee with a mic: "They're talking about me.
   I turn long videos into short form and post them everywhere. Let me show you how."
   Radio/camera graphic beside him with "clipper" style icons.
3. 13–22 s — Screen recording of the CapCut mobile/desktop app:
   - pick a long video (the two men talking),
   - add background gameplay (a Minecraft-style clip) as a second layer,
   - pinch/stack both into a **split screen**: podcast on top, gameplay on bottom,
   - **Auto Caption** (language English) -> generated word captions,
   - add a **hook title** at the top ("POV: My First Day in the Forest"),
   - export, then **post on every platform**.
4. 22–29.5 s — CTA over a gameplay clip with big word-by-word captions:
   "Comment 'CAPCUT' for an extra 7 days of CapCut Pro free and 90% off Pro."

**The method in one line**: long video (top) + gameplay (bottom) -> split
screen -> Auto Caption -> hook title -> export -> post everywhere.

**App note**: the app has split-screen drafting? Not in the notes read here.
`apply_captions_to_draft` + `apply_reframe_keyframes`/overlay tracks can do
caption + two-layer layouts (see `ARCHITECTURE_GUIDE.md`), but the CapCut
"Auto Caption" speech-to-text step is not a draft op in the files checked.
Mark that as not implemented in the app. (Only the caption look is.)

---

## 9. `DgYgWDSy5H8` — Story + AI Roblox video workflow (30 Nov, 105.5 s, #ccpartner #toronto)

Captions: "EVERYbody in this town 🙂‍↔️". One long reel with two parts.

**Part 1 (0–~75 s): the finished AI video (a 3D Roblox-style story)**

- A 3D animated town: everyone is out partying. The narrator is not.
- Narration (story, from ASR, cleaned):
  - "In this town everybody is out partying. Except me."
  - "They will party for anything. A birthday, a Tuesday, once, because somebody
    found a nice rock."
  - "While they are out partying, I am in here, preparing for my job interview.
    The job is wrapping burgers at Bun Town."
  - "So I train 5 a.m., wrist stretches, 200 wraps before breakfast. I do not eat
    breakfast. I wrap it."
  - "Fold, fold, tuck, roll. Four seconds. Too slow." ... "Two seconds. One second.
    I stopped being able to see my own hands."
  - The interview: "The manager put one burger on the counter... It was already
    wrapped. So was his clipboard. So was his tie. He was impressed."
  - "Then he asked me one question: Can you cook a burger? I have never cooked a
    burger. I have never even eaten one. I only wrapped. I did not get the job.
    The letter said: Thank you for wrapping my tie."
  - "So tonight, while they are out partying, I am back in here, learning to cook.
    5 a.m., 200 burgers before breakfast. 'You are hired,' he said. 'When can you start?'"
- **Look**: full 3D cartoon (Roblox-like) scenes: snow village, house interior,
  burger shop counter, kitchen. **Yellow highlighter word-by-word captions**
  at the bottom (white text, current word highlighted in yellow) — standard
  CapCut auto-caption style. A cut-out of Milo's face/head in the top-right
  corner in some parts. Fast cuts: new shot every ~2–3 s.

**Part 2 (~75–105 s): Milo to camera — "how these are made"**

- He sits in front of the camera and says these videos are blowing up and are
  made with AI; creators make money from them (the sheet shows a metrics screen
  with 33.6M views and "Estimated revenue $3,428.67 a month"). Then he shows
  the workflow on his phone.
- The workflow shown on screen:
  1. Open **ChatGPT**. Paste the **prompt that is pinned in his comment**
     (screen shows a long prompt starting "Write one original, ready-to-paste
     Seedance 2 part 2 prompt for ..."; also "Part 2" / "The Grinch" story text).
     The prompt tells the model the story format: a character, a town, a
     repetitive problem, a job interview, a twist (this is the same structure
     as the Bun Town story in Part 1).
  2. Copy the result.
  3. Open **CapCut**, go to **AI Lab**, paste the prompt.
  4. Pick the model **Seedance 2.0**.
  5. Tap **Generate**. Wait a few minutes.
  6. Get a video like the Bun Town story. Add **auto captions** (yellow word
     highlight) and the creator cut-out to finish.
  7. CTA: "Comment 'CAPCUT' for 7 days of CapCut Pro and 90% off Pro."

**The method in one line**: ChatGPT writes a Seedance prompt (same story formula)
-> CapCut AI Lab -> Seedance 2.0 -> generate -> auto captions + face cut-out.

---

## 10. `Dg_gzVQxP4D` — "Game over 👀" (16 Dec, 25.7 s, 1838 plays)

A reel about **AI video generation** (meme, not a tutorial), newest post:

- 0–6 s: 3D Roblox-style winter village. A kid with a narrator voice says
  "They will party for anything. A birthday?..." and "Hush hush hush". A crowd
  of Roblox characters dances in the snow.
- 6–16 s: Screen recording of an AI video generator UI (Seedance 2.0 model
  panel): aspect/aspect options, duration options (5 / 10 / 15 s), a long prompt
  box with text like "Roblox character animation ... green jacket ... balloon
  color and shape ... cartoon character, animal ...", then "Thinking..." and
  a progress/queue.
- 16–24 s: Output clips in the tool: a Roblox character crying, and the tears
  turn into gold. Yellow word-by-word captions on the clip:
  "When you cry, tears turn into gold". White overlay: "now post this online $$$$".
- 24–25.7 s: End card "Game over 👀" and a small strip "comment 'edit' for the
  edit I use". Small watermark: "generated using Seedance 2.0".

**Lesson**: the same Seedance 2.0 prompt -> generate -> auto captions ->
post pipeline. No step-by-step voice-over here; it is a "look what AI can do"
meme. Do not treat it as a tutorial.

---

## 11. The six meme / relatable reels (Nov 2026)

All six use the same simple recipe: one text line, hard picture cuts of the same
person, no sound design notes. Only the caption placement is worth copying.

| # | Code | Text on screen (exact) | Visual | Cuts / style |
|---|---|---|---|---|
| 25 | `DgOImzUhlfb` (1131 likes) | "When the first 2 mins of studying went better than expected so you lowkey take a 5 hour break" | Milo in a dark room, black tee, front to camera | 9 jump cuts in 5.2 s (every ~0.5–0.7 s): front, close-up, smirk, lean, hands together, chin on hands. White small sans text at **top centre** (under the top edge), multi-line, centred, no stroke visible (soft shadow) |
| 26 | `DgMRKqDh9Mc` (93 likes) | "for someone who loves sleep so much you'd think I'd go to sleep earlier" | Same room and same jump-cut face acting | Same text style and position as #25 |
| 27 | `DgJqH_aR8pD` (5 likes) | "I felt more pressure to use AI as an adult than for drugs as a teen" | Dark room, beanie, phone in hand | ~6 cuts: front, close, phone raised, hand swiping (blur), smirk, straight. White sans text at **centre** (middle of frame, left aligned in a narrow box) |
| 29 | `Df51szdNgD5` (3 likes) | "Me ignoring everyone's calls, because I'm recording content for 78 views, 10 likes and 5 unfollows" | Bright hallway/closet, white trousers, black top, he is fixing his jacket | **No cuts** — one static take, small body movement. **Yellow/cream bold sans** text, small, centre-left, 5 lines |
| 30 | `Df3jXfkO6lb` (2 likes) | Same text as #29 | Dark desk room, wide shot, sitting/leaning at the desk | **No cuts** — one static wide take. Same yellow/cream text, centre-left |

**Notes**:
- Text size is small (about 4–5% of frame height). It sits in the upper or
  middle area, not the bottom. It uses sentence case for #25–#27 and
  title-like caps/actually sentence case for #29–#30 too, yellow colour.
- The joke is in the cut rhythm: **the cut is the punchline**. Expression
  changes at every cut; no lip-sync needed.
- No yellow highlight, no word-by-word animation, no SFX in the sheets.

---

## 12. Master mapping — what the app can do

### 12.1 Real names that match the app catalog

Checked against `capcut_catalog.py` English tables and `pycapcut` enums
(`milo_check_names.py`, deleted):

| Milo name (reel) | App catalog | Note |
|---|---|---|
| Random Typewriter (`Dg1PJ0zRONv`, `Dglh7klJIkX`) | `TextIntro` "Random Typewriter" (随机打字机) | real, resolves with `capcut_catalog.resolve_text_intro` |
| Slide Left (`Dg1PJ0zRONv`, `Dg0-9cgBTy7`) | `TextIntro` "Slide Left" (向左滑动) and `TransitionType` `Swipe_Left` | real text intro; transition name is `Swipe_Left` |
| Glitch (`Dg0-9cgBTy7`) | `TextIntro` "Glitch" (故障) | real text intro |
| Shutter (`DgGo4ScuQww`) | `_TRANSITION_EN` "Shutter" / "Shutter II" | in the translation table, not in the 60 free `list_transition_names()` (VIP) |
| Cloud (`Dg4Bn45REYx`) | `_TRANSITION_EN` "Clouds" / "Clouds II" | in the table, not in the 60 free list |
| Scribble, Typing, Flicker, Stretch In, Squeeze, Scroll View, Pull in | not in `TextIntro` / `TextLoopAnim` / `TextOutro` tables checked | not in app |
| Purple Electric, VHS Snap, Nova Energy, Calendar Flip, Cam Shutter, Click Flip, Quaky Zoomout, Lightning Flash, Cartoon Love, Digital Whiteout, Bright Flash, Distorted Swirl, Past Revisited, Juice, Push Aside, Bokeh Crystal, Liquid Splash, Film Flare, Pink Smoke, Liquid Warp, Squeeze Morph, Cloud Smoke, Rose Flash, Lateral Glitch, Flash Zoom, Down, Cartoon Swirl, 9x Grid Swap, Spiral Unwind, Cursor Swipe, Film Erase, Cursor Zoom, Finger Swipe, Burned Portal, Glitter Spread, Powder Splash, Matte Snapshots, Paper Ball, Pixel Hole, Retro Exposure | no exact match in the app tables | These are CapCut English-library names. The app's `TransitionType` list (60 free) and its English tables do not hold them. Do not rename blindly. |

### 12.2 Sound names

The sound chips are **CapCut sound library** results, not files in
`repos/sfx-kit/sounds.json` (320 CC0 sounds with ids like `whoosh-fast-hard`).
The app's presets use sfx-kit ids. So in the `milo-*` presets, the sound was
mapped by **role** to a real sfx-kit id:

| Milo sound family (examples) | sfx-kit id used in presets |
|---|---|
| camera shutter ("Camera sound effect 02", "Camera shutter sound Kasha", "Shutter Sound of the Camera") | `mechanical-shutter-light`, `click-snap-soft` |
| glitch ("Glitch sound that matches the sound logo") | `digital-glitch-clear`, `digital-blip-clear` |
| typing ("Apple Phone Typing Sound", "Realistic sound effects for typing") | `keyboard-typing-quick-medium`, `keyboard-letter-soft` |
| mouse click ("Mouse click 1") | `click-mouse-medium`, `click-button-soft` |
| water splash ("Heavy Object Splash into Water") | `props-splash`, `props-drip`, `pop-medium-bubble` |
| page / paper ("Flip the book", "Paper bag rough 14") | `props-page-turn`, `foley-paper-touch` |
| explosion ("Explosion", "Boom, explosion sound") | `boom-hit-strong`, `impact-medium-hard`, `faller-1s-strong` |
| pencil writing ("writing sound (pencil)") | `writing-pencil-write`, `writing-scribble` |

### 12.3 New presets: `milo-*` (in `edit_presets.json`, 8 new, 21 total)

Every preset was checked with `./.venv/Scripts/python.exe edit_presets.py --check`
(21 presets, 0 problems). Each `evidence` line names the source reel(s) and says
where the app name is a closest match (guess).

| Preset id | Built from (reel) | Caption preset | Text intro | Transition | Sound role |
|---|---|---|---|---|---|
| `milo-shutter-snap` | `Dg8b1gpRiql`, `Dg3jkl1RL9M`, `Dg1gO89xTrR` | TS Pop Bold | - | `Snapshot` (guess) | shutter |
| `milo-glitch-flash` | `Dg71vJbxypz`, `Dg3jkl1RL9M`, `Dg3vFrCRE9q` | TS: Nova | Glitch | `Signal_Glitch_2` | glitch |
| `milo-typewriter-pop` | `Dg1PJ0zRONv`, `Dglh7klJIkX`, `DgGo4ScuQww` | TS Pop Bold | Random Typewriter | hard cut | keyboard |
| `milo-scribble-notes` | `DgGo4ScuQww` | TS: Margo | - | hard cut | pencil |
| `milo-cursor-click` | `Dgt2R4dRLxm`, `Dg1gO89xTrR`, `DgtU0C4Rmoc` | Clean Pill Box | Slide Left | `Swipe_Left` | mouse click |
| `milo-splash-slosh` | `Dg4Bn45REYx`, `Dg6VZqCx8RV`, `Dg3vFrCRE9q` | TS: Aria | - | `Slosh` (guess) | water splash |
| `milo-paper-flip` | `Dg-wGz5xzXj`, `Dgqpzq1xOQ7`, `Dg3jkl1RL9M` | TS: Cleo | Page Turn In | `Paper_Flip` (guess) | page turn |
| `milo-portal-burst` | `DgtU0C4Rmoc`, `Dg71vJbxypz`, `Dgvkf7axgXp` | TS: Ezra | Zoom In | `Subject_Flash` (guess) | boom |

Read them with:

```bash
./.venv/Scripts/python.exe edit_presets.py
./.venv/Scripts/python.exe edit_presets.py --check
```

The exact 69 pairs stay in §4 as the lookup table. Add a 9th `milo-*` preset only
when you really want one pair; copy the pattern and run `--check`.

### 12.4 What the app cannot do (from this channel)

| Thing | Why |
|---|---|
| Write CapCut mobile effects like "Burned Portal", "Glitter Spread", "Cursor Swipe", "Film Erase", "Cam Shutter" | not in the app's free `TransitionType` list or English tables; CapCut-side names |
| CapCut sound library sounds ("Explosion", "Apple Phone Typing Sound", ...) | app uses `repos/sfx-kit`; closest sounds used (see 12.2) |
| AI Lab / AI template / Seedance 2.0 generation | not a draft op; CapCut app feature |
| Speech-to-text Auto Caption | not in the checked draft ops; app needs SRT/cues |
| Split screen stacking (two clips, one on top of another) | not built here; needs a two-clip draft helper |
| "Scribble", "Flicker", "Stretch In", "Squeeze" text animations | not in `TextIntro`/`TextLoopAnim`/`TextOutro` tables checked |

---

## 13. Gaps and things I did not verify

- I did not open the CapCut app to confirm any of Milo's names. All names are
  what the frame sheets show. Labels marked `(trunc)` are cut by the UI itself.
- The exact maker names on some sound chips are tiny and partly unreadable
  (`Zuzazaza Movie Noise Glitch`, `Boyon / comical / spring / spring`,
  `It is sound effect such as d...`). They are reported as seen.
- `Dgt2R4dRLxm` pair 3 and `DgGo4ScuQww` pair 4 have **no readable animation
  name** in the frames (card blown out / label missing). Marked as not readable.
- `Dgy12y7xAr4` and `DgymYy9RDa8` — the asset type is not named on screen.
  Marked as "not shown". My guess (CapCut template/effect pairing) is only a guess.
- The `DgzDF0kRgH8` likes read as 0 in the metadata dump (new reel).
- The 18 older reels have likes but no comment counts in the metadata dump. Only
  the 12 newest show plays on the Reels tab; the other plays are `-`.
- I did not check whether `DgTLXExyzrC` / `DgYgWDSy5H8` are paid partnerships;
  they carry `#ccpartner` and a CapCut Pro discount CTA. The "estimated revenue"
  number on screen is a screen-recording prop, not verified.
- Word-by-word captions in `DgYgWDSy5H8` / `Dg_gzVQxP4D` look like CapCut
  auto-captions with a yellow active word. That is a visual match, not confirmed
  in a menu.
- Temp files (reel videos, frame sheets, crops, ASR JSON, helper scripts) were
  deleted after writing these notes.
