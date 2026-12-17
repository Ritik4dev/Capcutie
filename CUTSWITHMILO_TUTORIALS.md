# @cutswithmilo — Beginner Tutorials

Step-by-step tutorials built from the reels of `https://www.instagram.com/cutswithmilo/`.
Read `CHANNEL_CUTSWITHMILO_NOTES.md` for the full analysis, the exact 69 pairs, and the gaps.

Everything here comes from frame sheets + audio transcripts of the real reels.
Where a step is my own addition (not shown in the reel), the line says **extra**.
Where the app name is a guess, the line says **guess**.

| # | Tutorial | Source reel(s) | Length | Level |
|---|---|---|---|---|
| 1 | Safe zone and danger zone for text | `Dg_S0ACxw3D` | 16.6 s | easy |
| 2 | The "Use this / With this" combo method | 15 effect/transition reels + 3 text-animation reels | 12–22 s | easy |
| 3 | Christmas template with CapCut AI Lab | `DgzDF0kRgH8` | 21.5 s | easy |
| 4 | Clip a long video: split screen + auto captions | `DgTLXExyzrC` | 29.8 s | medium |
| 5 | AI Roblox story: prompt -> Seedance 2.0 -> captions | `DgYgWDSy5H8` | 105.5 s | medium |
| 6 | Text animation + sound pairs | `Dg1PJ0zRONv`, `Dglh7klJIkX`, `DgGo4ScuQww` | 13–22 s | easy |
| 7 | Match a look to a clip: "Use this / For this" | `Dgy12y7xAr4`, `DgymYy9RDa8` | 14 s | easy |

---

## 1. Safe zone and danger zone for text

Source: `Dg_S0ACxw3D` ("More tips! Super important. Save for later 😃", 16.6 s).

### What you learn
Where to put the text hook, the eyes, captions and images on a 9:16 video,
and where to put nothing.

### The map (what the reel shows with green, red and yellow blocks)

```
+----------------------------------------+  TOP BAND    = DANGER (red)
|  [image]                  [image]      |  images go in the top corners (yellow)
|                                        |
|  TEXT HOOK                <- near top of the safe zone (yellow)
|                                        |
|  ============== EYES ==============    |  eyeline must stay clear (green bar)
|                                        |
|                                        |
|  captions (bottom-left, yellow)        |
|                                [RED]   |  right-side UI area: avoid (red)
+----------------------------------------+  BOTTOM BAND = DANGER (red)
     ^ left edge and right edge = "not here" (red)
```

### Steps
1. Put your subject in the middle. Do not push the face to the edges.
2. Draw the **safe zone**: a rounded box in the centre (about 70% of the height,
   80% of the width). Everything important stays inside it.
3. Keep the **eyeline** clear. No text on the eyes or straight across the face.
4. Put the **text hook** near the top of the safe zone (top-left or top-centre).
5. Put **captions** at the bottom of the safe zone, just above the bottom band.
6. Put **images** in the top corners, inside the safe zone.
7. Keep the **left and right edges** empty.
8. Keep the **top band** and **bottom band** empty. This is where the app UI
   covers your video.
9. Keep the **right side** (especially lower right) free. The reel calls it
   "this zone" and says "avoid at all costs".
10. Export and look at the result in the phone app. If the app buttons or the
    caption bar cover anything, move it back inside the safe zone.

### Flowchart
```
frame -> subject in centre?
          -> eyes clear? -> no -> raise or lower the text
          -> hook near top of safe zone?
          -> captions at bottom of safe zone, above bottom band?
          -> images in top corners?
          -> edges / top band / bottom band / right side empty?
          -> done
```

### Check
- No text is on the eyes.
- Nothing sits in the top 10% or the bottom 12% of the frame.
- Nothing touches the left edge, right edge, or the lower-right corner.

### Common mistakes
- Text touching the bottom edge (the caption bar hides it).
- A big title across the forehead.
- Stickers on the right, under the like/comment buttons.

### How this app writes it
`apply_captions_to_draft(..., override_y=...)` takes `y` in -1..+1 style units
(`-0.52` = lower third, `+0.60` = upper third). Use `y=-0.50` to `-0.60` for the
caption line and `y=+0.20` to `+0.55` for a hook. Keep the hook out of the very
top. (Extra: these numbers are a starting point, not from the reel.)

---

## 2. The "Use this / With this" combo method

Source: 18 reels (`Dg-wGz5xzXj`, `Dg8b1gpRiql`, `Dg71vJbxypz`, `Dg6VZqCx8RV`,
`Dg6LPDfRXkV`, `Dg4Bn45REYx`, `Dg3vFrCRE9q`, `Dg3jkl1RL9M`, `Dg1gO89xTrR`,
`Dg0-9cgBTy7`, `Dgvkf7axgXp`, `Dgt2R4dRLxm`, `DgtU0C4Rmoc`, `Dgqpzq1xOQ7`,
`Dgob1uPRXOz`, `Dg1PJ0zRONv`, `Dglh7klJIkX`, `DgGo4ScuQww`).

### What you learn
How Milo builds a 15 s "Save for later" reel: one visual asset + one sound, four
times. This is the method behind every combo reel. The exact 69 pairs are in
`CHANNEL_CUTSWITHMILO_NOTES.md` §4.

### Rules the reels show
1. **One visual + one sound = one pair.** Never show one alone.
2. **Four pairs per reel** (3 in some short reels). Each pair is about 2 s:
   ~1 s card + sound chip, ~1 s demo.
3. The visual is a **CapCut card**: transition/effect, or a text animation card.
4. The sound is a **CapCut sound**: the chip shows name + maker + length.
   You can search the sound library by name and tap `+`.
5. The **demo** always shows the pair on a real clip, right after the chip.
6. The **CTA** is always the same: "Comment EDIT and I'll show you where to
   find these animations and sounds and what editor I use."

### Steps to make your own combo reel
1. Pick 4 pairs from the table in the notes. Mix families: one flash/shutter,
   one glitch, one whoosh/slide, one splash or paper.
2. For each pair, put a 1 s "card" shot: the visual name on the wall + the sound
   chip next to it.
3. Record or make a 1 s demo clip that actually uses the pair.
4. Order: card 1 -> demo 1 -> card 2 -> demo 2 -> ... -> CTA card.
5. Keep every pair equal. If one demo is longer, cut it, not the card.
6. Add the spoken line under the timing:
   "Use this transition with this sound." (one per pair, no other words).
7. End with the CTA card: `Comment EDIT`.
8. Put the caption: "Save for later" + a question ("What's your favourite
   combo?").

### Flowchart for one pair
```
pick visual (CapCut card)
      |
pick sound (CapCut sound chip)
      |
shot 1: name card + sound chip (about 1 s)
      |
shot 2: demo clip plays with the pair (about 1 s)
      |
next pair
```

### Sound family -> what it needs
| If the visual is ... | pick a sound that is ... | example from the channel |
|---|---|---|
| flash / shutter / snapshot | one short click | Cam Shutter + camera shutter sound |
| glitch / whiteout / VHS | a short dirty glitch | Digital Whiteout + glitch logo sound |
| slide / swipe / cursor | a fast air swish + click | Cursor Swipe + Mouse click 1 |
| splash / juice / powder | one wet hit | Liquid Splash + Heavy Object Splash into Water |
| paper / flip / page | a paper foley | Calendar Flip + Flip the book |
| portal / boom / burst | one big boom | Burned Portal + Explosion |
| text typing / scribble | a typing loop or pencil | Random Typewriter + Apple Phone Typing Sound |

### Using it in this app (extra)
`edit_presets.json` now has 8 ready presets `milo-*`. Each one writes caption
look + text intro + transition + SFX in one call:

```bash
./.venv/Scripts/python.exe edit_presets.py
./.venv/Scripts/python.exe edit_presets.py --check
./.venv/Scripts/python.exe edit_presets.py --plan milo-shutter-snap --draft <draft_dir>
./.venv/Scripts/python.exe edit_presets.py --apply milo-shutter-snap --draft <draft_dir> --srt <file.srt>
```

The exact CapCut names in the reels are not in the app's transition list for
most pairs (`milo-*` uses the closest real transition name, marked "guess" in
`evidence`). The pair logic is the same.

### Common mistakes
- Showing the sound name without a visual (a sound alone is not a combo).
- Using two sounds on one visual ("doubling").
- Letting one pair run 4 s. Keep it tight.
- Writing a long spoken script. Milo uses two sentences only.

---

## 3. Christmas template with CapCut AI Lab

Source: `DgzDF0kRgH8` ("Christmas one! Save for laughs 🙂", 21.5 s).

### What you learn
How to make a finished Christmas video from one photo with the CapCut app's
**AI Lab** templates.

### Steps (as shown on screen)
1. Open **CapCut**.
2. Go to **AI Lab**.
3. In the search box, type **Christmas**.
4. Wait. The **Christmas templates** list opens.
5. Scroll the cards and pick one (cards on screen include "The Grinch Pet
   Filter" and others).
6. Tap **Use AI template**.
7. **Select your photo** (use a clear photo with one face).
8. Tap **Generate**.
9. Wait **a few minutes**. Do not close the app.
10. The finished video is saved. Watch it. Then post it.
11. (Milo's CTA) Comment **edit** for the editor he uses, and use the word
    **Christmas** for this template.

### Timeline in the reel
| Time | Step |
|---|---|
| 0–2 s | Finished video (Santa on a donkey in a Christmas market) + hook |
| 2–5 s | CapCut home -> "editor go to AI Lab" |
| 5–8 s | Tools list -> "and then the word Christmas" |
| 8–12 s | Search "Christmas" -> templates grid |
| 12–16 s | Scroll -> "favourite one and then" |
| 16–18 s | Use AI template -> select photo -> generate |
| 18–21 s | Result + "just like this" + CTA |

### Flowchart
```
CapCut -> AI Lab -> search "Christmas" -> scroll -> pick template
      -> Use AI template -> select photo -> Generate -> wait -> video
```

### Check
- The result video has your photo inside the template scene.
- It plays end to end without the app open.
- Save/export at the highest setting you have (extra).

### Common mistakes
- Picking a template before typing "Christmas" (you get other lists).
- Using a dark or group photo. One clear face works best for AI templates (extra).
- Closing the app while it is generating.

### App note
This is a CapCut-app-only feature. The app has no AI Lab tool. If you build the
result by hand, copy its caption look: white bold captions at bottom centre,
one or two words at a time, word-by-word highlight.

---

## 4. Clip a long video: split screen + auto captions + hook title

Source: `DgTLXExyzrC` ("GAME CHANGER 👀‼️", 29.8 s, #ccpartner #toronto).

### What you learn
How Milo turns a long video into a short vertical clip: long video on top,
gameplay on the bottom, auto captions, hook title, post everywhere.

### Steps (as shown + spoken by Milo)
1. Pick a **long video** with a moment people want to watch (in the reel: a
   podcast clip of two men talking).
2. Pick some **background gameplay** (in the reel: a Minecraft-style clip)
   for the bottom half.
3. Open the editor (**CapCut**) and start a new project.
4. Add the long video. Add the gameplay as a **second layer**.
5. Resize both and **stack them into a split screen**: talking on top,
   gameplay on bottom.
6. Tap **Auto Caption** and choose the language (English in the reel).
   Wait for the caption text to finish.
7. Add a **hook title** at the top of the clip. In the reel the sample hook
   reads "POV: My First Day in the Forest".
8. Clean the captions: highlight the key word; keep them in the safe zone.
9. **Export.** In the reel the export panel shows 720p (pick higher if you can).
10. **Post it everywhere** (TikTok, Reels, Shorts).
11. (Milo's CTA) Comment **CAPCUT** for 7 days of CapCut Pro and a discount.

### Flowchart
```
long video + gameplay
        |
   editor -> two layers
        |
   split screen (top: talk, bottom: gameplay)
        |
   Auto Caption (language)
        |
   hook title at the top
        |
   export -> post on every platform
```

### Check
- The top half shows the talking moment; the bottom half is nice to look at.
- Captions match the speech, word by word.
- The hook title sits in the top safe zone and does not cover the eyes.
- No caption is hidden by the app UI (see Tutorial 1).

### Common mistakes
- Using a boring part of the long video just because the gameplay is good.
- Auto captions wrong on names. Fix them by hand.
- Making the hook one long sentence. Keep it short (about 4–7 words).

### App note
The app's draft ops do not have speech-to-text Auto Caption or a split-screen
stacking helper (as checked). `apply_captions_to_draft` covers the caption
look when you give it an SRT. Mark Auto Caption and split screen as CapCut-side
steps.

---

## 5. AI Roblox story: ChatGPT prompt -> Seedance 2.0 -> captions

Source: `DgYgWDSy5H8` ("EVERYbody in this town 🙂‍↔️", 105.5 s, #ccpartner #toronto).
Also shown as a meme in `Dg_gzVQxP4D` ("Game over 👀", 25.7 s).

### What you learn
How the 3D-cartoon (Roblox-style) story videos are made, and the workflow Milo
shows at the end of the reel.

### What the story looks like (part 1 of the reel)
- A 3D cartoon town. Everyone is out partying. One boy stays home.
- He trains for a job interview at **Bun Town** (wrapping burgers).
  "Fold, fold, tuck, roll. Four seconds. Too slow."
- At the interview the manager's burger is already wrapped. So are his clipboard
  and his tie. "He was impressed. I could tell."
- One question: "Can you cook a burger?" The boy never cooked a burger.
  "I did not get the job. The letter said: Thank you for wrapping my tie."
- Next night: he learns to cook. "200 burgers before breakfast."
  "You are hired," he said. "When can you start?"
- **Look**: cutout of the creator's head top-right; yellow word-by-word
  captions at the bottom; new shot every 2–3 s.

### The workflow (part 2 of the reel + `Dg_gzVQxP4D`)
1. Open **ChatGPT** on your phone.
2. Paste the **prompt that Milo pins in his comment** (the sheet shows a prompt
   that starts "Write one original, ready-to-paste Seedance 2 part 2 prompt for
   ..." and asks for a story in parts).
   - If you have no pinned prompt: ask for a story in the same structure:
     a town, a character who does not fit, a repeated problem, a job interview,
     a twist, a short ending. (Extra: this is the story shape the video uses.)
3. **Copy** the result.
4. Open **CapCut** -> **AI Lab**.
5. **Paste** the prompt in the box.
6. Select the model **Seedance 2.0**.
7. Tap **Generate**. Wait **a few minutes**.
8. The clip comes out (in the meme reel `Dg_gzVQxP4D`, the prompt created:
   "When you cry, tears turn into gold").
9. Do the finish: add **auto captions** (white words, current word yellow)
   and the **creator cut-out** in the corner (if you want that style).
10. Post it. (Milo's CTA: comment CAPCUT for a Pro discount.)

### Flowchart
```
ChatGPT: paste pinned prompt (or ask for the story shape)
      -> copy the answer
      -> CapCut -> AI Lab -> paste prompt
      -> model Seedance 2.0 -> Generate
      -> wait a few minutes -> clip
      -> auto captions (yellow active word) + face cut-out
      -> post
```

### Check
- The story has a start, a repeated joke, a twist, a short end.
- Captions are one or two words at a time, bottom of the safe zone.
- Each shot shows the action the words talk about.
- The clip is 9:16.

### Common mistakes
- One long prompt with a whole novel. Ask for part 1, then part 2, ...
  (the prompt on screen says "part 2").
- Skipping the wait. Generation takes minutes.
- No caption timing check; fix words the AI got wrong.

### App note
ChatGPT and CapCut AI Lab / Seedance are outside this app. The captions and
the cut rhythm can be written by this app (`apply_captions_to_draft` with
`word_by_word=True` and `highlight_color_hex` yellow), but the AI generation
step is not a draft op.

---

## 6. Text animation + sound pairs

Source: `Dg1PJ0zRONv` (13.5 s, "Use this text animation with this sound"),
`Dglh7klJIkX` (16.9 s, "FREE GAME 👀🤝"), `DgGo4ScuQww` (22.1 s,
"ANIMATION & SOUND PAIRINGS", #capcutambassador).

### What you learn
The same combo idea as Tutorial 2, but with **text animations** instead of
transitions.

### The 11 text-animation pairs from the channel
| # | Text animation | Sound | Reel |
|---|---|---|---|
| 1 | Scroll View | "KANT app scroll soun…" | `Dg1PJ0zRONv` |
| 2 | Random Typewriter | Apple Phone Typing Sound | `Dg1PJ0zRONv`, `Dglh7klJIkX` |
| 3 | Slide Left | "Fuwa: short wind nois…" | `Dg1PJ0zRONv` |
| 4 | Squeeze | "[Raw recording] The grip o…" | `Dglh7klJIkX` |
| 5 | Stretch In | "Monitor character display …" | `Dglh7klJIkX` |
| 6 | Flicker | "Glitch sound that matches…" | `Dglh7klJIkX` |
| 7 | Scribble | "writing sound (pencil)(892020)" | `DgGo4ScuQww` |
| 8 | Typing | "Realistic sound effects for typing on keyboards" | `DgGo4ScuQww` |
| 9 | Shutter | "click (camera shutter sound 8 burst shots)(1111058)" | `DgGo4ScuQww` |
| 10 | card "ABC1234" (name unreadable) | "Magic reveal" | `DgGo4ScuQww` |
| 11 | Random Typewriter / Squeeze / Stretch In (Mattt-style) | typing / squeeze / monitor | see `mattt-*` presets |

### Steps in CapCut (as shown)
1. Type your word as a text layer.
2. Tap the text -> **Animation** -> **In** (intro).
3. Pick the animation card (the card shows a preview "ABC123" and the name).
4. Search the **sound** by its name in the sound library -> tap `+`.
5. Put the sound at the **same start time** as the text.
6. Play it. The word should finish arriving exactly when the sound finishes.
7. For a "pairings" reel: do 4 of them, one after another, each about 2 s:
   header "Use this text animation / With this" -> demo word.

### Flowchart
```
text layer -> Animation -> In -> pick card
      -> sound library -> search sound -> + at same start time
      -> demo the word
      -> next pair
```

### Check
- The animation and the sound start together.
- The typing / scribble sound stops when the last letter lands.
- The word holds on screen for at least 0.5 s after it arrives (extra).

### Common mistakes
- Picking a sound that is longer than the animation (trim the tail).
- Using two glitch sounds on one word.
- Text placed over the eyes or in the bottom danger band (see Tutorial 1).

### App note
`Random Typewriter`, `Slide Left`, `Glitch`, `Typewriter`, `Pop Out`, `Fade In`
and others are real app text intros (`capcut_catalog.resolve_text_intro`).
`Scribble`, `Flicker`, `Stretch In`, `Squeeze`, `Scroll View`, `Pull in` are
not in the app's text intro tables checked. The `milo-typewriter-pop` and
`milo-scribble-notes` presets cover the two that map cleanly.

---

## 7. Match a look to a clip: "Use this / For this"

Source: `Dgy12y7xAr4` (13.8 s, "You must try these!") and `DgymYy9RDa8`
(14.2 s, "New ones! Save for later", 268 likes).

### What you learn
How to talk about a look: a small "Use this" reference photo and a tall "For
this" result photo, pointed at with the hands. No asset name, no sound, only
"Use this for this." The reels do not show which tool makes the pairs.
**Treat the method as a colour/mood match, not a named effect.**

### The pairs in the two reels
| Pair | Use this (reference) | For this (result) |
|---|---|---|
| 1 | Night tower, teal + red lights | Night city with bridge, teal + orange reflections |
| 2 | Man in a hat, sepia portrait | Golden grass field under a grey sky (`Dgy12y7xAr4`) / field under blue sky (`DgymYy9RDa8`) |
| 3 | Girl portrait on blue | Street with red umbrella, grey building (`Dgy12y7xAr4`) / Golden Gate bridge red + teal -> warm orange bedroom (`DgymYy9RDa8`) |
| 4 | Palm tree at orange-pink sunset | Clean dusk palm silhouette (`Dgy12y7xAr4`) / Yellow-top girl on blue -> night street with lamp (`DgymYy9RDa8`) |
| 5 | Woman in mustard top on blue | Cosy warm checkered room (`Dgy12y7xAr4`) / Orange-top woman on teal -> sparkling water (`DgymYy9RDa8`) |

### Steps to copy the idea
1. Pick a clip that has the "Use this" mood (same light, same colours).
2. Pick the colours that make the mood: one warm + one cool colour is the
   pattern in most pairs.
3. Grade or filter your clip until its colours match the "For this" photo.
4. Show both side by side: small reference left, tall result right.
5. Speak one line only: "Use this for this."

### Check
- The two photos share a colour family (warm + teal, or warm + orange).
- The result looks like the same "world" as the reference.
- No name, no sound in the pair.

### Common mistakes
- Copying the photo content instead of the colour/mood.
- Adding a sound to a photo pair. The reel has none.

### App note
No app preset was made for these two reels because no asset name is shown.
Use a caption preset + a colour filter of your choice if you want to recreate
the look in CapCut (guess: any warm/teal filter).

---

## Quick reference

- All 69 pairs with exact on-screen names: `CHANNEL_CUTSWITHMILO_NOTES.md` §4.
- 8 ready presets: `edit_presets.json` -> `milo-shutter-snap`, `milo-glitch-flash`,
  `milo-typewriter-pop`, `milo-scribble-notes`, `milo-cursor-click`,
  `milo-splash-slosh`, `milo-paper-flip`, `milo-portal-burst`.
- The channel's one-line prompt for comments: **"Comment EDIT"**.
