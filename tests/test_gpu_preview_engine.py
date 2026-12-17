"""Unit & integration tests for Coffee's GPU Shader + Proxy Preview Engine.

Covers:
  1. proxy_cache: 540p H.264 proxy build, audio PCM/peaks cache, RAM timeline mix.
  2. timeline_dag: CapCut draft JSON parsing, curved keyframe evaluation, live RAM overrides.
  3. frame_server: PyAV GOP decoding, bounded LRU cache hits, fast slice extraction.
  4. audio_engine: in-RAM RIFF WAV serialization & scrub blip gating.
  5. gl_preview_canvas: GLSL Desktop/ES shader compile on real GPU + uniform state loading.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cv2
import numpy as np
import pycapcut as cc

import audio_engine as aeng
import capcut_automator as auto_eng
import frame_server as fserv
import proxy_cache as pcache
import studio_preview as sprev
import timeline_dag as tdag


def _make_av_clip(mp4_path: Path, dur_sec: float = 2.0, w: int = 720, h: int = 1280) -> None:
    raw_vid = mp4_path.with_name("raw_silent.mp4")
    vw = cv2.VideoWriter(str(raw_vid), cv2.VideoWriter_fourcc(*"mp4v"), 24.0, (w, h))
    n = int(round(dur_sec * 24.0))
    for i in range(n):
        frm = np.full((h, w, 3), (32, 48 + (i * 3) % 120, 72), dtype=np.uint8)
        cv2.circle(frm, (w // 2, h // 2), 90, (0, 210, 60), -1)
        vw.write(frm)
    vw.release()

    # Mux clean sine tone WAV so audio track tests are genuine
    wav_tmp = mp4_path.with_name("raw_tone.wav")
    sr = 22050
    t = np.linspace(0.0, dur_sec, int(round(dur_sec * sr)), endpoint=False)
    tone = (0.3 * np.sin(2.0 * np.pi * 440.0 * t)).astype(np.float32)
    pcm16 = (tone * 32767.0).astype("<i2")
    with wave.open(str(wav_tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_vid), "-i", str(wav_tmp),
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-shortest", str(mp4_path),
        ],
        check=True,
    )
    raw_vid.unlink(missing_ok=True)
    wav_tmp.unlink(missing_ok=True)


def _make_draft(draft_dir: Path, video_path: Path, dur_us: int = 2_000_000) -> None:
    draft_dir.mkdir(parents=True, exist_ok=True)
    tl_id = "TL-GPU-TEST"
    tl_dir = draft_dir / "Timelines" / tl_id
    tl_dir.mkdir(parents=True, exist_ok=True)
    vmat = cc.VideoMaterial(str(video_path))
    vseg = cc.VideoSegment(vmat, cc.trange(0, dur_us))
    data = {
        "canvas_config": {"width": 720, "height": 1280, "ratio": "original"},
        "duration": dur_us,
        "materials": {
            "videos": [vmat.export_json()],
            "speeds": [vseg.speed.export_json()],
            "texts": [],
            "material_animations": [],
            "video_effects": [],
            "effects": [],
            "masks": [],
            "common_mask": [],
            "chromas": [],
            "audios": [],
        },
        "tracks": [{
            "id": "track_main", "name": "", "type": "video",
            "attribute": 0, "flag": 0, "is_default_name": True,
            "segments": [vseg.export_json()],
        }],
    }
    raw = json.dumps(data)
    (draft_dir / "draft_content.json").write_text(raw, encoding="utf-8")
    (draft_dir / "draft_info.json").write_text(raw, encoding="utf-8")
    (tl_dir / "draft_content.json").write_text(raw, encoding="utf-8")
    (draft_dir / "Timelines" / "project.json").write_text(
        json.dumps({"main_timeline_id": tl_id, "timelines": [{"id": tl_id, "is_marked_delete": False}]}),
        encoding="utf-8",
    )


def test_proxy_and_frameserver(tmp: Path) -> None:
    vid = tmp / "sample_hd.mp4"
    _make_av_clip(vid, dur_sec=2.0)
    draft = tmp / "Draft_GPU"
    _make_draft(draft, vid, dur_us=2_000_000)

    # Apply native CapCut curved zoom + mask to verify DAG parses them accurately
    auto_eng.set_clip_transform_keyframe(
        draft, 0, "UNIFORM_SCALE", [(0, 1.0), (1_000_000, 1.35), (2_000_000, 1.0)], "Ease In-Out"
    )
    auto_eng.add_mask_to_video_clip(draft, 0, "Circle", feather=0.18)

    bundle = sprev.prepare_live_scene_bundle(draft, max_width=540)
    proxy_p = Path(bundle["proxy_path"])
    assert proxy_p.exists() and proxy_p.stat().st_size > 1024
    meta = pcache.probe_video_stream(proxy_p)
    assert meta["width"] <= 544

    # Re-calling ensure_video_proxy must hit cache instantaneously
    proxy_p2 = pcache.ensure_video_proxy(vid, bundle["cache_dir"], max_width=540, gop=8)
    assert proxy_p2 == proxy_p

    # FrameServer LRU RAM cache & sequential/random seek
    srv = fserv.FrameServer(proxy_p, max_cache_frames=60)
    try:
        rgb0, idx0 = srv.get_frame(0.0)
        rgb1, idx1 = srv.get_frame(0.8)
        rgb0_hit, _ = srv.get_frame(0.0)
        assert rgb0.ndim == 3 and rgb0.shape[2] == 3 and rgb0.dtype == np.uint8
        assert rgb1.shape == rgb0.shape and idx1 > idx0
        assert np.array_equal(rgb0, rgb0_hit)
        assert srv.cache_size() >= 2
    finally:
        srv.close()

    # Fast PyAV slice extractor
    out_mp4, out_wav, eff_dur = sprev.extract_timeline_slice(draft, start_sec=0.0, duration_sec=1.2)
    assert out_mp4.exists() and out_wav is not None and out_wav.exists() and eff_dur > 1.0

    # TimelineScene DAG interpolation + live RAM override check
    scene: tdag.TimelineScene = bundle["scene"]
    ev_mid = scene.evaluate_at(1.0)
    assert 1.25 <= ev_mid.transform.scale_x <= 1.40
    assert ev_mid.mask.shape_id == 3 and ev_mid.mask.feather > 0.1

    scene.set_override("chroma", {"enabled": True, "color_hex": "#00D23C", "intensity": 0.42})
    scene.set_override("fx", {"name": "Chromatics", "intensity": 0.75})
    ev_ov = scene.evaluate_at(0.5)
    assert ev_ov.chroma.enabled is True
    assert abs(ev_ov.chroma.intensity - 0.42) < 1e-4
    assert ev_ov.fx.mode_id == 3

    # Audio mix & MemoryAudioEngine RAM packing
    pcm = bundle["pcm"]
    assert pcm.size > 20_000 and float(np.max(np.abs(pcm))) > 0.05
    wav_bytes = aeng.pack_pcm_wav_bytes(pcm[:4096], sr=22050)
    assert wav_bytes[:4] == b"RIFF" and wav_bytes[8:12] == b"WAVE"
    eng = aeng.MemoryAudioEngine(sr=22050)
    eng.set_pcm(pcm)
    assert eng.duration_sec() > 1.5
    print("[PASS] proxy_cache + timeline_dag + frame_server + audio_engine")


def test_gpu_shader_compile() -> None:
    if os.environ.get("QT_QPA_PLATFORM", "").lower() == "offscreen":
        print("[SKIP] GPU OpenGL context test skipped under offscreen platform")
        return
    from PySide6.QtGui import QOffscreenSurface, QOpenGLContext
    from PySide6.QtOpenGL import QOpenGLShader, QOpenGLShaderProgram
    from PySide6.QtWidgets import QApplication
    import gl_preview_canvas as glc

    app = QApplication.instance() or QApplication([])
    surf = QOffscreenSurface()
    surf.create()
    ctx = QOpenGLContext()
    assert ctx.create() and ctx.makeCurrent(surf)
    is_gles = ctx.isOpenGLES()
    prog = QOpenGLShaderProgram()
    vsrc = glc.build_shader_source((glc.SHADERS_DIR / "nle_compositor.vert").read_text(encoding="utf-8"), is_gles)
    fsrc = glc.build_shader_source((glc.SHADERS_DIR / "nle_compositor.frag").read_text(encoding="utf-8"), is_gles)
    assert prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, vsrc), prog.log()
    assert prog.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, fsrc), prog.log()
    assert prog.link(), prog.log()
    ctx.doneCurrent()
    print(f"[PASS] GPU GLSL compositor shader compiled & linked (GLES={is_gles})")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        test_proxy_and_frameserver(Path(td))
    test_gpu_shader_compile()
    print("ALL_GPU_PREVIEW_ENGINE_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
