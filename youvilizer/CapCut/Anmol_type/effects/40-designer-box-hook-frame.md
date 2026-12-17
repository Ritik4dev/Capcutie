# Effect 40 — Designer "Box" Hook Frame (textures + plant + rimmed words)

**Source:** `Y5Zp6ag-Ogw` "3 Best Visual Hook Inside CAPCUT" · **1:59–13:04** (hook 1)

## Result
A small card of **two textured boxes** with a **cut-out plant** in front, words stacked on top in a
white-rimmed italic font, all pushed forward on the face like a 3D camera. The viewer understands
the service (home design) before the voice-over says anything.

## Where
`Shapes → Rectangle` · `Alt`+drag = duplicate · `Shift`+drag = straight move · `≡ → Guidelines and
rulers` · `Cutout → Remove background` · `Effects → Blur` · `Right-click keyframe → Show all presets`
· `Text → Basic / Shadow / Background` · `Right-click → Create compound clip` · `Video → Mask` ·
`Animations → In → Pop up`, `Out → Fade out`.

## Build
### 1. Frame
1. Import the two **texture PNGs** and the **plant PNG**.
2. `Shapes → Rectangle` → shrink it → `Alt`+drag to duplicate → `Shift`+drag to keep the copies on
   one line.
3. `≡ → Guidelines and rulers` → add a **horizontal guide** and place it where the boxes must sit.
   Turn **rulers** on so you do not reopen the menu each time.
4. Plant → `Cutout → Remove background`. The edge will be rough — that is fine, the blur hides it.
5. `Alt`+drag the plant → enlarge → drop it onto the duplicated box → confirm **Replace clip**.
6. `Effects → Blur` onto both boxes → **Blur = 35**. This is what hides the rough cut-out.
7. Keyframes on both boxes (author uses the **Z** shortcut, assigned in `Shortcuts → Keyframes`):
   place 4 keyframes → select keyframe 1 and 2 → `Shift`+drag the boxes sideways.
8. Click each keyframe → `Right-click → Show all presets → **Cubic Out**`.

### 2. Words
9. `Text → +` → `Alt`+drag for each word → type the line. Use an **italic** body font and a second
   display font for the accent word.
10. Select all text → **Align** (horizontal + vertical) → the stack becomes one block.
11. Accent word → **Title case**.
12. Accent word → turn on **Background** → set the background to **white** (invisible for now) so it
    becomes a pill → grow **circle radius** and **width** until the word sits inside the pill.
13. Text colour → the client's brand colour.
14. **Make the rim:** `Text → Shadow` → **white**, blur low, **angle ≈ 125**, **distance = 4**.
15. **Add depth:** duplicate that text → `Shadow` → **black** → bigger angle and distance, more blur,
    **lower opacity**.
16. Second line → cut the animation where the second sentence starts → **Title case** →
    **letter spacing −1** (the author's "premium" trick).
17. All words → `Animations → In → **Pop up**` → shorten the duration to match the beat.
18. Each text group → `Right-click → Create compound clip` → `Video → Mask` → rectangle mask →
    **increase feather** → the words get soft, card-like edges.

### 3. The 3D push
19. `Guidelines → horizontal guide` → place it on the **eyes** of the subject.
20. Footage → `Transform` → keyframe → step forward → **scale up** → drag the frame so the eyes stay
    on the guide line. The eyes are the anchor; the guide keeps them from drifting.
21. Keyframe → `Show all presets → **Cubic**`.
22. Select the **text compound** and the **design compound** → `Right-click → Create compound clip`
    → keyframe `Transform` on the new compound → step forward → **scale up** with the *same* preset.
    Same preset on both layers is what makes the parallax read as camera movement.
23. If the compound will not stretch: **double-click** it and lengthen the inner layers first — the
    compound can only be as long as its contents.
24. `Animations → Out → **Fade out**` on the compound to hand focus to the next line.

## Sound design
- One **whoosh** on the box slide (the two moves land on one beat).
- **Pop / click** per word as the Pop up animation lands.
- **Low boom** on the scale-up, not on the words.
- Nothing on the plant — it must feel already there.

## Traps
- Two different easing presets on the two layers kill the parallax; both must match.
- A background set to the same colour as the text makes the word vanish — that is the author's own
  mistake at 7:40, fixed by the white shadow.
- Text created before the guides exist will not align to them; add the guide first.
- Do not push the scale past what the footage can hold or the face goes soft.
