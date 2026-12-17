# Effect 10 — Spotlight Mask on Text

**Source:** `H6nWHe0D36I` · **2:14–3:13**

## Result
A circular "spotlight" travels along a headline, revealing it like a scanner, then widens to
release the full word.

## Where
Text clip → **right-click → Create compound clip** · `Video → Mask → **Circle**` · mask position +
size keyframes · **Show keyframe animation → Position X/Y → Cubic Out** · **Glow**.

## Build
1. **Add text** → type the word → custom font, colour it (blue in the demo).
2. **Right-click → Create compound clip** (masking a text clip directly is unreliable; the
   compound fixes it).
3. `Video → Mask → **Circle**` → **Size** slightly smaller than the word → **Feather ≈ 15**.
4. Keyframe **mask Position** at 3+ points, walking it across the word → spotlight motion.
5. One keyframe before the end: add a **size** keyframe; at the final frame **increase Size** so the
   mask opens up and the whole word appears.
6. `Right-click → Show keyframe animation` → set **Position X** and **Position Y** graphs to
   **Cubic Out**.
7. Add **Glow** to the compound for the lit look.

## Traps
- Mask on the raw text layer + animation on the same clip = fighting keyframes; compound first.
- Circle too small hides letters permanently if the size keyframe is missed.
