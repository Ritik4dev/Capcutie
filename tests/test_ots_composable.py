"""Verification suite for audio engine fixes, synced Detach Audio, and Composable Over-the-Shoulder Zoom."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from PySide6.QtWidgets import QApplication

import audio_engine as aeng
import capcut_draft_ops as ops
import capcut_pro_audio as paud
import chart_renderer as cr
import composable_fx as cfx
import nle_workspace as nlew
import proxy_cache as pcache
import studio_preview as sprev
import timeline_dag as tdag
from aqua_ui.pro_timeline import MultiTrackProTimelineWidget

_APP = QApplication.instance() or QApplication([])


def _make_tone_mp4(out_mp4: Path, dur_sec: float = 4.5) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"color=c=#182438:s=360x640:r=20:d={dur_sec}",
            "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=44100:duration={dur_sec}",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(out_mp4),
        ],
        check=True,
    )


def _create_minimal_draft(draft_dir: Path, video_path: Path, *, dur_us: int = 4_500_000, start_us: int = 0, src_start_us: int = 0) -> tuple[str, dict]:
    draft_dir.mkdir(parents=True, exist_ok=True)
    vid_id = "mat_v1"
    spd_id = "spd_v1"
    seg_id = "seg_v1"
    data = {
        "canvas_config": {"width": 1080, "height": 1920, "ratio": "9:16"},
        "duration": start_us + dur_us,
        "fps": 30.0,
        "materials": {
            "videos": [{"id": vid_id, "path": str(video_path), "type": "video", "material_name": video_path.name, "width": 360, "height": 640, "duration": 4_500_000}],
            "audios": [],
            "texts": [],
            "speeds": [{"id": spd_id, "speed": 1.0, "type": "speed"}],
            "effects": [],
            "video_effects": [],
            "material_animations": [],
        },
        "tracks": [
            {
                "attribute": 0,
                "flag": 0,
                "id": "trk_v1",
                "is_default_name": True,
                "name": "",
                "type": "video",
                "segments": [
                    {
                        "id": seg_id,
                        "material_id": vid_id,
                        "target_timerange": {"start": start_us, "duration": dur_us},
                        "source_timerange": {"start": src_start_us, "duration": dur_us},
                        "extra_material_refs": [spd_id],
                        "volume": 1.0,
                        "clip": {"transform": {"x": 0.0, "y": 0.0}, "scale": {"x": 1.0, "y": 1.0}, "rotation": 0.0, "alpha": 1.0},
                        "common_keyframes": [],
                        "render_index": 0,
                    }
                ],
            }
        ],
    }
    (draft_dir / "draft_content.json").write_text(json.dumps(data), encoding="utf-8")
    (draft_dir / "draft_meta_info.json").write_text(json.dumps({"draft_id": draft_dir.name, "draft_name": draft_dir.name}), encoding="utf-8")
    tl_dir = draft_dir / "Timelines" / "main_tl"
    tl_dir.mkdir(parents=True, exist_ok=True)
    (tl_dir / "draft_content.json").write_text(json.dumps(data), encoding="utf-8")
    (draft_dir / "Timelines" / "project.json").write_text(json.dumps({"main_timeline_id": "main_tl"}), encoding="utf-8")
    return seg_id, data


class ComposableAndAudioTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="coffee_ots_test_"))
        self.vid = self.tmp / "sample_talk.mp4"
        _make_tone_mp4(self.vid, dur_sec=4.5)
        self.draft = self.tmp / "draft_01"
        self.seg_id, _ = _create_minimal_draft(self.draft, self.vid, dur_us=3_200_000, start_us=500_000, src_start_us=400_000)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_audio_engine_and_zero_volume_silence(self) -> None:
        eng = aeng.MemoryAudioEngine(sr=22050)
        t = np.linspace(0, 1.0, 22050, dtype=np.float32)
        tone = np.zeros(22050, dtype=np.float32)
        tone[11025:] = 0.4 * np.sin(2.0 * np.pi * 440.0 * t[:11025])
        eng.set_pcm(tone, sr=22050)
        self.assertLess(eng.peak_at(0.15), 0.01)
        self.assertGreater(eng.peak_at(0.75), 0.35)
        self.assertTrue(eng.play_range(0.5, 0.9))
        self.assertTrue(eng.play_scrub_blip(0.75))
        eng.stop()

        # Verify volume=0.0 video clip stays silent (regression check for `or 1.0`)
        pdir = self.tmp / "pcache"
        mixed_zero = pcache.build_timeline_audio_mix(
            self.vid,
            [{"src_start_sec": 0.0, "src_dur_sec": 1.5, "tl_start_sec": 0.0, "tl_dur_sec": 1.5, "volume": 0.0}],
            pdir,
            total_dur_sec=1.5,
            sr=22050,
        )
        self.assertEqual(float(np.max(np.abs(mixed_zero))), 0.0)

    def test_02_detach_audio_syncs_timeranges_and_mix(self) -> None:
        res = paud.extract_audio_to_separate_track(self.draft, self.seg_id)
        self.assertTrue(res["ok"])
        self.assertEqual(res["detached_count"], 1)

        data = ops._load_draft_json(self.draft)
        v_seg = next(s for tr in data["tracks"] if tr["type"] == "video" for s in tr["segments"] if s["id"] == self.seg_id)
        self.assertEqual(float(v_seg["volume"]), 0.0)

        a_tracks = [tr for tr in data["tracks"] if tr["type"] == "audio"]
        self.assertTrue(a_tracks)
        a_seg = a_tracks[0]["segments"][0]
        self.assertEqual(a_seg["target_timerange"], {"start": 500_000, "duration": 3_200_000})
        self.assertEqual(a_seg["source_timerange"], {"start": 400_000, "duration": 3_200_000})

        a_clips = sprev._collect_draft_audio_clips(self.draft)
        self.assertEqual(len(a_clips), 1)
        self.assertAlmostEqual(a_clips[0]["tl_start_sec"], 0.5, places=3)
        self.assertAlmostEqual(a_clips[0]["tl_dur_sec"], 3.2, places=3)
        self.assertAlmostEqual(a_clips[0]["src_start_sec"], 0.4, places=3)

        bundle = sprev.prepare_live_scene_bundle(self.draft)
        pcm = bundle["pcm"]
        self.assertGreater(float(np.max(np.abs(pcm))), 0.05)

    def test_03_composable_ots_zoom_layers_context_and_rebuild(self) -> None:
        # Write .words.json beside video so speech auto-context extracts spoken numbers & topics
        words = [
            {"word": "revenue", "start": 0.9, "end": 1.2},
            {"word": "hit", "start": 1.25, "end": 1.4},
            {"word": "600K", "start": 1.45, "end": 1.8},
            {"word": "while", "start": 1.9, "end": 2.1},
            {"word": "subscribers", "start": 2.15, "end": 2.5},
            {"word": "passed", "start": 2.55, "end": 2.8},
            {"word": "700K", "start": 2.85, "end": 3.2},
        ]
        self.vid.with_suffix(".words.json").write_text(json.dumps(words), encoding="utf-8")

        ctx = cfx.extract_context_for_fx(self.draft, 0.6, 3.6)
        self.assertEqual(ctx.get("card1_value"), "600K")
        self.assertEqual(ctx.get("card2_value"), "700K")

        ops.apply_claude_effects_to_draft(
            self.draft,
            [{"fx": "over-the-shoulder-zoom", "start": 0.6, "end": 3.6}],
            editable_layers=True,
        )

        data = ops._load_draft_json(self.draft)
        trk_names = [str(t.get("name") or "") for t in data.get("tracks") or []]
        self.assertNotIn("studio_claude_fx", trk_names)
        self.assertIn("studio_fx_ots_card1", trk_names)
        self.assertIn("studio_fx_ots_card2", trk_names)

        c1_seg = next(s for tr in data["tracks"] if tr.get("name") == "studio_fx_ots_card1" for s in tr["segments"])
        c2_seg = next(s for tr in data["tracks"] if tr.get("name") == "studio_fx_ots_card2" for s in tr["segments"])
        self.assertEqual(c1_seg["fx_card_spec"]["value"], "600K")
        self.assertEqual(c2_seg["fx_card_spec"]["value"], "700K")
        self.assertEqual(c1_seg["fx_card_spec"]["accent_color"], "#34D366")
        self.assertTrue(c2_seg["fx_card_spec"]["bar_color_sweep"])

        v1_seg = next(s for tr in data["tracks"] if tr["type"] == "video" and not str(tr.get("name") or "").startswith("studio_") for s in tr["segments"])
        kf_props = {k.get("property_type") for k in v1_seg.get("common_keyframes") or []}
        self.assertTrue({"KFTypeScaleX", "KFTypeScaleY", "KFTypePositionX", "KFTypePositionY"}.issubset(kf_props))
        # Verify default 2.0x zoom restored on V1
        sx_vals = [float(p["values"][0]) for k in v1_seg["common_keyframes"] if k["property_type"] == "KFTypeScaleX" for p in k["keyframe_list"]]
        self.assertGreaterEqual(max(sx_vals), 2.0)

        cmps = ops.load_compound_fx_groups(self.draft)
        self.assertEqual(len(cmps), 1)
        ots_cmp = cmps[0]
        self.assertIsInstance(ots_cmp.get("camera_rig"), dict)
        self.assertGreaterEqual(len(ots_cmp["member_ids"]), 2)

        # Verify Breakdown Timeline + AE Inspector UI integration
        tl = MultiTrackProTimelineWidget()
        tl.resize(900, 320)
        tl.load_draft_data(data, compounds=cmps)
        # Timeline zoom actually expands minimumWidth so horizontal scroll/zoom works cleanly
        w_1x = tl.canvas.minimumWidth()
        tl.canvas.set_zoom(4.0)
        self.assertGreater(tl.canvas.minimumWidth(), w_1x * 2)
        tl.canvas.set_zoom(1.0)

        # Clicking a segment must NOT teleport the playhead stick!
        from PySide6.QtCore import QPointF, Qt
        from PySide6.QtGui import QMouseEvent
        tl.canvas.set_playhead(0.25)
        fx_row_idx = next(i for i, t in enumerate(tl.canvas._tracks) if t["code"] == "FX")
        seg_fx = tl.canvas._tracks[fx_row_idx]["segments"][0]
        cx_fx = tl.canvas._time_to_x(0.5 * (seg_fx["start"] + seg_fx["end"]))
        cy_fx = tl.canvas._RULER_H + fx_row_idx * tl.canvas._row_h + 15.0
        press_seg = QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(cx_fx, cy_fx), QPointF(cx_fx, cy_fx), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        tl.canvas.mousePressEvent(press_seg)
        self.assertAlmostEqual(tl.canvas._playhead, 0.25, places=2)

        # Double-click Breakdown aligns left edge to 0:00 and populates camera keyframe diamonds
        tl.enter_compound_breakdown(ots_cmp["id"])
        self.assertAlmostEqual(tl.canvas._breakdown_offset_sec, float(ots_cmp["start"]), places=3)
        row_codes = [t["code"] for t in tl.canvas._tracks]
        self.assertIn("CAM", row_codes)
        cam_seg = next(t["segments"][0] for t in tl.canvas._tracks if t["code"] == "CAM")
        self.assertEqual(cam_seg["start"], 0.0)
        self.assertGreaterEqual(len(cam_seg.get("kf_times") or []), 6)

        insp = nlew.ContextualInspectorPanel()
        insp.load_ots_compound(ots_cmp)
        self.assertFalse(insp.ots_rig_group.isHidden())
        self.assertEqual(insp.ots_c1_val.text(), "600K")
        self.assertAlmostEqual(insp.ots_zl_spin.value(), 2.00, places=2)

        # Test dynamic local-time growth (0% -> 50% -> 100%) differs pixel-by-pixel!
        fg_early = cr.render_glass_card_fg_rgba(c1_seg["fx_card_spec"], 0.15, 560, 340)
        fg_late = cr.render_glass_card_fg_rgba(c1_seg["fx_card_spec"], 1.00, 560, 340)
        self.assertFalse(np.array_equal(fg_early, fg_late))

        # Test White->Green bars sweep animation differs over time
        bars_mid = cr.render_glass_card_fg_rgba(c2_seg["fx_card_spec"], 0.35, 560, 340)
        bars_end = cr.render_glass_card_fg_rgba(c2_seg["fx_card_spec"], 1.00, 560, 340)
        self.assertFalse(np.array_equal(bars_mid, bars_end))

        # Test liquid glass ROI shader parity over live RGB
        rgb_test = np.full((640, 360, 3), 90, dtype=np.uint8)
        rgb_test[120:280, 40:300] = (180, 120, 60)
        scene = tdag.TimelineScene.from_draft(self.draft)
        ev_c1 = scene.evaluate_at(2.10)
        self.assertTrue(ev_c1.glass_rects)
        glassed = cr.apply_liquid_glass_roi_rgb(rgb_test, ev_c1.glass_rects[0])
        self.assertFalse(np.array_equal(rgb_test, glassed))

        # Non-destructive live rebuild with new user values, entrance & speed
        updated = cfx.rebuild_ots_compound(
            self.draft,
            ots_cmp["id"],
            {
                "zoom_left": 1.85,
                "card1_value": "850K",
                "card1_entrance": "Drop In",
                "card1_speed": 1.4,
                "bar_order": "Center Out",
            },
        )
        self.assertEqual(updated["camera_rig"]["zoom_left"], 1.85)
        self.assertEqual(updated["camera_rig"]["card1_value"], "850K")
        self.assertEqual(updated["camera_rig"]["card1_entrance"], "Drop In")

        scene2 = tdag.TimelineScene.from_draft(self.draft)
        ev_mid = scene2.evaluate_at(2.05)
        self.assertGreater(ev_mid.transform.scale_x, 1.50)
        self.assertTrue(any(isinstance(o.get("fx_card_spec"), dict) for o in ev_mid.active_overlays))


if __name__ == "__main__":
    unittest.main()
