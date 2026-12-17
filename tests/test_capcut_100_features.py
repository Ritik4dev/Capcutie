"""End-to-end verification suite for CapCut 100-Feature Pack (#101-#200)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import uuid
import wave
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
from PIL import Image
from PySide6.QtWidgets import QApplication

import capcut_draft_ops as ops
import capcut_pro_audio as paud
import capcut_pro_color as pcol
import capcut_pro_output as pout
import capcut_pro_text as ptxt
import capcut_pro_timeline_ops as ptl
import capcut_pro_vision as pvis
from aqua_ui.nle_dialogs import ColorScopesWidget, ExportSettingsDialog, ProjectMediaBinWidget
from aqua_ui.pro_features_panel import (
    ProAudioMixerDialog,
    ProColorGradeDialog,
    ProTextDialog,
    ProVisionCutoutDialog,
    ProWorkflowExportDialog,
)
from aqua_ui.program_monitor import AquaProgramMonitorPanel, StereoVUMeterWidget
from capcut_studio_dock import CapCutStudioDock


def _make_av_draft(tmp: Path) -> tuple[Path, Path]:
    vid = tmp / "sample_source.mp4"
    writer = cv2.VideoWriter(str(vid), cv2.VideoWriter_fourcc(*"mp4v"), 15.0, (360, 640))
    try:
        for i in range(30):
            frm = np.full((640, 360, 3), (40, 75, 110), dtype=np.uint8)
            cv2.circle(frm, (180 + i * 2, 260), 45, (180, 210, 240), -1)
            writer.write(frm)
    finally:
        writer.release()

    draft = ops.create_draft_from_video(vid, "Pro100TestDraft", drafts_root=tmp / "projects")
    return draft, vid


def _make_stereo_wav(path: Path, dur_sec: float = 1.0, sr: int = 16000) -> Path:
    n = int(round(dur_sec * sr))
    t = np.arange(n, dtype=np.float32) / float(sr)
    # Vocal center (800 Hz) + stereo guitar side (200 Hz out of phase)
    center = 0.45 * np.sin(2.0 * np.pi * 800.0 * t)
    side = 0.25 * np.sin(2.0 * np.pi * 200.0 * t)
    lr = np.stack([center + side, center - side], axis=1)
    pcm16 = (np.clip(lr, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return path


def test_pro_text_pack() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        draft, _v = _make_av_draft(tmp)

        c_png = ptxt.render_curved_text_png("ARC TITLE", tmp / "curved.png", arc_deg=140.0)
        g_png = ptxt.render_gradient_text_png("GRADIENT", tmp / "grad.png", color_stops=("#38BDF8", "#F59E0B"))
        b_png = ptxt.render_text_bubble_png("Glass Tag", tmp / "bubble.png", preset_id="glass_tag")
        assert c_png.exists() and g_png.exists() and b_png.exists()

        res = ops.add_text_overlay_to_draft(draft, "um hello hello world", 0.2, 1.8)
        sid = str(res["segment_id"])
        ptxt.set_text_outer_glow(draft, sid, glow_hex="#38BDF8", blur_radius=20.0)
        ptxt.set_text_tracking_and_leading(draft, sid, letter_spacing=0.12, line_height=1.35)
        ptxt.set_text_animation_durations(draft, sid, in_sec=0.4, out_sec=0.25)
        rich = ptxt.apply_substring_rich_style(draft, sid, 3, 8, bold=True, color_hex="#FACC15")
        assert rich["utf16_range"] == [3, 8]

        assert ptxt.transform_text_case("hello world", "upper") == "HELLO WORLD"
        assert ptxt.to_vertical_stacked_text("AB C") == "A\nB\n \nC"
        sx, sy = ptxt.clamp_caption_safe_title(0.95, -0.5, aspect="9:16")
        assert sx <= 0.45 and sy >= -0.68

        hits = ptxt.scan_filler_words([
            {"word": "um", "start": 0.1, "end": 0.3},
            {"word": "hello", "start": 0.4, "end": 0.7},
            {"word": "hello", "start": 0.8, "end": 1.1},
        ])
        assert len(hits) == 2
        keeps = ptxt.compute_keep_intervals_from_deleted_words(
            [{"word": "um", "start": 0.1, "end": 0.4}, {"word": "clean", "start": 0.6, "end": 1.5}],
            {0},
            2.0,
        )
        assert len(keeps) == 2

        ptxt.apply_karaoke_word_pill(draft, [{"word": "BOOM", "start": 0.0, "end": 0.4}])
        ptxt.build_bilingual_caption_track(draft, [(0.0, 1.0, "Namaste World")])
        tts_res = ptxt.add_tts_voice_and_caption_to_draft(draft, "Test offline speech.", 0.0)
        assert tts_res["ok"] is True and Path(tts_res["wav_path"]).exists()
    print("PASS: CapCut Pro Text Pack (#101-#116)")


def test_pro_audio_pack() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        src = _make_stereo_wav(tmp / "mix.wav", dur_sec=1.2)
        voc = paud.isolate_vocals_wav(src, tmp / "voc.wav", mode="keep_vocal")
        inst = paud.isolate_vocals_wav(src, tmp / "inst.wav", mode="remove_vocal")
        assert voc.exists() and inst.exists()

        de = paud.enhance_voice_deecho_wav(src, tmp / "de.wav")
        lufs = paud.normalize_loudness_wav(src, tmp / "lufs.wav", target_lufs=-14.0)
        ch = paud.apply_voice_character_wav(src, tmp / "radio.wav", character="Radio")
        psh = paud.pitch_shift_wav(src, tmp / "pitch.wav", semitones=3.0)
        pan = paud.apply_stereo_pan_wav(src, tmp / "pan.wav", pan=-0.7)
        loop = paud.extend_music_loop_seamless(src, tmp / "loop.wav", target_duration_sec=2.6)
        assert all(p.exists() for p in (de, lufs, ch, psh, pan, loop))

        arr_loop, sr_loop = paud._read_wav(loop)
        assert arr_loop.shape[0] >= int(2.5 * sr_loop)
        beats = paud.detect_audio_beats(src, sensitivity="all")
        assert isinstance(beats, list)
        assert paud.check_audio_copyright_status(ops.SFX_KIT_DIR / "whoosh.wav")["status"] == "Royalty-Free Kit"

        draft, _v = _make_av_draft(tmp)
        ops.save_snapshot(draft, "dummy")
        paud.append_audio_file_to_draft(draft, src, 0.0, track_name="bgm_music")
        info = ops.get_primary_video_info(draft)
        seg_id = str(info["segments"][0]["id"])
        assert paud.set_audio_volume_envelope(draft, seg_id, [(0.0, 1.0), (0.5, 0.35)])["keyframe_count"] == 2
        assert paud.set_clip_speed_pitch_lock(draft, seg_id, speed=1.5, preserve_pitch=True)["preserve_pitch"] is True
        assert paud.apply_audio_bus_submix(draft, voice_db=1.5, music_db=-6.0, sfx_db=-3.0)["ok"] is True
    print("PASS: CapCut Pro Audio Pack (#117-#132)")


def test_pro_vision_pack() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        img = np.full((120, 120, 3), (80, 130, 160), dtype=np.uint8)
        img2 = np.roll(img, 4, axis=1)
        base_m = np.zeros((120, 120), dtype=np.uint8)
        refined = pvis.apply_smart_brush_matte_refine(base_m, [(60, 60)], [(10, 10)], brush_radius=12)
        assert refined[60, 60] > 200 and refined[10, 10] == 0

        mid = pvis.interpolate_frame_pair_optical_flow(img, img2, 0.5)
        assert mid.shape == img.shape
        poly = pvis.rasterize_polygon_mask(120, 120, [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)])
        assert poly[60, 60] > 0.8 and poly[2, 2] < 0.2
        k_eval = pvis.evaluate_animated_mask_at([{"time": 0.0, "x": 0.2}, {"time": 1.0, "x": 0.8}], 0.5)
        assert abs(k_eval["x"] - 0.5) < 0.05

        assert pvis.apply_face_skin_retouch_bgr(img).shape == img.shape
        assert pvis.apply_ai_relight_bgr(img).shape == img.shape
        assert pvis.apply_directional_motion_blur_bgr(img).shape == img.shape
        assert pvis.apply_video_denoise_bgr(img, level="weak").shape == img.shape

        ins = np.full((60, 80, 3), (20, 200, 240), dtype=np.uint8)
        comp = pvis.warp_planar_screen_replacement(img, ins, [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)])
        assert comp.shape == img.shape

        bgra = np.zeros((64, 64, 4), dtype=np.uint8)
        bgra[20:44, 20:44] = [40, 220, 40, 255]
        halo = pvis.add_cutout_stroke_outline_bgra(bgra, stroke_px=4)
        assert halo[17, 32, 3] > 0
        spilled = pvis.apply_chroma_spill_and_choke_bgra(bgra, spill_suppress=0.6, choke_px=1)
        assert spilled[32, 32, 1] < 220

        draft, vid = _make_av_draft(tmp)
        stab = pvis.stabilize_video_smooth(vid, tmp / "stab.mp4", mode="Recommended")
        assert stab.exists()
        fr = pvis.apply_auto_freeze_snapshot_fx(draft, 0.5, headline="SNAP")
        assert fr["ok"] is True
    print("PASS: CapCut Pro Vision Pack (#133-#146)")


def test_pro_color_pack() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        img = np.full((64, 64, 3), (120, 150, 190), dtype=np.uint8)
        spec = {
            "lift_rgb": (0.05, 0.0, -0.04),
            "gamma_rgb": (0.0, 0.05, 0.0),
            "gain_rgb": (0.06, 0.02, -0.03),
            "hsl": {"Blue": {"h": 6.0, "s": 0.2, "l": 0.05}},
            "curves": {"master": [(0.0, 0.0), (0.5, 0.56), (1.0, 1.0)]},
            "protect_skin": True,
            "halation": 0.25,
            "vignette_amt": 0.3,
            "chroma_aberration": 0.005,
        }
        cube_p = pcol.export_grade_to_cube_lut(tmp / "test.cube", spec, size=9)
        lut = pcol.parse_cube_lut(cube_p)
        assert lut["size"] == 9
        graded = pcol.evaluate_color_grade_bgr(img, {**spec, "lut": lut, "lut_intensity": 0.7})
        assert graded.shape == img.shape
        assert np.array_equal(pcol.evaluate_color_grade_bgr(img, {"grade_enabled": False}), img)

        ref = np.full((64, 64, 3), (40, 180, 90), dtype=np.uint8)
        matched = pcol.match_color_reinhard_bgr(img, ref, strength=0.8)
        assert matched.shape == img.shape
        gains = pcol.compute_wb_eyedropper_gains((100.0, 120.0, 150.0))
        assert len(gains) == 3
        assert abs(pcol.skin_tone_iline_vector()[0]) > 0.4

        draft, _v = _make_av_draft(tmp)
        adj = pcol.add_global_adjustment_layer_to_draft(draft, 0.0, 2.0, spec)
        assert adj["label"] == "Global LUT & Grade"
    print("PASS: CapCut Pro Color Pack (#147-#160)")


def test_pro_timeline_and_output_pack() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        assert abs(ptl.parse_compact_timecode_jump("1215", fps=30.0) - 12.5) < 0.02

        draft, vid = _make_av_draft(tmp)
        assert ptl.split_tracks_at_playhead(draft, 1.0, all_tracks=True)["splits"] >= 1
        info = ops.get_primary_video_info(draft)
        seg0 = str(info["segments"][0]["id"])
        ptl.set_segment_color_label(draft, seg0, "Amber")
        ptl.set_segment_disabled(draft, seg0, disabled=True)
        ptl.set_segment_disabled(draft, seg0, disabled=False)
        assert ptl.slip_edit_segment(draft, seg0, 0.1)["source_start_sec"] >= 0.0
        assert ptl.extend_clip_freeze_end(draft, seg0, extra_sec=0.6)["extra_sec"] >= 0.5
        assert ptl.apply_speed_curve_preset_to_segment(draft, seg0, "Hero")["preset"] == "Hero"
        assert ptl.close_all_timeline_gaps(draft)["new_duration_sec"] > 0.5
        ptl.ripple_delete_side(draft, 0.4, side="left")

        # Refresh primary seg0 id after speed-curve subdivision for transform checks
        seg0 = str(ops.get_primary_video_info(draft)["segments"][0]["id"])
        pout.set_draft_aspect_ratio(draft, "16:9")
        pout.apply_pip_corner_to_segment(draft, seg0, "top_left")
        pout.apply_canvas_flip_or_rotate(draft, seg0, flip_h=True, rotate_delta_deg=90.0)

        img_a = tmp / "a.png"
        Image.new("RGBA", (120, 120), (240, 120, 40, 255)).save(img_a)
        assert len(pout.build_collage_grid_layout(draft, [img_a, img_a], layout="2up_v")) == 2
        pout.add_watermark_brand_bug(draft, img_a)
        assert pout.relink_missing_media_from_folder(draft, tmp)["relinked_count"] == 0
        assert len(pout.list_snapshots_with_diff_size(draft)) >= 1

        ops.add_text_overlay_to_draft(draft, "Caption line 1", 0.0, 1.0)
        for fmt in ("srt", "vtt", "ass"):
            sp = pout.export_subtitles_file(draft, tmp / f"sub.{fmt}", fmt=fmt)
            assert sp.exists() and "Caption line 1" in sp.read_text(encoding="utf-8")

        wav_out = pout.export_audio_only(draft, tmp / "audio_out.wav", fmt="wav")
        assert wav_out.exists()
        cov = pout.generate_short_cover_jpg(vid, 0.2, "COVER TEST", tmp / "cover.jpg")
        assert cov.exists()
        px_res = pout.precache_selection_range(draft, 0.0, 1.5)
        assert Path(px_res["proxy_path"]).exists()
        bench = pout.benchmark_video_encoders()
        assert any(r["codec"] == "libx264" and r["available"] for r in bench)
        batch = pout.run_batch_export_queue([{"draft_dir": str(draft), "out_path": str(tmp / "q.srt"), "kind": "srt"}])
        assert batch[0]["ok"] is True
    print("PASS: CapCut Pro Timeline & Output Pack (#161-#200)")


def test_ui_wiring_smoke() -> None:
    app = QApplication.instance() or QApplication([])
    assert app is not None

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        draft, _v = _make_av_draft(tmp)

        vu = StereoVUMeterWidget()
        vu.set_levels_db(-0.2, -0.5)
        assert vu._peak_clip is True

        sc = ColorScopesWidget()
        sc._cycle_mode()
        sc._cycle_mode()
        assert sc._mode == "vectorscope"

        mb = ProjectMediaBinWidget()
        mb.set_media_items([{"name": "clip.mp4", "path": "clip.mp4"}])
        mb.media_list.setCurrentRow(0)
        mb._handle_trash_action()
        assert len(mb._trash_items) == 1

        ed = ExportSettingsDialog(10.0)
        assert "Audio Only" in ed.format_combo.itemText(1)

        for dlg_cls in (ProTextDialog, ProAudioMixerDialog, ProColorGradeDialog, ProVisionCutoutDialog, ProWorkflowExportDialog):
            d_obj = dlg_cls(draft)
            d_obj.close()

    dock = CapCutStudioDock()
    for method in ("_open_pro_dialog", "_on_monitor_aspect_changed", "_on_monitor_transform_action", "_split_all_tracks_now", "_ripple_side_now", "_close_timeline_gaps_now", "_toggle_selected_clip_disabled"):
        assert callable(getattr(dock, method, None)), f"Missing dock method: {method}"
    dock.close()
    print("PASS: Pro Features UI & Dock wiring verified offscreen")


if __name__ == "__main__":
    test_pro_text_pack()
    test_pro_audio_pack()
    test_pro_vision_pack()
    test_pro_color_pack()
    test_pro_timeline_and_output_pack()
    test_ui_wiring_smoke()
    print("ALL 100 CAPCUT FEATURES (#101-#200) TESTS PASSED")
