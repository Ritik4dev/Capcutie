# Effect 42 — Circle-to-Logo Morph Hook (profile card collapsing into a brand)

**Source:** `Y5Zp6ag-Ogw` · **29:03–38:35** (hook 3, the "pyramid" hook)

## Result
A white-stroked ring springs in around the subject. A profile picture and a name inside a pill slide
down, the pill **morphs** from a rounded rectangle into a small circle while its colour turns to white,
and a **logo** pops up in its place. Curiosity, then the brand — before the viewer knows what the video
is about.

## Where
`Cutout → Auto removal` · `Stickers → Shapes → Circle / Rectangle` · `Text → Stroke` ·
`Animations → In → Spring` · `Video → Mask → Circle / Split` + **Feather** · `Transform` keyframes
(+ **corner radius** keyframe) · `Video → Basic → Opacity`.

## Build
### 1. Subject and ring
1. `Alt`+drag the footage → `Cutout → **Auto removal**` on the top copy.
2. `Shapes → Circle` → drag **straight into the timeline** → lengthen → scale up to frame size.
3. **Fill** = your colour → **Stroke on** → **white** → increase weight → **reduce stroke opacity**.
4. Footage copy → `Basic → **Opacity 95**` → the white stroke now reads through the subject.
5. Ring → `Animations → In → **Spring**` → shorten the duration.
6. Ring alignment drifts as the clip plays → keyframe `Transform` at the start and re-centre the ring.

### 2. Profile card
7. Import the profile PNG → `Video → Mask → **Circle**` → fit it to the face → `Alt`+drag duplicates
   as needed.
8. Text: **name** and **role** → same font (author uses `Public Sans`) → **Title case** → align.
9. Select ring + profile + texts → `Right-click → Create compound clip` → `Transform` keyframe →
   `Shift`+drag so the whole card **moves down** → `Show all presets → **Cubic Out**`.
10. Compound → `Video → Mask → **Split**` → **feather** → the card fades out of the frame edge.

### 3. The morph
11. `Transform` keyframe → later keyframe: **scale down** and move the card to the logo position.
12. **Corner radius keyframe** at the same two points — an unkeyed radius is what makes a morph look
    like a fake shrink. Push the radius to full so the pill becomes a circle.
13. Preset **Quad Out** on both keyframes (the author also suggests Ease here).
14. `Text → Colour` keyframe → **white** at the end of the move.
15. `Text → Stroke` keyframe → stroke weight up, stroke **opacity** keyframe from 0 → the outline
    appears as the pill becomes the logo plate.
16. Everything inside the card → `Create compound clip` → `Animations → Out → **Fade out**` with a
    short duration so the card dies exactly as the logo appears.

### 4. Logo and final zoom
17. Logo PNG → on the timeline **after** the card → `Basic → Transform` keyframe → **scale 0** →
    step forward → **scale 1** → `Show all presets → **Cubic Out**`.
18. Optionally compound the ring + logo and add one more scale keyframe at the end — a small punch to
    close the hook.

## Sound design
- **Spring / boing** on the ring, matched to the Spring animation.
- **Pop** when the card settles.
- **Swoosh down** with the card move.
- **Small impact** on the logo landing; then silence for one beat before the voice-over.

## Traps
- Corner radius **must** be keyframed together with scale, or the morph reads as a cheap shrink.
- Auto removal on a busy background gives hairy edges — reduce the ring's visible edge with the
  footage at 95 % opacity instead of trying to fix the matte.
- The logo must not share frames with the card, or both read as one blob.
- Layer length: if the compound will not lengthen, lengthen the inner layers first (same rule as
  Effect 40).
