# Channel Style Notes — jerms.mp4 · matttclipz · cutswithadriana

Notes for the three accounts you named, plus the "one pick does everything" preset
system that came out of this work.

Read this with `edit_presets.json` and `edit_presets.py` open.

Zoom + editing tips from **@sharad_chauhann**: see `CHANNEL_SHARAD_CHAUHAN_NOTES.md`.

CapCut effect/transition + sound combos from **@cutswithmilo**: see `CHANNEL_CUTSWITHMILO_NOTES.md` and `CUTSWITHMILO_TUTORIALS.md` (8 new `milo-*` presets).

Viral Hindi reels CapCut tutorials from **@ShaileshTutorials**: see `CHANNEL_SHAILESH_NOTES.md` and `SHAILESH_CAPCUT_TUTORIALS.md` (machine plans in `shailesh_tutorials.json`).

---

## 1. What works now

Your cookies file is saved as `cookies.txt` in the app root. With it a **single post**
downloads fine:

```bash
yt-dlp --cookies cookies.txt https://www.instagram.com/reel/<code>/
```

Instagram still refuses a **whole profile list**. The web profile endpoint answers
`429` (too many requests), and yt-dlp's profile reader stays "broken". So the way in
is one reel link at a time, or the mp4 files themselves.

Tries and answers (13 Dec 2026):

| # | Try | Answer |
|---|---|---|
| 1 | `yt-dlp` on a profile, no login | `Unable to extract data` |
| 2 | `curl` the profile page | login wall, 0 hits for `"video_url"` |
| 3 | Chrome / Edge cookie read | `Could not copy …` / `Failed to decrypt with DPAPI` |
| 4 | `instaloader` on a profile | `Fetching Post metadata failed` |
| 5 | `smorand/mcp-instagram` repo | it wraps yt-dlp + instaloader, the same two that fail; also needs Python 3.13, this PC has 3.12 |
| 6 | `yt-dlp --cookies cookies.txt` on one reel | **works**, video downloaded |
| 7 | `web_profile_info` with cookies | `429` |

---

## 2. @matttclipz — read from 6 real reels

Six reels downloaded and read frame by frame. Uploader shows as "Matt", a talking
head in front of a shelf, with CapCut screen recordings and asset names on screen.

| Reel | Length | What is on screen |
|---|---|---|
| `Dg02YB1ofTh` | 10.2 s | "With this / Use this" split. CapCut text animation panel: **Random Typewriter**, **Squeeze**, **Stretch In**. Sound shown: **Apple Phone Typing Sound**. A big white word "Text" zooms over the face. |
| `Dg3eCdsoqzN` | 12.0 s | Same list on a red background: **Stretch In**, **Squeeze**, **Random Typewriter** + **Apple Phone Typing Sound**. |
| `Dg1kDPzIzQA` | 9.8 s | CapCut effects: **Burned Portal** with sound **Explosion**; **Glitter Spread** with sound **Kirarin glitter star Q**; **Cursor Swipe** with sound **swish_whoosh (large)**. |
| `DgOuZ2YId37` | 5.2 s | Caption style: white bold text, heavy black stroke, **top third**, full sentence held static: "POV: it's 7:03 AM and you already ran out of Claude credits…". |
| `DgHd6KWIDKu` | 8.3 s | Talking head, joke subtitle at the bottom, normal sentence case. |
| `DgLxbO4Sgq1` | 6.0 s | No text. Camera shake gag, thumb over the lens. |

### The rules this channel shows
1. **Text + sound are one pair, not two steps.** Every text animation has its own
   sound shown next to it: typewriter → typing sound, glitter → glitter sound,
   swipe → whoosh. Pick the pair, not the animation alone.
2. **The hook is a list.** One reel holds 3 to 4 pairs, each held about 2 s.
3. **The animation names are CapCut's own.** They match what the app can write.
4. **The POV caption sits in the top third** and does not animate. The story text
   moves, the caption stays.
5. **Sound length = text length.** The typing sound stops when the words stop.

### What the app can and cannot copy
| CapCut name | In this app | Preset |
|---|---|---|
| Random Typewriter / Typewriter | yes, `TextIntro.随机打字机` / `打字机` | `mattt-pov-typewriter` |
| Stretch In | yes, "Stretch" = `TextIntro.弹性伸缩_II` | `mattt-stretch-snap` |
| Squeeze | **no** such free intro; nearest is "Pop Out" | — |
| Burned Portal (effect) | no such effect; nearest transition `Lightflow_Scan` | `mattt-portal-boom` |
| Glitter Spread (effect) | no such effect; nearest transition `Hot_Shimmers` | `mattt-glitter-cut` |
| Cursor Swipe (effect) | no such effect; nearest transition `Swipe_Left` | `mattt-cursor-swipe` |
| Apple Phone Typing Sound | not in the kit; nearest `keyboard-typing-quick-*` | `mattt-pov-typewriter` |
| Kirarin glitter star Q | nearest `shimmer-*-sparkle` | `mattt-glitter-cut` |
| swish_whoosh (large) | nearest `whoosh-fast-medium` / `swish-hard` | `mattt-cursor-swipe` |
| Explosion | nearest `boom-hit-strong`, `cinematic-slam-massive` | `mattt-portal-boom` |

---

## 3. @jerms.mp4 and @cutswithadriana — still open

The profile list is blocked (`429`), so I have **no video from these two yet**.
I will not guess their style. Send 2 or 3 reel links for each and I read them the
same way (frames + sound + on-screen names).

---

## 4. The recipe grid (fill this when we get the videos)

| Field | What to write | Why it matters |
|---|---|---|
| Hook text | the first 3 words on screen | the hook decides if the reel is watched |
| Font pair | hook font + support font | the look of the channel |
| Text animation | CapCut intro name, e.g. `Random Typewriter` | exact name = exact copy |
| Text position | y value, -0.52 = lower third, +0.60 = upper third | safe zone |
| Transition | CapCut name, e.g. `Zoom_Transition` | one name per channel style |
| Transition length | ms | under 350 ms reads as a cut, over reads as a fade |
| SFX on cut | whoosh / impact / click / swish | the "hit" the ear hears |
| SFX on hook | riser / boom / impact | the build into the hook |
| Music | tempo and mood | the SFX must sit under it |
| Caption density | 1 word / 2-3 words / full line | the reading speed |

Frame recipe that worked:

```bash
ffmpeg -i x.mp4 -vf "fps=2,crop=iw:ih*0.34:0:ih*0.06,scale=560:-1,tile=3x4" -frames:v 2 out_%d.jpg
```

---

## 5. The 13 presets

One preset applies four layers at once: **caption look + text animation +
CapCut transition + SFX**.

```
 pick "mattt-pov-typewriter"
        │
        ├─ captions ──► TS Pop Bold, white + black stroke, y +0.62 (top third)
        │               native intro "Random Typewriter"
        │               font pair montserrat-truefate
        │
        ├─ transition ► hard cut
        │
        └─ SFX ───────► keyboard typing on start, quick typing on each cut
```

| Preset | Text look | Transition | Sound |
|---|---|---|---|
| `viral-hook-punch` | TS Pop Bold + Druk/Helvetica, word by word | `Zoom_Transition` 300 ms | whoosh on cut, impact on start |
| `flash-cut-hype` | Hormozi Yellow + Epic Pro/Arial, snap-in | `White_Flash` 160 ms | light impact, 808, faller |
| `clean-explainer` | Clean Pill Box + Montserrat pair | hard cut | soft click on cut |
| `cinematic-serif` | TS: Margo + Vogue/Contane | `Film_Burn` 420 ms every 2nd cut | slam, shimmer, soft faller |
| `velocity-beat` | TS: Nova + Futura/Manis | `Whip_Tear` 220 ms | swish, riser, boom drop |
| `glitch-tech` | Neon Cyan + Optimes/Alego | `Signal_Glitch_2` 260 ms | glitch on cut |
| `memory-soft` | TS: Yuki + Elegant/Symphony | `Dreamy_Bubbles` 500 ms | shimmer, pop, sparkle |
| `luxury-slow` | TS: Rhea + Recoleta/Berthold | `Zoom_to_Change` 480 ms | slow whoosh, riser, sting |
| `mattt-pov-typewriter` | white POV text top third + **Random Typewriter** | hard cut | typing sound on start and cuts |
| `mattt-stretch-snap` | big word + **Stretch** intro | `Snap_Zoom` 180 ms | pop-in, swish |
| `mattt-portal-boom` | TS: Ezra + Epic Pro/Arial | `Lightflow_Scan` 380 ms | boom, cinematic slam |
| `mattt-glitter-cut` | TS: Rhea + Vogue/Contane | `Hot_Shimmers` 320 ms | glitter sparkle |
| `mattt-cursor-swipe` | Clean Pill Box + Montserrat | `Swipe_Left` 240 ms | whoosh / swish |

Each preset also carries a `trap` line: the one mistake that kills that style.

---

## 6. How to use it

Run from the app root, with the app python:

```bash
.venv/Scripts/python.exe edit_presets.py                                   # list the 13 presets
.venv/Scripts/python.exe edit_presets.py --check                           # check every name against the app
.venv/Scripts/python.exe edit_presets.py --plan mattt-pov-typewriter --draft output/draft
.venv/Scripts/python.exe edit_presets.py --apply mattt-pov-typewriter --draft output/draft --srt captions.srt
```

In code, one call:

```python
from edit_presets import apply_preset
apply_preset(Path("output/draft"), "mattt-stretch-snap", srt=Path("captions.srt"))
```

The caption step needs text. Give it `--srt` or `cues=`. Without text the
transition and the SFX still apply, and the report says captions were skipped.

---

## 7. What I checked, and what I did not

Checked:
* `--check` → **13 presets, 0 problems.** Every caption preset, font template,
  transition, text intro name and sound id exists in the app.
* All 5 matttclipz presets applied on a **test draft I built myself** (3 clips, 6 s).
  Result: 2 caption segments, 2 transitions, 3 to 4 SFX parts, and the text intro
  written into the draft.

Not checked:
* I did not open a real CapCut project, so I did not see it render.
* I did not read @jerms.mp4 or @cutswithadriana (profile list blocked).
* 6 of the 12 font pairs still fall back to the nearest shipped font.

---

## 8. To finish the job

Send: 2 or 3 reel links each for @jerms.mp4 and @cutswithadriana. One link at a time
is enough. Then §3 gets a real table, and the closest preset becomes that channel's
default.
