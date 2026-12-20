# SYMBOL_MAP.md — Exact Feature → File & Line Locator

> Avoid scanning whole files (`capcut_studio_dock.py` = 7,681 lines, `capcut_draft_ops.py` = 5,925 lines). Jump directly to the lines below.

## Core Draft Engine (`capcut_draft_ops.py`, 5925L)
| Responsibility | Symbols & Exact Lines |
| :--- | :--- |
| CapCut UIA home/edit bounce & reload | `_find_capcut_uia_window` L142, `switch_capcut_to_home` L218, `open_draft_in_capcut` L266, `run_with_safe_capcut_reload` L351 |
| CapCut 9.9 mirror JSON, snapshots, ledger & deps | `_get_main_timeline_dir` L407, `save_snapshot` L559, `get_snapshot_ledger` L596, `audit_draft_dependencies` L611, `collect_draft_dependencies` L653, `undo_last_edit`, `redo_last_edit`, `_load_draft_json`, `_save_draft_json` |
| Auto-Editor silence/filler/cuts | `split_video_at_pauses` L1172, `run_auto_editor_cut` L1197, `restore_silence_gap` L1354, `apply_audio_fades` L1461, `detect_filler_words` L1633, `cut_source_intervals_in_draft` L1672 |
| Reframe keyframes | `apply_reframe_keyframes` L1771 |
| Naifu Zoom & target tracking | `scan_naifu_zooms` L1988, `apply_naifu_zooms` L2047, `list_draft_zoom_targets` L2179, `apply_transitions_to_cuts` L2239 |
| Native CapCut FX & Claude FX + Editable Photo Cards | `list_claude_effects` L2294, `preview_claude_effect_still` L2314, `add_native_capcut_effect_to_draft` L2379, `clear_native_capcut_effects` L2430, `_extract_timeline_window_mp4` L2440, `clear_claude_effects_from_draft` L2513, `_resolve_card_photo_specs` L2532, `_sample_card_fx_motion` L2589, `_apply_editable_card_fx_to_draft` L2717, `apply_claude_effects_to_draft` L2909 |
| Foreground subject cutout & overlays | `_attach_subject_cutout_to_data`, `add_overlay_image_to_draft` L5164, `add_text_overlay_to_draft` L5263 |
| Standalone Import/Export & Direct Layer Ops | `import_draft_archive_or_dir` L6600, `export_draft_package_zip` L6644, `send_draft_to_capcut` L6664, `get_draft_layer_details` L6718, `update_draft_layer_properties` L6780, `delete_draft_layer` L6882 |

## GUI & Reusable Visual Widgets
| File | Key Classes & Line Numbers |
| :--- | :--- |
| `capcut_studio_dock.py` | `CaptionPreviewWidget`, `WheelScrollGuard`, `DelayedRichTooltipFilter`, `BezierCurveGraphWidget`, `WaveformCutStripWidget`, `LiveVideoPlayerWidget`, `CapCutStudioDock`, `open_standalone_workspace`, `_play_section_reveal`, `_switch_aqua_workspace`, `_on_canvas_layer_selected`, `_on_canvas_layer_edited`, `_open_storage_cleaner_dialog`, `_open_goal_recipe_dialog`, `_open_shift_background_dialog`, `_run_dk3_matrix_sfx_now`, `_auto_prune_stale_caches` |
| `aqua_ui/` | `__init__.py`, `animations.py`, `resource_browser.py` (`CapCutResourceBrowser`), `text_studio.py` (`TextStudioPanel`), `nle_dialogs.py` (`ColorScopesWidget` w/ 123-deg Vectorscope I-Line, `HistoryPanelWidget`, `ProjectMediaBinWidget` w/ Smart Trash, `ExportSettingsDialog` w/ Audio/GIF/Subtitles/Benchmark, `ProjectHomeDialog`, `PasteAttributesDialog`, `ShortcutCheatsheetDialog`, `StorageCleanerDialog`, `GoalRecipeDiffDialog`, `ShiftBackgroundDialog`), `pro_features_panel.py` (`ProTextDialog`, `ProAudioMixerDialog`, `ProColorGradeDialog`, `ProVisionCutoutDialog`, `ProWorkflowExportDialog`), `liquid_cards.py`, `effect_controls.py`, `program_monitor.py`, `pro_timeline.py`, `booster_vault.py` |
| `capcut_pro_text.py` | CapCut Pro Text Pack `#101-#116` (Curved text, Bubbles, Gradients, Soft Glow, Tracking, Case, Stack, UTF-16 substrings, Karaoke pills, Bilingual, Filler Scan, Transcript cuts, Offline SAPI5 TTS, Safe-Title HUD snap) |
| `capcut_pro_audio.py` | CapCut Pro Audio Pack `#117-#132` (Vocal isolation, De-Echo, LUFS `-14/-16/-23`, 6 Voice characters, Beat detection, Pitch shift, Volume envelopes, Stereo Pan, Loop extender, Copyright badge, Extract audio, Speed-Pitch lock, Bus submix) |
| `capcut_pro_vision.py` | CapCut Pro Vision Pack `#133-#146` (Smart Brush matte, Farneback Optical Flow 2x/4x, Polygon/Animated Masks, Face Retouch, AI Relight, Freeze Snapshot, Planar 4-corner screen warp, Video Stabilize, Motion Blur, Denoise, Multi-Face Switcher, Cutout Halo, Spill/Choke) |
| `capcut_pro_color.py` | CapCut Pro Color Pack `#147-#160` (`.cube/.3dl` 3D LUT parser/evaluator/exporter, 8-Band HSL, RGB/Luma Curves, 3-Way Lift/Gamma/Gain Wheels, Skin Protect, Reinhard Match Color, Vignette, Film Halation, Optics CA/Distortion, Auto WB, Global Adjustment Layer, 123-deg I-Line) |
| `capcut_pro_timeline_ops.py` | CapCut Pro Timeline Ops `#161-#178` (Insert/Overwrite, Split All, Ripple Q/W, 6 Speed Curve Presets, Freeze End, Reorder Tracks, Close Gaps, Align, Slip Y, Slide U, Timecode Jump `1234`, Color Tags, Disable `Shift+E`, Reverse+Optical Flow) |
| `capcut_pro_output.py` | CapCut Pro Output Pack `#179-#200` (PiP corners, Flip/90° Rot, Aspect Ratio switcher, Blur Pillarboxes, Blend Compositor, Collage Grids, Replace/Relink Media, Snapshot byte sizes, Audio/Alpha/GIF/Cover/SRT/VTT/ASS Export, HW Encoder Benchmark, Pre-Cache, Auto-Proxy, Watermark Bug, Batch Queue) |
| `dk_recipes.py` | `GOAL_RECIPES`, `build_recipe_diff_plan`, `apply_recipe_diff_plan`, `apply_shift_background_recipe` (DK-2 outcome diff engine & DK-4 cutout 1-card recipe) |
| `font_catalog.py` | `list_system_fonts`, `list_all_fonts`, `fetch_google_font_ttf` (Unlimited Google + System Fonts API cache) |
| `build_coffee_launcher.py` | Pure frameless Coffee Mug `.png`/`.ico` generator + Windows Desktop/Start Menu `.lnk` launcher builder (`Coffee Studio.lnk`) |
| `nle_workspace.py` | `AutoHideEdgePane` L51 (right-click 7px edge rail), `ContextualInspectorPanel` L283 (live Caption/Overlay/Video credentials editor) |
| `visual_widgets.py` | `SpatialCanvasMixin` (`_scene_layer_entries`, click/drag/resize/rotate), `VisualPreviewCard`, `VisualEffectGalleryWidget`, `InteractiveFrameCanvas`, `InteractiveTimelineStripWidget` (`_paint_ruler`), `EffectTimelineWidget`, `AppliedLayerTimelineWidget`, `PhotoDeckEditorWidget` |
| `image_keying.py` | `chroma_key_bgra()` (sampled-color key), `remove_person_background_bgra()` (local selfie-segmentation model), `ChromaKeyDialog` (source/transparency preview and separate PNG output) |
| `asset_library.py` | `AssetLibraryDialog` (recursive local image/video/audio/SVG browser, visual preview, audio playback/transcode worker, source/license reminder, explicit multi-select import); `image_thumbnail()` |
| `motion_templates.py` | `MOTION_TEMPLATES`, `get_motion_templates()` (original Coffee multi-image templates mapped to existing FX recipes; Bloop source assets/templates are not copied) |
| `studio_preview.py` | `eval_curve_profile`, `read_template_clip_visual_style`, `extract_timeline_slice`, `prepare_live_scene_bundle`, `render_*_preview`, `inspect_draft_window` L1502, `run_editorial_hook_checklist` L1587, `export_draft_to_mp4` |

## Companion Engines
| Module | Key Functions & Lines |
| :--- | :--- |
| `body_tracker.py` | `track_subject_anchors`, `build_body_tracked_caption_kfs`, `render_subject_cutout_overlay`, `track_object_roi` L733, `build_roi_follow_kfs` L830 |
| `repos/claude-video-effects/scripts/fx.py` (2511L) | `_card_lbl` L192, `card` L201, `fx_orbit` L299, `fx_spotlight` L338, `fx_carousel_spin` L1558, `fx_fan_build` L2178, `Tracker` L2326, `load_cards` L2380, `main` L2416 |
| `preview_catalog.py` | `ensure_real_preview_cache_version`, `get_cached_strip_path`, `bake_preview_strip`, `BrandMemoryStore`, `EffectStyleMemoryStore`, `SFXBookmarkStore`, `ClonePackStore`, `ZoomCurvePresetStore`, `StyleKitStore` L2565 |
| `reference_analyzer.py` (1607L) | `analyze_reference_video` L546, `fuse_reference_styles` L1016, `export_antigravity_vision_pack` L1094, `download_reference_video` L1208, `build_master_reel_preset` L1288, `remap_master_preset_for_topic` L1501 |
| `capcut_catalog.py` (1138L) | `resolve_effect` L815, `recommend_capcut_bundle_from_stylesheet` L948, `load_official_capcut_catalog` L995, `lookup_official_capcut_cover` L1102 |
| `capcut_automator.py` | `add_filter_to_draft`, `add_mask_to_video_clip`, `set_clip_speed`, `set_clip_transform_keyframe`, `set_clip_behind_subject`, `set_mask_keyframe` L1369, `set_speed_curve` L1434, `freeze_frame` L1503, `reverse_clip` L1559, `add_audio_track` L1622, `add_hsl_adjustment` L1717, `track_object_to_layer` L1785, `preflight_automation_recipe` L1843, `execute_automation_recipe` |
| `capcut_effect_library.py` & `capcut_tutorials.py` | Wave 1/2 `tutorials_recipes/tier0_2_pack.json` + `tier3_5_pack.json` (44/44 `@Anmol_type` effects, 9/9 `caption:*` presets, 40+ `youvilizer:*` guides) |
| `shape_renderer.py` | Procedural vector badge/frame/calligraphy/ribbon/arrow/star/border PNG overlay generator |
| `asset_analyzer.py` (1349L) | `analyze_asset` L436, `find_open_screen_zone` L602, `plan_asset_placements` L783, `apply_planned_assets_to_draft` L1230 |
| `capcut_quick_bridge.py` (899L) | `parse_prompt_to_recipe` L142, `CapCutQuickPalette` L466, `CapCutFloatingLauncher` L663, `CapCutQuickBridge` L743 |
| `naifu_zoom_port.py` | `detect_zoom_moments` L158, `detect_caption_zoom_moments` L253, `build_capcut_zoom_keyframes` L316, `build_capcut_curved_kf_list` L469, `simplify_camera_path_keyframes` L555, `smooth_cross_cut_momentum` L601 |
| `sfx_planner.py` | `apply_sfx_overrides` L184, `ensure_wav_for_playback`, `add_custom_sfx_folder`, `SFXKitIndex`, `plan_sfx_cues`, `EVENT_TO_SFX_RULES_30FPS`, `CATEGORY_TRIM_DB`, `measure_wav_onset_apex_sec`, `plan_rules_events_from_draft_actions` |
| `capcut_vpn_guard.py` (446L) | `is_proton_vpn_connected` L173, `turn_on_proton_vpn` L204, `turn_off_proton_vpn` L273, `watch_loop` L373 |

## Static Effect Analysis
| File | Responsibility |
| :--- | :--- |
| `effect_script_analyzer.py` | `analyze_source()` parses Python AST without executing it; `analyze_file()` reads a script; CLI `--effect` and `--json-out` produce source-located evidence. Output remains `analysis_only`; it is not a draft/apply format. |
| `effect_capability_map.py` | `match_recipe_capabilities()` attaches conservative CapCut-path candidates, source lines, support classes, gaps, and fallback disposition; checks candidate titles against the read-only local CapCut cache. It never mutates drafts. |
| `EFFECT_TRANSLATOR_ARCHITECTURE.md` | Effect recipe findings, IR design, CapCut matching policy, staged implementation, and precision risks. |
| `effect_motion.py` | Pure shared motion curves; `fan_build_curve()` is used by Python rendering and editable CapCut sampling. It shares timing/angles, not face geometry. |
| `effect_native_routes.py` | Single source for whole-recipe native approximation routes and their constraints; currently standalone `moody` to a grade filter plus Vignette. |

## GPU Shader & Proxy Preview Engine
| File | Key Symbols & Responsibility |
| :--- | :--- |
| `proxy_cache.py` | `draft_proxy_dir`, `ensure_video_proxy` (`h264_qsv` / `libx264` 540p GOP=8), `ensure_audio_pcm_and_peaks`, `build_timeline_audio_mix`, `prune_proxy_and_preview_caches`, `scan_storage_buckets`, `clean_storage_bucket` |
| `timeline_dag.py` | `TimelineScene.from_draft`, `set_override`, `evaluate_at`, `evaluate_keyframe_list`, `resolve_mask_shape_id`, `resolve_fx_mode_id` |
| `frame_server.py` | `FrameServer` (PyAV GOP decoder + 180-frame LRU RAM cache), `extract_slice_frames_pyav` |
| `audio_engine.py` | `pack_pcm_wav_bytes`, `MemoryAudioEngine` (`play_range`, `play_scrub_blip`, `stop` via `SND_MEMORY`) |
| `gl_preview_canvas.py` | `GLPreviewCanvas(SpatialCanvasMixin, QOpenGLWidget)`, `is_gpu_canvas_supported`, `build_shader_source`; shaders in `shaders/nle_compositor.vert` & `shaders/nle_compositor.frag` |

---

## Coffee v3 Overhaul (Waves 1–5 Additions)
- **`coffee_cli.py`**: Universal AI CLI & JSON control bus (`--describe-ai`, `inspect-draft`, `transcribe`, `apply-captions`, `apply-fx`, `analyze-target`, `apply-tutorial`, `edit-layer`, `keyframe`, `undo`, `redo`, `export`).
- **`capcut_draft_ops.py`**: `load_compound_fx_groups()`, `save_compound_fx_groups()` (`_studio_backups/compounds.json`), `_split_cue_into_lines()`, `lines_per_cue` + `line_styles` + `apply_to_all` in `apply_captions_to_draft()`, `language` (`hinglish`) in `transcribe_to_srt_cues()`, `glow_hex`/`border_width` persistence in `update_draft_layer_properties()`, relativity/target anchor scaling in `_apply_editable_card_fx_to_draft()`.
- **`body_tracker.py`**: `analyze_frame_relativity()` returning `{anchor_x, anchor_y, face_ratio, relativity_scale, distance_tag, detected}`.
- **`studio_preview.py`**: `_unique_preview_path()` preventing Windows `WinError 32` file locks when previewing rapidly.
- **`visual_widgets.py` / `gl_preview_canvas.py`**: `"target_circle"` interactive canvas mode (`targetPointConfirmed` signal) + MIME drag support on `VisualPreviewCard`.
- **`aqua_ui/pro_timeline.py`**: Compound FX single-layer collapse + double-click Breakdown Sub-Timeline (`enter_compound_breakdown()`, `exit_compound_breakdown()`, `"← Back to Main Timeline"`), vertical gutter track reorder (`trackReordered`), playhead scrub anywhere.
- **`aqua_ui/nle_dialogs.py`**: `ProjectMediaBinWidget` 112x68 `IconMode` grid + 5-frame cached hover scrub thumbnails (`_sample_video_icons`, `_advance_hover_thumbnail`).
- **`nle_workspace.py`**: `ContextualInspectorPanel.mask_group` (deep Masking shape/feather/roundness/center/invert + `◆ Mask KF`) and `border_width_spin` + `glow_btn` controls.
- **`preview_catalog.py`**: `SFXBookmarkStore.set_caption_sfx_pool()` & `pick_next_caption_sfx()` (non-repeating 4–5 sound caption pool).
- **`capcut_studio_dock.py`**: CapCut Single-Panel Adaptive Context Mode (`_set_single_panel_mode`, `_show_context_inspector`), Target Circle & Master Size/Speed sliders, Hinglish Whisper selector, Multi-Line per-line caption editor, Random SFX Pool, and searchable `202 Tutorials` browser (`_build_tutorials_browser_page`).
