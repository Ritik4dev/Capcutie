# CapCut Studio Dock — AI Handoff & Architecture History

> **Workspace Root:** `c:\Users\ritik_kk99eyc\Downloads\asddf`
> **Purpose:** Complete architectural map, CapCut 9.9 draft schema contract, chronological upgrade history, verification protocol, and extension guide so any new AI session can work safely with zero prior context.

---

## 1. Project Overview & File Map

CapCut Studio Dock is a local Windows automation suite and always-on-top PySide6 companion dock for **CapCut Desktop (9.9+)**. It edits CapCut drafts non-destructively on disk, keeps CapCut 9.9's mirrored timeline files synchronized, provides undo/redo snapshots, renders 5s/10s/15s proxy previews inside the dock, and optionally automates Proton VPN around the `CapCut.exe` lifecycle.

### 1.1 Root Python & Batch Files (`c:\Users\ritik_kk99eyc\Downloads\asddf\`)

| File | Responsibility |
| :--- | :--- |
| `capcut_studio_dock.py` | PySide6 floating always-on-top GUI (`CapCutStudioDock`), single-instance Windows mutex (`_DOCK_MUTEX_HANDLE`), **8 tool tabs** (`Auto-Editor`, `Reframe`, `Naifu Zoom`, `Effects Studio`, `SFX Kit`, `TS Caps`, `Ref Style`, **`Assets & Auto`**), custom widgets (`CaptionPreviewWidget`, `WheelScrollGuard`, `DelayedRichTooltipFilter`, `BezierCurveGraphWidget`, `WaveformCutStripWidget`, `LiveVideoPlayerWidget`), background `TaskWorker` / `PollWorker` threads, preset gather/apply. |
| `capcut_draft_ops.py` | Core CapCut 9.9 draft engine: UIA Home/Edit switching & `.locked` guard, dual-mirror atomic JSON I/O, undo/redo snapshot manager, material GC, Auto-Editor cutting & gap restoration, Reframe keyframe injection, Naifu Zoom application, transitions/fades, Claude FX & native CapCut Face/Scene FX, SFX Kit placement & editorial auto-scoring, TS Caps rich-text/cloning (+ behind-subject cutout & custom point pop-out), Reference Stylesheet application, `run_batch_stack`, and studio presets. |
| `capcut_catalog.py` | Full free CapCut built-in asset registry (826 free `pycapcut` entries: 62 `TextIntro`, 35 `TextOutro`, 23 `TextLoopAnim`, 123 `VideoCharacterEffectType`, 314 `VideoSceneEffectType`, 112 `FilterType`, 6 `MaskType`, 151 `TransitionType`), bilingual resolvers, and `recommend_capcut_bundle_from_stylesheet`. |
| `capcut_automator.py` | Universal CapCut draft automation & recipe executor (`add_filter_to_draft`, `add_mask_to_video_clip`, `set_clip_speed`, `set_clip_transform_keyframe`, `set_clip_behind_subject`, `execute_automation_recipe` with single-snapshot rollback). |
| `asset_analyzer.py` | Multi-modal asset inspector & auto-placer (`analyze_asset`, `find_open_screen_zone`, `plan_asset_placements`, `apply_planned_assets_to_draft`) for PNG/WebP badges, B-roll/motion MP4s, and WAV/MP3 SFX/beds. |
| `preview_catalog.py` | Fast hover-loop sprite strip catalog (`_studio_cache/loop_previews/<category>/<id>.png`, `1536x72` 12-frame strips across Claude FX, CapCut FX, Presets, Spatial Modes, Filters, Masks, Reframe, Zoom, Ref Styles & Clone Packs), `BrandMemoryStore` (self-learning user profile), `SFXBookmarkStore` (starred SFX & pinned defaults), `ClonePackStore` (multi-clip `.clonetpl.json` packs), and `ZoomCurvePresetStore`. |
| `visual_widgets.py` | Reusable dark pro-NLE interactive Qt widgets: `VisualEffectGalleryWidget` + `VisualPreviewCard` (zero-wait 12fps loop playback on hover OR arrow-key focus), `InteractiveFrameCanvas` (click-to-pick CapCut `(x, y)` point, drag-zoom box, 9:16 safe-zone guides, before/after split wipe), `InteractiveTimelineStripWidget` (left-click scrub + right-click CapCut-style quick action menu), and `PhotoDeckEditorWidget` (visual photo card deck with click-to-swap, reorder, and inline per-photo text inputs). |
| `capcut_quick_bridge.py` | In-CapCut interactive Quick Bridge: `parse_prompt_to_recipe` (zero-network natural-language prompt -> `capcut_automator` steps), frameless cursor `CapCutQuickPalette`, draggable `CapCutFloatingLauncher` (`⚡ Studio`), and foreground watcher `CapCutQuickBridge` (`Alt+RightClick`, `Middle-Click`, `Ctrl+Shift+Space` inside CapCut without breaking native Right-Click). |
| `capcut_pipeline.py` | One-shot CLI pipeline (`main`, `build_capcut_draft`, `transcribe_words`, `words_to_srt`, `probe_video`, `register_capcut_draft`) chaining `auto-editor` → `reframe` → `claude-video-effects` → `naifu_zoom_port` → `sfx_planner` → `faster-whisper` + `pycapcut` draft generation. |
| `naifu_zoom_port.py` | Python port of `harishwtf/naifu` loudness + transcript hook/pause zoom detector (`detect_zoom_moments`, `detect_caption_zoom_moments`), 5 speed curves (`CURVE_PROFILES`), smart move choreography (`whip`, `creep`, `punch`, `stair`, `pan_sweep`), `build_capcut_zoom_keyframes`, and `build_capcut_curved_kf_list`. |
| `sfx_planner.py` | `SFXKitIndex` over `repos/sfx-kit/sounds.json`, `DEFAULT_SFX_MAP` (covering timeline/caption events + all 56 `claude-video-effects`), 5 `TONE_PROFILES` (`Tender`, `Clean`, `Casual`, `Bold`, `Playful`), `SPEECH_SAFE_SUBSTITUTES`, `move-peak` ease-offset calculation, and `plan_sfx_cues`. |
| `reference_analyzer.py` | Multimodal reference MP4 analyzer (`analyze_reference_video`): RapidOCR + OpenCV ROI visual classifier, 1-frame scan (`frame_step=1`) + Ramer-Douglas-Peucker simplification (`_rdp_simplify`, `_extract_raw_keyframes`), glow halo detection, spatial perspective (`hand_origin`/`head_arc`/`face_side`/`chest_torso`/`empty_space`) + `fallback_mode`, auto-matched CapCut effects (`capcut_native_effects`), FFmpeg 16kHz PCM spectral flux + `sfx-kit` matching, PySceneDetect/HSV cut detection, 3-way `fuse_reference_styles`, and `export_antigravity_vision_pack`. |
| `body_tracker.py` | MediaPipe Tasks landmark tracking (`_init_mp_landmarkers` for 468-pt Face, 21-joint Hand, 33-pt Pose) with YuNet/Haar/YCrCb fallbacks (`track_subject_anchors`), all 10 `SPATIAL_MODES` + smart fallback keyframe generator (`build_body_tracked_caption_kfs`), and foreground alpha cutout `.mov` renderer (`render_subject_cutout_overlay` via `selfie_segmenter.tflite` + FFmpeg `qtrle`). |
| `studio_preview.py` | Non-destructive 5s/10s/15s proxy MP4 + WAV preview engine (`extract_timeline_slice`, `render_auto_editor_preview`, `render_reframe_preview`, `render_zoom_preview`, `render_claude_fx_preview`, `render_sfx_preview`, `render_captions_preview`, `render_asset_placements_preview`, `render_clone_preview`, `render_automator_preview`, `render_draft_timeline_preview`, `read_template_clip_visual_style`, `eval_curve_profile`). |
| `capcut_vpn_guard.py` | Single-instance Proton VPN UIA controller & `CapCut.exe` lifecycle watcher (`prepare_vpn_before_capcut`, `turn_on_proton_vpn`, `turn_off_proton_vpn`, `watch_loop`, `ensure_studio_dock_running`). |
| `launch_capcut_studio.bat` | Standard launcher: runs `capcut_vpn_guard.py --prepare-launch --settle 7`, starts background `capcut_vpn_guard.py` via `pythonw.exe`, launches `CapCut.exe` if not running, and opens `capcut_studio_dock.py`. |
| `install_vpn_guard_startup.bat` | Creates `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\CapCutProtonVPNGuard.vbs` to auto-start `capcut_vpn_guard.py` on Windows login and starts it immediately. |
| `uninstall_vpn_guard_startup.bat` | Deletes `CapCutProtonVPNGuard.vbs` from Startup and kills running `capcut_vpn_guard.py` `python.exe`/`pythonw.exe` processes. |

> [!NOTE]
> **Extension Architecture Note:** `tscaps` rules reside in `.agents/skills/tscaps-editor/`. All 826 free `pycapcut` metadata entries live in [`capcut_catalog.py`](file:///c:/Users/ritik_kk99eyc/Downloads/asddf/capcut_catalog.py), recipe automation in [`capcut_automator.py`](file:///c:/Users/ritik_kk99eyc/Downloads/asddf/capcut_automator.py), and multi-modal asset planning in [`asset_analyzer.py`](file:///c:/Users/ritik_kk99eyc/Downloads/asddf/asset_analyzer.py).

### 1.2 Directories, Presets, Sub-Repos, Skills & Models

- **`presets/`**: Bundled Studio Dock preset JSONs (`Fast 1-Word Hook.json`, `Podcast Clean.json`, `Talking Head Viral.json`), matching `STARTER_PRESETS` in `capcut_draft_ops.py` and synced to `%USERPROFILE%\.capcut_studio_presets\` (`PRESETS_DIR`). Reference stylesheets live in `%USERPROFILE%\.capcut_studio_presets\references\` (`REFERENCES_DIR`).
- **`repos/`**:
  - `repos/claude-video-effects/`: 56 Python/FFmpeg face-tracked visual effects (`scripts/fx.py`, `scripts/words.py`, `fonts/`, `assets/`, `models/`).
  - `repos/sfx-kit/`: 320 CC0 WAV sound effects indexed by `sounds.json` and `analysis.json` (`GUIDE.md`, `catalogue.md`, `sounds/`).
  - `repos/naifu/`: Original Premiere Pro CEP panel source (`jsx/`, `js/`, `index.html`) whose zoom/camera-pull math was ported natively to CapCut in `naifu_zoom_port.py`.
  - `repos/reframe/`: `vxnuaj/reframe` subject-tracking crop/pan/zoom package (`src/`, `pyproject.toml`), executed via isolated `.venv-reframe\Scripts\reframe.exe`.
- **`tscaps` Skill (`.agents/skills/tscaps-editor/`)**: Note that `tscaps` is **not** under `repos/tscaps`; it is installed as the `tscaps-editor` skill in `.agents/skills/tscaps-editor/` (recorded in `skills-lock.json` from `francozanardi/tscaps`). Its `references/direction.md` and `references/sound.md` rules drive `TONE_PROFILES` and `CAPTION_PRESETS`.
- **Vision Models (`repos/claude-video-effects/models/`)**:
  - `face_landmarker.task` (~3.76 MB) — 468-pt MediaPipe FaceLandmarker (crown `#10`, eye roll `#33`/`#263`, lips `#13`/`#14`).
  - `hand_landmarker.task` (~7.82 MB) — 21-joint MediaPipe HandLandmarker (thumb `#4`, index tip `#8`).
  - `pose_landmarker_lite.task` (~5.78 MB) — 33-pt MediaPipe PoseLandmarker (wrist/shoulder fallback).
  - `selfie_segmenter.tflite` (~250 KB) — Foreground person confidence matte for `behind_subject` cutouts.
  - `yunet.onnx` (~233 KB) — Fast OpenCV FaceDetectorYN fallback when MediaPipe FaceLandmarker is unavailable or misses.
- **Dual Virtual Environments**:
  - `.venv\` (`Python` with `pycapcut==0.0.4`, `PySide6==6.12.1`, `opencv-python==5.1.0.95`, `mediapipe==1.3.0`, `faster-whisper==1.2.1`, `rapidocr-onnxruntime==1.4.4`, `onnxruntime==1.32.0`, `numpy==2.5.5`, `Pillow==13.0.0`, `scenedetect==0.7.4`, `uiautomation==2.0.29`, `auto-editor==31.11.0`).
  - `.venv-reframe\`: Separate isolated environment solely for `reframe.exe` (`VENV_REFRAME`).

---

## 2. CapCut 9.9 Draft Architecture & Critical Rules

All draft discovery, reads, mutations, backups, and reloads live in `capcut_draft_ops.py`. Drafts are stored under `%LOCALAPPDATA%\CapCut\User Data\Projects\com.lveditor.draft\` (`CAPCUT_DRAFTS_DIR`).

### 2.1 Dual / Mirror Sync & Atomic Writes

CapCut 9.9 stores multi-timeline drafts inside `Timelines/<main_timeline_id>/draft_content.json` rather than trusting only the root `draft_content.json`.

- **Authoritative Read (`_get_main_timeline_dir`, `_get_primary_timeline_json`, `_load_draft_json`)**:
  1. Checks `Timelines/project.json` for `main_timeline_id` (falling back to the first timeline entry where `is_marked_delete` is false).
  2. If `Timelines/<id>/draft_content.json` exists, that file is authoritative for reads and duration probes. Otherwise falls back to root `draft_content.json`.
- **Synchronized Write (`_save_draft_json`, `_atomic_write_text`, `_sync_metadata`)**:
  1. Calls `_normalize_render_indices(data)` and recomputes root `data["duration"]` (microseconds) across all tracks/segments.
  2. Writes via temp file + `os.replace` (`_atomic_write_text`) to **both** root `draft_content.json` **and** `Timelines/<id>/draft_content.json`.
  3. Also overwrites `draft_content.json.bak` and `template-2.tmp` in every synced directory **if they already exist**, preventing CapCut from reloading stale backups.
  4. Updates `update_time` in `Timelines/project.json`, `draft_last_edit_time` in `draft_settings`, `tm_draft_modified` / `tm_duration` in `draft_meta_info.json`, and the draft's entry in `root_meta_info.json`.

### 2.2 `.locked` Safety Check, Safe Reload & Snapshot History

Never overwrite a draft while CapCut Desktop has its timeline actively open in the editor.

- **Lock Detection (`is_draft_locked`, `_wait_for_unlock`)**: A draft is considered actively locked when `(draft_dir / ".locked").exists() and is_capcut_running()`.
- **Safe Reload Bounce (`run_with_safe_capcut_reload`, `switch_capcut_to_home`, `open_draft_in_capcut`, `quick_reload_draft`)**:
  1. Uses Windows UI Automation (`uiautomation`) via `_find_capcut_uia_window()` to distinguish `"home"` (`homepage` window class) vs `"edit"` (`mainwindow` window class).
  2. If locked or in `"edit"` mode with `auto_reload=True`, sends CapCut 9.9's `Ctrl+Alt+Q` (`returnDraftPage`) hotkey (falling back to UIA clicking `Menu` → `Back to home page` / `TitleBarButton`) until `.locked` clears—**without closing `CapCut.exe` or interrupting Proton VPN**.
  3. Runs `edit_fn()` on disk.
  4. Reopens the draft card on Home via UIA (`HomePageDraftTitle:<draft_name>`) in ~1.5–2s.
- **Undo / Redo Snapshots (`save_snapshot`, `undo_last_edit`, `redo_last_edit`)**:
  - Stored in `draft_dir/_studio_backups/undo/` and `draft_dir/_studio_backups/redo/` (capped at `_MAX_SNAPSHOTS = 25`, ordered by `<time_ns>_<seq>_<label>`).
  - `_copy_state_files` / `_restore_state_files` preserve `draft_content.json`, `draft_meta_info.json`, `auto_editor_gaps.json`, and `reframe_state.json`, keeping CapCut 9.9's `Timelines/<id>/` and root in sync on undo/redo.
- **Material Garbage Collection (`_gc_unreferenced_materials`)**:
  - Walks every segment's `material_id` and `extra_material_refs`, pruning orphaned entries from `texts`, `material_animations`, `audio_fades`, `transitions`, `speeds`, `effects`, `video_effects`, and `sfx-kit` entries in `audios` (while preserving non-SFX user audio).

### 2.3 Verified CapCut 9.9 Segment & Material JSON Schemas

- **Time Units:** CapCut uses integer **microseconds** (`1_000_000` per second) for `duration`, `target_timerange`, `source_timerange`, and keyframe `time_offset`. Coordinates use CapCut normalized canvas space: X ∈ `[-1.0, 1.0]` (left to right), Y ∈ `[-1.0, 1.0]` (bottom to top).
- **Video & Text Keyframes (`naifu_zoom_port.build_capcut_curved_kf_list`)**:
  - `common_keyframes` entries use `property_type` values: `KFTypeScaleX`, `KFTypeScaleY`, `KFTypePositionX`, `KFTypePositionY`, `KFTypeRotation`, `KFTypeAlpha`.
  - Each point in `keyframe_list` carries `id` (uppercase 32-hex UUID), `curveType` (`"FreeCurveInOut"`, `"FreeCurveOut"`, `"FreeCurveIn"`, `"Line"`), `left_control: {"x": -prev_dt * in_r, "y": 0.0}`, `right_control: {"x": next_dt * out_r, "y": 0.0}`, `time_offset` (microseconds), and `values: [float]`.
  - **Non-uniform scaling:** When `KFTypeScaleX` and `KFTypeScaleY` diverge (e.g., `Horizontal (X only)`, `Vertical (Y only)`, or squash-and-stretch `raw_keyframes`), segments **must** set `seg["uniform_scale"] = {"on": False, "value": 1.0}` (otherwise `{"on": True, "value": 1.0}`).
- **Rich Text, UTF-16 Ranges & Outer Glow (`apply_captions_to_draft`, `_build_inline_content_styles`)**:
  - Text `content` JSON string contains `{"text": ..., "styles": [...]}`.
  - All `styles[].range` offsets **must** be measured in **UTF-16-LE code units**: `len(text.encode("utf-16-le")) // 2` (critical for emojis/non-BMP characters).
  - Inline multi-word highlights and per-word font overrides set `tmat["is_rich_text"] = True`, `tmat["check_flag"] = 39`, and partition `content.styles[]` into non-overlapping UTF-16 ranges, each with its own `size`, `fill.content.solid.color`, `strokes`, and `font: {"path": forward_slash_path, "id": ""}`.
  - **Neon Outer Glow vs Drop Shadow:** Outer glow uses `TextShadow(color=rgb, alpha=0.92, distance=0.0, diffuse=glow_diffuse)` (zero offset + high diffuse radius); standard drop shadow uses `TextShadow(alpha=sh_alpha, distance=6.0, diffuse=18.0)`.
- **Track Layering & `render_index` Contracts (`_normalize_render_indices`)**:

| Track Name / Type | Track `type` | Segment `render_index` | Notes |
| :--- | :--- | :--- | :--- |
| Primary video track | `"video"` | `0` | `track_render_index` updated by `_normalize_render_indices` |
| `sfx_1`, `sfx_2`, ... | `"audio"` | `0` | Audio material uses forward-slash `path` & `check_flag = 1`; non-overlapping auto-allocated into `sfx_N` tracks |
| `studio_capcut_effects` | `"effect"` | `12000` | `EffectSegment` referencing `materials.video_effects[]` (`VideoCharacterEffectType` / `VideoSceneEffectType`) |
| `studio_captions` | `"text"` | `14000` (min `14000 + t_idx`) | Editable `TextSegment`s; `material_animations` in `extra_material_refs` |
| `studio_image_overlays` | `"video"` | `14200` | Custom / Vision-Pack PNG overlays via `add_overlay_image_to_draft` |
| `subject_cutout_overlay` | `"video"` | `14500` | Foreground alpha-matte `.mov` (`qtrle`, `argb`) rendered by `body_tracker.render_subject_cutout_overlay` so captions sit **behind** the speaker |

---

## 3. Chronological Build History (Upgrades 1–5 + Previews + Part 2)

1. **Foundation & Auto-Editor (`capcut_pipeline.py`, `capcut_draft_ops.py`)**:
   - Non-destructive silence trimming (`run_auto_editor_cut`) using `auto-editor.exe` JSON export (`_parse_timebase`) and `_compute_adaptive_threshold_pct` (FFmpeg 16kHz PCM dynamic noise-floor analysis clamped to `[4.5%, 14.0%]`).
   - Records deleted intervals in `_studio_backups/auto_editor_gaps.json` for `list_deleted_silence_gaps` and `restore_silence_gap` (with matching `target_timerange.duration == source_timerange.duration`).
   - Center pause splitter (`split_video_at_pauses`), Whisper filler-word detector & cutter (`detect_filler_words`, `cut_source_intervals_in_draft`, `_map_source_words_to_timeline`), audio fades (`apply_audio_fades`), and cut transitions (`apply_transitions_to_cuts` via `pycapcut.TransitionType`).
2. **Reframe (`apply_reframe_keyframes`)**:
   - Calls `.venv-reframe\Scripts\reframe.exe` (`vxnuaj/reframe`) with aspect/preset/deadzone/damping/face-tracking overrides, computes `fit_scale`, maps crop centers to CapCut normalized `KFTypePositionX`, `KFTypePositionY`, and `KFTypeScaleX` curved keyframes, and persists base scale curves in `_studio_backups/reframe_state.json` so Naifu Zoom multiplies cleanly on top of Reframe.
3. **Naifu Zoom (`naifu_zoom_port.py`, `apply_naifu_zooms`)**:
   - Loudness RMS + Whisper sentence-pause + hook-word detector (`detect_zoom_moments`) and caption-keyword trigger (`detect_caption_zoom_moments`).
   - Upgraded with **Smart Director Modes** (`DIRECTOR_MODES`: `smart`, `whip`, `creep`, `stair`, `punch`), YuNet/Haar face-center tracking (`_detect_face_focus_points`), `axis_mode` (`Uniform (X+Y)`, `Horizontal (X only)`, `Vertical (Y only)`, `Pan + Zoom (Focus X/Y)`), and `CURVE_PROFILES`.
   - **Part 2 Extensions:** `list_draft_zoom_targets` discovers active `studio_captions` and `studio_image_overlays` (`Caption` and `Graphic` targets); `ZoomMoment` supports `pan_end_x` / `pan_end_y` for 4-phase `pan_sweep` choreography (Zoom In → Pan Across → Ease Out to 100%); `build_capcut_curved_kf_list` & `BezierCurveGraphWidget` accept `custom_handles=(out_r, in_r)` (`nf_accel_out` / `nf_decel_in` sliders).
4. **Claude FX & Native CapCut Face/Scene FX**:
   - Wraps all 56 `claude-video-effects` (`list_claude_effects`, `apply_claude_effects_to_draft`) with `--still` single-frame PNG preview (`preview_claude_effect_still`) and `key=val` option parsing (`fx_opts`), plus target-locking onto Caption/Graphic coordinates (`fx_target_combo`) and face-center sync (`fx_face_sync`).
   - **Part 2 Extension:** `FREE_CAPCUT_NATIVE_EFFECTS` (16 free effects: 9 `[Face]` `VideoCharacterEffectType` + 7 `[Scene]` `VideoSceneEffectType`) attached via `add_native_capcut_effect_to_draft` onto `studio_capcut_effects` (`clear_native_capcut_effects`, preserved across caption GC).
5. **SFX Kit (`sfx_planner.py`, `auto_score_sfx_for_draft`)**:
   - Indexes all 320 CC0 WAVs (`SFXKitIndex`), maps all 56 `claude-video-effects` + 11 editorial events in `DEFAULT_SFX_MAP`.
   - Implements `tscaps-editor` `TONE_PROFILES` (`Tender`=0/30s, `Clean`=2/30s, `Casual`=3/30s, `Bold`=4/30s, `Playful`=5/30s), `move-peak` ease-curve offset (`0.25` Snap Out / `0.75` Slow Start / `0.50` In-Out), speech-overlap detection (`_speech_intervals_for_draft`) with `under_voiceover_db` ducking + `SPEECH_SAFE_SUBSTITUTES`, and editorial timeline scoring (`list_draft_timeline_events`, `auto_score_sfx_for_draft`).
   - Dock UI provides a 2-page category folder browser (`sfx_cat_list` → `sfx_list` via `sfx_browser_stack`) and WAV preview.
6. **TS Caps, Real Local Fonts, Rich Text, Template Cloning & Image Overlays**:
   - 15 `CAPTION_PRESETS` (4 studio presets + 11 `TS:` editorial presets).
   - `list_available_local_fonts()` scans `repos/claude-video-effects/fonts` and CapCut `AITextTemplate` / `effect` / `SystemFont` directories for `.ttf`/`.otf` fonts (filtering `__MACOSX` and `._*`).
   - Supports word-by-word pop, inline multi-span UTF-16 highlighting (`_build_inline_content_styles`), per-word custom font overrides (`word_font_overrides`, e.g., `VIRAL=PermanentMarker-Regular`), `TextShadow` colored outer glow (`glow_color_hex`, `glow_diffuse`), free CapCut `FREE_CAPCUT_TEXT_INTROS` (16), `OUTROS` (8), `LOOPS` (10), **Clone CapCut Template** (`apply_cloned_template_captions` with full UUID regeneration for `common_keyframes` and `extra_material_refs`), and `+ Image Overlay...` (`add_overlay_image_to_draft`).
7. **Ref Style, Precision Upgrade 5 & Antigravity Vision Pack (`reference_analyzer.py`)**:
   - Deep multimodal analysis (`analyze_reference_video`): RapidOCR text tracking, ROI color/stroke/pill/glow-halo classification (`_classify_roi_visual_style`), FFmpeg PCM spectral-flux SFX fingerprinting against `sfx-kit/analysis.json`, PySceneDetect/HSV cut profiling, and 3-way **Preset Fusion** (`fuse_reference_styles` combining Motion + Color/Font + SFX/Cuts).
   - **Upgrade 5 Precision:** `frame_step=1` every-frame scan mode, Ramer-Douglas-Peucker (`_rdp_simplify`) extraction of 6 normalized raw curves (`scale_x`, `scale_y`, `pos_x`, `pos_y`, `rotation`, `alpha`) replayed via `_build_raw_cloned_keyframes` (automatically disabling `uniform_scale` for squash-and-stretch), and `export_antigravity_vision_pack` (outputs `storyboard_grid.png`, `caption_crops/`, `stylesheet.ref.json`, `ANTIGRAVITY_BRIEF.md`).
8. **Body Tracking & Behind-Subject Cutouts (`body_tracker.py`)**:
   - Uses `face_landmarker.task` (468-pt), `hand_landmarker.task` (21-joint), `pose_landmarker_lite.task` (33-pt) with YuNet/Haar/YCrCb fallbacks to drive 6 caption placement modes: `standard_overlay`, `above_head`, `head_arc` (auto-pairs with CapCut `Upper Arc Ring (上弧)`), `mouth_origin`, `hand_origin`, and `behind_subject` (`selfie_segmenter.tflite` → FFmpeg `qtrle` `.mov` on `subject_cutout_overlay` at `render_index=14500`).
9. **Live 5s/10s/15s Preview Monitor & Dock UX (`studio_preview.py`, `capcut_studio_dock.py`)**:
   - `LiveVideoPlayerWidget` plays 5s/10s/15s non-destructive MP4+WAV previews inside the drawer for every tool (`render_auto_editor_preview`, `render_reframe_preview`, `render_zoom_preview`, `render_claude_fx_preview`, `render_sfx_preview`, `render_captions_preview`, `render_draft_timeline_preview`), backed by `BezierCurveGraphWidget`, `WaveformCutStripWidget`, `ImageFolderStripWidget`, and `CaptionPreviewWidget`.
   - `WheelScrollGuard` + `QScrollArea` (`ScrollBarAsNeeded` H & V) prevent combo/spinbox wheel hijacking and forward Shift+Wheel / trackpad X-scroll horizontally.

10. **Universal CapCut Catalog, Automator, Smart Assets & Spatial Fallbacks**:
   - `capcut_catalog.py` indexes all 826 free `pycapcut` assets + stylesheet matcher; `capcut_automator.py` executes 11-action `.recipe.json` pipelines atomically; `asset_analyzer.py` inspects & auto-places PNG/MP4/WAV assets in open screen space (`render_asset_placements_preview`).
   - `body_tracker.py` expands `SPATIAL_MODES` to 10 perspectives with automatic `fallback_mode` (`hand_origin`/`head_arc` -> `empty_space`/`standard_overlay` when missing landmarks) and `custom_point=(ox, oy)`.
11. **Zero-Wait Hover-Loop Galleries, Interactive Canvas & Quick Command Bridge**:
   - `preview_catalog.py` pre-bakes 12-frame `1536x72` sprite loops (`VisualEffectGalleryWidget`) so hovering or keyboard arrow navigation previews Claude FX, CapCut FX, Presets, Spatial Modes, Zoom Moves, Reframe Aspects, Filters, Masks, Clone Packs & Ref Styles at 0ms wait.
   - `InteractiveFrameCanvas` adds click-to-pick Custom Origin `(X, Y)` / Zoom Focus, interactive Drag-Zoom Box, 9:16 Safe Zones & Before/After split compare; `WaveformCutStripWidget` supports click-to-keep pause toggling + 35ms cut crossfades; `TS Caps` supports Cue-by-Cue Overrides (`cue_overrides`) and multi-clip `ClonePackStore`; `SFXBookmarkStore` adds starred SFX + Pinned Auto-Caption SFX; `BrandMemoryStore` learns user style across sessions; `InteractiveTimelineStripWidget` + `CapCutQuickBridge` (`Alt+RightClick` / `Middle-Click` / `Ctrl+Shift+Space` inside CapCut) execute natural-language prompts & 1-click actions without form filling.
12. **Custom Trendy SFX Library, Deep CapCut Animation/Compound Cloning & Decluttered Visual Controls**:
   - `sfx_planner.py` supports mounting custom user SFX folders (`CUSTOM_SFX_CONFIG`, `add_custom_sfx_folder`, `list_custom_sfx_folders`, `_scan_custom_sfx_folder`) alongside or replacing the legacy `repos/sfx-kit` (`include_legacy` flag) and transcodes `.mp3`/`.m4a`/`.aac`/`.ogg`/`.flac` to cached PCM `.wav` on demand (`ensure_wav_for_playback`); `capcut_draft_ops.add_sfx_cues_to_draft` fixes `cue_dur_us -> cue_tl_us` track-reuse collisions.
   - Deep CapCut Text Cloning (`list_template_text_clips`, `_resolve_template_container`, `_clone_single_capcut_text_cue`, `apply_cloned_template_captions(..., copy_motion=True)`) clones `material_animations` (In/Out/Loop, proportionally scaling overlapping `in`+`out` windows onto short cues while keeping CapCut GUI `start=0` semantics), `common_keyframes`, `keyframe_graph_list` ease curves (`graphID` remapping), `effects`, multi-span `styles`, AND captions nested inside Compound Clips (`materials.drafts`), while `studio_preview.read_template_clip_visual_style` + `render_clone_preview` mirror the template's real `kf_hint` (`has_motion`) and `bg_color_hex`.
   - `capcut_studio_dock.py` declutters `Reframe`, `Naifu Zoom`, and `TS Caps` by moving dense numeric spinboxes/hex inputs into collapsed `"⚙ Numbers"` drawers (`rf_adv_box`, `nf_adv_box`, `cap_adv_box`) with 1-click preset pills (`Gentle`/`Balanced`/`Tight Lock`, `Subtle`/`Viral`/`Punchy`), `Pick Point on Video` / `Draw Zoom on Video`, `★` animated clip auto-selection, `Copy Exact CapCut Motion & Keyframes`, and `SFX Kit` `+ Import Trendy SFX Folder...` / `Hide Legacy SFX Kit`.
13. **Coffee Studio Rebrand, Real-Image & Official CapCut GIF Previews, Fast Editable FX, Reel Master Preset & Instant AI Handoff (`AI_QUICKSTART_STATE.json`)**:
   - **Why CapCut Bounces to Home + Auto-Reopen Fix:** CapCut Desktop caches timelines in RAM while `.locked` exists and overwrites/ignores external JSON edits if left open. `switch_capcut_to_home` now waits strictly until both `.locked` clears and `status == "home"`, `_sync_metadata` moves the edited draft to index `0` in `root_meta_info.json`, and `open_draft_in_capcut` clicks the thumbnail cover above `HomePageDraftTitle:{draft_name}` (with double-click + Enter fallbacks) inside a verification loop until `.locked` or `status == "edit"` confirms timeline entry.
   - **Fast Editable Claude FX (`apply_claude_effects_to_draft` & `fx.py`):** Slices only the `[min_start, max_end]` timeline window via `_extract_timeline_window_mp4`, runs `fx.py` (`--preset veryfast`, `--no-text` when editable), streams stdout live via `progress_cb`, places output non-destructively onto `studio_claude_fx`, and emits editable CapCut `TextSegment`s (`studio_fx_text`) + image layers (`studio_fx_images`).
   - **Real-Asset Previews & Official CapCut Catalog (`preview_catalog.py`, `capcut_catalog.py`):** Renders `claude_fx` strips on real photo/video frames + MediaPipe segmentation (`_load_hi_res_real_sample` + `_render_real_claude_fx_frames`), reads real PCM SFX waveforms (`_compute_real_sfx_bars`), and loads official CapCut animated `.gif` previews from `%LOCALAPPDATA%\CapCut\User Data\Cache\ressdk_db\*\rp.db` (`load_official_capcut_catalog`). Cache invalidates stale strips automatically via `.preview_version = "real_v2"`.
   - **Coffee UX (`capcut_studio_dock.py`):** Branded `"Coffee — CapCut Studio"` with `F11` / `⛶` Fullscreen mode, `Focus Mode` auto-hiding top header with hover reveal (`top_hover_bar`), precision two-finger trackpad scroll (`WheelScrollGuard` with `pixelDelta` accumulation & `ChildAdded` auto-hooking), 1.85s rich button tooltips (`DelayedRichTooltipFilter`), real-time timeline playhead scrubbing + draft mtime auto-refresh, SFX visual waveform gallery (`sfx_visual_gallery`), Boxed Caption Editor (`cap_box_list`), and Ref Studio **Direct Reel URL Downloader** (`download_reference_video` via `yt-dlp`) + **Master Reel Breakdown & Topic Asset Swapper** (`build_master_reel_preset`, `remap_master_preset_for_topic`, `apply_master_reel_preset_to_draft`).
   - **Zero-Token AI Resume:** Read [`AGENTS.md`](AGENTS.md), [`AI_QUICKSTART_STATE.json`](AI_QUICKSTART_STATE.json), and [`SYMBOL_MAP.md`](SYMBOL_MAP.md) first in any new session.
14. **Editable Multi-Photo Revolving Effects on CapCut Timeline & Uncluttered Effects Studio**:
    - **Per-Photo Customization & Baked Label Parity (`repos/claude-video-effects/scripts/fx.py`, `visual_widgets.py`):** `fx.py` accepts explicit `cards: [{path, text}]` + `card_texts` arrays, drawing rounded pill labels inside `card(..., label=...)` (honoring `--no-text` when CapCut native text tracks are exported). `visual_widgets.PhotoDeckEditorWidget` provides multi-photo selection, click-to-swap thumbnails, reorder arrows, removal, and per-photo inline text fields.
    - **CapCut-Native Revolving Photo & Linked Text Tracks (`capcut_draft_ops.py`, `body_tracker.py`):** `apply_claude_effects_to_draft` routes `CARD_EDITABLE_FX` (`orbit`, `carousel-spin`, `fan-build`, `place-in-grid`, `phone-fan`, `noise`, etc.) in `"capcut_layers"` delivery mode through `_apply_editable_card_fx_to_draft()`:
      - Computes face-anchored 0.10s curved keyframes (`KFTypePositionX`, `KFTypePositionY`, `KFTypeScaleX`/`Y`, `KFTypeRotation`, `KFTypeAlpha`) for each photo `i` plus a synchronized linked CapCut `TextSegment` positioned below each photo card.
      - With `behind_person=True`, `body_tracker.render_subject_cutout_overlay(..., time_window=...)` renders a fast windowed cutout onto `studio_fx_subject_cutout` (`render_index=14500`) and splits each photo/text arc at `depth==0` crossings onto `studio_fx_photo_<N>_behind` (`14200+i`) / `studio_fx_photo_<N>_front` (`14700+i`). With `behind_person=False`, each photo stays 1 unbroken clip (`studio_fx_photo_<N>`, `studio_fx_photo_text_<N>`).
    - **Decluttered Effects Studio (`_build_effects_page`):** Splits `Visual & Photo FX` and `CapCut Built-In FX` into clean tabs, auto-hides the photo deck for non-card FX (`spotlight`, `lean-in`), adds a native color swatch picker (`QColorDialog`), and tucks `fx_opts` / `4K` / multi-effect queue into a collapsed `▸ Advanced & Multi-Effect Queue` drawer.

---

## 4. Testing & Verification Protocol

### 4.1 Environment & Commands

- **Python Interpreter:** `c:\Users\ritik_kk99eyc\Downloads\asddf\.venv\Scripts\python.exe`
- **Headless Qt Variable:** Set `QT_QPA_PLATFORM=offscreen` before running GUI tests or importing `capcut_studio_dock.py` in headless checks.
- **Syntax Check (PowerShell 5.1 safe):**
  ```powershell
  c:\Users\ritik_kk99eyc\Downloads\asddf\.venv\Scripts\python.exe -m py_compile (Get-ChildItem c:\Users\ritik_kk99eyc\Downloads\asddf\*.py).FullName
  ```
- **Full Regression Suite:**
  - Location: `tests/verify_studio.py`
  - Run command:
    ```powershell
    $env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -u tests\verify_studio.py
    ```
  - Covers `py_compile` across all modules, `SFXKitIndex` + `naifu_zoom_port` + `capcut_catalog`, `fx.py --still` per-photo card labels, CapCut 9.9 dual-mirror sync, editable 3D behind-person + flat revolving photo/text tracks, undo/redo, rich UTF-16 captions, and offscreen Qt UI (`PhotoDeckEditorWidget`, `CapCutStudioDock`, and `STARTER_PRESETS` key parity).

### 4.2 Hard Workspace Constraints

1. **Windows PowerShell 5.1 Only:** Never use bash `&&` / `||` chaining or POSIX utilities (`head`, `tail`, `grep`, `rm -rf`). Use `;`, `$?` / `$LASTEXITCODE`, and PowerShell cmdlets (`Get-ChildItem`, `Select-String`, `Remove-Item`).
2. **Never Auto-Open Browser or CapCut UI to Screenshot:** Do not launch a browser or CapCut Desktop to take verification screenshots; run `py_compile` + `QT_QPA_PLATFORM=offscreen` tests and ask the user to visually inspect CapCut if UI verification is needed.
3. **Never Delete Entire Files Without Asking:** Always confirm with the user before deleting any file.
4. **Protect `.venv` Dependency Pins:** Do **not** install conflicting packages (such as `librosa`) into `.venv\`, as they can downgrade `numpy==2.5.5` and break `opencv-python==5.1.0.95`, `mediapipe==1.3.0`, or `onnxruntime==1.32.0`. Keep `reframe` isolated in `.venv-reframe\`.

---

## 5. Where & How Future Upgrades Plug In

| Upgrade Type | Primary File(s) & Exact Extension Points |
| :--- | :--- |
| **New Studio Dock Tab / Tool Panel** | `capcut_studio_dock.py`: add `(key, label)` to `CapCutStudioDock.TOOLS`, implement `_build_<tool>_page()`, append it to `self.stack` in `_build_ui()`, and register draft-action buttons in `self._draft_action_buttons`. |
| **New Zoom Move / Bezier Speed Curve** | `naifu_zoom_port.py`: add curve tuple `(capcut_curveType, out_r, in_r)` to `CURVE_PROFILES`, add move choreography branch in `build_capcut_zoom_keyframes()`, and add UI label in `DIRECTOR_MODES` (`capcut_studio_dock.py`). Mirror easing math in `studio_preview.eval_curve_profile()`. |
| **New Caption Preset, Native Anim, or Body Mode** | `capcut_draft_ops.py`: add entries to `CAPTION_PRESETS` (keep 15+ tested cleanly in `verify_all.py`), `FREE_CAPCUT_TEXT_INTROS` / `OUTROS` / `LOOPS`, or `FREE_CAPCUT_NATIVE_EFFECTS`. For new body-tracking anchors, add a mode branch in `body_tracker.build_body_tracked_caption_kfs()` and wire the mode name into `apply_captions_to_draft()` + `dock.cap_body_mode`. |
| **New SFX Mapping or Editorial Tone** | `sfx_planner.py`: map event keys or `effect:<name>` in `DEFAULT_SFX_MAP` (verified against `SFXKitIndex` in `repos/sfx-kit/sounds.json`), add speech-safe pairs in `SPEECH_SAFE_SUBSTITUTES`, or add a profile in `TONE_PROFILES`. |
| **New Reference Extractor / Fusion Field** | `reference_analyzer.py`: extend `analyze_reference_video()` output dict (`schema_version: 2`), carry the field through `fuse_reference_styles()`, and consume it inside `capcut_draft_ops.apply_reference_stylesheet()` and `CapCutStudioDock._populate_reference_inspector()` / `_gather_edited_ref_sheet()`. |
| **New Full-Stack Batch Stage & Preset Key** | `capcut_draft_ops.py`: add stage parameters to `run_batch_stack()` and default values to every profile in `STARTER_PRESETS`. **Important:** `verify_all.py` asserts exact key parity between `dock._gather_preset_config()` and `STARTER_PRESETS["Talking Head Viral"].keys()`, so always update `STARTER_PRESETS`, `presets/*.json`, `_gather_preset_config()`, and `_apply_preset_config()` together. |
| **New Live 5s/10s/15s Preview Renderer** | `studio_preview.py`: add `render_<tool>_preview(draft_dir, ..., start_sec, duration_sec) -> tuple[Path, Path]` reusing `extract_timeline_slice()` and `_preview_cache_dir()`, then connect a button in `capcut_studio_dock.py` to `self.studio_monitor.load_video(mp4, wav, title)`. |
| **Companion Modules (`capcut_catalog.py`, `capcut_automator.py`, `asset_analyzer.py`, `preview_catalog.py`, `visual_widgets.py`, `capcut_quick_bridge.py`)** | Already implemented in root; always integrate any new action/gallery/store through `capcut_draft_ops.py`'s `_load_draft_json` / `_save_draft_json` / `run_with_safe_capcut_reload` contracts so CapCut 9.9 mirror sync and `.locked` protection are never bypassed. |
