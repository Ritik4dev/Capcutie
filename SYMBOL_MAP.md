# SYMBOL_MAP.md — Exact Feature → File & Line Locator

> Avoid scanning whole files (`capcut_studio_dock.py` = 7,681 lines, `capcut_draft_ops.py` = 5,925 lines). Jump directly to the lines below.

## Core Draft Engine (`capcut_draft_ops.py`, 5925L)
| Responsibility | Symbols & Exact Lines |
| :--- | :--- |
| CapCut UIA home/edit bounce & reload | `_find_capcut_uia_window` L142, `switch_capcut_to_home` L218, `open_draft_in_capcut` L266, `run_with_safe_capcut_reload` L351 |
| CapCut 9.9 mirror JSON, snapshots & GC | `_get_main_timeline_dir` L407, `save_snapshot` L559, `undo_last_edit` L581, `redo_last_edit` L604, `_gc_unreferenced_materials` L627, `_load_draft_json` L658, `_normalize_render_indices` L662, `_save_draft_json` L677, `_sync_metadata` L731 |
| Auto-Editor silence/filler/cuts | `split_video_at_pauses` L1172, `run_auto_editor_cut` L1197, `restore_silence_gap` L1354, `apply_audio_fades` L1461, `detect_filler_words` L1633, `cut_source_intervals_in_draft` L1672 |
| Reframe keyframes | `apply_reframe_keyframes` L1771 |
| Naifu Zoom & target tracking | `scan_naifu_zooms` L1988, `apply_naifu_zooms` L2047, `list_draft_zoom_targets` L2179, `apply_transitions_to_cuts` L2239 |
| Native CapCut FX & Claude FX + Editable Photo Cards | `list_claude_effects` L2294, `preview_claude_effect_still` L2314, `add_native_capcut_effect_to_draft` L2379, `clear_native_capcut_effects` L2430, `_extract_timeline_window_mp4` L2440, `clear_claude_effects_from_draft` L2513, `_resolve_card_photo_specs` L2532, `_sample_card_fx_motion` L2589, `_apply_editable_card_fx_to_draft` L2717, `apply_claude_effects_to_draft` L2909 |
| Foreground subject cutout | `_attach_subject_cutout_to_data` L4796 |

## GUI & Reusable Visual Widgets
| File | Key Classes & Line Numbers |
| :--- | :--- |
| `capcut_studio_dock.py` (7681L) | `CaptionPreviewWidget` L270, `WheelScrollGuard` L532, `DelayedRichTooltipFilter` L639, `BezierCurveGraphWidget` L744, `WaveformCutStripWidget` L817, `LiveVideoPlayerWidget` L931, `CapCutStudioDock` L1214, `_build_ui` L1352, `_build_auto_editor_page` L1603, `_build_reframe_page` L1828, `_build_naifu_page` L1966, `_build_effects_page` L2210, `_build_sfx_page` L2517, `_build_tscaps_page` L2688, `_build_reference_page` L3206, `_build_assets_page` L3539, `_gather_preset_config` L4061, `_apply_preset_config` L4127, `_on_fx_type_changed` L5159, `_build_fx_item_from_ui` L5165, `_preview_fx_still` L5246, `_preview_fx_video` L5266, `_apply_effects` L5343 |
| `visual_widgets.py` (1832L) | `VisualPreviewCard` L224, `VisualEffectGalleryWidget` L482, `InteractiveFrameCanvas` L859, `InteractiveTimelineStripWidget` L1234, `PhotoDeckEditorWidget` L1561 |
| `studio_preview.py` (1200L) | `eval_curve_profile` L37, `read_template_clip_visual_style` L89, `extract_timeline_slice` L261, `render_auto_editor_preview` L341, `render_reframe_preview` L424, `render_zoom_preview` L514, `render_claude_fx_preview` L616, `render_sfx_preview` L670, `render_captions_preview` L760, `render_draft_timeline_preview` L947, `render_asset_placements_preview` L996, `render_clone_preview` L1065, `render_automator_preview` L1104 |

## Companion Engines
| Module | Key Functions & Lines |
| :--- | :--- |
| `body_tracker.py` (697L) | `track_subject_anchors` L141, `build_body_tracked_caption_kfs` L419, `render_subject_cutout_overlay` L561 (supports `time_window=(ws, we)`) |
| `repos/claude-video-effects/scripts/fx.py` (2511L) | `_card_lbl` L192, `card` L201, `fx_orbit` L299, `fx_spotlight` L338, `fx_carousel_spin` L1558, `fx_fan_build` L2178, `Tracker` L2326, `load_cards` L2380, `main` L2416 |
| `preview_catalog.py` (2517L) | `ensure_real_preview_cache_version` L1484, `get_cached_strip_path` L1501, `bake_preview_strip` L1619, `BrandMemoryStore` L1710, `SFXBookmarkStore` L1945, `ClonePackStore` L2114, `ZoomCurvePresetStore` L2440 |
| `reference_analyzer.py` (1607L) | `analyze_reference_video` L546, `fuse_reference_styles` L1016, `export_antigravity_vision_pack` L1094, `download_reference_video` L1208, `build_master_reel_preset` L1288, `remap_master_preset_for_topic` L1501 |
| `capcut_catalog.py` (1138L) | `resolve_effect` L815, `recommend_capcut_bundle_from_stylesheet` L948, `load_official_capcut_catalog` L995, `lookup_official_capcut_cover` L1102 |
| `capcut_automator.py` (785L) | `add_filter_to_draft` L141, `add_mask_to_video_clip` L185, `set_clip_speed` L273, `set_clip_transform_keyframe` L324, `set_clip_behind_subject` L368, `execute_automation_recipe` L719 |
| `asset_analyzer.py` (1349L) | `analyze_asset` L436, `find_open_screen_zone` L602, `plan_asset_placements` L783, `apply_planned_assets_to_draft` L1230 |
| `capcut_quick_bridge.py` (899L) | `parse_prompt_to_recipe` L142, `CapCutQuickPalette` L466, `CapCutFloatingLauncher` L663, `CapCutQuickBridge` L743 |
| `naifu_zoom_port.py` (510L) | `detect_zoom_moments` L158, `detect_caption_zoom_moments` L253, `build_capcut_zoom_keyframes` L316, `build_capcut_curved_kf_list` L469 |
| `sfx_planner.py` (482L) | `ensure_wav_for_playback` L180, `add_custom_sfx_folder` L222, `SFXKitIndex` L278, `plan_sfx_cues` L350 |
| `capcut_vpn_guard.py` (446L) | `is_proton_vpn_connected` L173, `turn_on_proton_vpn` L204, `turn_off_proton_vpn` L273, `watch_loop` L373 |
