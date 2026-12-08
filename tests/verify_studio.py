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
import capcut_draft_ops as ops
import capcut_studio_dock as dock_mod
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

    win.fx_combo.setCurrentIndex(win.fx_combo.findData("orbit"))
    assert not win.fx_card_panel.isHidden()
    win.fx_photo_deck.set_cards(photos)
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
