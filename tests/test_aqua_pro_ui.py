"""Verification suite for AQUA PRO • NLE STUDIO redesign and sequential UI mechanics."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path as _P
import cv2
import numpy as np

ROOT = _P(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import aqua_ui
from aqua_ui.animations import (
    AcousticTickRulerSlider,
    AIActivityMicroIcon,
    ChromaticPrismPillButton,
    FrostedPerforatedToggle,
    PrismaticAIStatusCapsule,
    SmoothPanelTransitionStack,
    SmoothSectionSwitcher,
)
from aqua_ui.booster_vault import AIBoosterVaultPanel
from aqua_ui.effect_controls import BezierSpeedGraphCanvas, KeyframeDiamondTrackWidget, SourceEffectControlsPanel
from aqua_ui.liquid_cards import ClipCutActionCard, LiquidPresetGridWidget, SFXWaveformCard
from aqua_ui.pro_timeline import MultiTrackProTimelineWidget
from aqua_ui.program_monitor import AquaProgramMonitorPanel, StereoVUMeterWidget
import capcut_draft_ops as ops
import capcut_studio_dock as dock_mod


def _make_sample_mp4(path: Path, frames: int = 20, fps: int = 15) -> None:
    w, h = 360, 640
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    try:
        for _ in range(frames):
            frm = np.full((h, w, 3), (38, 52, 74), dtype=np.uint8)
            writer.write(frm)
    finally:
        writer.release()


def test_tokens_and_svg_icons() -> None:
    from PySide6.QtWidgets import QApplication

    _app = QApplication.instance() or QApplication([])
    assert aqua_ui.TOKENS["brand"] == "AQUA PRO \u2022 NLE STUDIO"
    assert aqua_ui.OBSIDIAN_BASE == "#0D1117"
    assert aqua_ui.PORCELAIN_REST == "#EEF2F6"
    assert aqua_ui.AQUA_CYAN == "#38BDF8"
    assert aqua_ui.format_smpte_timecode(863.4, 30.0) == "00:14:23:12"
    for name in ("magnet-snap", "sfx-waveform", "reel-ripper", "keyframe-diamond", "razor-cut"):
        ic = aqua_ui.load_aqua_svg_icon(name, 18)
        assert not ic.isNull(), f"Missing SVG icon: {name}"
    print("[PASS] AQUA PRO design tokens + SMPTE timecode + 5 SVG vector icons")


def test_aqua_panels_and_dock_integration(tmp: Path) -> None:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    vid = tmp / "surf.mp4"
    _make_sample_mp4(vid)
    draft = ops.create_draft_from_video(vid, "AquaOceanDraft", drafts_root=tmp / "projects")
    ops.add_text_overlay_to_draft(draft, "CHASING THE SWELL", 0.1, 1.2)

    win = dock_mod.CapCutStudioDock()
    assert win.objectName() == "AquaProRoot"
    # Verify normal desktop window behavior (never forced always-on-top or frameless)
    assert not bool(win.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
    assert not bool(win.windowFlags() & Qt.WindowType.FramelessWindowHint)
    assert hasattr(win, "aqua_title_bar")
    assert hasattr(win, "booster_vault")
    assert hasattr(win, "effect_controls")
    assert hasattr(win, "aqua_monitor_panel")
    assert hasattr(win, "pro_timeline")

    # Select standalone draft & populate timeline + keyframe diamonds
    win.draft_combo.addItem("AquaOceanDraft (1.3s)", draft)
    win.draft_combo.setCurrentIndex(win.draft_combo.count() - 1)
    win.resize(1360, 820)
    win.show()
    app.processEvents()

    # Exercise all 6 AI Booster tabs & liquid preset swaps
    for tab_idx in range(6):
        win.booster_vault.set_tab(tab_idx)
        app.processEvents()
    win.booster_vault.set_tab(0)
    win.booster_vault.preset_grid.select_card("golden-horizon")
    assert win.booster_vault.preset_grid.active_id() == "golden-horizon"
    assert win.booster_vault.preset_grid._cards["golden-horizon"].is_active()
    assert not win.booster_vault.preset_grid._cards["deep-ocean"].is_active()

    # Caption liquid swap
    win.booster_vault.caption_grid.select_card("Cyber Cyan Glow")
    assert win.booster_vault.caption_grid.active_id() == "Cyber Cyan Glow"

    # Workspace switcher routes cleanly across all Master Sections + Resizable Subtopics Rail
    for ws in ("Media", "Audio", "Text", "Effects", "Cut & Zoom", "Templates"):
        win._switch_aqua_workspace(ws)
        app.processEvents()
        assert win.resource_browser._current_master == ws
        assert win.resource_browser.subtopic_list.count() >= 2
    # Draggable splitter inside Left Panel resizes subtopics vs content smoothly
    assert win.resource_browser.sub_splitter.count() == 2
    win.resource_browser.sub_splitter.setSizes([145, 245])

    # Legacy alias parity
    for ws in ("Presets", "Captions", "Audio & SFX", "Color", "Editing", "AI Booster", "Audio"):
        win._switch_aqua_workspace(ws)
        app.processEvents()

    # Dedicated Text Studio + Unlimited Fonts + Instant Add Text -> Timeline -> Inspector Switch
    import font_catalog as fcat
    assert len(fcat.list_all_fonts()) >= 50
    assert win.text_studio.font_list.count() >= 20
    win._switch_aqua_workspace("Text")
    win.text_studio.quick_text_edit.setText("HELLO CAPCUT")
    win.text_studio.add_default_btn.click()
    app.processEvents()
    assert win.inspector_panel._kind == "caption"
    assert win.inspector_panel.text_group.isVisible()
    assert win.inspector_panel.txt_edit.text() == "HELLO CAPCUT"

    # Clicking an effect populates Center Effect Controls -> Inspector dynamically
    win._on_fx_gallery_selected("orbit", {"title": "Orbit Photo", "index": 0})
    app.processEvents()
    assert win.inspector_panel.effect_group.isVisible()
    win.inspector_panel.ef_headline_edit.setText("TEST HEADLINE")
    win.inspector_panel.ef_headline_edit.textEdited.emit("TEST HEADLINE")
    assert win.fx_text.text() == "TEST HEADLINE"

    # Dynamic Track creation ("Not pre-decided" tracks + clean initial state)
    empty_tracks = win.pro_timeline.canvas._default_placeholder_tracks()
    assert len(empty_tracks) == 2 and all(len(t["segments"]) == 0 for t in empty_tracks)
    n_before = len(win.pro_timeline.canvas._tracks)
    win.pro_timeline.add_trk_btn.click()
    assert len(win.pro_timeline.canvas._tracks) == n_before + 1

    # Program Monitor timecode & Stereo VU meter update
    win._on_aqua_monitor_time_changed(12.5)
    assert win.aqua_timecode_lbl.text() != "00:00:00:00"

    # Pro Timeline tracks populated from draft JSON
    v1_trk = next(t for t in win.pro_timeline.canvas._tracks if t["code"] == "V1")
    cc_trk = next(t for t in win.pro_timeline.canvas._tracks if t["code"] == "CC")
    assert len(v1_trk["segments"]) >= 1
    assert len(cc_trk["segments"]) == 2

    # Grab repaints on every custom widget cleanly
    for w in (
        win.workspace_switcher,
        win.ai_micro_icon,
        win.lock_badge,
        win.export_btn,
        win.booster_vault.section_switcher,
        win.booster_vault.blend_slider,
        win.booster_vault.min_clip_ruler,
        win.booster_vault.chk_beat_sync,
        win.booster_vault.preset_grid,
        win.effect_controls.sub_switcher,
        win.effect_controls.rot_ruler,
        win.effect_controls.kf_track,
        win.effect_controls.speed_graph,
        win.aqua_monitor_panel.vu_meter,
        win.pro_timeline.canvas,
    ):
        pm = w.grab()
        assert not pm.isNull() and pm.width() > 0

    # Exercise AQUA PRO Master Animation components directly
    assert isinstance(win.workspace_switcher, SmoothSectionSwitcher)
    assert isinstance(win.ai_micro_icon, AIActivityMicroIcon)
    assert isinstance(win.lock_badge, PrismaticAIStatusCapsule)
    assert isinstance(win.export_btn, ChromaticPrismPillButton)
    assert isinstance(win.booster_vault.section_switcher, SmoothSectionSwitcher)
    assert isinstance(win.booster_vault.stack, SmoothPanelTransitionStack)
    assert isinstance(win.effect_controls.stack, SmoothPanelTransitionStack)
    assert isinstance(win.booster_vault.chk_beat_sync, FrostedPerforatedToggle)
    assert isinstance(win.booster_vault.blend_slider, AcousticTickRulerSlider)

    assert win.ai_micro_icon.state() == "Idle"
    for st in AIActivityMicroIcon.VALID_STATES:
        win.ai_micro_icon.set_state(st)
        assert win.ai_micro_icon.state() == st
        app.processEvents()
        pm = win.ai_micro_icon.grab()
        assert not pm.isNull()
    win.ai_micro_icon.set_state("Idle")

    before_chk = win.booster_vault.chk_beat_sync.isChecked()
    win.booster_vault.chk_beat_sync.toggle()
    assert win.booster_vault.chk_beat_sync.isChecked() is (not before_chk)
    win.booster_vault.chk_beat_sync.setChecked(before_chk)

    win.booster_vault.blend_slider.setValue(60, emit_signal=True)
    assert win.booster_vault.blend_slider.value() == 60
    win.effect_controls.rot_ruler.setValue(18, emit_signal=True)
    assert win.effect_controls.rot_ruler.value() == 18

    win.lock_badge.set_busy(True)
    win.lock_badge.setText("AI Engine: Syncing")
    app.processEvents()
    win.lock_badge.set_busy(False)
    win.lock_badge.setText("AI Engine: Active")

    # Exercise 100-point NLE Benchmark additions cleanly
    from aqua_ui.nle_dialogs import (
        ExportSettingsDialog,
        PasteAttributesDialog,
        ProjectHomeDialog,
        ShortcutCheatsheetDialog,
    )

    # 1. Media Bin + Scopes + History
    assert hasattr(win.booster_vault, "media_bin") and win.booster_vault.stack.count() == 7
    win.booster_vault.media_bin.set_media_items([{"name": "surf.mp4", "path": str(vid), "resolution": "360x640", "used_count": 1}])
    assert win.booster_vault.media_bin.media_list.count() == 1
    win.effect_controls.color_scopes.update_from_rgb(np.zeros((32, 32, 3), dtype=np.uint8))
    win.effect_controls.history_panel.load_ledger([{"label": "Import Clip", "timestamp": "2026-12-16T20:00:00"}])
    assert win.effect_controls.color_scopes.grab().width() > 0

    # 2. Multi-tab ContextualInspector (Audio / Multi-select / FX stack / Reset)
    win.inspector_panel.set_fx_stack([{"id": "glow", "name": "Glow"}])
    assert win.inspector_panel.fx_stack_list.count() == 1
    win.inspector_panel.set_multi_selection(["seg_a", "seg_b"])
    assert "2 selected" in win.inspector_panel.header_lbl.text()

    # 3. Interactive Timeline (Razor, Markers, In/Out, Gutter lock/mute, Audio ducking, Overview)
    win._set_timeline_tool("razor")
    assert win.pro_timeline.canvas._tool_mode == "razor"
    win._set_timeline_tool("select")
    win.pro_timeline.canvas.add_marker(0.5, "Beat Drop")
    assert len(win.pro_timeline.canvas._markers) == 1
    win._mark_in_out(True)
    assert win.pro_timeline.canvas._in_sec is not None

    # 4. NLE Dialog instantiation check (Export / Home / Paste Attrs / Shortcuts)
    exp_d = ExportSettingsDialog(15.0, win)
    assert exp_d.export_options()["height"] == 1080
    home_d = ProjectHomeDialog(win._drafts, win)
    assert home_d.list_w.count() >= 1
    pa_d = PasteAttributesDialog("Clip 01", win)
    assert "motion" in pa_d.selected_buckets()
    sc_d = ShortcutCheatsheetDialog(win._shortcut_map, win)
    assert sc_d.table.rowCount() >= 20

    # Verify create_blank_draft + import Media Bin population + _select_draft_path sync
    blank = ops.create_blank_draft("BlankSeqTest", drafts_root=tmp / "projects")
    win._refresh_drafts()
    win._select_draft_path(blank)
    assert win._current_draft() is not None and win._current_draft().resolve() == blank.resolve()
    win._select_draft_path(draft)
    assert win.booster_vault.media_bin.media_list.count() >= 1
    assert hasattr(win, "_import_media_smart") and hasattr(win, "_create_blank_project_dialog")

    win.close()
    print("[PASS] AQUA PRO 4-panel dock, 100-point NLE features, animations, timeline & inspector")


def main() -> int:
    test_tokens_and_svg_icons()
    with tempfile.TemporaryDirectory() as td:
        test_aqua_panels_and_dock_integration(Path(td))
    print("ALL_AQUA_PRO_UI_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
