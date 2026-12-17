# Effect 36 — Moving Gradient Background (from oversized text)

**Source:** `0H70oPNHCN8` and `DBtPJS0asY0` (same tutorial uploaded twice) · **0:00–0:57**

## Result
A slow, soft colour gradient that drifts behind the subject — the "premium" backplate used under
motion-graphic text. CapCut has no gradient generator that animates, so the author builds it from
**two feathered circle masks on an oversized text layer**.

## Where
`Text` (oversized) · `Text → **Colour**` · **Compound clip** · `Video → Mask → **Circle**` +
**Feather** · duplicated layer · **mask position keyframes** · preset **Ease In**.

## Build
1. `Text` → add a text clip → **stretch it long** (it becomes the background, not a caption).
2. Type any character(s). It does not matter: you will scale it past the frame.
3. **Scale it up** until it covers the whole screen — now the layer is a flat colour field.
4. **Duplicate** the layer → `Text → **Colour**` → pick the second colour. You now have two colour
   fields.
5. Select each field → `Right-click → **Create compound clip**` (so the mask applies to a clip, not
   to live text).
6. `Video → **Mask** → **Add mask** → **Circle**` → set the circle's size and position → **raise
   Feather** until the edge disappears into a soft blend.
7. **Duplicate** the masked layer → `Video → **Mask**` → **move the mask** to the other side of the
   frame. The two feathered circles now overlap into a gradient.
8. Animate:
   - select layer 1 → `Video → Mask` → **keyframe** the mask at its current spot → go **backwards**
     in the timeline → **drag the mask** to a new spot (second keyframe is added) →
     `right-click the keyframe → **Ease In**`.
   - repeat on layer 2, moving its mask the opposite way.
9. The two circles drift apart and back together → the gradient keeps moving for the whole clip.

## Sound
None. If the frame needs life, put the sound on the text that sits on top.

## Traps
- Mask the **compound clip**. Masking live text brings its own behaviour and the result is not
  consistent.
- Feather too low = you see the circle, and the illusion of a gradient dies.
- Both masks must travel in **different** directions, or the frame just slides.
