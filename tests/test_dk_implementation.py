"""Comprehensive verification suite for DECAM Phases DK-1 through DK-4."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import time
import uuid
import wave
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from PySide6.QtWidgets import QApplication

import capcut_draft_ops as ops
import dk_recipes
import naifu_zoom_port as nzp
import proxy_cache as pcache
import sfx_planner as sfxp
import studio_preview as sprev
from aqua_ui.nle_dialogs import GoalRecipeDiffDialog, ShiftBackgroundDialog, StorageCleanerDialog
from capcut_studio_dock import CapCutStudioDock


def _make_minimal_draft(draft_dir: Path, *, duration_sec: float = 8.0) -> Path:
    draft_dir.mkdir(parents=True, exist_ok=True)
    tl_id = uuid.uuid4().hex.upper()
    tl_dir = draft_dir / "Timelines" / tl_id
    tl_dir.mkdir(parents=True, exist_ok=True)
    vid_id = uuid.uuid4().hex
    spd_id = uuid.uuid4().hex
    dur_us = int(round(duration_sec * 1_000_000))
    dummy_vid = draft_dir / "source_clip.mp4"
    dummy_vid.write_bytes(b"\x00" * 1024)

    draft_json = {
        "id": uuid.uuid4().hex.upper(),
        "fps": 30.0,
        "duration": dur_us,
        "canvas_config": {"width": 1080, "height": 1920, "ratio": "9:16"},
        "materials": {
            "videos": [
                {
                    "id": vid_id,
                    "path": str(dummy_vid),
                    "type": "video",
                    "width": 1080,
                    "height": 1920,
                    "duration": dur_us,
                    "material_name": "source_clip.mp4",
                }
            ],
            "speeds": [{"id": spd_id, "mode": 0, "speed": 1.0, "type": "speed"}],
            "texts": [],
            "audios": [],
            "canvases": [],
            "sound_channel_mappings": [],
            "vocal_separations": [],
        },
        "tracks": [
            {
                "id": uuid.uuid4().hex,
                "name": "main",
                "type": "video",
                "flag": 0,
                "attribute": 0,
                "segments": [
                    {
                        "id": uuid.uuid4().hex,
                        "material_id": vid_id,
                        "extra_material_refs": [spd_id],
                        "target_timerange": {"start": 0, "duration": dur_us},
                        "source_timerange": {"start": 0, "duration": dur_us},
                        "clip": {"alpha": 1.0, "rotation": 0.0, "scale": {"x": 1.0, "y": 1.0}, "transform": {"x": 0.0, "y": 0.0}},
                        "common_keyframes": [],
                        "render_index": 0,
                        "speed": 1.0,
                        "visible": True,
                    }
                ],
            }
        ],
        "keyframe_graph_list": [],
    }
    (draft_dir / "Timelines" / "project.json").write_text(
        json.dumps({"main_timeline_id": tl_id, "timelines": [{"id": tl_id, "name": "Timeline 01"}]}),
        encoding="utf-8",
    )
    (draft_dir / "draft_meta_info.json").write_text(
        json.dumps({"draft_id": draft_json["id"], "draft_name": draft_dir.name, "tm_duration": dur_us}),
        encoding="utf-8",
    )
    (tl_dir / "draft_content.json").write_text("{}", encoding="utf-8")
    ops._save_draft_json(draft_dir, draft_json)
    return draft_dir


def _write_test_wav(path: Path, *, apex_sec: float = 0.18, dur_sec: float = 0.6, sr: int = 16000) -> None:
    n = int(round(dur_sec * sr))
    t = np.arange(n, dtype=np.float32) / float(sr)
    env = np.exp(-0.5 * ((t - apex_sec) / 0.018) ** 2)
    sig = (0.85 * env * np.sin(2.0 * np.pi * 440.0 * t) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(sig.tobytes())


def test_dk1_storage_and_lru_prune() -> None:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        raw_dir = ws / "youvilizer" / "CapCut" / "_raw"
        raw_dir.mkdir(parents=True)
        (raw_dir / "ref.mp4").write_bytes(b"A" * 2048)
        (raw_dir / "notes.md").write_text("keep markdown notes", encoding="utf-8")

        venv_keep = ws / ".venv" / "pkg.mp4"
        venv_keep.parent.mkdir(parents=True)
        venv_keep.write_bytes(b"V" * 1024)

        input_keep = ws / "input" / "source.mp4"
        input_keep.parent.mkdir(parents=True)
        input_keep.write_bytes(b"I" * 1024)

        buckets = {b["id"]: b for b in pcache.scan_storage_buckets(ws)}
        assert buckets["youvilizer_raw"]["file_count"] == 1
        assert buckets["youvilizer_raw"]["bytes"] == 2048

        clean_res = pcache.clean_storage_bucket("youvilizer_raw", ws, use_recycle_bin=False)
        assert clean_res["removed_files"] == 1
        assert not (raw_dir / "ref.mp4").exists()
        assert (raw_dir / "notes.md").exists(), "Markdown notes must never be removed"
        assert venv_keep.exists() and input_keep.exists(), "Protected folders must never be touched"

        # LRU + active keep_draft protection test
        sc = ws / "_studio_cache"
        sc.mkdir(parents=True)
        old_f = sc / "old.png"
        new_f = sc / "new.png"
        old_f.write_bytes(b"X" * 600)
        new_f.write_bytes(b"Y" * 600)
        old_ts = time.time() - (20 * 86400)
        os.utime(old_f, (old_ts, old_ts))

        drafts_root = ws / "drafts"
        active_d = drafts_root / "ActiveDraft"
        active_proxy = active_d / "_studio_backups" / "proxies" / "active.mp4"
        active_proxy.parent.mkdir(parents=True)
        active_proxy.write_bytes(b"Z" * 800)

        prune_res = pcache.prune_proxy_and_preview_caches(
            ws,
            draft_roots=[drafts_root],
            max_proxy_bytes=700,
            ttl_days=14.0,
            keep_draft=active_d,
            use_recycle_bin=False,
        )
        assert prune_res["removed_files"] == 1
        assert not old_f.exists()
        assert new_f.exists()
        assert active_proxy.exists(), "Active draft proxy must be preserved"
    print("PASS: DK-1 storage scan, recycle-safe clean & LRU proxy pruner")


def test_dk2_non_mutating_diff_and_apply_undo() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = _make_minimal_draft(Path(td) / "TestDraft", duration_sec=8.0)
        tl_json = ops._get_main_timeline_dir(d) / "draft_content.json"
        before_hash = hashlib.sha256(tl_json.read_bytes()).hexdigest()

        plan = dk_recipes.build_recipe_diff_plan(d, "three_beat_explainer")
        after_plan_hash = hashlib.sha256(tl_json.read_bytes()).hexdigest()
        assert before_hash == after_plan_hash, "build_recipe_diff_plan must be strictly non-mutating"
        assert plan["mutates_draft"] is False
        assert len(plan["steps"]) == 3

        # Test applying only text beat step + SFX optional check -> snapshot undo restores clean baseline
        res = dk_recipes.apply_recipe_diff_plan(d, plan, enabled_step_ids=["three_headlines"])
        assert res["ok"] is True
        assert Path(res["snapshot_path"]).exists()
        data_after = ops._load_draft_json(d)
        txt_tracks = [t for t in data_after.get("tracks", []) if t.get("type") == "text"]
        assert len(txt_tracks) >= 1 and len(txt_tracks[0]["segments"]) == 3

        undone_name, _u_left, _r_left = ops.undo_last_edit(d)
        assert undone_name is not None
        restored_hash = hashlib.sha256(tl_json.read_bytes()).hexdigest()
        assert restored_hash == before_hash, "Single Undo must restore draft identically after DK-2 apply"
    print("PASS: DK-2 non-mutating build_recipe_diff_plan + apply + snapshot undo")


def test_dk3_matrix_and_onset_calibration() -> None:
    with tempfile.TemporaryDirectory() as td:
        wav_p = Path(td) / "test_hit.wav"
        _write_test_wav(wav_p, apex_sec=0.18, dur_sec=0.6)
        apex = sfxp.measure_wav_onset_apex_sec(wav_p)
        assert abs(apex - 0.18) <= 0.025, f"Measured apex {apex} out of range"

    assert sfxp.EVENT_TO_SFX_RULES_30FPS["cut"]["pre_roll_frames"] == -2
    assert sfxp.CATEGORY_TRIM_DB["whoosh"] == -16.0

    idx = sfxp.SFXKitIndex(ops.SFX_KIT_DIR)
    actions = [
        {"action": "cut", "time_sec": 2.0, "priority": 2},
        {"action": "zoom_in", "time_sec": 2.1, "priority": 5},  # Clustered within 0.35s -> higher priority wins
        {"action": "overlay_pop", "time_sec": 5.0, "priority": 4},
    ]
    cues = sfxp.plan_rules_events_from_draft_actions(
        idx,
        actions,
        fps=30.0,
        duration_sec=10.0,
        speech_intervals=[(4.8, 5.4)],
        cluster_window_sec=0.35,
    )
    assert len(cues) == 2, f"Expected cluster dedupe from 3 -> 2 cues, got {len(cues)}"
    assert any("zoom_in" in c.reason or "move-zoom" in c.sound_id for c in cues)
    assert all(0.03 <= c.volume_linear <= 1.2 for c in cues)
    print("PASS: DK-3 30-FPS Matrix, WAV onset apex & cluster dedupe")


def test_dk4_camera_simplify_and_hook_checklist() -> None:
    samples = [
        nzp.ZoomKeyframe(
            time_sec=round(i * 0.04, 3),
            scale_x=round(1.0 + 0.25 * (1.0 - abs(i - 25) / 25.0), 4),
            scale_y=round(1.0 + 0.25 * (1.0 - abs(i - 25) / 25.0), 4),
            pos_x=round(0.1 * np.sin(i / 8.0), 4),
            pos_y=0.0,
            curve_profile="Linear",
            event_kind="zoom_in" if i == 25 else None,
        )
        for i in range(51)
    ]
    simplified = nzp.simplify_camera_path_keyframes(samples, max_keys=8)
    assert len(simplified) <= 8
    assert simplified[0].time_sec == 0.0 and simplified[-1].time_sec == 2.0
    assert any(k.event_kind == "zoom_in" for k in simplified)

    spiked = [
        nzp.ZoomKeyframe(1.0, 1.0, 1.0, 0.0, 0.0, "Ease In-Out"),
        nzp.ZoomKeyframe(1.98, 1.45, 1.45, 0.3, 0.0, "Whip (Steep Snappy)"),
        nzp.ZoomKeyframe(2.5, 1.05, 1.05, 0.0, 0.0, "Ease In-Out"),
    ]
    smoothed = nzp.smooth_cross_cut_momentum(spiked, [2.0], boundary_guard_sec=0.08)
    assert smoothed[1].scale_x < spiked[1].scale_x
    assert smoothed[1].curve_profile == "Snap Out (Smooth Settle)"

    with tempfile.TemporaryDirectory() as td:
        d = _make_minimal_draft(Path(td) / "HookDraft", duration_sec=6.0)
        chk = sprev.run_editorial_hook_checklist(d)
        assert chk["warn_count"] >= 1
        assert "virality" not in json.dumps(chk).lower()
        ops.add_text_overlay_to_draft(d, "Real Hook Line", 0.2, 2.8, pos_y=0.1, size=10.0)
        chk2 = sprev.run_editorial_hook_checklist(d)
        hook_item = next(c for c in chk2["checks"] if c["id"] == "opening_hook_text")
        assert hook_item["status"] == "PASS"
    print("PASS: DK-4 camera simplifier, cross-cut smoother & editorial hook checklist")


def test_dk_ui_dialogs_and_dock_wiring() -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None

    with tempfile.TemporaryDirectory() as td:
        d = _make_minimal_draft(Path(td) / "UIDraft", duration_sec=8.0)
        cleaner = StorageCleanerDialog(ROOT)
        assert cleaner.clean_btn.text() == "Clean Selected to Recycle Bin"
        cleaner.close()

        recipe_dlg = GoalRecipeDiffDialog(d, initial_recipe="clean_talking_head")
        plan, steps = recipe_dlg.selected_plan_and_steps()
        assert plan is not None and len(steps) >= 1
        recipe_dlg.close()

        shift_dlg = ShiftBackgroundDialog(10.0)
        payload = shift_dlg.payload()
        assert payload["end_sec"] > payload["start_sec"]
        shift_dlg.close()

    dock = CapCutStudioDock()
    for attr in (
        "_open_storage_cleaner_dialog",
        "_open_goal_recipe_dialog",
        "_open_shift_background_dialog",
        "_run_dk3_matrix_sfx_now",
        "_auto_prune_stale_caches",
    ):
        assert callable(getattr(dock, attr, None)), f"Missing dock method: {attr}"
    dock.close()
    print("PASS: DK dialogs & CapCutStudioDock wiring verified offscreen")


if __name__ == "__main__":
    test_dk1_storage_and_lru_prune()
    test_dk2_non_mutating_diff_and_apply_undo()
    test_dk3_matrix_and_onset_calibration()
    test_dk4_camera_simplify_and_hook_checklist()
    test_dk_ui_dialogs_and_dock_wiring()
    print("ALL DK-1..DK-4 TESTS PASSED")
