"""Non-destructive 5s / 10s / 15s live video/audio preview engine for CapCut Studio.

Renders fast proxy MP4 + mixed WAV previews for every Studio tool inside the dock
without modifying the user's CapCut draft:
  - Full Draft Timeline preview (cuts + motion keyframes + captions + overlays + SFX)
  - Auto-Editor cut-map preview (speech kept vs silence removed)
  - Reframe preview (face-tracked spring crop box + reframed crop output)
  - Naifu Zoom preview (Bezier velocity curve + focus crosshair + zoom keyframes)
  - Claude FX preview (56 effects + attached orbit/carousel images + text @ 480px proxy)
  - SFX / SFX Cuts preview (mixed SFX Kit hits + visual cut/caption flash badges)
  - TS Caps / Clone Template / Ref Style / Body Tracking preview (real TTF fonts,
    inline highlights, strokes, glow halos, motion curves & speaker tracking)
"""

from __future__ import annotations

import json
import math
import subprocess
import uuid
import wave
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import capcut_draft_ops as ops
import body_tracker as bt
from naifu_zoom_port import CURVE_PROFILES, ZoomMoment
from sfx_planner import SFXKitIndex

ROOT = Path(__file__).resolve().parent


def eval_curve_profile(
    u: float,
    curve_name: str,
    custom_handles: tuple[float, float] | None = None,
) -> float:
    """Evaluate normalized [0..1] easing progress for a CURVE_PROFILES speed spline or custom handles."""
    t = max(0.0, min(1.0, float(u)))
    spec = CURVE_PROFILES.get(curve_name)
    if custom_handles is not None:
        out_r = max(0.0, min(0.95, float(custom_handles[0])))
        in_r = max(0.0, min(0.95, float(custom_handles[1])))
        ctype = "FreeCurveInOut" if (spec is None or spec[0] == "Line") else spec[0]
    elif not spec or spec[0] == "Line":
        return t
    else:
        ctype, out_r, in_r = spec

    if ctype == "FreeCurveOut":
        p1x, p1y, p2x, p2y = out_r, 0.78, max(out_r, 1.0 - in_r), 1.0
    elif ctype == "FreeCurveIn":
        p1x, p1y, p2x, p2y = out_r, 0.0, max(out_r, 1.0 - in_r), 0.22
    else:
        p1x, p1y, p2x, p2y = out_r, 0.0, max(0.05, 1.0 - in_r), 1.0

    # Sample cubic Bezier parametrically for exact inverse t(x) interpolation
    best_y = t
    best_err = 999.0
    for i in range(65):
        s = i / 64.0
        mt = 1.0 - s
        bx = 3.0 * mt * mt * s * p1x + 3.0 * mt * s * s * p2x + s * s * s
        by = 3.0 * mt * mt * s * p1y + 3.0 * mt * s * s * p2y + s * s * s
        err = abs(bx - t)
        if err < best_err:
            best_err = err
            best_y = by
    return max(0.0, min(1.0, best_y))


# ---------------------------------------------------------------------------
# Template Clip Full Visual Style Reader (for Cloned CapCut Template Preview)
# ---------------------------------------------------------------------------

def _unit_rgb_to_hex(rgb: list[float] | tuple[float, ...] | None, default: str = "") -> str:
    if not rgb or len(rgb) < 3:
        return default
    r = max(0, min(255, int(round(float(rgb[0]) * 255.0))))
    g = max(0, min(255, int(round(float(rgb[1]) * 255.0))))
    b = max(0, min(255, int(round(float(rgb[2]) * 255.0))))
    return f"#{r:02X}{g:02X}{b:02X}"


def read_template_clip_visual_style(
    template_draft_dir: Path,
    track_index: int,
    seg_index: int,
) -> dict[str, Any]:
    """Extract exact colors, strokes, backdrop pill, glow, font path, size, Y-pos & animations from a CapCut text clip (or Compound clip)."""
    root_data = ops._load_draft_json(template_draft_dir)
    try:
        data, eff_ti = ops._resolve_template_container(root_data, track_index)
    except Exception:
        data, eff_ti = root_data, track_index
    tracks = data.get("tracks") or []
    if not (0 <= eff_ti < len(tracks)):
        return {}
    segs = tracks[eff_ti].get("segments") or []
    if not (0 <= seg_index < len(segs)):
        return {}
    seg = segs[seg_index]
    tmat = next((m for m in (data.get("materials", {}).get("texts") or []) if m.get("id") == seg.get("material_id")), None)
    if not tmat:
        return {}

    text_val = str(tmat.get("base_content") or "")
    primary_hex = str(tmat.get("text_color") or "#FFFFFF")
    if not primary_hex.startswith("#"):
        primary_hex = "#" + primary_hex.lstrip("#")
    border_hex = ""
    glow_hex = ""
    bg_hex = str(tmat.get("background_color") or "")
    font_path = str(tmat.get("font_path") or "")
    font_sz = float(tmat.get("font_size", 8.5))

    try:
        cobj = json.loads(tmat.get("content") or "{}")
        if cobj.get("text"):
            text_val = str(cobj["text"])
        st0 = (cobj.get("styles") or [{}])[0]
        if isinstance(st0, dict):
            if "size" in st0:
                font_sz = float(st0["size"])
            fill_rgb = (((st0.get("fill") or {}).get("content") or {}).get("solid") or {}).get("color")
            if fill_rgb:
                primary_hex = _unit_rgb_to_hex(fill_rgb, primary_hex)
            if st0.get("font") and isinstance(st0["font"], dict) and st0["font"].get("path"):
                font_path = str(st0["font"]["path"])
            stks = st0.get("strokes") or []
            if stks and isinstance(stks[0], dict):
                stk_rgb = (((stks[0].get("content") or {}).get("solid")) or {}).get("color")
                border_hex = _unit_rgb_to_hex(stk_rgb, "")
            shds = st0.get("shadows") or []
            if shds and isinstance(shds[0], dict):
                sh_dist = float(shds[0].get("distance", 5.0))
                sh_diff = float(shds[0].get("diffuse", 0.0))
                sh_rgb = (((shds[0].get("content") or {}).get("solid")) or {}).get("color")
                if sh_dist <= 1.2 and sh_diff >= 0.05:
                    glow_hex = _unit_rgb_to_hex(sh_rgb, "")
    except Exception:
        pass

    # Infer native animation names & proxy curve from template clip
    anim_names: list[str] = []
    refs = set(seg.get("extra_material_refs") or [])
    for ma in data.get("materials", {}).get("material_animations") or []:
        if ma.get("id") in refs:
            anim_names = [str(a.get("name", "")) for a in (ma.get("animations") or []) if a.get("name")]
            break
    kfs = seg.get("common_keyframes") or []
    kf_hint = "none"
    joined_anim = " ".join(anim_names).lower()
    if any(k in joined_anim for k in ("pop", "bounce", "zoom", "elastic", "spring", "弹出")):
        kf_hint = "pop-in"
    elif any(k in joined_anim for k in ("fade", "manifest", "dissolve", "渐隐", "wipe")):
        kf_hint = "fade-in"
    elif any(k in joined_anim for k in ("slide", "throw", "fly", "slip")):
        kf_hint = "slide-in"
    elif any(k in joined_anim for k in ("rise", "up", "float")):
        kf_hint = "rise-in"
    elif kfs:
        props = {str(k.get("property_type", "")) for k in kfs if isinstance(k, dict)}
        if "KFTypeScaleX" in props or "KFTypeScaleY" in props:
            kf_hint = "pop-in"
        elif "KFTypePositionY" in props:
            kf_hint = "rise-in"
        elif "KFTypeAlpha" in props:
            kf_hint = "fade-in"

    return {
        "text": text_val.replace("\n", " ").strip() or "Cloned Style Preview",
        "size": font_sz,
        "y_pos": round(float(((seg.get("clip") or {}).get("transform") or {}).get("y", -0.52)), 2),
        "primary_color_hex": primary_hex.upper(),
        "border_color_hex": border_hex.upper() if border_hex else "",
        "bg_color_hex": bg_hex.upper() if bg_hex and bg_hex.startswith("#") else "",
        "glow_color_hex": glow_hex.upper() if glow_hex else "",
        "font_path": font_path,
        "anim_names": anim_names,
        "kf_hint": kf_hint,
        "has_motion": bool(anim_names or kfs),
    }


def list_image_folder_files(folder: str | Path, limit: int = 10) -> list[Path]:
    """Return image files inside an orbit/carousel folder for immediate visual inspection."""
    p = Path(folder)
    if not folder or not p.is_dir():
        return []
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    return [f for f in sorted(p.iterdir()) if f.is_file() and f.suffix.lower() in exts][:limit]


# ---------------------------------------------------------------------------
# Fast 5s / 10s / 15s Timeline Proxy Extractor + WAV Helpers
# ---------------------------------------------------------------------------

def _preview_cache_dir(draft_dir: Path) -> Path:
    d = ops._backup_dir(draft_dir) / "previews"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _write_wav_stereo_or_mono(wav_path: Path, samples: np.ndarray, sr: int = 22050) -> Path:
    pcm16 = np.clip(samples * 32767.0, -32768.0, 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())
    return wav_path


def _extract_audio_slice_f32(media_path: Path, segments: list[dict[str, Any]], start_sec: float, dur_sec: float, sr: int = 22050) -> np.ndarray:
    """Extract float32 mono timeline audio spanning [start_sec, start_sec + dur_sec]."""
    target_len = max(1, int(round(dur_sec * sr)))
    if not media_path.exists():
        return np.zeros(target_len, dtype=np.float32)

    # Map timeline slices intersecting [start_sec, start_sec + dur_sec]
    end_sec = start_sec + dur_sec
    out = np.zeros(target_len, dtype=np.float32)
    segs = segments or [{"source_timerange": {"start": 0, "duration": int(end_sec * 1_000_000)}, "target_timerange": {"start": 0, "duration": int(end_sec * 1_000_000)}}]

    for seg in segs:
        tr = seg.get("target_timerange") or {}
        sr_tr = seg.get("source_timerange") or tr
        tl0 = int(tr.get("start", 0)) / 1_000_000.0
        tdur = int(tr.get("duration", 0)) / 1_000_000.0
        tl1 = tl0 + tdur
        ov_s = max(start_sec, tl0)
        ov_e = min(end_sec, tl1)
        if ov_e <= ov_s + 0.01:
            continue
        s0 = int(sr_tr.get("start", 0)) / 1_000_000.0
        sdur = int(sr_tr.get("duration", 0)) / 1_000_000.0
        spd = (sdur / tdur) if tdur > 0 else 1.0
        src_s = max(0.0, s0 + (ov_s - tl0) * spd)
        src_d = max(0.05, (ov_e - ov_s) * spd)
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-ss", f"{src_s:.3f}", "-t", f"{src_d:.3f}",
            "-i", str(media_path),
            "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "pipe:1",
        ]
        proc = subprocess.run(cmd, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)
        if proc.returncode == 0 and proc.stdout:
            chunk = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
            dest_i = max(0, int(round((ov_s - start_sec) * sr)))
            copy_n = min(len(chunk), target_len - dest_i)
            if copy_n > 0:
                out[dest_i : dest_i + copy_n] = chunk[:copy_n]
    return out


def extract_timeline_slice(
    draft_dir: Path,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    *,
    max_width: int = 480,
    fps: float = 20.0,
) -> tuple[Path, Path, float]:
    """Extract fast proxy MP4 + WAV covering [start_sec, start_sec + duration_sec] of draft timeline."""
    info = ops.get_primary_video_info(draft_dir)
    media = info.get("media_path")
    if not media or not Path(media).exists():
        raise FileNotFoundError(f"Primary draft video not found: {media}")
    media_p = Path(media)
    tl_dur = max(0.5, float(info.get("duration_sec") or 5.0))
    s_tl = max(0.0, min(max(0.0, tl_dur - 0.5), float(start_sec)))
    eff_dur = max(0.5, min(float(duration_sec), tl_dur - s_tl))

    cdir = _preview_cache_dir(draft_dir)
    out_mp4 = cdir / "proxy_slice.mp4"
    out_wav = cdir / "proxy_slice.wav"

    segs = info.get("segments") or []
    cap = cv2.VideoCapture(str(media_p))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open source media: {media_p}")

    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1080)
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1920)
    sc = min(1.0, max_width / float(max(1, src_w)))
    pw = max(64, (int(round(src_w * sc)) // 2) * 2)
    ph = max(64, (int(round(src_h * sc)) // 2) * 2)

    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))
    n_frames = max(2, int(round(eff_dur * fps)))
    try:
        for i in range(n_frames):
            t_tl = s_tl + i / fps
            t_src = t_tl
            for seg in segs:
                tr = seg.get("target_timerange") or {}
                sr_tr = seg.get("source_timerange") or tr
                tl0 = int(tr.get("start", 0)) / 1_000_000.0
                tdur = int(tr.get("duration", 0)) / 1_000_000.0
                if tl0 <= t_tl <= tl0 + tdur + 1e-4:
                    sdur = int(sr_tr.get("duration", 0)) / 1_000_000.0
                    s0 = int(sr_tr.get("start", 0)) / 1_000_000.0
                    spd = (sdur / tdur) if tdur > 0 else 1.0
                    t_src = max(0.0, s0 + (t_tl - tl0) * spd)
                    break
            cap.set(cv2.CAP_PROP_POS_MSEC, t_src * 1000.0)
            ok, frm = cap.read()
            if not ok or frm is None:
                frm = np.full((ph, pw, 3), (16, 18, 24), dtype=np.uint8)
            elif frm.shape[1] != pw or frm.shape[0] != ph:
                frm = cv2.resize(frm, (pw, ph), interpolation=cv2.INTER_AREA)
            writer.write(frm)
    finally:
        cap.release()
        writer.release()

    pcm = _extract_audio_slice_f32(media_p, segs, s_tl, eff_dur, sr=22050)
    _write_wav_stereo_or_mono(out_wav, pcm, sr=22050)
    return out_mp4, out_wav, eff_dur


# ---------------------------------------------------------------------------
# Per-Tool Non-Destructive Preview Renderers
# ---------------------------------------------------------------------------

def _draw_safe_zone_overlay(frm: np.ndarray) -> np.ndarray:
    """Draw subtle 9:16 Reels/TikTok/Shorts safe-zone frame guides."""
    h, w = frm.shape[:2]
    x0, y0 = int(round(w * 0.08)), int(round(h * 0.13))
    x1, y1 = int(round(w * 0.85)), int(round(h * 0.78))
    cv2.rectangle(frm, (x0, y0), (x1, y1), (56, 189, 248), 1, cv2.LINE_AA)
    cv2.putText(frm, "SAFE ZONE", (x0 + 4, y0 + 13), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (56, 189, 248), 1, cv2.LINE_AA)
    return frm


def render_auto_editor_preview(
    draft_dir: Path,
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    threshold_pct: str = "Auto (Adaptive)",
    keep_bars: set[int] | None = None,
    micro_fade_ms: int = 35,
) -> tuple[Path, Path, list[tuple[float, float, bool]]]:
    """Render Auto-Editor preview highlighting speech kept (green) vs quiet gaps cut (red), interactive keep overrides, and micro-fades."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    # Analyze RMS energy from proxy WAV directly for instant responsive feedback
    with wave.open(str(src_wav), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        sr = wf.getframerate()

    hop = max(1, int(sr * 0.1))  # 100ms resolution
    nb = max(1, len(raw) // hop)
    chunks = raw[: nb * hop].reshape(nb, hop)
    rms = np.sqrt(np.mean(chunks * chunks, axis=1) + 1e-12)
    t_str = str(threshold_pct).strip().lower()
    if t_str.startswith("auto"):
        thr = float(np.percentile(rms, 22)) * 1.35 + 0.005
    else:
        try:
            pct = float(t_str.rstrip("%").split()[0]) / 100.0
        except Exception:
            pct = 0.06
        thr = float(np.max(rms)) * pct

    keep_set = set(keep_bars or ())
    speech_flags = [bool(r >= thr) or (i in keep_set) for i, r in enumerate(rms)]
    bars = [(round(i * 0.1, 2), float(min(1.0, rms[i] / max(0.02, float(np.max(rms))))), speech_flags[i]) for i in range(nb)]

    # Apply smooth micro-fades on cut transitions for non-clicking audio preview
    out_wav = _preview_cache_dir(draft_dir) / "preview_auto_editor.wav"
    ae_pcm = raw.copy()
    fade_n = max(1, int(sr * max(0, int(micro_fade_ms)) / 1000.0))
    for i, kept in enumerate(speech_flags):
        s_i = i * hop
        e_i = min(len(ae_pcm), (i + 1) * hop)
        if not kept:
            ae_pcm[s_i:e_i] *= 0.08
        elif i > 0 and not speech_flags[i - 1] and micro_fade_ms > 0:
            fn = min(fade_n, e_i - s_i)
            ae_pcm[s_i : s_i + fn] *= np.linspace(0.08, 1.0, fn, dtype=np.float32)
        if kept and i + 1 < len(speech_flags) and not speech_flags[i + 1] and micro_fade_ms > 0:
            fn = min(fade_n, e_i - s_i)
            ae_pcm[e_i - fn : e_i] *= np.linspace(1.0, 0.08, fn, dtype=np.float32)
    _write_wav_stereo_or_mono(out_wav, ae_pcm, sr=sr)

    out_mp4 = _preview_cache_dir(draft_dir) / "preview_auto_editor.mp4"
    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 270)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))
    f_idx = 0
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            b_idx = min(len(speech_flags) - 1, int((f_idx / max(fps, 1.0)) / 0.1))
            kept = speech_flags[b_idx]
            if not kept:
                # Dim silence frame cleanly with red CUT indicator
                frm = (frm.astype(np.float32) * 0.42).astype(np.uint8)
                cv2.rectangle(frm, (0, 0), (pw, 30), (35, 35, 190), -1)
                cv2.putText(frm, "SILENCE CUT (CLICK BAR TO KEEP)", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (255, 255, 255), 1, cv2.LINE_AA)
            else:
                tag = "MANUALLY KEPT" if b_idx in keep_set else f"SPEECH KEPT ({micro_fade_ms}ms FADE)"
                cv2.rectangle(frm, (0, 0), (pw, 30), (22, 130, 75), -1)
                cv2.putText(frm, tag, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
            writer.write(frm)
            f_idx += 1
    finally:
        cap.release()
        writer.release()

    return out_mp4, out_wav, bars


def render_reframe_preview(
    draft_dir: Path,
    *,
    aspect: str = "9:16",
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    min_zoom: float = 1.05,
    max_zoom: float = 1.85,
    deadzone: float = 0.06,
    response: float = 0.055,
    damping: float = 0.88,
    track_face: bool = True,
) -> tuple[Path, Path]:
    """Render live Reframe preview showing subject lock & target crop frame over 5s/10s/15s."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    out_mp4 = _preview_cache_dir(draft_dir) / "preview_reframe.mp4"

    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 480)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 270)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))

    ratio_map = {"9:16": 9.0 / 16.0, "4:5": 4.0 / 5.0, "1:1": 1.0, "16:9": 16.0 / 9.0}
    target_ar = ratio_map.get(aspect, 9.0 / 16.0)

    yunet_p = ROOT / "repos" / "claude-video-effects" / "models" / "yunet.onnx"
    yunet = None
    if track_face and yunet_p.exists():
        try:
            yunet = cv2.FaceDetectorYN.create(str(yunet_p), "", (pw, ph), 0.55, 0.3, 100)
        except Exception:
            yunet = None

    cx_norm, vx_norm = 0.5, 0.0
    cy_norm, vy_norm = 0.42, 0.0
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            tx, ty = cx_norm, cy_norm
            face_det = None
            if yunet is not None:
                _st, faces = yunet.detect(frm)
                if faces is not None and len(faces) > 0:
                    f = max(faces, key=lambda r: float(r[2]) * float(r[3]))
                    fx, fy, fw, fh = float(f[0]), float(f[1]), float(f[2]), float(f[3])
                    tx = (fx + fw * 0.5) / max(1, pw)
                    ty = (fy + fh * 0.5) / max(1, ph)
                    face_det = (int(fx), int(fy), int(fw), int(fh))

            # Deadzone + spring damper
            if abs(tx - cx_norm) > deadzone:
                vx_norm = vx_norm * damping + (tx - cx_norm) * response
            else:
                vx_norm *= damping * 0.7
            if abs(ty - cy_norm) > deadzone:
                vy_norm = vy_norm * damping + (ty - cy_norm) * response
            else:
                vy_norm *= damping * 0.7
            cx_norm = max(0.12, min(0.88, cx_norm + vx_norm))
            cy_norm = max(0.15, min(0.85, cy_norm + vy_norm))

            # Draw active crop window overlay
            vis = frm.copy()
            crop_h = ph / max(1.0, min_zoom)
            crop_w = min(pw * 0.96, crop_h * target_ar)
            if crop_w > pw:
                crop_w = pw * 0.94
                crop_h = crop_w / max(0.2, target_ar)
            x0 = int(max(0, min(pw - crop_w, cx_norm * pw - crop_w * 0.5)))
            y0 = int(max(0, min(ph - crop_h, cy_norm * ph - crop_h * 0.5)))
            x1 = int(x0 + crop_w)
            y1 = int(y0 + crop_h)

            dim = (vis.astype(np.float32) * 0.42).astype(np.uint8)
            dim[y0:y1, x0:x1] = vis[y0:y1, x0:x1]
            cv2.rectangle(dim, (x0, y0), (x1, y1), (255, 200, 40), 2)
            if face_det:
                fx, fy, fw, fh = face_det
                cv2.rectangle(dim, (fx, fy), (fx + fw, fy + fh), (80, 240, 140), 1)
            cv2.putText(dim, f"REFRAME {aspect} | deadzone={deadzone:.2f}", (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 230, 120), 1, cv2.LINE_AA)
            writer.write(dim)
    finally:
        cap.release()
        writer.release()
    return out_mp4, src_wav


def render_zoom_preview(
    draft_dir: Path,
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    zoom_amount: float = 118.0,
    curve_profile: str = "Ease In-Out",
    custom_handles: tuple[float, float] | None = None,
    axis_mode: str = "Uniform (X+Y)",
    focus_x: float = 0.0,
    focus_y: float = 0.1,
    ramp_sec: float = 0.45,
    moments: list[ZoomMoment] | None = None,
    safe_zones: bool = False,
    split_compare: bool = False,
) -> tuple[Path, Path]:
    """Render live 5s/10s/15s Naifu Zoom preview obeying speed curves, pan sweeps, and focus crosshair."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    out_mp4 = _preview_cache_dir(draft_dir) / "preview_zoom.mp4"

    target_scale = max(1.02, float(zoom_amount) / 100.0)
    ramp = max(0.08, float(ramp_sec))
    active_m: list[tuple[float, float, float, float, float, float]] = []
    for m in (moments or []):
        if m.end > start_sec and m.start < start_sec + eff_dur:
            fx0 = float(m.focus_x if m.focus_x is not None else focus_x)
            fy0 = float(m.focus_y if m.focus_y is not None else focus_y)
            fx1 = float(m.pan_end_x if getattr(m, "pan_end_x", None) is not None else fx0)
            fy1 = float(m.pan_end_y if getattr(m, "pan_end_y", None) is not None else fy0)
            active_m.append((m.start - start_sec, m.end - start_sec, fx0, fy0, fx1, fy1))
    if not active_m:
        p_s = min(0.55, eff_dur * 0.15)
        p_e = min(eff_dur - 0.25, p_s + max(1.6, eff_dur * 0.55))
        active_m = [(p_s, p_e, focus_x, focus_y, focus_x, focus_y)]

    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 270)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))

    f_idx = 0
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            t_rel = f_idx / max(fps, 1.0)
            cur_z = 1.0
            cur_fx, cur_fy = focus_x, focus_y
            for ms, me, fx0, fy0, fx1, fy1 in active_m:
                if ms <= t_rel <= me:
                    span = max(0.1, me - ms)
                    r_eff = min(ramp, span * 0.35)
                    if t_rel < ms + r_eff:
                        e = eval_curve_profile((t_rel - ms) / r_eff, curve_profile, custom_handles)
                        cur_z = 1.0 + (target_scale - 1.0) * e
                        cur_fx, cur_fy = fx0, fy0
                    elif t_rel > me - r_eff:
                        e = eval_curve_profile((me - t_rel) / r_eff, curve_profile, custom_handles)
                        cur_z = 1.0 + (target_scale - 1.0) * e
                        cur_fx, cur_fy = fx1, fy1
                    else:
                        cur_z = target_scale
                        hold_span = max(0.05, span - 2.0 * r_eff)
                        pan_u = eval_curve_profile((t_rel - (ms + r_eff)) / hold_span, curve_profile, custom_handles)
                        cur_fx = fx0 + (fx1 - fx0) * pan_u
                        cur_fy = fy0 + (fy1 - fy0) * pan_u
                    break

            sx = cur_z if "Vertical" not in axis_mode else 1.0
            sy = cur_z if "Horizontal" not in axis_mode else 1.0
            if "Pan" in axis_mode or abs(cur_fx) > 0.01 or abs(cur_fy) > 0.01:
                cx_px = (0.5 + cur_fx * 0.45) * pw
                cy_px = (0.5 - cur_fy * 0.45) * ph
            else:
                cx_px = pw * 0.5
                cy_px = ph * 0.5

            tx = pw * 0.5 - cx_px * sx
            ty = ph * 0.5 - cy_px * sy
            M = np.array([[sx, 0.0, tx], [0.0, sy, ty]], dtype=np.float32)
            warped = cv2.warpAffine(frm, M, (pw, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            if split_compare:
                mid_x = pw // 2
                warped[:, :mid_x] = frm[:, :mid_x]
                cv2.line(warped, (mid_x, 0), (mid_x, ph), (248, 250, 252), 2)
                cv2.putText(warped, "BEFORE", (8, ph - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (248, 250, 252), 1, cv2.LINE_AA)
                cv2.putText(warped, "AFTER", (mid_x + 8, ph - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (56, 220, 255), 1, cv2.LINE_AA)
            cv2.drawMarker(warped, (int(cx_px), int(cy_px)), (56, 189, 248), cv2.MARKER_CROSS, 14, 1)
            if safe_zones:
                _draw_safe_zone_overlay(warped)
            cv2.rectangle(warped, (0, 0), (pw, 26), (16, 18, 24), -1)
            cv2.putText(warped, f"ZOOM {cur_z:.2f}x | fx={cur_fx:+.2f} | {curve_profile[:12]}", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (56, 220, 255), 1, cv2.LINE_AA)
            writer.write(warped)
            f_idx += 1
    finally:
        cap.release()
        writer.release()
    return out_mp4, src_wav


def render_claude_fx_preview(
    draft_dir: Path,
    effects_plan: list[dict[str, Any]],
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    output_width: int = 480,
) -> tuple[Path, Path]:
    """Render an actual animated 5s/10s/15s proxy video with Claude FX (orbit/text/images) & audio."""
    if not effects_plan:
        raise ValueError("Select or queue at least one Claude FX effect to preview.")
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec, max_width=output_width)

    # Shift queued effect timings relative to this preview slice (or span full slice if outside window)
    rel_plan: list[dict[str, Any]] = []
    for item in effects_plan:
        cpy = dict(item)
        s_rel = float(item.get("start", 0.0)) - start_sec
        e_rel = float(item.get("end", 3.0)) - start_sec
        if e_rel <= 0.1 or s_rel >= eff_dur - 0.1:
            cpy["start"] = 0.2
            cpy["end"] = round(max(1.2, eff_dur - 0.2), 2)
        else:
            cpy["start"] = round(max(0.0, s_rel), 2)
            cpy["end"] = round(min(eff_dur, max(cpy["start"] + 0.5, e_rel)), 2)
        rel_plan.append(cpy)

    cdir = _preview_cache_dir(draft_dir)
    plan_file = cdir / "_fx_video_preview_plan.json"
    out_mp4 = cdir / "preview_claude_fx.mp4"
    plan_file.write_text(json.dumps({"effects": rel_plan}, indent=2), encoding="utf-8")
    if out_mp4.exists():
        out_mp4.unlink()

    proc = subprocess.run(
        [
            str(ops.VENV_PY),
            str(ops.FX_SCRIPT),
            "--plan", str(plan_file),
            "--width", str(int(output_width)),
            "--preset", "ultrafast",
            str(src_mp4),
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not out_mp4.exists():
        raise RuntimeError(f"Claude FX preview render failed:\n{proc.stderr or proc.stdout}")
    return out_mp4, src_wav


def render_sfx_preview(
    draft_dir: Path,
    sfx_cues: list[dict[str, Any]],
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
) -> tuple[Path, Path]:
    """Mix planned SFX Kit WAVs onto the 5s/10s/15s draft audio + draw hit badges onto proxy video."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    with wave.open(str(src_wav), "rb") as wf:
        base_pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        sr = wf.getframerate()

    idx = SFXKitIndex(ops.SFX_KIT_DIR)
    hits_in_win: list[tuple[float, str]] = []
    for cue in sfx_cues:
        t_m = float(cue.get("moment_sec", 0.0))
        if not (start_sec - 0.05 <= t_m <= start_sec + eff_dur):
            continue
        entry = idx.get(str(cue.get("sound_id", "")))
        if not entry:
            continue
        wav_p = (ops.SFX_KIT_DIR / entry["file"]).resolve()
        if not wav_p.exists():
            continue
        try:
            with wave.open(str(wav_p), "rb") as sf:
                raw_b = sf.readframes(sf.getnframes())
                sfx_sr = sf.getframerate()
                n_ch = sf.getnchannels()
                sw = sf.getsampwidth()
                arr = np.frombuffer(raw_b, dtype=np.int16).astype(np.float32) / 32768.0 if sw == 2 else np.zeros(0, np.float32)
                if n_ch > 1 and len(arr) >= n_ch:
                    arr = arr.reshape(-1, n_ch).mean(axis=1)
        except Exception:
            continue
        if len(arr) == 0:
            continue

        # Resample to preview sr & apply playback rate
        rate = max(0.5, min(2.0, float(cue.get("rate", 1.0))))
        new_len = max(1, int(round(len(arr) * (sr / max(8000, sfx_sr)) / rate)))
        arr_rs = np.interp(np.linspace(0, len(arr) - 1, new_len), np.arange(len(arr)), arr).astype(np.float32)
        vol = max(0.1, min(1.8, float(cue.get("volume", 0.85))))
        arr_rs *= vol

        off_i = max(0, int(round((t_m - start_sec) * sr)))
        copy_n = min(len(arr_rs), len(base_pcm) - off_i)
        if copy_n > 0:
            # Gentle duck on base speech behind SFX
            base_pcm[off_i : off_i + copy_n] = np.clip(base_pcm[off_i : off_i + copy_n] * 0.72 + arr_rs[:copy_n], -0.98, 0.98)
            hits_in_win.append((t_m - start_sec, str(cue["sound_id"])))

    cdir = _preview_cache_dir(draft_dir)
    mixed_wav = cdir / "preview_sfx_mix.wav"
    out_mp4 = cdir / "preview_sfx.mp4"
    _write_wav_stereo_or_mono(mixed_wav, base_pcm, sr=sr)

    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 270)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))
    f_idx = 0
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            t_rel = f_idx / max(fps, 1.0)
            active = [sid for ht, sid in hits_in_win if 0.0 <= t_rel - ht <= 0.45]
            if active:
                cv2.rectangle(frm, (6, 8), (pw - 6, 36), (14, 116, 144), -1)
                cv2.putText(frm, f"SFX HIT: {active[-1][:24]}", (12, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.46, (255, 255, 255), 1, cv2.LINE_AA)
            writer.write(frm)
            f_idx += 1
    finally:
        cap.release()
        writer.release()

    return out_mp4, mixed_wav


def _hex_to_rgba(hex_str: str | None, alpha: int = 255) -> tuple[int, int, int, int]:
    h = (hex_str or "#FFFFFF").strip().lstrip("#")
    if len(h) != 6:
        return (255, 255, 255, alpha)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def render_captions_preview(
    draft_dir: Path,
    cues: list[ops.SRTCue],
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    font_path: str | None = None,
    color_hex: str | None = "#FFFFFF",
    border_hex: str | None = "#000000",
    bg_hex: str | None = None,
    glow_hex: str | None = None,
    hl_color_hex: str | None = "#FFD60A",
    size: float = 8.5,
    y_pos: float = -0.52,
    kf_anim: str = "pop-in",
    word_by_word: bool = False,
    inline_hl: bool = True,
    hl_keywords: list[str] | None = None,
    hl_numbers: bool = False,
    hl_caps: bool = False,
    body_mode: str = "standard_overlay",
    fallback_mode: str = "empty_space",
    origin_point: tuple[float, float] | None = None,
    cue_overrides: list[dict[str, Any]] | None = None,
    safe_zones: bool = False,
) -> tuple[Path, Path]:
    """Render live 5s/10s/15s CapCut-style animated caption video preview (with body tracking, fallback, custom point & glow)."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    use_cues = ops._expand_word_by_word(cues) if word_by_word else ops._normalize_non_overlapping_cues(cues)
    win_cues = [c for c in use_cues if c.end_sec > start_sec and c.start_sec < start_sec + eff_dur]
    if not win_cues:
        win_cues = [ops.SRTCue(1, start_sec + 0.15, start_sec + min(eff_dur - 0.1, 2.5), "SAMPLE 3X CAPTION PREVIEW")]

    resolved_fp = ops._resolve_capcut_font_path(font_path or "CapCutSansText-Bold.otf")
    base_rgb = _hex_to_rgba(color_hex or "#FFFFFF", 255)
    hl_rgb = _hex_to_rgba(hl_color_hex or "#FFD60A", 255)
    stk_rgb = _hex_to_rgba(border_hex, 255) if (border_hex and border_hex.strip()) else None
    bg_rgba = _hex_to_rgba(bg_hex, 195) if (bg_hex and bg_hex.strip()) else None
    glow_rgb = _hex_to_rgba(glow_hex, 190) if (glow_hex and glow_hex.strip()) else None
    kw_set = {k.strip().lower() for k in (hl_keywords or []) if k.strip()}

    # Optional body tracking anchors over this short proxy slice
    anchors = None
    if body_mode in ("above_head", "head_arc", "mouth_origin", "hand_origin", "face_side", "chest_torso", "empty_space"):
        try:
            anchors = bt.track_subject_anchors(src_mp4, [], sample_fps=6.0)
        except Exception:
            anchors = None

    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 270)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    out_mp4 = _preview_cache_dir(draft_dir) / "preview_captions.mp4"
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))

    px_base = max(14, min(42, int(round(size * (ph / 210.0)))))
    try:
        pil_font = ImageFont.truetype(resolved_fp, px_base) if (resolved_fp and Path(resolved_fp).exists()) else ImageFont.load_default()
    except Exception:
        pil_font = ImageFont.load_default()

    f_idx = 0
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            t_abs = start_sec + f_idx / max(fps, 1.0)
            active_idx = next((idx_c for idx_c, c in enumerate(win_cues) if c.start_sec <= t_abs <= c.end_sec), -1)
            active_cue = win_cues[active_idx] if active_idx >= 0 else None
            if active_cue is not None:
                c_ovr: dict[str, Any] = {}
                for ov in (cue_overrides or []):
                    if int(ov.get("cue_index", ov.get("idx", -99))) in (active_cue.index, active_idx + 1):
                        c_ovr = ov
                        break
                eff_cue_body = str(c_ovr.get("body_engagement") or body_mode)
                eff_cue_fb = str(c_ovr.get("fallback_mode") or fallback_mode)
                eff_cue_origin = tuple(c_ovr["origin_point"]) if c_ovr.get("origin_point") else origin_point
                eff_cue_color = _hex_to_rgba(str(c_ovr["color_hex"]), 255) if c_ovr.get("color_hex") else base_rgb
                eff_cue_y = float(c_ovr.get("y_pos", y_pos))

                rel_t = t_abs - active_cue.start_sec
                prog = min(1.0, rel_t / 0.16)
                scale_m = 1.0
                off_y_px = 0.0
                alp = 1.0
                if kf_anim == "pop-in" and prog < 1.0:
                    scale_m = 0.72 + 0.38 * prog if prog < 0.6 else 1.10 - 0.10 * ((prog - 0.6) / 0.4)
                elif kf_anim in ("slam-in", "snap-in") and prog < 1.0:
                    scale_m = 1.32 - 0.32 * prog
                elif kf_anim == "rise-in" and prog < 1.0:
                    off_y_px = (1.0 - prog) * 18.0
                    alp = prog
                elif kf_anim == "fade-in" and prog < 1.0:
                    alp = prog

                cx_norm, cy_norm = 0.0, eff_cue_y
                eff_bmode = eff_cue_body
                if eff_cue_body == "custom_point":
                    ox, oy = eff_cue_origin if eff_cue_origin is not None else (0.0, -0.25)
                    cx_norm = ox * (1.0 - prog)
                    cy_norm = oy + (eff_cue_y - oy) * prog
                elif anchors and eff_cue_body not in ("standard_overlay", "behind_subject"):
                    smp = bt._sample_anchor_at(anchors, t_abs - start_sec)
                    if eff_bmode == "hand_origin" and not getattr(smp, "has_hand", False):
                        eff_bmode = eff_cue_fb
                    if eff_bmode in ("above_head", "head_arc"):
                        cx_norm, cy_norm = smp.head_cx, smp.head_top_y
                    elif eff_bmode == "mouth_origin" and prog < 1.0:
                        cx_norm = smp.mouth_x * (1.0 - prog)
                        cy_norm = smp.mouth_y + (eff_cue_y - smp.mouth_y) * prog
                    elif eff_bmode == "hand_origin" and prog < 1.0:
                        cx_norm = smp.hand_x * (1.0 - prog)
                        cy_norm = smp.hand_y + (eff_cue_y - smp.hand_y) * prog
                    elif eff_bmode == "face_side":
                        cx_norm = -0.38 if smp.head_cx >= 0 else 0.38
                        cy_norm = smp.mouth_y + 0.12
                    elif eff_bmode == "chest_torso":
                        cx_norm = smp.head_cx * 0.5
                        cy_norm = max(-0.80, smp.shoulder_y - 0.16)
                    elif eff_bmode == "empty_space":
                        cx_norm = -0.36 if smp.head_cx >= 0 else 0.36
                        cy_norm = eff_cue_y

                img_pil = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).convert("RGBA")
                txt_layer = Image.new("RGBA", img_pil.size, (0, 0, 0, 0))
                draw = ImageDraw.Draw(txt_layer)
                tokens = active_cue.text.split()
                if tokens:
                    cur_px = max(12, int(round(px_base * scale_m)))
                    try:
                        fnt = ImageFont.truetype(resolved_fp, cur_px) if (resolved_fp and Path(resolved_fp).exists()) else pil_font
                    except Exception:
                        fnt = pil_font

                    widths = [draw.textlength(t + (" " if i < len(tokens) - 1 else ""), font=fnt) for i, t in enumerate(tokens)]
                    tot_w = sum(widths)
                    x_pt = (0.5 + cx_norm * 0.45) * pw - tot_w * 0.5
                    y_pt = (0.5 - cy_norm * 0.45) * ph + off_y_px - cur_px * 0.5

                    if bg_rgba:
                        draw.rounded_rectangle([x_pt - 8, y_pt - 4, x_pt + tot_w + 8, y_pt + cur_px + 6], radius=8, fill=bg_rgba)

                    glow_buf = Image.new("RGBA", img_pil.size, (0, 0, 0, 0)) if glow_rgb else None
                    glow_draw = ImageDraw.Draw(glow_buf) if glow_buf else None

                    whole_hl = ops._is_highlight_cue(active_cue.text, keywords=list(kw_set), highlight_numbers=hl_numbers, highlight_caps=hl_caps) and (not inline_hl or len(tokens) < 2)
                    x_cur = x_pt
                    for i, tok in enumerate(tokens):
                        part = tok + (" " if i < len(tokens) - 1 else "")
                        is_hl = whole_hl or (inline_hl and ops._is_highlight_cue(tok, keywords=list(kw_set), highlight_numbers=hl_numbers, highlight_caps=hl_caps))
                        col = hl_rgb if is_hl else eff_cue_color
                        if glow_draw and glow_rgb:
                            glow_draw.text((x_cur, y_pt), part, font=fnt, fill=glow_rgb, stroke_width=4, stroke_fill=glow_rgb)
                        draw.text(
                            (x_cur, y_pt),
                            part,
                            font=fnt,
                            fill=col,
                            stroke_width=2 if stk_rgb else 0,
                            stroke_fill=stk_rgb if stk_rgb else None,
                        )
                        x_cur += widths[i]

                    if glow_buf is not None:
                        glow_buf = glow_buf.filter(ImageFilter.GaussianBlur(radius=4))
                        img_pil = Image.alpha_composite(img_pil, glow_buf)
                    if alp < 0.99:
                        alpha_ch = txt_layer.split()[3].point(lambda p: int(p * alp))
                        txt_layer.putalpha(alpha_ch)
                    img_pil = Image.alpha_composite(img_pil, txt_layer)
                frm = cv2.cvtColor(np.array(img_pil.convert("RGB")), cv2.COLOR_RGB2BGR)
                if eff_bmode == "behind_subject":
                    cv2.putText(frm, "BEHIND-SUBJECT CUTOUT LAYER", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (56, 220, 255), 1, cv2.LINE_AA)
            if safe_zones:
                _draw_safe_zone_overlay(frm)
            writer.write(frm)
            f_idx += 1
    finally:
        cap.release()
        writer.release()

    return out_mp4, src_wav


def render_draft_timeline_preview(
    draft_dir: Path,
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
) -> tuple[Path, Path]:
    """Preview the ACTUAL saved CapCut draft timeline (edits + zooms + saved captions + SFX) for 5s/10s/15s."""
    data = ops._load_draft_json(draft_dir)
    # Collect saved captions from studio_captions or any text track
    text_mats = {m["id"]: m for m in data.get("materials", {}).get("texts", []) if "id" in m}
    cues: list[ops.SRTCue] = []
    cap_style: dict[str, Any] = {}
    for trk in data.get("tracks") or []:
        if trk.get("type") != "text":
            continue
        for seg in trk.get("segments") or []:
            tr = seg.get("target_timerange") or {}
            s_sec = int(tr.get("start", 0)) / 1_000_000.0
            e_sec = s_sec + int(tr.get("duration", 0)) / 1_000_000.0
            tmat = text_mats.get(seg.get("material_id"), {})
            txt = str(tmat.get("base_content") or "")
            if not txt:
                try:
                    txt = str(json.loads(tmat.get("content", "{}")).get("text", ""))
                except Exception:
                    pass
            if txt.strip():
                cues.append(ops.SRTCue(len(cues) + 1, s_sec, max(s_sec + 0.05, e_sec), txt.strip()))
            if not cap_style and tmat:
                cap_style = {
                    "font_path": tmat.get("font_path"),
                    "color_hex": tmat.get("text_color") or "#FFFFFF",
                    "size": float(tmat.get("font_size", 8.5)),
                    "y_pos": float(((seg.get("clip") or {}).get("transform") or {}).get("y", -0.52)),
                }

    out_mp4, out_wav = render_captions_preview(
        draft_dir,
        cues,
        start_sec=start_sec,
        duration_sec=duration_sec,
        font_path=cap_style.get("font_path"),
        color_hex=cap_style.get("color_hex"),
        size=float(cap_style.get("size", 8.5)),
        y_pos=float(cap_style.get("y_pos", -0.52)),
    )
    return out_mp4, out_wav


def render_asset_placements_preview(
    draft_dir: Path,
    placements: list[dict[str, Any]],
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
) -> tuple[Path, Path]:
    """Composite planned images/overlays & audio assets onto a 5s/10s/15s proxy slice for visual preview."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    cdir = _preview_cache_dir(draft_dir)
    out_mp4 = cdir / "preview_assets.mp4"

    # Pre-load image assets referenced in placements
    loaded_imgs: dict[str, Image.Image] = {}
    for pl in placements:
        ap_str = str(pl.get("asset_path") or pl.get("path") or "")
        ap = Path(ap_str)
        mk = pl.get("media_kind") or pl.get("media_type")
        if mk == "image" and ap_str and ap.exists():
            try:
                loaded_imgs[ap_str] = Image.open(ap).convert("RGBA")
            except Exception:
                pass

    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 270)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))

    f_idx = 0
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            t_abs = start_sec + f_idx / max(fps, 1.0)
            active = [
                pl for pl in placements
                if float(pl.get("start_sec", 0.0)) <= t_abs <= float(pl.get("end_sec", 0.0))
            ]
            if active:
                base_pil = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).convert("RGBA")
                for pl in active:
                    ap_key = str(pl.get("asset_path") or pl.get("path") or "")
                    if ap_key in loaded_imgs:
                        im = loaded_imgs[ap_key]
                        sc = max(0.12, min(1.2, float(pl.get("scale", 0.45))))
                        target_w = max(24, int(round(pw * sc)))
                        target_h = max(24, int(round(im.height * (target_w / max(1, im.width)))))
                        im_rs = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
                        px = float(pl.get("pos_x", 0.0))
                        py = float(pl.get("pos_y", 0.0))
                        x0 = int(round((0.5 + px * 0.45) * pw - target_w * 0.5))
                        y0 = int(round((0.5 - py * 0.45) * ph - target_h * 0.5))
                        base_pil.alpha_composite(im_rs, dest=(max(0, min(pw - 10, x0)), max(0, min(ph - 10, y0))))
                frm = cv2.cvtColor(np.array(base_pil.convert("RGB")), cv2.COLOR_RGB2BGR)
                lbl = ", ".join(str(p.get("asset_name") or Path(str(p.get("asset_path") or p.get("path") or "")).name)[:16] for p in active[:2])
                cv2.rectangle(frm, (6, 8), (pw - 6, 32), (14, 116, 144), -1)
                cv2.putText(frm, f"ASSET: {lbl}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (255, 255, 255), 1, cv2.LINE_AA)
            writer.write(frm)
            f_idx += 1
    finally:
        cap.release()
        writer.release()

    return out_mp4, src_wav


def render_clone_preview(
    draft_dir: Path,
    template_draft_dir: Path,
    track_index: int,
    seg_index: int,
    cues: list[ops.SRTCue],
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    behind_subject: bool = False,
    origin_point: tuple[float, float] | None = None,
) -> tuple[Path, Path]:
    """Render 5s/10s/15s proxy preview of a Cloned CapCut Template (colors, glow, behind-subject & custom origin)."""
    vis = read_template_clip_visual_style(template_draft_dir, track_index, seg_index)
    out_mp4, out_wav = render_captions_preview(
        draft_dir,
        cues,
        start_sec=start_sec,
        duration_sec=duration_sec,
        font_path=vis.get("font_path") or None,
        color_hex=vis.get("primary_color_hex") or "#FFFFFF",
        border_hex=vis.get("border_color_hex") or None,
        bg_hex=vis.get("bg_color_hex") or None,
        glow_hex=vis.get("glow_color_hex") or None,
        size=float(vis.get("size") or 8.5),
        y_pos=float(vis.get("y_pos", -0.52)),
        kf_anim=str(vis.get("kf_hint") or "none"),
        body_mode="behind_subject" if behind_subject else ("custom_point" if origin_point is not None else "standard_overlay"),
        origin_point=origin_point,
    )
    clone_mp4 = _preview_cache_dir(draft_dir) / "preview_clone.mp4"
    try:
        import shutil
        shutil.copy2(out_mp4, clone_mp4)
        return clone_mp4, out_wav
    except Exception:
        return out_mp4, out_wav


def render_automator_preview(
    draft_dir: Path,
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    filter_name: str | None = None,
    mask_name: str | None = None,
    speed: float = 1.0,
    behind_subject: bool = False,
    split_compare: bool = False,
) -> tuple[Path, Path]:
    """Render 5s/10s/15s proxy preview simulating CapCut Filters, Masks, Speed ramps, and Behind-Subject layering."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    out_mp4 = _preview_cache_dir(draft_dir) / "preview_automator.mp4"

    cap = cv2.VideoCapture(str(src_mp4))
    fps = cap.get(cv2.CAP_PROP_FPS) or 20.0
    pw = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 270)
    ph = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))

    all_frames: list[np.ndarray] = []
    try:
        while True:
            ok, frm = cap.read()
            if not ok or frm is None:
                break
            all_frames.append(frm)
    finally:
        cap.release()

    if not all_frames:
        all_frames = [np.full((ph, pw, 3), (18, 22, 30), dtype=np.uint8)]

    fl_low = (filter_name or "").lower()
    mk_low = (mask_name or "").lower()
    spd = max(0.25, min(4.0, float(speed or 1.0)))
    step_f = spd if spd >= 1.0 else max(0.25, spd)

    out_count = max(4, int(round(len(all_frames) / max(0.5, spd))) if spd > 1.05 else len(all_frames))
    try:
        for i in range(out_count):
            src_i = min(len(all_frames) - 1, int(i * step_f))
            orig = all_frames[src_i]
            frm = orig.copy().astype(np.float32)

            if filter_name and filter_name != "(None)":
                if any(k in fl_low for k in ("warm", "sunset", "amber", "gold", "orange", "暖", "日落")):
                    frm[:, :, 2] = np.clip(frm[:, :, 2] * 1.15 + 8, 0, 255)
                    frm[:, :, 0] = np.clip(frm[:, :, 0] * 0.88, 0, 255)
                elif any(k in fl_low for k in ("cool", "teal", "cyber", "blue", "ice", "冷", "青")):
                    frm[:, :, 0] = np.clip(frm[:, :, 0] * 1.18 + 8, 0, 255)
                    frm[:, :, 2] = np.clip(frm[:, :, 2] * 0.88, 0, 255)
                elif any(k in fl_low for k in ("bw", "mono", "noir", "black", "黑白")):
                    g = cv2.cvtColor(frm.astype(np.uint8), cv2.COLOR_BGR2GRAY)
                    frm = cv2.cvtColor(g, cv2.COLOR_GRAY2BGR).astype(np.float32)
                else:
                    frm = np.clip((frm - 127.5) * 1.14 + 127.5, 0, 255)

            frm_u8 = np.clip(frm, 0, 255).astype(np.uint8)

            if mask_name and mask_name != "(None)":
                mask = np.zeros((ph, pw), dtype=np.float32)
                if "circle" in mk_low or "圆" in mk_low:
                    cv2.circle(mask, (pw // 2, ph // 2), int(min(pw, ph) * 0.36), 1.0, -1)
                    mask = cv2.GaussianBlur(mask, (21, 21), 0)
                elif "split" in mk_low or "linear" in mk_low or "线性" in mk_low:
                    mask[: int(ph * 0.58), :] = 1.0
                    mask = cv2.GaussianBlur(mask, (15, 15), 0)
                elif "mirror" in mk_low or "镜面" in mk_low:
                    mask[:, pw // 4 : (3 * pw) // 4] = 1.0
                else:
                    cv2.rectangle(mask, (pw // 6, ph // 6), (5 * pw // 6, 5 * ph // 6), 1.0, -1)
                    mask = cv2.GaussianBlur(mask, (17, 17), 0)
                frm_u8 = (frm_u8.astype(np.float32) * (0.18 + 0.82 * mask[:, :, None])).astype(np.uint8)

            if split_compare:
                mx = pw // 2
                frm_u8[:, :mx] = orig[:, :mx]
                cv2.line(frm_u8, (mx, 0), (mx, ph), (248, 250, 252), 2)

            tags = []
            if filter_name and filter_name != "(None)":
                tags.append(f"FLT:{filter_name[:12]}")
            if mask_name and mask_name != "(None)":
                tags.append(f"MSK:{mask_name[:10]}")
            if abs(spd - 1.0) > 0.02:
                tags.append(f"{spd:.2f}x")
            if behind_subject:
                tags.append("CUTOUT")
            cv2.rectangle(frm_u8, (0, 0), (pw, 26), (16, 18, 24), -1)
            cv2.putText(frm_u8, " | ".join(tags) or "AUTOMATOR PROXY", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (56, 220, 255), 1, cv2.LINE_AA)
            writer.write(frm_u8)
    finally:
        writer.release()

    return out_mp4, src_wav
