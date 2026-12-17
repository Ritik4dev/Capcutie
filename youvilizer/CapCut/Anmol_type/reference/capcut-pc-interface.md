# Reference — CapCut PC: interface, settings and the smooth-playback fixes

**Source:** `96BIYLrBEag` "Explained capcut pc in just 30mins" · **0:00–31:38**
(Author's version at time of recording: **6.60**.)

## The four columns
| Column | What it does |
|---|---|
| **Media / import** | drag-and-drop for video, audio and PNG; `Import` for everything else |
| **Player** | the preview; ratio picker sits above it |
| **Timeline** | the edit itself |
| **Inspector** (right) | `Video`, `Text`, `Audio`, `Adjust`, `Animation`, `Effects`, `Export` … |

## Player details
- **Ratio:** `16:9` for YouTube, `9:16` for Reels/Shorts. Changing the ratio does **not** rescale the
  footage — a 16:9 clip inside a 9:16 project must be scaled, and scaling up past native size
  destroys sharpness.
- **Preview quality:** `Full` / `High` / `Medium` / `Low`. Low = smoother playback on a weak PC, soft
  image. The author keeps Low while editing and switches to Full to judge a look.
- **Audio meter on the player:** shows the level of the clip under the playhead, not the mix.
- **Colour oscilloscope** (`≡` menu): the colour spread of the frame. Seldom used, hidden here.
- **`≡ → Guidelines and rulers`:** horizontal/vertical guides plus rulers — the single most useful
  alignment tool for motion graphics (talking-head layout: icons on one rule, captions on another,
  face in the middle). Guides can be **locked** so objects cannot drag them.
- **Full screen** hides the timeline; useful only to judge the frame.

## Timeline tools (left to right)
`Select` · `Split` · `Blade` (cut anywhere the playhead is) · `Left/Right trim` · `Del` ·
`Delete left` / `Delete right` (`Q` cuts right of the playhead, `W` deletes right of the playhead) ·
`Marker` (colour-coded section starts) · `Crop` (a ratio, **not** a mask) · `Mirror` · `Rotate` ·
`Speed` · `Smart cutout`.

## Inspector sections
- **Basic:** `Scale`, `Position` (X/Y, typed values work), `Rotation`, `Opacity`, `Blend`.
  - Blend is where an overlay with a black background becomes a usable element: **Screen** removes
    black, **Multiply** keeps the dark and removes white — the author uses Multiply for grids.
- **Cutout:** `Auto removal` (subject), `Custom removal` (brush what to keep), `Chroma key`
  (removes one colour everywhere, with intensity).
- **Mask:** basic shapes, `Split` (line mask, animatable), duplicate-style masks that open from the
  middle — the "cinematic opening" look is a mask, not a transition. **Feather** softens the edge;
  feather on both sides is what makes a mask stop looking like a mask.
- **Animation:** `In`, `Out`, `Combo`, `Loop`. Combo exists but the author does not use it.
- **Adjust:** `Saturation` (to 0 = greyscale), `Contrast`, `Sharpen`, `Clarity`, `Particles`, `Fade`,
  `Vignette`, `HSL` (recolour or remove a single hue — the clean way to unify stock art or fix a
  client's shirt colour), `Curves` (`Luma` to darken and build shadow, `Chroma` for colour wheels),
  `Color mask`, `Stylize` (unused).
- **Keyframes:** the stopwatch on a property starts animation. Moving the object later auto-creates
  the next keyframe. **Smooth = right-click the keyframe → `Show all presets`**; the author calls
  **Quad Out** the smoothest average and uses `Ease`, `Cubic Out`, `Circular`, `Rebound` around it.
  Adding a *control* point removes the auto keyframes again.

## Settings that decide whether CapCut runs well
`Settings → Edit`:
- **Play audio when you drag the playhead: ON.**
- **Linkage: OFF.** This is the one that ruins projects — with linkage on, moving a layer drags its
  audio and neighbours. Turn it off, then `Select all → Deselect all` to be sure.
- **Arrange layers automatically: ON** (new layers stack in order).
- **Frame rate 30 fps**, notifications optional.

`Settings → Performance`:
- **GPU rendering: ON.** Off = stutter even on a strong PC.
- **Proxy / "convert to proxy to prevent playback lag": ON.** 4K sources become light files; the
  timeline stops lagging.
- **Render cache: ≈ 10 GB.**

`Settings → General`: language, notifications (off here), and **automatic update: OFF** — an update
mid-project can change shortcuts and settings.

## Proxies, two ways
1. `Settings → Performance → Proxy ON` — automatic, per project.
2. `Modify → Performance → 720p / 480p` on the media itself — converts the source to a light proxy;
   the timeline runs smooth, and **images get proxies too**.

## Audio level rule
Voice-over sits around **−3 to 0 dB on the meter, roughly 80 % intensity**. Above that the voice
cracks; the author keeps his slightly low on purpose.

## Limits
The transcript is auto-captioned Hindi-English, so a few commands are paraphrased. Shortcut names
(`Q`, `W`, `Alt`+drag, `Shift`+drag) are as spoken; CapCut allows you to reassign them in
`Shortcuts`, and the author remaps **Z** to keyframes for this reason.
