# @viewcci — Instagram Notes for Editing Skills

Source: https://www.instagram.com/viewcci/
Read on: December 12, 2026.
Account: "Viewcci | Short-Form Tips", 31.1K Instagram followers, 77K Facebook followers.
They edit short vertical videos for businesses, mostly Reels, TikTok and Shorts.

This file holds what the account teaches, turned into skills we can build in Youvilizer.

---

## 1. What I could read, and what I could not

| I could read | How |
|---|---|
| Profile text and bio | public profile page |
| Every reel caption and hashtag | reel pages and the Facebook mirror |
| The music used in each reel | audio link on each reel |
| Comment replies, which show the "magic word" | reel comment list |
| Post dates and view counts | profile and Facebook video list |

| I could not read | Why |
|---|---|
| The font names on the three font reels | I downloaded the reels with yt-dlp and read the names on the frames (see `FONT_TEMPLATES_VIEWCCI.md`) |
| The sound effect names shown inside the video | the names are drawn on the frames, and I did not download those reels |
| The DM lists behind "comment FONTS / SFX / SONGS" | they send them by direct message only |
| Any text that appears only on screen | no captions file exists for these reels |

**So:** the *principles* below are theirs, quoted from the captions.
The *exact font names* of the three font reels are now read from the frames. They live in `font_templates.json`, 12 pairs in total.
The *sound names* are still unknown. Where the sound section gives a name, it is "our pick".

If you want their exact lists, you must comment the word on the reel and read the DM. That is their funnel, not a hidden trick.

---

## 2. What the account is really about

They teach **short vertical video rhythm**, not a software.

Three ideas repeat in almost every reel:

1. A cut, a text, or a move must be **heard**, not only seen. Sound lands with the change.
2. Text must stay **inside the safe zone**, or the app buttons cover it.
3. The video must keep the viewer **from one moment to the next**. Editing serves watching time.

Software is secondary. They use CapCut, the Edits app, Captions by Mirage (an ad), and their own presets.

---

## 3. Reel-by-reel evidence

Times are the post dates. "Skill" is what we can copy.

### 3.1 Font pairing reels (4 reels)

Posts: `DeVKbIFOOy0` (Oct 10), `DgrpXttuK_1` (Dec 8), `Dg1PeiHuiSB` (Dec 11), and a Facebook mirror copy.
Caption wording: *"Comment FONTS for the full list / for more pairs!"*
Hashtags: `#fonts #edits #videoediting #contentcreator`.
View counts: 132K, 155K, 100K, 22.6K. This is their best performing topic.

What the format shows: a split screen of **two text styles that work together** — one display line and one support line. The value is not one font. It is the **pair**.

**Skill: FONT-PAIR-01 — one loud, one quiet.**
The rule that makes their pairs work:

- Line 1 (the hook) uses a **heavy display font**, all caps, tight line spacing, big size.
- Line 2 (the support or subtitle) uses a **plain neutral font**, normal case, smaller, thinner.
- The two fonts must **look different in width and weight**. If both are heavy, the pair fails.
- The pair stays for the whole video. No third font.

**The 12 real pairs, read from the frames** (full detail in `FONT_TEMPLATES_VIEWCCI.md`):

| Reel | Pairs as shown |
|---|---|
| `DeVKbIFOOy0` | MODERN + Contane · DrukWide + Helvetica · Optimes + Alego · Vanguard + Athelas |
| `DgrpXttuK_1` | ELEGANT + Symphony Pro · EPIC PRO + Arial · Abrame + Impact · recoleta + BERTHOLD |
| `Dg1PeiHuiSB` | VOGUE + Contane · Montserrat + True Fate · Futura + Manis · ELEGANT + IMPACT |

The four rules behind all 12:

1. One heavy font, one light font. They never have the same weight.
2. If both are heavy, the widths must differ (pair 12 only).
3. The script or italic is always the support line, never the hook.
4. The hook is caps; the support line is normal case, 20 to 30 % smaller.

The app already supports a **main font** and a **highlight font** (`override_font_path`, `highlight_font_path`), so a pair can run today. `font_templates.py` turns each pair into those two paths.

### 3.2 Safe zone reels (2 reels)

Posts: `DgyoIJfObO4` (Dec 10), `Dgj1LM8OrlI` (Dec 5).
Caption: *"Keep your captions and on-screen text inside the safe zone so buttons and descriptions never cover them. It's a simple video editing tip that makes your short-form videos look clean and easy to read on any phone."*
Magic words: "ZONE" (free template) and "SAFE" (free overlay).

**Skill: SAFE-01 — text goes inside the box.**
For a 1080×1920 vertical video the platform covers these parts:

```
┌──────────────────────────┐
│  top 250 px  → TIME/BACK │  keep clear
├──────────────────────────┤
│                          │
│      SAFE TEXT AREA      │  y from -0.55 to +0.25
│      x from -0.75 to     │  (our transform units)
│           +0.75          │
│                          │
├──────────────────────────┤
│  bottom 480 px → CAPTION,│  keep clear
│  USER, BUTTONS, MUSIC    │
└──────────────────────────┘
```

Practical numbers for us:

- Bottom limit: no text below **y = -0.55** in CapCut transform units (the app's caption presets already sit near y = -0.5 to -0.62; `-0.62` is **too low** for Instagram and TikTok).
- Top limit: no text above **y = +0.6**.
- Side limit: keep **90 px** of margin each side for the like and share buttons.
- Captions with a background box need the box inside the same limits, not only the letters.

### 3.3 Sound effect reels (3 reels)

Posts: `De5IMx_OYho` (Oct 24), `DgwmzmMAuJ8y` (Dec 10), plus a Facebook copy with 27.5K views.
Caption: *"A good transition only feels smooth when the sound lands with it. Pairing the right sound effect with your cut makes the whole edit feel cleaner and keeps people watching right through the switch."*
Magic word: "SFX".

**Skill: SFX-CUT-01 — every move gets one sound.**
Their rule, restated for us:

- A **cut with a transition** → one whoosh on the transition, timed to the **end** of the move, not the start.
- A **text that pops in** → one pop, on the frame it lands.
- A **zoom** → one soft rise on the zoom start.
- A **key line revealed** → one click.
- **Nothing else** gets a sound. Sound marks an action, never a spoken word.

This is already how `sfx_planner.py` thinks (`DEFAULT_SFX_MAP`, `move-peak` offsets, `SPEECH_SAFE_SUBSTITUTES`), so the account and our engine agree. Our gap is **the transition sound timing** and the **volume of the transition bed**.

### 3.4 Music by video type (2 reels)

Posts: `DgkABQZu4mp` (Dec 5, 11K likes), `DghPF1zOOTj` (Dec 4).
Caption: *"The most used sounds in four types of video: informational, challenge, motivation, and deep."*
Magic word: "SONGS". Comments name tracks such as "Ylang Ylang" and Crystal Castles, so the picks are **real songs**, not sound effects.

**Skill: MUSIC-TYPE-01 — pick the track from the job, not from taste.**

| Video type | What the track must do | Our tone profile | Our sound count |
|---|---|---|---|
| Informational | steady pulse, no big drops, room for the voice | `Clean` | 2 per 30 s |
| Challenge | fast, punchy, clear beat to cut on | `Bold` | 4 per 30 s |
| Motivation | build, then lift; drop lands on the turn | `Playful` | 5 per 30 s |
| Deep / story | slow, sparse, almost no beat | `Tender` | 0 per 30 s |

The app already has these four profiles in `TONE_PROFILES`. What it does not have: a **link between the tone and the music file**. Today the user picks the music by ear. A music folder tagged by mood fixes this (see §3.6, item 6).

### 3.5 Animation per section (1 reel, Facebook)

Post: Facebook `1177020758330339`, Nov 2, 43K views.
Title: *"The best animations to use for each section of your video."*

**Skill: ANIM-SECTION-01 — the animation changes with the job of the section.**

```
HOOK (0-3 s)      → the loudest move: slam in, scale pop, hard zoom
CONTEXT (3-10 s)  → simple rise or fade, nothing that distracts
POINTS (10-40 s)  → pop on keywords only, small moves
PAYOFF            → one big move, the same one as the hook
LAST FRAME        → text stays, no exit animation
```

Rule of thumb: **one big animation per 5 seconds maximum.** If every section moves, none of them do.

### 3.6 The 13-item AI asset pack (1 reel, very useful)

Post: `DgZKa8cOf8G` (Dec 10). Caption lists 13 folders and rules for editing with an AI tool. This is the most directly useful post for us.

1. **Videos you love** — 10 to 20 clips that show the look you want.
2. **Videos that are bad** — 3 to 5 clips, marked "never do this".
3. **Why** — one short sentence per clip ("fast cuts", "clean fonts"). No contradictions.
4. **B-roll folder** — hands typing, city shots, walking.
5. **SFX folder** — whooshes, pops, dings, clicks, with clear names like `whoosh_fast`. They say AI-generated sounds are bad, so import real ones.
6. **Music folder** — sorted by mood: hype, sad, story.
7. **Caption style** — font, colour, size, position. One screenshot.
8. **Brand stuff** — logo, colour palette.
9. **Prompts** — short and exact.
10. **Rules** — "cut every 2 seconds", "no dead air", "zoom on punchlines".
11. **Before and after** — raw and edited version of one clip.
12. **Hook examples** — text hook inspiration.
13. **Pro tip** — look at their other videos to find assets.

**Skill: ASSET-PACK-01 — a named, typed folder beats a prompt.**

This is a feature, not a note. The app has `presets/` (5 JSON presets) and a `Ref Studio`. It has **no single "style pack" folder** that holds reference clips, good and bad examples, rules, brand and caption style together.

### 3.7 Transitions (2 reels)

Posts: `DgeD2eWA9OR` (Dec 2), Facebook `1419884676891707` (38.4K views).
Caption: *"The right transition can make your video feel smooth and keep people watching from one clip to the next."*

**Skill: TRANS-01 — one transition, used again.**
Pick **one** transition for the whole video, plus **one** for the hook only. Moving between shots should not surprise the viewer. Surprise costs watching time.

### 3.8 Retention and formats (3 reels, strategy not editing)

- `DeXnbhxurWk`: *"Your hook isn't the problem. It's what comes right after."* Give the answer late, not at once, or people leave the moment they get it.
- `Dgo0Y9aufgV`: read the retention graph **against the length**. A dip at 3 s means something different in a 7 s loop than in a 60 s video.
- `DgbgGsEgxZ4` / Facebook `1043572958790242`: some formats bring **views**, others bring **followers**. Plan both.

**Skill: RET-01 — judge the edit by the drop point, not by the look.**
After a build, the app can read the cut and caption density and say where a viewer is likely to drop (longest stretch with no change, late payoff). The app has `list_draft_timeline_events`, so the data is there.

---

## 4. What we already do, and what is missing

| Skill from @viewcci | App today | Gap |
|---|---|---|
| Two-font pair | `CAPTION_PRESETS` has main + highlight font | no **pair** concept; no rule that stops two heavy fonts |
| Safe zone | partial (`safe` mentions in `studio_preview.py`, `capcut_studio_dock.py`) | no hard clamp on caption y; presets at y = -0.62 go under the Instagram buttons |
| Sound on every move | `sfx_planner.py`, `DEFAULT_SFX_MAP`, 320 CC0 sounds | transition sound timing is set, volume of the transition bed is not tuned per platform |
| Music by video type | `TONE_PROFILES` (Tender / Clean / Casual / Bold / Playful) | no music folder sorted by mood |
| Animation per section | keyframe engine, `kf_anim` per preset | no section-aware rule (hook vs body vs payoff) |
| One transition, reused | `add_transition` recipe action | no "lock one transition for the video" guard |
| 13-item style pack | `presets/`, Ref Studio | no single style-pack folder with good/bad references and rules |
| Retention check | `list_draft_timeline_events` | no report of the longest dead stretch |

---

## 5. Build order (small, testable steps)

```
STEP 1  Safe-zone clamp            (~40 lines)   no new UI
        clamp caption y to [-0.55, +0.60] and x to +-0.75 inside
        apply_captions_to_draft(); log every clamped cue.

STEP 2  Font pairs                 (~60 lines)   one combo box
        DONE as data: font_templates.json + font_templates.py (12 pairs).
        Still open: a combo box in the dock, and pass both paths to
        apply_captions_to_draft() from one pick.

STEP 3  Mood-tagged music folder   (~30 lines)   folder convention
        music/hype, music/sad, music/story; map tone -> folder.

STEP 4  One transition per video   (~25 lines)   a guard in the recipe
        refuse a second different transition unless force=True.

STEP 5  Dead-stretch report        (~50 lines)   text output only
        longest gap with no cut, no caption, no keyframe; warn above 4 s.

STEP 6  Style pack folder         (bigger)      later
        folder per style: refs/, good/, bad/, rules.md, brand/, caption.png
```

Steps 1 to 4 are pure wins with no schema risk. Step 5 needs no draft write. Step 6 changes the app's data model, so do it last.

---

## 6. The rules to keep, in one page

1. One loud font, one quiet font. Same pair for the whole video.
2. Text inside the safe zone, always. Bottom limit y = -0.55.
3. Every move gets one sound, on the frame the move lands.
4. No sound on a spoken word. Sound marks an action.
5. Pick the music by the video's job: info, challenge, motivation, deep.
6. One transition for the video, one for the hook.
7. One big animation per 5 seconds at most.
8. The hook moves the most; the body moves the least.
9. Name every asset. A clear folder beats a clever prompt.
10. Judge the edit by where people drop, not by how it looks to you.

---

## 7. Unknowns (do not guess these)

| Unknown | How to get it |
|---|---|
| Their font list beyond the 12 pairs shown on screen | comment "FONTS", read the DM |
| Their exact SFX names | comment "SFX", read the DM |
| Their exact song list | comment "SONGS", read the DM |
| The safe-zone template they give away | comment "ZONE" or "SAFE" |
| What the on-screen text says in each reel | watch the reel; I cannot |

Do not write their lists into the app as if they were facts. If you get a DM list, add it as a **preset** with a source note.

---

## 8. Sources

- Profile: https://www.instagram.com/viewcci/
- Font reels: https://www.instagram.com/reel/DeVKbIFOOy0/ · https://www.instagram.com/p/DgrpXttuK_1 · https://www.instagram.com/reel/Dg1PeiHuiSB/
- SFX reels: https://www.instagram.com/reel/De5IMx_OYho/ · https://www.instagram.com/reel/DgwzmMAuJ8y/
- Songs by type: https://www.instagram.com/p/DgkABQZu4mp · https://www.instagram.com/reel/DghPF1zOOTj/
- Safe zone: https://www.instagram.com/reel/DgyoIJfObO4/ · https://www.instagram.com/reel/Dgj1LM8OrlI/
- 13-item asset pack: https://www.instagram.com/reel/DgZKa8cOf8G/
- Transitions: https://www.instagram.com/reel/DgeD2eWA9OR/
- Animations per section: https://www.facebook.com/61551043765684/videos/1177020758330339/
- Retention: https://www.instagram.com/p/DeXnbhxurWk · https://www.instagram.com/reel/Dgo0Y9aufgV/
- Font templates for this account: `FONT_TEMPLATES_VIEWCCI.md`, `font_templates.json`, `font_templates.py`
- App side: `capcut_draft_ops.py` (`CAPTION_PRESETS`, `apply_captions_to_draft`), `sfx_planner.py` (`DEFAULT_SFX_MAP`, `TONE_PROFILES`), `agents/skills/tscaps-editor/references/sound.md`.
