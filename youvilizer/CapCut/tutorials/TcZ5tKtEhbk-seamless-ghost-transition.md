# Seamless Ghost Transition (fade in/out + remove BG)

| | |
|---|---|
| **Source** | https://www.youtube.com/shorts/TcZ5tKtEhbk · **1:0x** |
| **Files** | `_raw/TcZ5tKtEhbk.*` · sheet `_frames/TcZ5tKtEhbk/sheet_1.jpg` · OCR `_meta/ocr/TcZ5tKtEhbk.txt` |

## What it does
A "ghost" blend between two shots: the overlay fades in and out while its background is removed,
so the subject double-exposes instead of cutting.

## Burned-in captions
> 3 TRANSITION · FADE IN FADE OUT · SEAMLESS · GHOST

## Flow from the recording
1. Clip on the main track; clip strip **Retouch · Video quality · Remove BG · Change BG** and the
   AI row **AI remove · AI expand · AI remix · Eye contact · Relight · Opacity · Motion blur · Lip
   sync**.
2. `+ Add text` and **Cover** used for the frame fill.
3. **Speed · Beats · Crop · Duplicate** alongside.

## Steps
1. Shot A on the main track; shot B as **Add overlay**, aligned.
2. **Remove BG** on B (**Auto removal** → *"Background removed"*).
3. Keyframe **Opacity** 0 → 100 over 0.4 s in, then 100 → 0 over 0.4 s out.
4. Add **Motion blur** on the overlay if the two shots move differently.
5. **Cover** both clips so no bars appear during the blend.

## Traps
- Ghost transitions need the same framing on both shots or it reads as a double error.
- Removing BG on a moving subject flickers — split and re-apply.
