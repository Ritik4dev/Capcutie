# Effect 18 — Fake Glass / Glossy Card (frosted panel over footage)

**Source:** `fYaZjvynq6k` · **15:13–21:28**

## Result
A frosted-glass panel floats over the video with a profile card, text and a diagonal light streak —
the "iOS glass" look, all faked with a blurred duplicate + masks.

## Where
`Stickers → Shapes` (rounded card) · **Mask → Circle** (avatar) · **Mask → Rectangle** (blur
region) · `Effects → **Blur**` · **Mask → Film strip** (gloss highlight) · **Split** mask.

## Build
1. Set canvas **9:16**; import the client clip → fill frame.
2. `Stickers → Shapes` → square → **corner radius** to a card → **Fill = light grey** → **Stroke**
   white, thin.
3. Avatar: import profile picture → `Mask → **Circle**` → size to a small avatar; add the blue-tick
   PNG beside it.
4. **Add text**: name, then duplicate for handle/bio; **Paragraph** alignment; reduce **Line
   spacing**; small **Entrepreneur** label as another duplicate.
5. Animate every text layer: keyframe **Position** (shifted) → `Animations → **Blur fade in**` →
   **right-click → Cubic Out**; stagger by 3–5 frames.
6. Select all card content → **compound clip** → `Mask → **Split**` → drag the split across for the
   reveal.
7. **Frost:** duplicate the *raw video* layer → `Mask → **Rectangle**`, exactly card-sized with
   rounded corners → `Effects → **Blur**` → this is the glass body behind the card.
8. **Gloss:** duplicate a text/card layer → **white**, opacity up → **compound clip** → `Mask →
   **Film strip**` → feather ↑ → **Opacity ↓** → a diagonal sheen.
9. Compound everything → keyframe **Position** in from off-frame + **Fade in** + **Cubic Out**.

## Traps
- Without the blurred duplicate the panel isn't glass, just a grey rectangle.
- The gloss streak must be subtle (opacity < 40 %) or it looks like a scratch.
