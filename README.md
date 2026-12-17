# Coffee — CapCut Studio (`Capcutie`)

Local Windows automation suite and PySide6 floating companion dock for **CapCut Desktop (9.9+)**. Edits CapCut 9.9 multi-timeline drafts non-destructively with undo/redo snapshots, renders real 5s/10s/15s proxy previews inside the dock, and exports editable keyframes, rich text, audio SFX, and 3D multi-photo effects directly to your CapCut timeline.

## Key Capabilities

- **Effects Studio (`Visual & Photo FX` + `CapCut Built-In FX`)**:
  - **Editable Multi-Photo Revolving FX on CapCut Timeline**: Add & reorder custom photos, click thumbnails to swap, type per-photo labels in `PhotoDeckEditorWidget`, and export each photo + linked text as keyframed CapCut clips (`studio_fx_photo_<N>*` & `studio_fx_photo_text_<N>*`) with optional **3D Behind-Person** speaker cutout layering (`studio_fx_subject_cutout`).
  - **56 Face-Tracked Procedural FX** (`repos/claude-video-effects/scripts/fx.py`) + **826 Free Native CapCut Assets & Official GIF Previews** (`capcut_catalog.py`).
- **Auto-Editor & Silence Restore**: Silence/filler-word cutting (`auto-editor`, `faster-whisper`), pause splitting, cut transitions, and lossless gap restoration (`_studio_backups/auto_editor_gaps.json`).
- **Reframe & Naifu Director Zoom**: Subject-tracking pan/crop (`vxnuaj/reframe`), loudness/caption-target zooms, bezier speed curves, and Pan-Sweep choreography written as CapCut keyframes.
- **Preview-first Tutorials**: Guided punch-in, Soft Grain, and circle-mask recipes plus the local Youvilizer Markdown tutorial library. Coffee marks unmapped guides `[REFERENCE ONLY]`; partial routes preview/apply the static Circle mask step, the 0.6x speed step, or the 2.0x speed step on the first video clip. Remaining steps in those multi-part lessons are clearly called out as manual. Imported `.recipe.json` files still require a supported preview adapter before they can be applied. Filter/mask/speed previews are source-footage proxies, not full CapCut timeline renders.
- **Effect library from the Youvilizer guides** (`capcut_effect_library.py`): all 44 effect guides from `youvilizer/CapCut/Anmol_type/effects` appear in the same Effect / Lesson picker. Ten guides have a real recipe: Blur layer, Glitch outline, Circle spotlight, Rectangle border frame, full-frame circle hook, Tyndall light sweep, two colour filters, Vaporwave background tint, and the eased zoom hook with a slow whoosh. Picking one renders the proxy preview at once; Apply to CapCut then writes the native draft steps after one confirmation. The other 34 guides show `(manual)` and never change the draft. Every automated effect carries a `(partial)` tag when part of the written method still needs manual work in CapCut.
- **TS Caps, Template Cloning & Spatial Body Tracking**: UTF-16 inline rich-text styling, outer glow, CapCut animation/compound-clip cloning, and 10 MediaPipe face/hand/pose/behind-subject spatial modes (`body_tracker.py`).
- **SFX Kit & Custom Trendy Folders**: 320 CC0 WAVs (`repos/sfx-kit`) + custom user folders (`sfx_planner.py`), editorial mood scoring, speech ducking, and waveform hover previews.
- **Ref Studio & Quick Command Bridge**: Reel/Short URL analysis (`reference_analyzer.py`), asset-space auto-placement (`asset_analyzer.py`), and in-CapCut floating command palette (`capcut_quick_bridge.py`).

## Quick Start (Windows)

- **GUI Dock:** Double-click `launch_capcut_studio.bat` (or run `.\.venv\Scripts\pythonw.exe capcut_studio_dock.py`).
- **CLI Pipeline:**
  ```powershell
  .\.venv\Scripts\python.exe capcut_pipeline.py input\myclip.mp4 --open-capcut
  ```
- **Verification Suite (Headless):**
  ```powershell
  $env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -u tests\verify_studio.py
  ```

## For AI Assistants & Contributors

Start with these token-saving index files instead of scanning large modules blindly:
1. [`AGENTS.md`](AGENTS.md) / [`CLAUDE.md`](CLAUDE.md) — Critical CapCut 9.9 invariants & verification protocol.
2. [`AI_QUICKSTART_STATE.json`](AI_QUICKSTART_STATE.json) — Compact JSON state & module map.
3. [`SYMBOL_MAP.md`](SYMBOL_MAP.md) — Exact function/class line-number lookup table.
4. [`STUDIO_HANDOFF_GUIDE.md`](STUDIO_HANDOFF_GUIDE.md) — Full Phase 1–14 engineering architecture & extension guide.
