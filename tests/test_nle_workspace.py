"""Integration tests for Coffee Standalone NLE Workspace, Auto-Hide Rails, Direct Canvas Edit & MP4 Export."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import capcut_draft_ops as ops
import capcut_studio_dock as dock_mod
import nle_workspace as nlew
import studio_preview as sprev
import timeline_dag as tdag


def _make_sample_mp4(path: Path, frames: int = 30, fps: int = 15, w: int = 360, h: int = 640) -> None:
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    try:
        for i in range(frames):
            frm = np.zeros((h, w, 3), dtype=np.uint8)
            frm[:, :, 0] = 35
            frm[:, :, 1] = 48
            frm[:, :, 2] = 68
            cv2.circle(frm, (w // 2, h // 3 + int(8 * np.sin(i * 0.25))), 42, (200, 210, 230), -1)
            writer.write(frm)
    finally:
        writer.release()


def test_standalone_import_export_and_direct_layer_ops(tmp: Path) -> None:
    vid = tmp / "input_clip.mp4"
    _make_sample_mp4(vid)
    standalone_root = tmp / "standalone_projects"

    # 1. Create standalone project without CapCut running
    draft = ops.create_draft_from_video(vid, "StandaloneNLETest", drafts_root=standalone_root)
    assert (draft / "Timelines").is_dir()

    # Add an overlay & a caption
    ov_img = tmp / "badge.png"
    Image.new("RGBA", (180, 120), (56, 189, 248, 220)).save(ov_img)
    ov_res = ops.add_overlay_image_to_draft(draft, ov_img, 0.1, 1.8, pos_x=0.1, pos_y=0.25, scale_x=0.9, scale_y=0.9)
    ov_id = str(ov_res["segment_id"])

    txt_res = ops.add_text_overlay_to_draft(draft, "COFFEE TEST", 0.0, 1.8, size=10.0, color_hex="#FFFFFF")
    txt_id = str(txt_res["segment_id"])

    # 2. Direct inspection + mutation of text credentials & transform
    details = ops.get_draft_layer_details(draft, txt_id)
    assert details["kind"] == "caption" and details["text"] == "COFFEE TEST"
    updated = ops.update_draft_layer_properties(
        draft,
        txt_id,
        {"text": "UPDATED HERO", "font_size": 14.5, "color_hex": "#38BDF8", "x": 0.15, "y": -0.25, "rotation": 6.0},
        save_undo=True,
    )
    assert updated["text"] == "UPDATED HERO"
    assert abs(updated["font_size"] - 14.5) < 0.01
    assert updated["color_hex"] == "#38BDF8"
    assert abs(updated["x"] - 0.15) < 0.01

    # Verify CapCut 9.9 mirror sync intact
    data_root = json.loads((draft / "draft_content.json").read_text(encoding="utf-8"))
    tl_json = ops._get_primary_timeline_json(draft)
    data_tl = json.loads(tl_json.read_text(encoding="utf-8"))
    assert data_root == data_tl

    # 3. TimelineScene DAG IDs + <1ms RAM layer override
    scene = tdag.TimelineScene.from_draft(draft)
    ev0 = scene.evaluate_at(0.5)
    assert ev0.primary_segment_id
    assert any(c.segment_id == txt_id and c.text == "UPDATED HERO" for c in ev0.active_captions)
    assert any(o.get("segment_id") == ov_id for o in ev0.active_overlays)

    scene.set_layer_override(txt_id, {"text": "RAM PREVIEW", "x": -0.3})
    ev_ram = scene.evaluate_at(0.5)
    cap_ram = next(c for c in ev_ram.active_captions if c.segment_id == txt_id)
    assert cap_ram.text == "RAM PREVIEW" and abs(cap_ram.x_norm - (-0.3)) < 1e-4

    # 4. Standalone MP4 Export (direct compositor + audio mux, no CapCut)
    out_mp4 = tmp / "exported_nle.mp4"
    exported = sprev.export_draft_to_mp4(draft, out_mp4, width=270, height=480, fps=15.0)
    assert exported.exists() and exported.stat().st_size > 2000
    cap_chk = cv2.VideoCapture(str(exported))
    ok_frm, frm_out = cap_chk.read()
    cap_chk.release()
    assert ok_frm and frm_out is not None and frm_out.shape[:2] == (480, 270)

    # 5. Export .zip package & re-import into standalone root
    out_zip = tmp / "pkg.zip"
    ops.export_draft_package_zip(draft, out_zip, collect_media=True)
    assert out_zip.exists() and out_zip.stat().st_size > 2000
    reimp_root = tmp / "reimported"
    reimp = ops.import_draft_archive_or_dir(out_zip, target_root=reimp_root)
    assert ops._get_primary_timeline_json(reimp).exists()

    # 6. Delete layer cleanly
    assert ops.delete_draft_layer(draft, ov_id)
    assert ops.get_draft_layer_details(draft, ov_id) == {}
    print("[PASS] Standalone project lifecycle, direct layer ops, MP4 export & ZIP roundtrip")


def test_nle_dock_autohide_and_canvas_selection(tmp: Path) -> None:
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    vid = tmp / "ui_nle.mp4"
    _make_sample_mp4(vid, frames=20, fps=15)
    draft = ops.create_draft_from_video(vid, "UINLETest", drafts_root=tmp / "ui_projects")
    txt_res = ops.add_text_overlay_to_draft(draft, "CLICK ME", 0.0, 1.5, pos_x=0.0, pos_y=0.0, size=12.0)
    txt_id = str(txt_res["segment_id"])

    win = dock_mod.CapCutStudioDock()
    win.draft_combo.addItem("UINLETest (1.3s)", draft)
    win.draft_combo.setCurrentIndex(win.draft_combo.count() - 1)
    win._toggle_tool("effects")
    win.resize(1240, 760)
    win.show()
    app.processEvents()

    # Verify NLE panes, Import/Export menus, Timeline & Inspector exist
    assert hasattr(win, "workspace_h_splitter")
    assert hasattr(win, "right_v_splitter")
    assert hasattr(win, "import_btn") and hasattr(win, "export_btn")
    assert hasattr(win, "nle_layer_timeline") and hasattr(win, "inspector_panel")
    assert win.studio_monitor.isVisible()

    # Auto-Hide Edge Rail behavior
    win.inspector_pane.set_auto_hide(True)
    app.processEvents()
    assert win.inspector_pane.is_auto_hide()
    assert win.inspector_pane.maximumWidth() == nlew.AutoHideEdgePane.RAIL_THICKNESS
    win.inspector_pane.reveal_from_hover()
    app.processEvents()
    assert win.inspector_pane._wrap.isVisible()
    win.inspector_pane.set_auto_hide(False)

    # Simulate direct canvas selection + drag on preview monitor
    scene = tdag.TimelineScene.from_draft(draft)
    ev = scene.evaluate_at(0.5)
    canvas = win.studio_monitor.video_lbl
    canvas.setFixedSize(360, 640)
    win.studio_monitor._live_scene = scene
    canvas.set_eval_state_only(ev)
    rect = canvas.displayed_pixmap_rect()
    entries = canvas._scene_layer_entries(rect)
    cap_ent = next(e for e in entries if e["segment_id"] == txt_id)

    # Click directly on caption -> selects caption & opens Inspector credentials
    click_pt = QPointF(cap_ent["cx"], cap_ent["cy"])
    press_ev = QMouseEvent(
        QMouseEvent.Type.MouseButtonPress,
        click_pt,
        click_pt,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    assert canvas._handle_hud_mouse_press(press_ev)
    assert canvas.selected_layer() == ("caption", txt_id)
    assert win.inspector_panel.txt_edit.text() == "CLICK ME"

    # Drag right by 40px and release -> commits updated pos_x into draft JSON
    move_pt = QPointF(cap_ent["cx"] + 40.0, cap_ent["cy"] - 20.0)
    move_ev = QMouseEvent(
        QMouseEvent.Type.MouseMove,
        move_pt,
        move_pt,
        Qt.MouseButton.NoButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    assert canvas._handle_hud_mouse_move(move_ev)
    rel_ev = QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease,
        move_pt,
        move_pt,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    assert canvas._handle_hud_mouse_release(rel_ev)
    saved_after = ops.get_draft_layer_details(draft, txt_id)
    assert saved_after["x"] > 0.05 and saved_after["y"] > 0.02

    # Edit text copy in Inspector -> updates draft JSON
    win.inspector_panel.txt_edit.setText("EDITED INLINE")
    win.inspector_panel._commit_current()
    assert ops.get_draft_layer_details(draft, txt_id)["text"] == "EDITED INLINE"

    win.close()
    print("[PASS] NLE Split UI, Auto-Hide Edge Rails, Canvas Click/Drag & Live Inspector")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_standalone_import_export_and_direct_layer_ops(tmp)
        test_nle_dock_autohide_and_canvas_selection(tmp)
    print("ALL_NLE_WORKSPACE_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
