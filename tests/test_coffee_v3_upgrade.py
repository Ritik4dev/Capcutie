"""Verification suite for Coffee — CapCut Studio v3 upgrade (Waves 1–5)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
from PIL import Image

import body_tracker as bt
import capcut_draft_ops as ops
import capcut_tutorials as tutorials
import preview_catalog as pcat
import studio_preview as sprev


def _make_sample_mp4(path: Path, *, w: int = 360, h: int = 640, frames: int = 24, fps: float = 12.0) -> None:
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    vw = cv2.VideoWriter(str(path), fourcc, fps, (w, h))
    for i in range(frames):
        frm = np.zeros((h, w, 3), dtype=np.uint8)
        frm[:, :, 0] = 35
        frm[:, :, 1] = 65 + (i * 4) % 90
        frm[:, :, 2] = 110
        cv2.circle(frm, (w // 2, h // 3), 42, (200, 180, 160), -1)
        vw.write(frm)
    vw.release()


def _make_sample_png(path: Path, color: tuple[int, int, int]) -> None:
    Image.new("RGB", (240, 320), color).save(path, format="PNG")


def test_unique_preview_paths_and_relativity(tmp: Path) -> None:
    p1 = sprev._unique_preview_path(tmp, "unit_test", ".mp4")
    p2 = sprev._unique_preview_path(tmp, "unit_test", ".mp4")
    assert p1 != p2 and p1.suffix == ".mp4" and p2.suffix == ".mp4"

    vid = tmp / "portrait.mp4"
    _make_sample_mp4(vid)
    rel = bt.analyze_frame_relativity(vid, time_sec=0.25, target_norm=(0.1, 0.2))
    for key in ("anchor_x", "anchor_y", "face_ratio", "relativity_scale", "distance_tag", "detected"):
        assert key in rel
    assert 0.35 <= float(rel["relativity_scale"]) <= 2.4
    print("[PASS] Unique preview paths (WinError 32 guard) & frame relativity analyzer")


def test_compound_fx_and_multiline_captions(tmp: Path) -> None:
    from PySide6.QtWidgets import QApplication
    from aqua_ui.pro_timeline import MultiTrackProTimelineWidget

    app = QApplication.instance() or QApplication([])
    vid = tmp / "clip.mp4"
    _make_sample_mp4(vid, frames=72, fps=12.0)  # 6.0s video
    img_dir = tmp / "cards"
    img_dir.mkdir(exist_ok=True)
    for i, col in enumerate(((240, 90, 70), (70, 190, 240))):
        _make_sample_png(img_dir / f"c{i}.png", col)

    draft = ops.create_draft_from_video(vid, "CompoundCapTest", drafts_root=tmp / "drafts")
    fx_plan = [
        {
            "fx": "orbit",
            "name": "Orbit Test",
            "start": 0.5,
            "end": 3.5,
            "images": str(img_dir),
            "count": 2,
            "text": "TEST HEADLINE",
            "behind_person": False,
            "target_anchor": [0.1, 0.2],
            "relativity_scale": 1.15,
            "master_size": 1.1,
        }
    ]
    ops.apply_claude_effects_to_draft(draft, fx_plan, fast_render=True, replace_existing=True)
    cmps = ops.load_compound_fx_groups(draft)
    assert len(cmps) == 1
    assert len(cmps[0]["member_ids"]) >= 2

    data = ops._load_draft_json(draft)
    tl = MultiTrackProTimelineWidget()
    tl.resize(900, 300)
    tl.show()
    tl.load_draft_data(data, compounds=cmps)
    fx_trk = next((t for t in tl.canvas._tracks if t["code"] == "FX"), None)
    assert fx_trk is not None and len(fx_trk["segments"]) == 1
    cid = fx_trk["segments"][0]["compound_fx_id"]
    tl.enter_compound_breakdown(cid)
    assert tl.breakdown_bar.isVisible()
    assert tl.canvas.active_compound_descriptor() is not None
    tl.exit_compound_breakdown()
    assert not tl.breakdown_bar.isVisible()

    # Multi-line captions over a 5s cue duration + non-repeating SFX pool
    cues = [ops.SRTCue(1, 0.2, 5.2, "This one edit trick changes everything today")]
    n_caps = ops.apply_captions_to_draft(
        draft,
        cues,
        "TS Hormozi Bold",
        lines_per_cue=3,
        line_styles=[
            {"color_hex": "#FFFFFF", "anim": "pop-in"},
            {"color_hex": "#38BDF8", "anim": "rise-in"},
            {"color_hex": "#FFD60A", "anim": "snap-in"},
        ],
        apply_to_all=True,
    )
    assert n_caps == 1
    d_after = ops._load_draft_json(draft)
    cap_trks = [t for t in d_after.get("tracks", []) if str(t.get("name") or "").startswith("studio_captions")]
    assert len(cap_trks) == 3

    store = pcat.SFXBookmarkStore(tmp / "prefs")
    store.set_caption_sfx_pool(["sfx_a", "sfx_b", "sfx_c", "sfx_d"], mode="random_pool")
    picks = []
    prev = ""
    for ci in range(5):
        nx = store.pick_next_caption_sfx(ci, prev)
        assert nx and nx != prev
        picks.append(nx)
        prev = nx
    app.processEvents()
    print("[PASS] Compound FX collapse/breakdown, 3-line captions & non-repeating SFX pool")


def test_dock_v3_ui_and_tutorials(tmp: Path) -> None:
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QApplication
    import capcut_studio_dock as dock_mod

    app = QApplication.instance() or QApplication([])
    vid = tmp / "dock_clip.mp4"
    _make_sample_mp4(vid, frames=36, fps=12.0)
    draft = ops.create_draft_from_video(vid, "CoffeeV3DockDraft", drafts_root=tmp / "dock_projects")

    win = dock_mod.CapCutStudioDock()
    win.draft_combo.addItem("CoffeeV3DockDraft (3.0s)", draft)
    win.draft_combo.setCurrentIndex(win.draft_combo.count() - 1)
    win.resize(1380, 840)
    win.show()
    app.processEvents()

    # 1. Target Circle & relativity confirmation
    win.studio_monitor.set_collapsed(False)
    win.studio_monitor.set_target_circle_mode(True)
    assert win.studio_monitor.video_lbl.interaction_mode() == "target_circle"
    win.studio_monitor.targetPointConfirmed.emit(0.12, -0.05)
    assert win._fx_target_anchor == (0.12, -0.05)
    assert "Target (+0.12,-0.05)" in win.fx_relativity_badge.text()

    # 2. Adaptive single-panel switch back & forth
    win._on_fx_gallery_selected("orbit", {"title": "Orbit Photo", "index": 0})
    assert win.left_mode_stack.currentIndex() == 1
    win.context_back_btn.click()
    assert win.left_mode_stack.currentIndex() == 0

    # 3. Playhead stick scrub on empty timeline area
    tl = win.pro_timeline.canvas
    tl.resize(800, 220)
    x_mid = tl._GUTTER + (tl.width() - tl._GUTTER) * 0.5
    empty_y = min(float(tl.height()) - 10.0, float(tl._RULER_H) + len(tl._tracks) * float(tl._row_h) + 16.0)
    ev = QMouseEvent(
        QMouseEvent.Type.MouseButtonPress,
        QPointF(x_mid, empty_y),
        QPointF(x_mid, empty_y),
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    tl.mousePressEvent(ev)
    assert tl._playhead > 0.5

    # 4. Mask, Stroke & Glow, Hinglish, Multi-line, and 202 Tutorials UI
    assert hasattr(win.inspector_panel, "mask_group")
    assert hasattr(win.inspector_panel, "kf_mask_btn")
    assert hasattr(win.inspector_panel, "border_width_spin")
    assert hasattr(win.inspector_panel, "glow_btn")
    langs = [win.cap_lang_combo.itemData(i) for i in range(win.cap_lang_combo.count())]
    assert "hinglish" in langs
    assert win.cap_lines_spin.maximum() == 3
    assert win.tut_browser_list.count() == len(tutorials.list_tutorials())
    assert win.tut_browser_list.count() >= 190
    print(f"[PASS] Coffee v3 Dock UI checks ({win.tut_browser_list.count()} tutorials visible)")


def test_coffee_cli_control_bus(tmp: Path) -> None:
    vid = tmp / "cli_vid.mp4"
    _make_sample_mp4(vid, frames=30, fps=10.0)
    draft = ops.create_draft_from_video(vid, "CliDraft", drafts_root=tmp / "cli_projects")

    def _run_cli(*args: str) -> dict:
        res = subprocess.run(
            [str(ROOT / ".venv" / "Scripts" / "python.exe"), str(ROOT / "coffee_cli.py"), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        assert res.returncode == 0, f"CLI failed ({args}): {res.stdout}\n{res.stderr}"
        return json.loads(res.stdout)

    schema_out = _run_cli("--describe-ai")
    assert schema_out["ok"] and "apply-fx" in schema_out["schema"]["commands"]

    tuts_out = _run_cli("list-tutorials")
    assert tuts_out["ok"] and tuts_out["count"] >= 190

    txt_out = _run_cli("add-text", "--draft", str(draft), "--text", "AI CLI ROCKS", "--glow-color", "#38BDF8")
    assert txt_out["ok"]
    sid = txt_out["result"]["segment_id"]

    insp_out = _run_cli("inspect-draft", "--draft", str(draft))
    assert insp_out["ok"] and any(
        s["id"] == sid for t in insp_out["tracks"] for s in t["segments"]
    )
    print("[PASS] coffee_cli.py AI control bus verified end-to-end")


def test_real_tutorials_and_effects_fixes(tmp: Path) -> None:
    import capcut_automator as auto_eng
    import capcut_catalog as cat
    import timeline_dag as tdag

    vid = tmp / "real_fx.mp4"
    _make_sample_mp4(vid, frames=60, fps=12.0)  # 5.0s
    draft = ops.create_draft_from_video(vid, "RealFxTutDraft", drafts_root=tmp / "real_projects")

    # 1. Test 1 of the 421 cat.resolve_effect() tuple-based CapCut FX that crashed with TypeError before
    first_scene_disp = cat.list_all_free_scene_effects()[0][0]
    nat_res = ops.add_native_capcut_effect_to_draft(draft, first_scene_disp, 0.2, 2.0)
    assert nat_res["effect"] == first_scene_disp
    # Overlapping second native effect allocates non-overlapping effect track
    ops.add_native_capcut_effect_to_draft(draft, first_scene_disp, 0.5, 2.2)
    d_nat = ops._load_draft_json(draft)
    eff_trks = [t for t in d_nat.get("tracks", []) if t.get("type") == "effect"]
    assert len(eff_trks) == 2

    # 2. Verify TimelineScene evaluates common_keyframes on card overlays (previously frozen alpha=0.0)
    img_dir = tmp / "cards_real"
    img_dir.mkdir(exist_ok=True)
    _make_sample_png(img_dir / "c0.png", (250, 120, 40))
    _make_sample_png(img_dir / "c1.png", (40, 180, 250))
    ops.apply_claude_effects_to_draft(
        draft,
        [{"fx": "orbit", "start": 0.2, "end": 3.0, "images": str(img_dir), "count": 2, "behind_person": False}],
        fast_render=True,
        replace_existing=True,
    )
    scene = tdag.TimelineScene.from_draft(draft)
    ev_mid = scene.evaluate_at(1.2)
    assert any(float(ov.get("alpha", 0.0)) > 0.5 for ov in ev_mid.active_overlays), "Card FX stayed invisible at alpha=0!"

    # 3. Execute & preview multi-step tutorials that previously crashed preview_automation_recipe()
    for tid in (
        "effect:01-stacked-typography-lockup",
        "effect:04-slide-up-blur-text",
        "effect:08-colour-isolation-hsl",
        "effect:09-light-sweep-curves-mask",
        "effect:10-spotlight-mask-text",
        "effect:31-blink-glitch-text",
        "effect:43-blur-instead-of-glow",
        "youvilizer:2jWSEk0maLs-capcut-flash-effect",
        "youvilizer:RMEkfPcM5jM-glow-up-effect",
        "youvilizer:YGhgOe0HsFg-trending-blur-text-animation",
    ):
        recipe = tutorials.build_tutorial_recipe(tid, start_sec=0.2, duration_sec=2.0)
        assert len(recipe) >= 1
        out_res = auto_eng.execute_automation_recipe(draft, recipe)
        assert out_res["ok"], f"Tutorial {tid} failed: {out_res}"

    # Verify previously-crashing multi-step effect preview works!
    p_vid, p_wav, _note = tutorials.preview_automation_recipe(
        draft,
        tutorials.build_tutorial_recipe("effect:09-light-sweep-curves-mask", start_sec=0.2, duration_sec=1.5),
        start_sec=0.2,
        duration_sec=1.5,
    )
    assert p_vid.exists() and p_wav.exists()
    print("[PASS] 421 CapCut native FX tuple fix, keyframed overlay TimelineScene evaluation & multi-step tutorials")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_unique_preview_paths_and_relativity(tmp)
        test_compound_fx_and_multiline_captions(tmp)
        test_dock_v3_ui_and_tutorials(tmp)
        test_coffee_cli_control_bus(tmp)
        test_real_tutorials_and_effects_fixes(tmp)
    print("ALL_COFFEE_V3_UPGRADE_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
