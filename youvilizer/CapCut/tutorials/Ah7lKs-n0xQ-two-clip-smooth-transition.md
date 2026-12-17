# Smooth Transition From Just Two Clips (rotated mask)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/Ah7lKs-n0xQ · **0:52** |
| **Files** | `_raw/Ah7lKs-n0xQ.*` · `_frames/Ah7lKs-n0xQ/sheet_1.jpg` · `_meta/ocr/Ah7lKs-n0xQ.txt` |

## What it does
Two clips only — no transition pack. The second clip is duplicated onto an overlay and given
a **diagonal linear mask at 50°** that sweeps, so the shots slide past each other.

## Burned-in captions read from the recording
> THE TRANSITION SEEMS · JUST TWO CLIPS · THE TRICK I'M GOING TO TELL · CAN MAKE A · GREAT
> PROFESSIONAL SIMULATION · SECOND CLIPS AS · IT A LITTLE FURTHER IN THE · THE MASK AT ·
> THE OVERLY CLIPS · AND SELECT THE · THEN ROTATE THE · FIFTY DEGREES · THE MASS LINE ·
> THE TOP LEFT CORNER AND ADD · INSERT A FRAME

## Steps
1. **Two clips** on the main track.
2. Select the **second clip** → **Duplicate** → **Add overlay** (clip menu:
   *Add overlay · Split · Volume · Splice*).
3. Drag the overlay **a little further in** so it overlaps the outgoing clip.
4. With the overlay selected → **Mask** → shapes **None · Horizontal · Mirror · Circle ·
   Rectangle · Heart** + **Invert**. Choose **Horizontal**.
5. **Rotate the mask line to 50°** (the readout shows *27° → 50°* while dragging).
6. Move the mask line from the **top-left corner** to the **bottom-right corner**, feather it
   slightly (**Position · Rotate · Feather · Reset** panel).
7. **Insert a frame** (split) and keyframe the mask/overlay position so the diagonal travels
   across the frame — the hand-off is a moving diagonal seam, not a dissolve.
8. Sound: the same music runs across both clips so nothing marks the cut.

## Numbers
| Setting | Value |
|---|---|
| Mask | Horizontal, rotated 50° |
| Mask travel | top-left → bottom-right |
| Overlap | 1–2 s |

## Traps
- Feather 0 gives a razor seam; 5–15 reads as a natural edge.
- The overlay must be **longer** than the outgoing clip or the seam stops mid-frame.
