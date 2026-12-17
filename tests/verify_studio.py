r"""Self-contained headless regression suite for Coffee — CapCut Studio.

Run in Windows PowerShell 5.1:
    $env:QT_QPA_PLATFORM="offscreen"; .\.venv\Scripts\python.exe -u tests\verify_studio.py
"""

from __future__ import annotations

import json
import os
import py_compile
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
import pycapcut as cc

import capcut_catalog as cat
import capcut_automator as auto_eng
import capcut_draft_ops as ops
import capcut_studio_dock as dock_mod
import capcut_tutorials as tutorials
import naifu_zoom_port as nzp
import sfx_planner as sfxp
import visual_widgets as vw


def _make_sample_video(path: Path, frames: int = 72, w: int = 360, h: int = 640) -> None:
    vw_out = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24.0, (w, h))
    for _ in range(frames):
        frm = np.full((h, w, 3), 38, dtype=np.uint8)
        cv2.circle(frm, (w // 2, int(h * 0.34)), 52, (185, 145, 125), -1)
        cv2.rectangle(frm, (w // 3, int(h * 0.44)), (2 * w // 3, int(h * 0.88)), (85, 118, 160), -1)
        vw_out.write(frm)
    vw_out.release()


def _make_temp_draft(draft_dir: Path, video_path: Path, dur_us: int = 3_000_000) -> None:
    draft_dir.mkdir(parents=True, exist_ok=True)
    tl_id = "MAIN-TL-0001"
    tl_dir = draft_dir / "Timelines" / tl_id
    tl_dir.mkdir(parents=True, exist_ok=True)
    vmat = cc.VideoMaterial(str(video_path))
    vseg = cc.VideoSegment(vmat, cc.trange(0, dur_us))
    data = {
        "canvas_config": {"width": 360, "height": 640, "ratio": "original"},
        "duration": dur_us,
        "materials": {
            "videos": [vmat.export_json()],
            "speeds": [vseg.speed.export_json()],
            "texts": [],
            "material_animations": [],
            "video_effects": [],
            "audios": [],
        },
        "tracks": [
            {
                "id": "track_main",
                "name": "",
                "type": "video",
                "attribute": 0,
                "flag": 0,
                "is_default_name": True,
                "segments": [vseg.export_json()],
            }
        ],
    }
    raw = json.dumps(data)
    (draft_dir / "draft_content.json").write_text(raw, encoding="utf-8")
    (draft_dir / "draft_info.json").write_text(raw, encoding="utf-8")
    (tl_dir / "draft_content.json").write_text(raw, encoding="utf-8")
    (draft_dir / "Timelines" / "project.json").write_text(
        json.dumps({"main_timeline_id": tl_id, "timelines": [{"id": tl_id, "is_marked_delete": False}]}),
        encoding="utf-8",
    )


def test_py_compile() -> None:
    py_files = sorted(ROOT.glob("*.py")) + [ROOT / "repos" / "claude-video-effects" / "scripts" / "fx.py"]
    for p in py_files:
        py_compile.compile(str(p), doraise=True)
    print(f"[PASS] py_compile ({len(py_files)} files)")


def test_core_engines(tmp: Path) -> None:
    idx = sfxp.SFXKitIndex(ROOT / "repos" / "sfx-kit", include_custom=False, include_legacy=True)
    assert len(idx.sounds) >= 300
    kf = nzp.build_capcut_curved_kf_list("KFTypeScaleX", [(0, 1.0), (250_000, 1.15), (750_000, 1.0)], "Ease In-Out")
    assert kf["property_type"] == "KFTypeScaleX" and len(kf["keyframe_list"]) == 3
    assert len(cat.list_all_free_scene_effects()) > 100
    tutorial_catalog = tutorials.list_tutorials()
    tutorial_ids = {item["id"] for item in tutorial_catalog}
    assert {"punch-in-emphasis", "soft-grain-film", "circle-spotlight"} <= tutorial_ids
    youvilizer_guides = [item for item in tutorial_catalog if item["id"].startswith("youvilizer:")]
    assert len(youvilizer_guides) >= 141
    assert len({item["id"] for item in youvilizer_guides}) == len(youvilizer_guides)
    yv_mask_id = "youvilizer:iPjhEfa5rXY-mask-editing-basics"
    assert tutorials.get_tutorial(yv_mask_id)["status"] == "partial"
    yv_slow_id = "youvilizer:tDVyUFOvyAE-cinematic-06x-vibes"
    yv_fast_id = "youvilizer:yqjYDmU8dQw-mini-vlog-tutorial"
    assert tutorials.get_tutorial(yv_slow_id)["status"] == "partial"
    assert tutorials.get_tutorial(yv_fast_id)["status"] == "partial"
    assert tutorials.build_tutorial_recipe(yv_slow_id, start_sec=0.0, duration_sec=2.0)[0]["speed"] == 0.6
    assert tutorials.build_tutorial_recipe(yv_fast_id, start_sec=0.0, duration_sec=2.0)[0]["speed"] == 2.0
    yv_reference_id = "youvilizer:nTPS86NnKz0-reverse-editing-effect"
    assert tutorials.get_tutorial(yv_reference_id)["status"] == "reference-only"
    try:
        tutorials.build_tutorial_recipe(yv_reference_id, start_sec=0.0, duration_sec=2.0)
    except ValueError as exc:
        assert "reference-only" in str(exc)
    else:
        raise AssertionError("A reference-only Youvilizer tutorial unexpectedly got an apply recipe.")
    punch = tutorials.build_tutorial_recipe("punch-in-emphasis", start_sec=1.0, duration_sec=5.0)
    assert punch[0]["action"] == "zoom"
    assert 1.0 <= punch[0]["moments"][0]["start"] < punch[0]["moments"][0]["end"] <= 6.0
    print("[PASS] sfx_planner + naifu_zoom_port + capcut_catalog")


def test_draft_mirror_and_card_fx(tmp: Path) -> None:
    vid = tmp / "clip.mp4"
    _make_sample_video(vid)
    photos = []
    for i, col in enumerate([(220, 80, 80), (80, 200, 120), (80, 140, 230)]):
        p = tmp / f"card_{i + 1}.png"
        Image.new("RGB", (400, 400), col).save(p)
        photos.append({"path": str(p), "text": f"Step {i + 1}"})

    # Still preview with per-photo labels
    plan_p = tmp / "fx_plan.json"
    still_p = tmp / "still.png"
    plan_p.write_text(json.dumps({"effects": [{"fx": "orbit", "start": 0.4, "end": 2.8, "cards": photos}]}), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ops.FX_SCRIPT), "--plan", str(plan_p), "--still", "1.4", "--width", "360", str(vid), str(still_p)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0 and still_p.exists(), proc.stdout + proc.stderr

    # CapCut 9.9 mirror draft + editable 3D photo/text tracks + undo/redo
    draft = tmp / "TestDraft"
    _make_temp_draft(draft, vid)

    # Tutorial previews render from the source draft without mutating its CapCut JSON.
    tutorial_draft = tmp / "TutorialDraft"
    _make_temp_draft(tutorial_draft, vid)
    tutorial_recipe = tutorials.build_tutorial_recipe("soft-grain-film", start_sec=0.25, duration_sec=1.8)
    tutorial_json = tutorial_draft / "draft_content.json"
    before_preview = tutorial_json.read_bytes()
    tutorial_preview, tutorial_audio, tutorial_note = tutorials.preview_automation_recipe(
        tutorial_draft,
        tutorial_recipe,
        start_sec=0.25,
        duration_sec=1.8,
    )
    assert tutorial_preview.exists() and tutorial_audio.exists()
    assert "Approximate" in tutorial_note
    assert tutorial_json.read_bytes() == before_preview

    tutorial_result = auto_eng.execute_automation_recipe(tutorial_draft, tutorial_recipe)
    assert tutorial_result["ok"] and tutorial_result["completed_steps"] == 1
    tutorial_data = json.loads(tutorial_json.read_text(encoding="utf-8"))
    assert any(track.get("name", "").startswith("studio_filters") for track in tutorial_data["tracks"])

    zoom_draft = tmp / "ZoomTutorialDraft"
    _make_temp_draft(zoom_draft, vid)
    zoom_recipe = tutorials.build_tutorial_recipe("punch-in-emphasis", start_sec=0.25, duration_sec=1.8)
    zoom_json = zoom_draft / "draft_content.json"
    before_zoom_preview = zoom_json.read_bytes()
    zoom_preview, _, _ = tutorials.preview_automation_recipe(
        zoom_draft,
        zoom_recipe,
        start_sec=0.25,
        duration_sec=1.8,
    )
    assert zoom_preview.exists() and zoom_json.read_bytes() == before_zoom_preview
    zoom_result = auto_eng.execute_automation_recipe(zoom_draft, zoom_recipe)
    assert zoom_result["ok"]
    zoom_data = json.loads(zoom_json.read_text(encoding="utf-8"))
    assert zoom_data["tracks"][0]["segments"][0].get("common_keyframes")

    mask_draft = tmp / "MaskTutorialDraft"
    _make_temp_draft(mask_draft, vid)
    mask_recipe = tutorials.build_tutorial_recipe("circle-spotlight", start_sec=0.25, duration_sec=1.8)
    mask_json = mask_draft / "draft_content.json"
    before_mask_preview = mask_json.read_bytes()
    mask_preview, _, _ = tutorials.preview_automation_recipe(
        mask_draft,
        mask_recipe,
        start_sec=0.25,
        duration_sec=1.8,
    )
    assert mask_preview.exists() and mask_json.read_bytes() == before_mask_preview
    mask_result = auto_eng.execute_automation_recipe(mask_draft, mask_recipe)
    assert mask_result["ok"]
    mask_data = json.loads(mask_json.read_text(encoding="utf-8"))
    assert mask_data["tracks"][0]["segments"][0].get("extra_material_refs")

    yv_mask_draft = tmp / "YouvilizerMaskTutorialDraft"
    _make_temp_draft(yv_mask_draft, vid)
    yv_mask_recipe = tutorials.build_tutorial_recipe(
        "youvilizer:iPjhEfa5rXY-mask-editing-basics",
        start_sec=0.25,
        duration_sec=1.8,
    )
    yv_mask_json = yv_mask_draft / "draft_content.json"
    before_yv_mask_preview = yv_mask_json.read_bytes()
    yv_mask_preview, _, yv_mask_note = tutorials.preview_automation_recipe(
        yv_mask_draft,
        yv_mask_recipe,
        start_sec=0.25,
        duration_sec=1.8,
    )
    assert yv_mask_preview.exists() and "Partial tutorial execution" in yv_mask_note
    assert yv_mask_json.read_bytes() == before_yv_mask_preview
    yv_mask_result = auto_eng.execute_automation_recipe(yv_mask_draft, yv_mask_recipe)
    assert yv_mask_result["ok"] and yv_mask_result["completed_steps"] == 1
    yv_mask_data = json.loads(yv_mask_json.read_text(encoding="utf-8"))
    assert yv_mask_data["tracks"][0]["segments"][0].get("extra_material_refs")

    for guide_id, expected_speed in (
        ("youvilizer:tDVyUFOvyAE-cinematic-06x-vibes", 0.6),
        ("youvilizer:yqjYDmU8dQw-mini-vlog-tutorial", 2.0),
    ):
        speed_draft = tmp / ("YouvilizerSpeed" + str(expected_speed))
        _make_temp_draft(speed_draft, vid)
        speed_recipe = tutorials.build_tutorial_recipe(guide_id, start_sec=0.25, duration_sec=1.8)
        speed_json = speed_draft / "draft_content.json"
        before_speed_preview = speed_json.read_bytes()
        speed_preview, _, speed_note = tutorials.preview_automation_recipe(
            speed_draft,
            speed_recipe,
            start_sec=0.25,
            duration_sec=1.8,
        )
        assert speed_preview.exists() and "Partial tutorial execution" in speed_note
        assert speed_json.read_bytes() == before_speed_preview
        speed_result = auto_eng.execute_automation_recipe(speed_draft, speed_recipe)
        assert speed_result["ok"] and speed_result["completed_steps"] == 1
        speed_data = json.loads(speed_json.read_text(encoding="utf-8"))
        assert speed_data["tracks"][0]["segments"][0]["speed"] == expected_speed

    before_unsupported_preview = tutorial_json.read_bytes()
    try:
        tutorials.preview_automation_recipe(
            tutorial_draft,
            [{"action": "apply_captions"}],
            start_sec=0.25,
            duration_sec=1.8,
        )
    except ValueError as exc:
        assert "No draft changes were made" in str(exc)
    else:
        raise AssertionError("Unsupported tutorial action unexpectedly produced a proxy preview.")
    assert tutorial_json.read_bytes() == before_unsupported_preview

    plan_3d = {"fx": "orbit", "start": 0.4, "end": 2.8, "cards": photos, "delivery": "capcut_layers", "behind_person": True}
    ops.apply_claude_effects_to_draft(draft, [plan_3d], output_width=360, editable_layers=True)

    root_data = json.loads((draft / "draft_content.json").read_text(encoding="utf-8"))
    tl_data = json.loads((draft / "Timelines" / "MAIN-TL-0001" / "draft_content.json").read_text(encoding="utf-8"))
    assert root_data == tl_data, "Root and Timeline draft_content.json drifted out of sync!"
    tnames = [t["name"] for t in tl_data["tracks"]]
    assert "studio_fx_subject_cutout" in tnames
    assert any(n.startswith("studio_fx_photo_1_") for n in tnames)
    assert any(n.startswith("studio_fx_photo_text_1_") for n in tnames)
    for t in tl_data["tracks"]:
        segs = sorted(t["segments"], key=lambda s: s["target_timerange"]["start"])
        for a, b in zip(segs, segs[1:]):
            assert a["target_timerange"]["start"] + a["target_timerange"]["duration"] <= b["target_timerange"]["start"] + 1

    # Switch to Flat single-clip-per-photo mode & verify no stale cutout track remains
    ops.apply_claude_effects_to_draft(draft, [dict(plan_3d, behind_person=False)], output_width=360, editable_layers=True)
    tl_flat = json.loads((draft / "Timelines" / "MAIN-TL-0001" / "draft_content.json").read_text(encoding="utf-8"))
    flat_names = [t["name"] for t in tl_flat["tracks"]]
    assert "studio_fx_subject_cutout" not in flat_names
    assert "studio_fx_photo_1" in flat_names and "studio_fx_photo_text_1" in flat_names

    # Undo/redo snapshot roundtrip & Clear FX
    assert ops.undo_last_edit(draft)
    assert ops.redo_last_edit(draft)
    assert ops.clear_claude_effects_from_draft(draft) == 6

    # Caption application with rich UTF-16 highlighting
    cues = [ops.SRTCue(index=1, start_sec=0.2, end_sec=1.8, text="HELLO 🔥 WORLD")]
    n_caps = ops.apply_captions_to_draft(draft, cues, "TS: Clean Pop", highlight_numbers=True, highlight_caps=True)
    assert n_caps == 1
    print("[PASS] fx.py still + CapCut 9.9 mirror + editable photo/text tracks + captions")


def test_gui_and_preset_parity(tmp: Path) -> None:
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    photos = []
    for i in range(2):
        p = tmp / f"ui_{i}.png"
        Image.new("RGB", (200, 200), (90 + i * 60, 130, 210)).save(p)
        photos.append({"path": str(p), "text": f"Pic {i + 1}"})

    deck = vw.PhotoDeckEditorWidget()
    deck.set_cards(photos)
    assert len(deck.get_cards()) == 2
    deck._move_card(0, 1)
    assert deck.get_cards()[1]["text"] == "Pic 1"

    win = dock_mod.CapCutStudioDock()
    gathered_keys = set(win._gather_preset_config().keys())
    starter_keys = set(ops.STARTER_PRESETS["Talking Head Viral"].keys())
    assert gathered_keys == starter_keys, f"Preset key drift: {gathered_keys ^ starter_keys}"
    assert win.tutorial_combo.count() >= 45
    win.tutorial_runnable_only_chk.setChecked(False)
    assert win.tutorial_combo.count() == len(tutorials.list_tutorials())
    win.tutorial_runnable_only_chk.setChecked(True)
    assert not win.tutorial_apply_btn.isEnabled()

    assert not win.fx_fast_apply.isChecked()
    assert win.cap_font_pair_combo.count() == 12
    assert win.cap_edit_kit_combo.count() >= 10
    win._apply_selected_font_pair()

    win.fx_combo.setCurrentIndex(win.fx_combo.findData("orbit"))
    assert not win.fx_card_panel.isHidden()
    win.fx_photo_deck.set_cards(photos)
    win.fx_card_ratio_combo.setCurrentIndex(1)  # 1:1 custom ratio must NOT force baked
    item = win._build_fx_item_from_ui()
    assert len(item["cards"]) == 2 and item["delivery"] == "capcut_layers"
    win.fx_combo.setCurrentIndex(win.fx_combo.findData("spotlight"))
    assert win.fx_card_panel.isHidden()
    win.close()
    print("[PASS] Offscreen PySide6 UI + PhotoDeckEditor + STARTER_PRESETS key parity")


def main() -> int:
    test_py_compile()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_core_engines(tmp)
        test_draft_mirror_and_card_fx(tmp)
        test_gui_and_preset_parity(tmp)
    print("ALL_STUDIO_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
