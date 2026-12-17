# Effect 13 — Timer Ring Countdown (with SRT-generated numbers)

**Source:** `H6nWHe0D36I` · **7:34–9:07**

## Result
A circular progress ring that wipes around while the numbers count down. Built from **two "O"
characters** and one **Out animation**, then reversed.

## Where
Text: letter **O** in a thin rounded font (**Red Hat**) · `Animations → Out → **Clockwise**` ·
**Compound clip → Reverse** · `Captions → Import` (SRT) for the numbers.

## Build
1. **Add text** → type **O** → scale it big → font **Red Hat** → colour **grey** → centre.
2. **Ctrl+C / Ctrl+V** to duplicate → colour the copy **blue** (bright).
3. On the bright copy: `Animations → **Out**` → choose **Clockwise**.
4. Extend both clips to the countdown length (e.g. 10 s).
5. Re-open the animation and **set its duration to maximum** → you get a smooth wipe.
6. It wipes the wrong way → **right-click the top layer → Create compound clip → Reverse**.
7. Numbers: ask ChatGPT *"create an SRT file for a 10-second countdown"* → paste into Notepad →
   save as `.srt` → `Captions → **Import**` the SRT → apply a **digital/tech font**.
8. Line up the caption times with the ring's progress.

## Sound
A tick per second, and a final hit when the ring closes.

## Traps
- Clockwise Out on the *lower* layer is hidden by the top one — order matters.
- SRT captions may need timing nudged ±0.2 s after import.
