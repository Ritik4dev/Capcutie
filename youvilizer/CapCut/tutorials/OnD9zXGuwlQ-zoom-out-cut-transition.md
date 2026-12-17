# Zoom Out Cut Transition

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/OnD9zXGuwlQ · **1:54** |
| **Files** | `_raw/OnD9zXGuwlQ.*` · `_frames/OnD9zXGuwlQ/sheet_1.jpg` · `_meta/ocr/OnD9zXGuwlQ.txt` |

## What it does
Slides of AI-art stills move toward the viewer: each one starts **zoomed in** and scales out
while the next slides in from behind it — the "zoom-out cut" that makes photo reels feel like
camera moves.

## Flow seen in the frames
1. Home screen (**New video / Edit photo / AutoCut / Collage / Retouch / AI generator / Photo
   tools / Teleprompter / Auto enhance / Space / Auto captions**) — the stills come from an
   image generator (*"Saved to device / Done"* appears before returning to CapCut).
2. **Recents / Stock → Photos** grid → **Add (1)**.
3. Each still is placed as a clip, with the previous one as **Add overlay** so the layers
   overlap (`Main track · Adjust · Filters · Retouch · Video quality · Remove BG`).
4. Clip menu: **Crop · Duplicate · Replace · Adjust · Filters**; **Splice** on the joins.
5. Export header set to **AI UHD**.

## Steps
1. Line up the stills on the timeline, each ~1 s.
2. On each still: **keyframe Scale from 1.3 → 1.0** (zoom out) — or the reverse for zoom in.
3. Offset the next clip so it starts while the previous is still scaling → the cuts feel
   continuous.
4. **Graphs → Ease Out** on every scale keyframe.
5. If the still does not fill 9:16, use **Cover** (or **AI expand**) rather than stretching.

## Numbers
| Setting | Value |
|---|---|
| Clip length | ~1 s |
| Scale | 1.3 → 1.0 |
| Easing | Ease Out |
| Export | AI UHD / 1080p |

## Traps
- Linear scale easing looks mechanical; always change the graph.
- Same direction on every clip becomes monotonous — alternate in/out.
