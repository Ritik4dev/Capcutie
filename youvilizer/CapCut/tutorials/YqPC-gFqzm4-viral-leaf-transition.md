# Viral Leaf Transition — CapCut (mobile)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/YqPC-gFqzm4 |
| **Channel** | [@Reelmastery-4K](https://www.youtube.com/@Reelmastery-4K/shorts) |
| **Video ID** | `YqPC-gFqzm4` |
| **Length** | 0:38 |
| **Difficulty** | Easy–Medium (1 chroma key + 8 keyframes) |
| **Local file** | `CapCut/_raw/YqPC-gFqzm4.webm` |
| **Frame sheet** | `CapCut/_frames/YqPC-gFqzm4/sheet_01.jpg` |

## What the effect is

A green leaf lying on a gravel floor wipes the shot away. The leaf is keyed out with
**Chroma key**, so everything the leaf covers becomes see-through and reveals a second
clip (a misty mountain lake) that sits on the track underneath. As the leaf grows and
drifts, it "opens" the landscape underneath — the classic leaf/paper reveal.

## Assets you need

1. **Foreground clip** — hand-held shot of a green leaf on a textured surface (gravel,
   sand, paper). Green must be clean and evenly lit; no green in the surface itself.
2. **Background clip** — the shot you reveal (misty mountains, sky, any b-roll).

## Timeline blueprint

| Track | Item | Content | Notes |
|---|---|---|---|
| Main | Clip 1 | Background (mountains) | Stays visible for the whole edit |
| Overlay 1 | Clip 2 | Leaf-on-gravel shot | Needs Chroma key; scaled up over time |

## Step-by-step (what happens on screen)

1. **Start** — open CapCut mobile → **New project** → pick the leaf clip first, then add
   the mountain clip as the second item.
2. **Main** — the mountain clip is pushed to the **main track** (long-press → *Main track*),
   so it acts as the base layer.
3. **Name** — tap the leaf clip and give it a clear name in the clip menu (the creator
   names his layers here so the two similar clips never get mixed up).
4. **And** — pull the leaf clip **above** the mountain clip: select it → **Overlay** →
   *Add as overlay* (or long-press → *Move to overlay*). It now renders on top.
5. **Duplicate** — duplicate the leaf overlay. The duplicate is used later as the second
   half of the wipe so the motion continues seamlessly after the first keyframe pass.
6. **Chroma key** — select the leaf overlay → bottom toolbar → **Cutout** → **Chroma key**.
   Drag the **key colour picker** onto the green leaf, then raise **Intensity** until the
   leaf turns fully transparent and only the gravel remains. Keep **Shadow** low so the
   edge does not darken.
7. **The Transva[l]** (transition) — the keyed leaf now acts as the transition object:
   whatever the leaf covered shows the mountains underneath.
8. **Become / Frames** — add **keyframes** on the leaf overlay (the ◆ diamond on the right
   of the playhead):
   - at the start: leaf small, sitting in frame;
   - midway: leaf scaled up and rotated slightly, drifting across frame;
   - at the end: leaf pushed off-screen so the mountain clip is fully revealed.
   Scale + Rotation + Position are animated together, which is what makes the wipe feel
   physical instead of a plain zoom.
9. **In** — check that the mountain clip's in-point lines up with the moment the leaf
   starts covering the frame, so no black gap shows at the hand-off.
10. **That's it / The End** — playback the last 2 s: the leaf should exit frame and leave
    the mountains clean.

## Settings seen on screen

| Panel | Control | Value |
|---|---|---|
| Project | Resolution / FPS | 1080p / 30 fps |
| Overlay clip | Duration | ~5.0 s |
| Cutout → Chroma key | Key colour | sampled from the leaf (magenta/pink marker) |
| Cutout → Chroma key | Intensity | high (leaf fully transparent) |
| Cutout → Chroma key | Shadow | low |
| Keyframes | Animated props | Scale, Rotation, Position |

## Why it works

- The reveal is driven by a **real object**, not a mask shape, so edges look organic.
- Two layers only — it renders in seconds and exports cleanly on a phone.
- The leaf's own shadow keeps the composite grounded; do not key the shadow out.

## Common mistakes

- Green spill on the gravel → the key eats the surface too. Re-shoot with softer light or
  lower **Intensity** and use **Shadow** to keep depth.
- Forgetting to move the leaf clip to **Overlay** — on the main track it simply cuts the
  background instead of revealing it.
- Keyframing Scale only → the leaf "pumps" in place. Add rotation/drift for a real wipe.

> Analysis based on the frames of the short (the clip is Hindi-narrated with burned-in
> English step captions). Where the frames did not show a value, the standard CapCut
> default is stated.
