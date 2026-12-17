# Hide a Face Without a Mosaic Sticker

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/RXYJcoKTY0w |
| **ID** `RXYJcoKTY0w` · **1:37** · difficulty: easy |
| **Files** `CapCut/_raw/RXYJcoKTY0w.*` · `CapCut/_frames/RXYJcoKTY0w/sheet_1.jpg` |

## Effect
The face is removed/blurred by **cutting it out of a duplicate layer** instead of sticking a
pixelated sticker on top. The result tracks naturally and never "floats".

## Steps
1. **Clip** on main track (16 s in the short, keep it short for tracking).
2. **Duplicate** the clip → move the copy to the **overlay** track (*Add overlay*), aligned
   frame-accurately.
3. **Cutout on the overlay** — **Cutout → Custom removal** and paint over the face with
   **Quick brush / Brush / Quick erase / Erase / Stroke** and the **Size** slider. Removing
   the face from the *top* layer reveals the layer beneath.
4. **What is underneath?** Put a **blurred copy** of the same clip below the overlay (blur
   via **Effects → Blur**) so the revealed area is soft, or leave the original and only
   remove small patches (the sticker-free "patch" method).
5. **Auto removal** first — it often grabs the head correctly; only the face area needs the
   manual brush.
6. **Chroma key / Change BG** — if the subject was shot against a plain wall, **Chroma key**
   is faster than painting.
7. **Body / face AI** — the toolbar also offers **Video effects · Body effects · Style ·
   AI effects** if you want a soft portrait blur instead.
8. **Keyframe if needed** — for a moving head, keyframe the overlay's cutout (or split the
   clip into 1 s parts and re-paint) — this is the honest limit of the method.
9. **Colour match** — the revealed blur must share the same grade; **Filters → Adjust** on
   the blurred layer.

## Numbers
| Layer | Content |
|---|---|
| main | original clip |
| middle | blurred version (Effects → Blur) |
| overlay | duplicate with face removed (Custom removal) |

## Traps
- A static painted patch drifts off the face within a second — split & re-paint.
- Removing with **Auto removal** can take the whole head; use **Restore** to bring areas back.
- Blurred copy must be the *same frame* of the clip, not the previous shot.
