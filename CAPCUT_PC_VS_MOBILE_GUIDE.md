# CapCut PC vs. Mobile — Unified Tool, UI & Parameter Mapping Guide

> **Core takeaway:** Mobile tutorials (`youvilizer/CapCut/tutorials/*.md`) and PC tutorials (`youvilizer/CapCut/Anmol_type/`) look different on screen only because the **menus moved**. Under the hood, ByteDance's VE engine uses the **exact same tool names, math, normalized `[-1, 1]` canvas space, and draft JSON schemas** across both platforms.

---

## 1. Where Menus Live: Mobile vs. PC (9.9 Desktop)

| Editing Concept | CapCut **Mobile** UI Path *(Youvilizer Tutorials)* | CapCut **PC Desktop** UI Path *(Anmol_type / 9.9)* | Underlying Coffee / JSON Schema |
|---|---|---|---|
| **Add Layer / Picture-in-Picture** | Bottom bar → `Overlay` → `Add overlay` | Top-left `Media` / `Import` → drag above main clip on `Timeline` | Track `type="video"` stacked by `render_index` (`capcut_draft_ops` / `add_image_layer`) |
| **Blend / Remove Black or White** | Select overlay → `Splice` (`Filter`, `Lighten`, `Darken`, `Overlay`, `Soft`, `Hard`, `Burn`, `Dodge`) | Right Inspector → `Video → Basic → Blend` (`Screen`, `Multiply`, `Overlay`, `Soft Light`, etc.) | `VideoSegment.set_mix_mode(MixModeType)` (`set_blend_mode`) |
| **Green Screen / Color Key** | `Cutout` → `Chroma key` → Color picker, `Intensity`, `Shadow` | Inspector → `Video → Cutout → Chroma key` (`Color picker`, `Strength`, `Shadow`) | `VideoSegment.add_chroma(color, intensity, shadow, edge_smooth, spill)` (`set_chroma_key`) |
| **Speaker / Person Cutout** | `Cutout` → `Remove background` / `Custom cutout` | Inspector → `Video → Cutout → Auto cutout` / `Custom cutout` | `body_tracker.render_subject_cutout_overlay` (`render_index=14500` `.mov`) or `image_keying.py` PNG |
| **Masks (Split, Circle, Rect, Heart)** | Select overlay → `Mask` → `Horizontal` / `Mirror` / `Circle` / `Rectangle` / `Heart` + `Invert` + drag feather | Inspector → `Video → Mask` → `Split` / `Mirror` / `Circle` / `Rectangle` / `Heart` + `Feather`, `Rotate`, `Corner`, `Invert` | `materials.common_mask` & `materials.masks` (`add_mask` / `add_mask_to_segment`) |
| **Easing / Keyframe Graphs** | Tap diamond keyframe → bottom `Graphs` (`Ease Out`, `Cubic`, etc.) | Keyframe stopwatch → right-click diamond → `Show all presets` (`Quad Out`, `Ease In-Out`, `Cubic Out`, `Circular`, `Rebound`) | `common_keyframes[]` `curveType` + `left_control`/`right_control` handles |
| **Animate Layer In/Out/Loop** | Select clip/text → `Animation` (`In`, `Out`, `Combo` / `Loop`) | Inspector → `Animation` (`In`, `Out`, `Combo` / `Loop`) | `MaterialAnimation` (`IntroType`, `OutroType`, `TextIntro`, `TextOutro`, `TextLoopAnim`) |
| **Group Multiple Layers** | Select clips → `Compound` *(limited on older mobile versions; tutorials often export+re-import instead)* | Select multiple clips on Timeline → Right-click → `Create compound clip` (`Alt+G`) | `materials.drafts[]` (`type="combination"`, `combination_id`, sub-draft tracks/materials) |
| **Color Grade / HSL / Curves** | Bottom bar → `Adjust` *(adds purple adjust layer)* → `HSL` / `Curves` / `Vignette` | Top-left `Adjustment` track OR clip Inspector → `Adjust` → `Basic` / `HSL` / `Curves` | `FilterSegment`, `materials.hsl[]`, shader LUT / Adjustment track |
| **Subtitles / SRT** | `Text` → `Auto captions` | Left `Text` → `Local captions` (import `.srt` directly) | `apply_captions_to_draft` + standalone `add_text` (`TextSegment` + UTF-16 `styles[]`) |
| **Alignment Rulers** | Snap guides on drag | Preview player `≡ → Guidelines and rulers` *(lockable)* | Normalized `X ∈ [-1, 1]`, `Y ∈ [-1, 1]` + Safe-Zone HUD |
| **Performance Lag Fix** | Lower preview quality | `Settings → Performance → GPU rendering ON`, `Proxy ON`, or right-click clip `Modify → Performance → 480p/720p` | `proxy_cache.py` (`540p` QSV proxy) + `GLPreviewCanvas` GPU shaders |

---

## 2. Why Some Mobile Names Look Different (Quick Translation Table)

| Term Seen in Mobile Tutorial | Exact PC & `pycapcut` Equivalent |
|---|---|
| `Splice → Filter` / `Lighten` | PC Blend → **`Screen`** / `Lighten` (`MixModeType.滤色` / `变亮`) |
| `Splice → Dark` / `Burn` | PC Blend → **`Multiply`** / `Linear Burn` (`MixModeType.正片叠底` / `线性加深`) |
| `Mask → Horizontal` | PC Mask → **`Split`** (`MaskType.线性`) |
| `Pinch to resize/rotate` | PC Inspector → `Basic → Scale / Position / Rotation` (or `Edit Headline` drag handles in Coffee) |
| `"Export blank project and re-import as Overlay"` *(30s black text zoom / whiteout trick)* | PC **`Create compound clip` (`Alt+G`)** OR standalone `Text` / `Shape` track with `Scale` keyframes — **zero export/re-import needed in Coffee!** |
| `Tick mark` (checkmark) to confirm | Auto-applied live in PC Inspector & Coffee GPU Monitor |

---

## 3. Extracted `youvilizer/` Production Metadata Summary

Generated automatically into [`youvilizer/CapCut/youvilizer_notes_index.json`](youvilizer/CapCut/youvilizer_notes_index.json):
- **Tutorials indexed:** `146` mobile short-form recipes + `44` `@Anmol_type` PC effects + `9` Anmol caption guides
- **Explicit SFX cues captured:** `126` tutorials tag `whoosh`, `riser`, `swoosh`, `boom`, `pop`, `click`, `impact`, `shine`, `shutter`, `typing` (mapped to `sfx-kit` inside `sfx_planner.py`)
- **Concrete font notes captured:** `28` tutorials + `12` `@viewcci` font pairs in [`font_templates.json`](font_templates.json) (`Montserrat`, `Bebas Neue`, `Poppins`, `Archivo Narrow`, `Quicksand`, `Gotham`, `CalSans`, `Anton`, `Playfair Display`, `Instrument Serif`)
