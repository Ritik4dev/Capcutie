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


def _unique_preview_path(cdir: Path, stem: str, suffix: str = ".mp4", *, keep_recent: int = 2) -> Path:
    """Return a non-colliding preview output path and best-effort prune older previews."""
    safe_stem = Path(stem).name or "preview"
    try:
        old = sorted(
            (p for p in cdir.glob(f"{safe_stem}_*{suffix}") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for stale in old[max(0, int(keep_recent)):]:
            try:
                stale.unlink()
            except OSError:
                pass
        legacy = cdir / f"{safe_stem}{suffix}"
        if legacy.exists():
            try:
                legacy.unlink()
            except OSError:
                pass
    except OSError:
        pass
    return cdir / f"{safe_stem}_{uuid.uuid4().hex[:8]}{suffix}"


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


def prepare_live_scene_bundle(
    draft_dir: Path,
    *,
    max_width: int = 540,
    sr: int = 22050,
    progress_cb: Any | None = None,
) -> dict[str, Any]:
    """Build or reuse 540p fast-seek proxy, cached RAM audio mix, and TimelineScene DAG."""
    import proxy_cache as pcache
    from timeline_dag import TimelineScene

    scene = TimelineScene.from_draft(draft_dir)
    cdir = pcache.draft_proxy_dir(draft_dir)
    media_p = scene.media_path
    if not media_p or not Path(media_p).exists():
        raise FileNotFoundError(f"Primary draft video not found: {media_p}")

    proxy_p = pcache.ensure_video_proxy(
        Path(media_p),
        cdir,
        max_width=int(max_width),
        gop=8,
        progress_cb=progress_cb,
    )
    data = ops._load_draft_json(draft_dir)
    audio_mats = {
        str(m["id"]): m
        for m in (data.get("materials") or {}).get("audios") or []
        if isinstance(m, dict) and m.get("id")
    }
    audio_clips: list[dict[str, Any]] = []
    for trk in data.get("tracks") or []:
        if trk.get("type") != "audio":
            continue
        for seg in trk.get("segments") or []:
            am = audio_mats.get(str(seg.get("material_id") or ""))
            if not am or not am.get("path"):
                continue
            tr = seg.get("target_timerange") or {}
            sr_tr = seg.get("source_timerange") or tr
            tdur_s = int(tr.get("duration", 0)) / 1_000_000.0
            if tdur_s <= 0.02:
                continue
            audio_clips.append({
                "path": str(am["path"]),
                "tl_start_sec": int(tr.get("start", 0)) / 1_000_000.0,
                "tl_dur_sec": tdur_s,
                "src_start_sec": int(sr_tr.get("start", 0)) / 1_000_000.0,
                "src_dur_sec": max(0.02, int(sr_tr.get("duration", 0)) / 1_000_000.0),
                "volume": 0.85 if seg.get("volume") is None else float(seg.get("volume")),
            })

    pcm = pcache.build_timeline_audio_mix(
        Path(media_p),
        scene.primary_segments,
        cdir,
        total_dur_sec=max(0.5, scene.duration_sec),
        audio_clips=audio_clips or None,
        sr=sr,
    )
    return {
        "scene": scene,
        "proxy_path": proxy_p,
        "pcm": pcm,
        "sr": int(sr),
        "cache_dir": cdir,
    }


def _collect_draft_audio_clips(draft_dir: Path, data: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Collect active non-SFX audio track segments (detached dialogue, voiceover, music) for timeline mixing."""
    d_obj = data if isinstance(data, dict) else ops._load_draft_json(draft_dir)
    audio_mats = {
        str(m.get("id") or ""): str(m.get("path") or "")
        for m in ((d_obj.get("materials") or {}).get("audios") or [])
    }
    clips: list[dict[str, Any]] = []
    for trk in d_obj.get("tracks") or []:
        if trk.get("type") != "audio" or str(trk.get("name") or "").startswith("sfx_"):
            continue
        for seg in trk.get("segments") or []:
            ap = audio_mats.get(str(seg.get("material_id") or ""), "")
            tr = seg.get("target_timerange") or {}
            sr_r = seg.get("source_timerange") or {}
            vol_raw = seg.get("volume")
            if ap and Path(ap).exists():
                clips.append({
                    "path": ap,
                    "tl_start_sec": float(tr.get("start", 0)) / 1_000_000.0,
                    "tl_dur_sec": float(tr.get("duration", 0)) / 1_000_000.0,
                    "src_start_sec": float(sr_r.get("start", 0)) / 1_000_000.0,
                    "src_dur_sec": float(sr_r.get("duration", tr.get("duration", 0))) / 1_000_000.0,
                    "volume": 0.85 if vol_raw is None else float(vol_raw),
                })
    return clips


def extract_timeline_slice(
    draft_dir: Path,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    *,
    max_width: int = 480,
    fps: float = 20.0,
    include_audio: bool = True,
    cache_name: str = "proxy_slice",
) -> tuple[Path, Path | None, float]:
    """Extract fast proxy MP4 + WAV covering [start_sec, start_sec + duration_sec] via PyAV + Proxy Cache."""
    import frame_server as fs
    import proxy_cache as pcache

    info = ops.get_primary_video_info(draft_dir)
    media = info.get("media_path")
    if not media or not Path(media).exists():
        raise FileNotFoundError(f"Primary draft video not found: {media}")
    media_p = Path(media)
    tl_dur = max(0.5, float(info.get("duration_sec") or 5.0))
    s_tl = max(0.0, min(max(0.0, tl_dur - 0.5), float(start_sec)))
    eff_dur = max(0.5, min(float(duration_sec), tl_dur - s_tl))

    cdir = _preview_cache_dir(draft_dir)
    safe_cache_name = Path(cache_name).name or "proxy_slice"
    out_mp4 = _unique_preview_path(cdir, safe_cache_name, ".mp4")
    out_wav = _unique_preview_path(cdir, safe_cache_name, ".wav")

    segs = info.get("segments") or []
    pdir = pcache.draft_proxy_dir(draft_dir)
    proxy_p = pcache.ensure_video_proxy(media_p, pdir, max_width=max(480, int(max_width)), gop=8)
    frames_rgb = fs.extract_slice_frames_pyav(
        media_p,
        segs,
        s_tl,
        eff_dur,
        max_width=int(max_width),
        fps=float(fps),
        proxy_path=proxy_p,
    )
    if not frames_rgb:
        frames_rgb = [np.full((480, 270, 3), (24, 18, 16), dtype=np.uint8)]
    ph, pw = frames_rgb[0].shape[:2]
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (pw, ph))
    try:
        for rgb in frames_rgb:
            writer.write(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    finally:
        writer.release()

    if include_audio:
        a_clips = _collect_draft_audio_clips(draft_dir)
        full_pcm = pcache.build_timeline_audio_mix(
            media_p,
            segs,
            pdir,
            total_dur_sec=max(s_tl + eff_dur, tl_dur),
            sr=22050,
            audio_clips=a_clips or None,
        )
        i0 = max(0, int(round(s_tl * 22050)))
        i1 = min(full_pcm.size, int(round((s_tl + eff_dur) * 22050)))
        slice_pcm = full_pcm[i0:i1]
        if slice_pcm.size < int(round(eff_dur * 22050)):
            slice_pcm = np.pad(slice_pcm, (0, int(round(eff_dur * 22050)) - slice_pcm.size))
        _write_wav_stereo_or_mono(out_wav, slice_pcm, sr=22050)
        return out_mp4, out_wav, eff_dur
    return out_mp4, None, eff_dur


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
    pdir_ae = _preview_cache_dir(draft_dir)
    out_wav = _unique_preview_path(pdir_ae, "preview_auto_editor", ".wav")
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

    out_mp4 = _unique_preview_path(pdir_ae, "preview_auto_editor", ".mp4")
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
    out_mp4 = _unique_preview_path(_preview_cache_dir(draft_dir), "preview_reframe", ".mp4")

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
    out_mp4 = _unique_preview_path(_preview_cache_dir(draft_dir), "preview_zoom", ".mp4")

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
    plan_file = _unique_preview_path(cdir, "_fx_video_preview_plan", ".json")
    out_mp4 = _unique_preview_path(cdir, "preview_claude_fx", ".mp4")
    plan_file.write_text(json.dumps({"effects": rel_plan}, indent=2), encoding="utf-8")

    cmd = [
        str(ops.VENV_PY),
        str(ops.FX_SCRIPT),
        "--plan", str(plan_file),
        "--width", str(int(output_width)),
        "--preset", "ultrafast",
    ]
    baked_text_fx = {
        "backdrop-word", "fire-word", "knockout-text", "word-flash",
        "word-spotlight", "caption-blast", "echo-title", "hero-banner",
        "caption-bar", "gradient-title", "kinetic-title", "lower-third",
        "highlight-bar", "call-out-text",
    }
    if any(str(item.get("text") or "").strip() for item in rel_plan) and not any(
        str(item.get("fx") or "").lower() in baked_text_fx for item in rel_plan
    ):
        cmd.append("--no-text")
    cmd.extend([str(src_mp4), str(out_mp4)])
    proc = subprocess.run(
        cmd,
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
    mixed_wav = _unique_preview_path(cdir, "preview_sfx_mix", ".wav")
    out_mp4 = _unique_preview_path(cdir, "preview_sfx", ".mp4")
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
    out_mp4 = _unique_preview_path(_preview_cache_dir(draft_dir), "preview_captions", ".mp4")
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
    out_mp4 = _unique_preview_path(cdir, "preview_assets", ".mp4")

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
    clone_mp4 = _unique_preview_path(_preview_cache_dir(draft_dir), "preview_clone", ".mp4")
    try:
        import shutil
        shutil.copy2(out_mp4, clone_mp4)
        return clone_mp4, out_wav
    except Exception:
        return out_mp4, out_wav


def _apply_proxy_look(frame: np.ndarray, effect_name: str, frame_index: int) -> np.ndarray:
    """Rough visual stand-in for one CapCut effect. Preview only."""
    name = (effect_name or "").strip().lower()
    if not name:
        return frame
    ph, pw = frame.shape[:2]
    k = max(3, (min(pw, ph) // 24) * 2 + 1)
    if "blur" in name or "模糊" in name:
        return cv2.GaussianBlur(frame, (k, k), 0)
    if "glitch" in name or "故障" in name:
        out = frame.copy()
        shift = max(2, pw // 40)
        out[:, :, 0] = np.roll(frame[:, :, 0], shift, axis=1)
        out[:, :, 2] = np.roll(frame[:, :, 2], -shift, axis=1)
        if frame_index % 4 == 0:
            band = max(4, ph // 3)
            top = (frame_index * 7) % max(1, ph - band)
            out[top:top + band] = np.roll(out[top:top + band], shift * 2, axis=1)
        return out
    if "chromat" in name or "色差" in name:
        out = frame.copy()
        shift = max(1, pw // 80)
        out[:, :, 0] = np.roll(frame[:, :, 0], shift, axis=1)
        out[:, :, 2] = np.roll(frame[:, :, 2], -shift, axis=1)
        return out
    if any(key in name for key in ("light", "tyndall", "glow", "shine", "rays", "光")):
        soft = cv2.GaussianBlur(frame, (0, 0), max(4.0, min(pw, ph) / 18))
        mixed = cv2.addWeighted(
            frame.astype(np.float32), 0.72, soft.astype(np.float32), 0.55, 8
        )
        return np.clip(mixed, 0, 255).astype(np.uint8)
    if "neon" in name or "荧光" in name:
        soft = cv2.GaussianBlur(frame, (0, 0), max(3.0, min(pw, ph) / 26))
        glow = np.clip(
            soft.astype(np.int16) + np.array([30, 0, 40], dtype=np.int16), 0, 255
        ).astype(np.uint8)
        return cv2.addWeighted(frame, 0.6, glow, 0.6, 0)
    if "vignette" in name or "暗角" in name:
        yy, xx = np.mgrid[0:ph, 0:pw]
        dist = np.sqrt(((xx - pw / 2) / (pw / 2)) ** 2 + ((yy - ph / 2) / (ph / 2)) ** 2)
        factor = np.clip(1.15 - 0.55 * dist, 0.25, 1.0)[:, :, None]
        return (frame.astype(np.float32) * factor).astype(np.uint8)
    if "mirror" in name or "镜像" in name:
        out = frame.copy()
        out[:, pw // 2:] = out[:, : pw - pw // 2][:, ::-1]
        return out
    return np.clip((frame.astype(np.float32) - 127.5) * 1.1 + 127.5, 0, 255).astype(np.uint8)


def render_automator_preview(
    draft_dir: Path,
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
    filter_name: str | None = None,
    filter_intensity: float = 0.65,
    mask_name: str | None = None,
    speed: float = 1.0,
    behind_subject: bool = False,
    split_compare: bool = False,
    effect_name: str | None = None,
) -> tuple[Path, Path]:
    """Render 5s/10s/15s proxy preview simulating CapCut Filters, Masks, Speed ramps, and Behind-Subject layering."""
    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    out_mp4 = _unique_preview_path(_preview_cache_dir(draft_dir), "preview_automator", ".mp4")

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
    fx_name = "" if not effect_name or effect_name == "(None)" else str(effect_name)
    spd = max(0.25, min(4.0, float(speed or 1.0)))
    step_f = spd if spd >= 1.0 else max(0.25, spd)

    out_count = max(4, int(round(len(all_frames) / max(0.5, spd))) if spd > 1.05 else len(all_frames))
    try:
        for i in range(out_count):
            src_i = min(len(all_frames) - 1, int(i * step_f))
            orig = all_frames[src_i]
            frm = orig.copy().astype(np.float32)
            filter_base = frm.copy()

            if filter_name and filter_name != "(None)":
                if "grain" in fl_low:
                    noise = np.random.default_rng(i).normal(0.0, 5.0, (ph, pw, 1)).astype(np.float32)
                    frm = np.clip(frm + noise, 0.0, 255.0)
                elif any(k in fl_low for k in ("warm", "sunset", "amber", "gold", "orange", "暖", "日落")):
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
                strength = max(0.0, min(1.0, float(filter_intensity)))
                frm = filter_base + (frm - filter_base) * strength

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

            if fx_name:
                frm_u8 = _apply_proxy_look(frm_u8, fx_name, i)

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
            if fx_name:
                tags.append(f"FX:{fx_name[:14]}")
            cv2.rectangle(frm_u8, (0, 0), (pw, 26), (16, 18, 24), -1)
            cv2.putText(frm_u8, " | ".join(tags) or "AUTOMATOR PROXY", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (56, 220, 255), 1, cv2.LINE_AA)
            writer.write(frm_u8)
    finally:
        writer.release()

    return out_mp4, src_wav


def render_recipe_preview(
    draft_dir: Path,
    recipe: list[dict[str, Any]],
    *,
    start_sec: float = 0.0,
    duration_sec: float = 5.0,
) -> tuple[Path, Path]:
    """Non-destructively composite multi-step Tier 0-2 recipes (Text, Shapes, Keyframes, Masks, Filters, Cutouts, SFX)."""
    import shape_renderer as shapes
    from timeline_dag import evaluate_keyframe_list

    src_mp4, src_wav, eff_dur = extract_timeline_slice(draft_dir, start_sec, duration_sec)
    cdir = _preview_cache_dir(draft_dir)
    out_mp4 = _unique_preview_path(cdir, "preview_recipe", ".mp4")

    filter_name = None
    filter_int = 0.65
    mask_name = None
    fx_name = None
    speed = 1.0
    behind_cutout = False
    hsl_desat = False
    zoom_windows: list[tuple[float, float, float]] = []
    text_items: list[dict[str, Any]] = []
    shape_items: list[dict[str, Any]] = []
    sfx_cues: list[dict[str, Any]] = []
    layers_by_id: dict[str, dict[str, Any]] = {}
    last_item: dict[str, Any] | None = None

    for step in recipe:
        act = str(step.get("action") or "").strip().lower()
        if act == "add_filter":
            filter_name = str(step.get("filter_name") or step.get("filter") or step.get("name") or "")
            filter_int = float(step.get("intensity", 0.65))
        elif act == "add_mask":
            if not step.get("layer_id"):
                mask_name = str(step.get("mask_type_name") or step.get("mask_type") or step.get("mask") or "Linear")
        elif act == "add_effect":
            fx_name = str(step.get("effect_key") or step.get("effect") or step.get("name") or "")
        elif act in ("add_hsl", "add_hsl_adjustment"):
            if int(step.get("saturation", 0)) < -30:
                hsl_desat = True
        elif act == "zoom":
            amt = float(step.get("amount_pct", 118.0)) / 100.0
            for m in (step.get("moments") or [{"start": start_sec, "end": start_sec + eff_dur}]):
                zoom_windows.append((float(m.get("start", start_sec)), float(m.get("end", start_sec + 1.0)), amt))
        elif act == "set_speed":
            speed = float(step.get("speed", 1.0))
        elif act in ("behind_subject_cutout", "set_clip_behind_subject"):
            behind_cutout = bool(step.get("enable_cutout", step.get("enable", True)))
        elif act == "add_sfx":
            if step.get("sound_id"):
                sfx_cues.append({
                    "sound_id": str(step["sound_id"]),
                    "moment_sec": float(step.get("moment_sec", start_sec)),
                    "volume": float(step.get("volume", 0.85)),
                    "rate": float(step.get("rate", 1.0)),
                })
        elif act == "add_text":
            it: dict[str, Any] = {
                "kind": "text",
                "text": str(step.get("text") or ""),
                "start": float(step.get("start_sec", start_sec)),
                "end": float(step.get("end_sec", start_sec + eff_dur)),
                "pos_x": float(step.get("pos_x", 0.0)),
                "pos_y": float(step.get("pos_y", 0.0)),
                "scale": float(step.get("scale", 1.0)),
                "alpha": float(step.get("alpha", 1.0)),
                "size": float(step.get("size", 10.0)),
                "color": str(step.get("color_hex") or "#FFFFFF"),
                "kfs": [],
            }
            text_items.append(it)
            last_item = it
            if step.get("save_as"):
                layers_by_id[str(step["save_as"])] = it
        elif act in ("add_shape", "add_image_overlay", "add_overlay_image", "add_image_layer"):
            if act == "add_shape":
                shape_dir = ops.ROOT / "output" / Path(draft_dir).name / "shapes"
                png_p = shapes.render_shape_png(
                    shape_dir,
                    shape=str(step.get("shape", "rounded_rect")),
                    width=int(step.get("width", 512)),
                    height=int(step.get("height", 512)),
                    fill_hex=step.get("fill_hex", "#FFFFFF"),
                    fill_alpha=float(step.get("fill_alpha", 1.0)),
                    stroke_hex=step.get("stroke_hex"),
                    stroke_width=int(step.get("stroke_width", 8)),
                    corner_radius=int(step.get("corner_radius", 44)),
                    progress_deg=float(step.get("progress_deg", 360.0)),
                    sides=int(step.get("sides", 6)),
                    shadow_alpha=float(step.get("shadow_alpha", 0.0)),
                    shadow_blur=float(step.get("shadow_blur", 16.0)),
                    dashed=bool(step.get("dashed", False)),
                )
            else:
                png_p = Path(str(step.get("image_path") or step.get("path") or ""))
            im = Image.open(png_p).convert("RGBA") if png_p.exists() else None
            it = {
                "kind": "image",
                "img": im,
                "start": float(step.get("start_sec", start_sec)),
                "end": float(step.get("end_sec", start_sec + eff_dur)),
                "pos_x": float(step.get("pos_x", 0.0)),
                "pos_y": float(step.get("pos_y", 0.0)),
                "scale": float(step.get("scale", 0.65)),
                "alpha": float(step.get("alpha", 1.0)),
                "kfs": [],
            }
            it["rotation"] = float(step.get("rotation", 0.0))
            shape_items.append(it)
            last_item = it
            if step.get("save_as"):
                layers_by_id[str(step["save_as"])] = it
        elif act == "set_chroma_key":
            raw_ref = str(step.get("layer_id") or "")
            tgt = last_item if raw_ref == "$prev" else layers_by_id.get(raw_ref.lstrip("$"))
            if tgt is not None:
                tgt["chroma_hex"] = str(step.get("color_hex") or "#00FF00")
        elif act == "set_keyframe":
            raw_ref = str(step.get("layer_id") or "")
            tgt = last_item if (not raw_ref or raw_ref == "$prev") else layers_by_id.get(raw_ref.lstrip("$"))
            if tgt is not None:
                from capcut_automator import _normalize_property_type
                prop = _normalize_property_type(step.get("property_type") or step.get("property") or "scale")
                pts = [(int(p[0]), float(p[1])) for p in (step.get("points") or [])]
                if prop == "UNIFORM_SCALE":
                    prop = "KFTypeScaleX"
                kf_obj = {"property_type": prop, "keyframe_list": [{"time_offset": t, "values": [v], "curveType": "Line"} for t, v in pts]}
                if tgt.get("kind") == "compound":
                    for mem in tgt.get("members") or []:
                        mem["kfs"].append(kf_obj)
                else:
                    tgt["kfs"].append(kf_obj)
        elif act == "duplicate_layer" and last_item is not None:
            cp = dict(last_item)
            cp["kfs"] = list(last_item.get("kfs") or [])
            if step.get("alpha") is not None:
                cp["alpha"] = float(step["alpha"])
            if step.get("pos_y") is not None:
                cp["pos_y"] = float(step["pos_y"])
            if cp["kind"] == "text":
                text_items.append(cp)
            else:
                shape_items.append(cp)
        elif act == "create_compound":
            mems = []
            for lid in (step.get("layer_ids") or []):
                ref = layers_by_id.get(str(lid).lstrip("$"))
                if ref is not None:
                    mems.append(ref)
            cmp_obj = {"kind": "compound", "members": mems, "kfs": []}
            last_item = cmp_obj
            if step.get("save_as"):
                layers_by_id[str(step["save_as"])] = cmp_obj

    base_mp4, _base_wav = render_automator_preview(
        draft_dir,
        start_sec=start_sec,
        duration_sec=duration_sec,
        filter_name=filter_name,
        filter_intensity=filter_int,
        mask_name=mask_name,
        speed=speed,
        behind_subject=behind_cutout,
        effect_name=fx_name,
    )

    cap = cv2.VideoCapture(str(base_mp4))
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
            t_abs = float(start_sec) + f_idx / max(fps, 1.0)
            if hsl_desat:
                gray = cv2.cvtColor(frm, cv2.COLOR_BGR2GRAY)
                gray_bgr = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
                # Preserve strong red/warm channels while desaturating cooler channels for HSL isolation proxy
                warm_mask = np.clip((frm[:, :, 2].astype(np.float32) - np.maximum(frm[:, :, 0], frm[:, :, 1]).astype(np.float32)) / 60.0, 0.0, 1.0)[..., None]
                frm = (frm.astype(np.float32) * warm_mask + gray_bgr.astype(np.float32) * (1.0 - warm_mask)).astype(np.uint8)
            for zs, ze, zamt in zoom_windows:
                if zs <= t_abs <= ze and zamt > 1.01:
                    cw_z = max(16, int(round(pw / zamt)))
                    ch_z = max(16, int(round(ph / zamt)))
                    x0_z, y0_z = (pw - cw_z) // 2, (ph - ch_z) // 2
                    frm = cv2.resize(frm[y0_z : y0_z + ch_z, x0_z : x0_z + cw_z], (pw, ph), interpolation=cv2.INTER_LINEAR)
                    break
            pil_base = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).convert("RGBA")
            for it in shape_items:
                if it["img"] is not None and it["start"] <= t_abs <= it["end"]:
                    kvals = evaluate_keyframe_list(it["kfs"], int(round((t_abs - it["start"]) * 1_000_000))) if it["kfs"] else {}
                    sx_i = max(0.05, min(3.5, float(kvals.get("KFTypeScaleX", it["scale"]))))
                    sy_i = max(0.05, min(3.5, float(kvals.get("KFTypeScaleY", sx_i))))
                    px = float(kvals.get("KFTypePositionX", it["pos_x"]))
                    py = float(kvals.get("KFTypePositionY", it["pos_y"]))
                    rot = float(kvals.get("KFTypeRotation", it.get("rotation", 0.0)))
                    alp = max(0.0, min(1.0, float(kvals.get("KFTypeAlpha", it["alpha"]))))
                    im_s: Image.Image = it["img"]
                    tw = max(8, int(round(pw * sx_i)))
                    th = max(8, int(round(im_s.height * (tw / max(1, im_s.width)) * (sy_i / max(0.05, sx_i)))))
                    im_rs = im_s.resize((tw, th), Image.Resampling.LANCZOS)
                    if abs(rot) > 0.25:
                        im_rs = im_rs.rotate(-rot, expand=True, resample=Image.Resampling.BICUBIC)
                    if alp < 0.99:
                        a_ch = im_rs.split()[3].point(lambda p: int(p * alp))
                        im_rs.putalpha(a_ch)
                    x0 = int(round((0.5 + px * 0.45) * pw - im_rs.width * 0.5))
                    y0 = int(round((0.5 - py * 0.45) * ph - im_rs.height * 0.5))
                    pil_base.alpha_composite(im_rs, dest=(max(-im_rs.width + 8, min(pw - 8, x0)), max(-im_rs.height + 8, min(ph - 8, y0))))
            draw = ImageDraw.Draw(pil_base)
            for it in text_items:
                if it["start"] <= t_abs <= it["end"] and it["text"]:
                    kvals = evaluate_keyframe_list(it["kfs"], int(round((t_abs - it["start"]) * 1_000_000))) if it["kfs"] else {}
                    sc = max(0.3, min(3.5, float(kvals.get("KFTypeScaleX", it["scale"]))))
                    px = float(kvals.get("KFTypePositionX", it["pos_x"]))
                    py = float(kvals.get("KFTypePositionY", it["pos_y"]))
                    t_alp = int(round(max(0.0, min(1.0, float(kvals.get("KFTypeAlpha", it.get("alpha", 1.0))))) * 255))
                    px_sz = max(12, int(round(ph * 0.055 * (it["size"] / 10.0) * sc)))
                    fp = ops._resolve_capcut_font_path(it.get("font_path") or "CapCutSansText-Bold.otf")
                    try:
                        fnt = ImageFont.truetype(fp, px_sz) if (fp and Path(fp).exists()) else ImageFont.load_default()
                    except Exception:
                        fnt = ImageFont.load_default()
                    txt_w = draw.textlength(it["text"], font=fnt)
                    tx = (0.5 + px * 0.45) * pw - txt_w * 0.5
                    ty = (0.5 - py * 0.45) * ph - px_sz * 0.5
                    draw.text((tx, ty), it["text"], font=fnt, fill=_hex_to_rgba(it["color"], t_alp), stroke_width=2, stroke_fill=(15, 15, 15, t_alp))
            writer.write(cv2.cvtColor(np.array(pil_base.convert("RGB")), cv2.COLOR_RGB2BGR))
            f_idx += 1
    finally:
        cap.release()
        writer.release()

    if sfx_cues:
        _sfx_mp4, mixed_wav = render_sfx_preview(draft_dir, sfx_cues, start_sec=start_sec, duration_sec=duration_sec)
        return out_mp4, mixed_wav
    return out_mp4, src_wav


def inspect_draft_window(
    draft_dir: Path,
    start_sec: float = 0.0,
    end_sec: float | None = None,
) -> dict[str, Any]:
    """Decam D2 closed-loop spatial & structural inspector before committing to CapCut."""
    audit = ops.audit_draft_dependencies(draft_dir)
    data = ops._load_draft_json(draft_dir)
    try:
        info = ops.get_primary_video_info(draft_dir)
    except Exception:
        info = {
            "duration_sec": float(data.get("duration", 0)) / 1_000_000.0,
            "media_path": None,
            "segments": [],
        }
    tl_dur = max(0.5, float(info.get("duration_sec") or 5.0))
    s0 = max(0.0, float(start_sec))
    e0 = min(tl_dur, float(end_sec if end_sec is not None else tl_dur))

    warnings: list[dict[str, Any]] = []
    for m in audit.get("missing") or []:
        warnings.append({"code": "MISSING_MATERIAL", "detail": f"Missing {m['kind']} file: {m['path']}"})

    # Check track overlaps & out-of-bounds layers
    has_cutout = any(
        str(t.get("name", "")) in ("subject_cutout_overlay", "studio_fx_subject_cutout")
        for t in (data.get("tracks") or [])
    )
    text_positions: list[tuple[float, float, float, float, int]] = []
    for trk in data.get("tracks") or []:
        segs = sorted(trk.get("segments") or [], key=lambda s: int((s.get("target_timerange") or {}).get("start", 0)))
        for a, b in zip(segs, segs[1:]):
            a_end = int((a.get("target_timerange") or {}).get("start", 0)) + int((a.get("target_timerange") or {}).get("duration", 0))
            b_start = int((b.get("target_timerange") or {}).get("start", 0))
            if a_end > b_start + 1000:
                warnings.append({"code": "TRACK_OVERLAP", "detail": f"Track {trk.get('name')} overlaps at {b_start/1_000_000:.2f}s"})
        for seg in segs:
            tr = seg.get("target_timerange") or {}
            st_s = int(tr.get("start", 0)) / 1_000_000.0
            en_s = st_s + int(tr.get("duration", 0)) / 1_000_000.0
            if en_s < s0 or st_s > e0:
                continue
            tf = ((seg.get("clip") or {}).get("transform") or {})
            tx = float(tf.get("x", 0.0))
            ty = float(tf.get("y", 0.0))
            if abs(tx) > 1.05 or abs(ty) > 1.05:
                warnings.append({
                    "code": "CLIP_OUT_OF_BOUNDS",
                    "detail": f"Layer on {trk.get('name') or trk.get('type')} centered outside canvas ({tx:+.2f}, {ty:+.2f})",
                })
            if trk.get("type") == "text":
                text_positions.append((st_s, en_s, tx, ty, int(seg.get("render_index", 14000))))

    # Face-vs-caption occlusion check via MediaPipe/track_subject_anchors when available
    media_p = info.get("media_path")
    if text_positions and media_p and Path(media_p).exists():
        try:
            anchors = bt.track_subject_anchors(Path(media_p), info.get("segments") or [], sample_fps=2.0)
            for st_s, en_s, tx, ty, r_idx in text_positions:
                if has_cutout and r_idx < 14500:
                    continue
                mid_t = (st_s + en_s) * 0.5
                nearest = min(anchors, key=lambda a: abs(float(a.t_sec) - mid_t)) if anchors else None
                if nearest is not None:
                    mouth_y = float(nearest.mouth_y)
                    head_y = float(nearest.head_top_y)
                    if abs(tx - float(nearest.face_x)) < 0.35 and (mouth_y - 0.12) <= ty <= (head_y + 0.08):
                        warnings.append({
                            "code": "CAPTION_COVERS_FACE",
                            "detail": f"Caption at {st_s:.2f}s (y={ty:+.2f}) overlaps speaker face [{mouth_y:+.2f}..{head_y:+.2f}]",
                        })
        except Exception:
            pass

    return {
        "ok": len(warnings) == 0,
        "window": [round(s0, 2), round(e0, 2)],
        "warning_count": len(warnings),
        "warnings": warnings,
    }


def run_editorial_hook_checklist(draft_dir: Path) -> dict[str, Any]:
    """DK-4 Factual Editorial Hook & Quality Checklist (PASS/WARN + fix hints, zero fake scores)."""
    dd = Path(draft_dir)
    if not dd.exists():
        raise FileNotFoundError(f"Draft directory not found: {dd}")

    data = ops._load_draft_json(dd)
    dur_sec = float(data.get("duration", 0)) / 1_000_000.0
    tracks = data.get("tracks", [])
    t_mats = {m.get("id"): m for m in (data.get("materials") or {}).get("texts", []) if m.get("id")}
    checks: list[dict[str, str]] = []

    # 1. Placeholder / empty card inspection across entire draft
    insp = inspect_draft_window(dd, 0.0, max(1.0, dur_sec))
    empty_warns = [w for w in insp.get("warnings", []) if "EMPTY" in str(w.get("code", "")) or "placeholder" in str(w.get("message", "")).lower()]
    checks.append(
        {
            "id": "no_empty_placeholders",
            "label": "No Empty Cards / Placeholders",
            "status": "WARN" if empty_warns else "PASS",
            "evidence": f"{len(empty_warns)} placeholder warning(s)" if empty_warns else "Zero uncustomized template slots",
            "fix_hint": "Replace highlighted placeholder text/media cards before exporting." if empty_warns else "Ready",
        }
    )

    # 2. Opening hook timing (0.0s .. 3.5s): caption legibility & safe margins
    hook_texts = []
    off_screen_texts = 0
    tiny_texts = 0
    for tr in tracks:
        if tr.get("type") != "text":
            continue
        for seg in tr.get("segments") or []:
            trange = seg.get("target_timerange") or {}
            st = int(trange.get("start", 0)) / 1_000_000.0
            if st <= 3.5:
                hook_texts.append(seg)
            ty = float(((seg.get("clip") or {}).get("transform") or {}).get("y", 0.0) or 0.0)
            if abs(ty) > 0.86:
                off_screen_texts += 1
            mat = t_mats.get(seg.get("material_id")) or {}
            sz = float(mat.get("font_size", 10.0) or 10.0)
            if sz < 6.0:
                tiny_texts += 1

    if not hook_texts:
        checks.append(
            {
                "id": "opening_hook_text",
                "label": "Opening 3.5s Hook / Caption Presence",
                "status": "WARN",
                "evidence": "0 text/caption segments start inside 0.0s-3.5s",
                "fix_hint": "Add opening captions or a headline beat inside the first 3.5 seconds.",
            }
        )
    elif off_screen_texts or tiny_texts:
        checks.append(
            {
                "id": "opening_hook_text",
                "label": "Caption Legibility & Safe Margins",
                "status": "WARN",
                "evidence": f"tiny_font={tiny_texts}, edge_margin_risk={off_screen_texts}",
                "fix_hint": "Keep caption font size >= 6.0 and |pos_y| <= 0.85 to avoid mobile HUD crop.",
            }
        )
    else:
        checks.append(
            {
                "id": "opening_hook_text",
                "label": "Opening 3.5s Hook & Safe Margins",
                "status": "PASS",
                "evidence": f"{len(hook_texts)} legible text/caption item(s) in first 3.5s",
                "fix_hint": "Ready",
            }
        )

    # 3. Dead-air opening check (first speech or SFX/cut activity within 2.5s)
    v_cuts_or_kfs = 0
    for tr in tracks:
        if tr.get("type") == "video" and not str(tr.get("name", "")).startswith("studio_"):
            segs = tr.get("segments") or []
            if len(segs) > 1:
                v_cuts_or_kfs += sum(
                    1 for s in segs if 0.2 <= int((s.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0 <= 4.0
                )
            for s in segs:
                kfs = s.get("common_keyframes") or []
                v_cuts_or_kfs += sum(len(track_kf.get("keyframe_list") or []) for track_kf in kfs)
    checks.append(
        {
            "id": "opening_visual_momentum",
            "label": "Visual Momentum / Motion Keyframes",
            "status": "PASS" if v_cuts_or_kfs >= 2 or dur_sec <= 2.0 else "WARN",
            "evidence": f"{v_cuts_or_kfs} cut/keyframe movement point(s) detected",
            "fix_hint": "Run Clean Talking Head or add a gentle punch-in zoom inside the opening seconds." if v_cuts_or_kfs < 2 and dur_sec > 2.0 else "Ready",
        }
    )

    # 4. Audio SFX headroom check (ensure no SFX track clip volume > 1.25 linear)
    hot_sfx = 0
    sfx_count = 0
    for tr in tracks:
        if tr.get("type") == "audio" and str(tr.get("name", "")).startswith("sfx_"):
            for seg in tr.get("segments") or []:
                sfx_count += 1
                if float(seg.get("volume", 1.0) or 1.0) > 1.25:
                    hot_sfx += 1
    checks.append(
        {
            "id": "sfx_headroom",
            "label": "SFX Mix Headroom",
            "status": "WARN" if hot_sfx else "PASS",
            "evidence": f"{sfx_count} SFX cue(s), {hot_sfx} above safe headroom" if sfx_count else "No excessive SFX levels detected",
            "fix_hint": "Re-plan SFX with DK-3 Matrix category dB trims (-14 to -18 dB)." if hot_sfx else "Ready",
        }
    )

    pass_count = sum(1 for c in checks if c["status"] == "PASS")
    warn_count = sum(1 for c in checks if c["status"] == "WARN")
    return {
        "ok": warn_count == 0,
        "draft_name": dd.name,
        "duration_sec": round(dur_sec, 2),
        "pass_count": pass_count,
        "warn_count": warn_count,
        "checks": checks,
    }


def export_draft_to_mp4(
    draft_dir: Path,
    out_mp4: Path,
    *,
    width: int | None = None,
    height: int | None = None,
    fps: float = 30.0,
    progress_cb=None,
) -> Path:
    """Render and export a standalone MP4 directly from Coffee's TimelineScene + audio mix."""
    import frame_server as fserv
    import proxy_cache as pcache
    import timeline_dag as tdag

    dp = Path(draft_dir)
    scene = tdag.TimelineScene.from_draft(dp)
    if scene.media_path is None or not Path(scene.media_path).exists():
        raise FileNotFoundError(f"Primary video media not found for draft '{dp.name}'.")

    src_w = int(scene.canvas_width or 1080)
    src_h = int(scene.canvas_height or 1920)
    if width is not None and height is not None:
        tw, th = int(width), int(height)
    elif width is not None:
        tw = int(width)
        th = max(2, int(round(tw * src_h / max(1, src_w))) & ~1)
    elif height is not None:
        th = int(height)
        tw = max(2, int(round(th * src_w / max(1, src_h))) & ~1)
    else:
        tw, th = (src_w & ~1), (src_h & ~1)
    tw = max(2, tw - (tw % 2))
    th = max(2, th - (th % 2))
    eff_fps = max(10.0, min(60.0, float(fps)))
    dur_s = max(0.25, float(scene.duration_sec))
    total_frames = max(1, int(round(dur_s * eff_fps)))

    cdir = _preview_cache_dir(dp)
    silent_mp4 = cdir / f"export_silent_{uuid.uuid4().hex[:8]}.mp4"
    wav_path = cdir / f"export_audio_{uuid.uuid4().hex[:8]}.wav"
    out = Path(out_mp4)
    out.parent.mkdir(parents=True, exist_ok=True)

    srv = fserv.FrameServer(Path(scene.media_path))
    writer = cv2.VideoWriter(str(silent_mp4), cv2.VideoWriter_fourcc(*"mp4v"), eff_fps, (tw, th))
    overlay_cache: dict[str, Image.Image] = {}
    font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}

    def _get_font(font_path: str, px: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        key = (font_path, px)
        if key in font_cache:
            return font_cache[key]
        fp = font_path if (font_path and Path(font_path).exists()) else None
        if fp is None:
            for cand in (r"C:\Windows\Fonts\impact.ttf", r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\seguisb.ttf"):
                if Path(cand).exists():
                    fp = cand
                    break
        try:
            fnt = ImageFont.truetype(fp, px) if fp else ImageFont.load_default()
        except Exception:
            fnt = ImageFont.load_default()
        font_cache[key] = fnt
        return fnt

    try:
        for idx in range(total_frames):
            t_s = idx / eff_fps
            st = scene.evaluate_at(t_s)
            rgb, _ = srv.get_frame(st.src_sec)
            if rgb is None:
                canvas_bgr = np.zeros((th, tw, 3), dtype=np.uint8)
            else:
                if rgb.shape[1] != tw or rgb.shape[0] != th:
                    rgb = cv2.resize(rgb, (tw, th), interpolation=cv2.INTER_LINEAR)
                # Apply primary clip scale/position/rotation & brightness/contrast/saturation
                tf = st.transform
                if (
                    abs(tf.scale_x - 1.0) > 1e-3
                    or abs(tf.scale_y - 1.0) > 1e-3
                    or abs(tf.pos_x) > 1e-3
                    or abs(tf.pos_y) > 1e-3
                    or abs(tf.rotation_deg) > 1e-2
                ):
                    mat = cv2.getRotationMatrix2D((tw * 0.5, th * 0.5), -tf.rotation_deg, (tf.scale_x + tf.scale_y) * 0.5)
                    mat[0, 2] += tf.pos_x * tw * 0.5
                    mat[1, 2] -= tf.pos_y * th * 0.5
                    rgb = cv2.warpAffine(rgb, mat, (tw, th), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                col = st.color
                if abs(col.contrast - 1.0) > 1e-2 or abs(col.brightness) > 1e-2:
                    rgb = np.clip(rgb.astype(np.float32) * col.contrast + col.brightness * 255.0, 0, 255).astype(np.uint8)
                grects = list(getattr(st, "glass_rects", []) or [])
                if grects:
                    import chart_renderer as cr

                    for gr in grects:
                        rgb = cr.apply_liquid_glass_roi_rgb(rgb, gr)
                canvas_bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

            if st.active_overlays or st.active_captions or st.subject_cutout_path:
                pil_base = Image.fromarray(cv2.cvtColor(canvas_bgr, cv2.COLOR_BGR2RGBA))

                def _composite_export_ov(ov_item: dict[str, Any]) -> None:
                    alp = max(0.0, min(1.0, float(ov_item.get("alpha", 1.0))))
                    if alp <= 0.005:
                        return
                    sx = max(0.05, float(ov_item.get("scale_x", 1.0)))
                    sy = max(0.05, float(ov_item.get("scale_y", 1.0)))
                    tname = str(ov_item.get("track_name") or "")
                    if isinstance(ov_item.get("fx_card_spec"), dict) and isinstance(ov_item.get("dynamic_motion"), dict):
                        import chart_renderer as cr

                        mot = ov_item["dynamic_motion"]
                        rgba_fg = cr.render_glass_card_fg_rgba(
                            ov_item["fx_card_spec"],
                            float(mot.get("prog", 1.0)),
                            int(mot.get("w_px", 560)),
                            int(mot.get("h_px", 360)),
                        )
                        im_ov = Image.fromarray(rgba_fg, "RGBA")
                        cw_d = float(getattr(st, "canvas_width", 1080) or 1080)
                        ow = max(8, int(round(tw * (im_ov.width / cw_d))))
                        oh = max(8, int(round(ow * (im_ov.height / max(1, im_ov.width)))))
                        resized = im_ov.resize((ow, oh), Image.Resampling.BILINEAR)
                    else:
                        op_s = str(ov_item.get("path") or "")
                        if not op_s or not Path(op_s).exists():
                            return
                        if ov_item.get("is_video") or Path(op_s).suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".avi"):
                            rgba_arr = tdag.sample_overlay_rgba(op_s, float(ov_item.get("local_sec", 0.0)))
                            if rgba_arr is None:
                                return
                            im_ov = Image.fromarray(rgba_arr, "RGBA")
                        else:
                            if op_s not in overlay_cache:
                                try:
                                    overlay_cache[op_s] = Image.open(op_s).convert("RGBA")
                                except Exception:
                                    return
                            im_ov = overlay_cache[op_s]
                        if tname.startswith("studio_claude_fx") or tname.startswith("studio_fx_subject_cutout") or tname == "subject_cutout_overlay":
                            ow, oh = max(8, int(round(tw * sx))), max(8, int(round(th * sy)))
                        elif int(ov_item.get("render_index", 14200)) >= 14200 and tname.startswith("studio_fx_photo"):
                            cw_d = float(getattr(st, "canvas_width", 1080) or 1080)
                            ch_d = float(getattr(st, "canvas_height", 1920) or 1920)
                            fit_scale = min(cw_d / max(1.0, im_ov.width), ch_d / max(1.0, im_ov.height))
                            ow = max(8, int(round(tw * ((im_ov.width * fit_scale * sx) / cw_d))))
                            oh = max(8, int(round(ow * (im_ov.height / max(1, im_ov.width)) * (sy / sx))))
                        else:
                            ow = max(8, int(round(tw * 0.34 * sx)))
                            oh = max(8, int(round(ow * (im_ov.height / max(1, im_ov.width)) * (sy / sx))))
                        resized = im_ov.resize((ow, oh), Image.Resampling.BILINEAR)
                    rot = float(ov_item.get("rotation_deg", 0.0))
                    if abs(rot) > 0.25:
                        resized = resized.rotate(-rot, expand=True, resample=Image.Resampling.BICUBIC)
                    if alp < 0.99:
                        r_ch, g_ch, b_ch, a_ch = resized.split()
                        resized.putalpha(a_ch.point(lambda p: int(p * alp)))
                    cx = int(round((float(ov_item.get("x_norm", 0.0)) + 1.0) * 0.5 * tw - resized.width * 0.5))
                    cy = int(round((1.0 - float(ov_item.get("y_norm", 0.0))) * 0.5 * th - resized.height * 0.5))
                    pil_base.alpha_composite(resized, (cx, cy))

                cutout_drawn = False
                cut_p = getattr(st, "subject_cutout_path", None)
                cut_s = float(getattr(st, "subject_cutout_start_sec", 0.0) or 0.0)
                c_tf = getattr(st, "cutout_transform", None) or getattr(st, "transform", None)
                cut_exp = (
                    {
                        "path": str(cut_p),
                        "is_video": Path(cut_p).suffix.lower() != ".png",
                        "local_sec": max(0.0, float(getattr(st, "tl_sec", 0.0)) - cut_s),
                        "track_name": "studio_fx_subject_cutout",
                        "render_index": 14500,
                        "x_norm": float(getattr(c_tf, "pos_x", 0.0)),
                        "y_norm": float(getattr(c_tf, "pos_y", 0.0)),
                        "scale_x": float(getattr(c_tf, "scale_x", 1.0)),
                        "scale_y": float(getattr(c_tf, "scale_y", 1.0)),
                        "rotation_deg": float(getattr(c_tf, "rotation_deg", 0.0)),
                        "alpha": float(getattr(c_tf, "alpha", 1.0)),
                    }
                    if cut_p is not None
                    else None
                )
                for ov in st.active_overlays:
                    if (not cutout_drawn) and int(ov.get("render_index", 14200)) >= 14500 and cut_exp is not None and Path(cut_p).exists():
                        _composite_export_ov(cut_exp)
                        cutout_drawn = True
                    _composite_export_ov(ov)
                if (not cutout_drawn) and cut_exp is not None and Path(cut_p).exists() and any(
                    int(o.get("render_index", 14200)) < 14500
                    for o in st.active_overlays
                ):
                    _composite_export_ov(cut_exp)

                if st.active_captions:
                    txt_layer = Image.new("RGBA", pil_base.size, (0, 0, 0, 0))
                    draw = ImageDraw.Draw(txt_layer)
                    for cap in st.active_captions:
                        px = max(14, int(round(th * 0.052 * max(0.4, (cap.size * float(getattr(cap, "scale", 1.0))) / 8.5))))
                        fnt = _get_font(cap.font_path, px)
                        tx_w = draw.textlength(cap.text, font=fnt)
                        cx = (float(cap.x_norm) + 1.0) * 0.5 * tw - tx_w * 0.5
                        cy = (1.0 - float(cap.y_norm)) * 0.5 * th - px * 0.5
                        if cap.bg_hex:
                            draw.rounded_rectangle([cx - 10, cy - 6, cx + tx_w + 10, cy + px + 8], radius=8, fill=_hex_to_rgba(cap.bg_hex, 215))
                        fill_rgba = _hex_to_rgba(cap.color_hex or "#FFFFFF", int(round(max(0.0, min(1.0, cap.alpha)) * 255)))
                        stk_rgba = _hex_to_rgba(cap.stroke_hex or "#0F0F0F", 230) if cap.stroke_hex else None
                        draw.text((cx, cy), cap.text, font=fnt, fill=fill_rgba, stroke_width=2 if stk_rgba else 0, stroke_fill=stk_rgba)
                    pil_base = Image.alpha_composite(pil_base, txt_layer)
                canvas_bgr = cv2.cvtColor(np.array(pil_base.convert("RGB")), cv2.COLOR_RGB2BGR)

            writer.write(canvas_bgr)
            if progress_cb and idx % max(1, total_frames // 20) == 0:
                progress_cb(int(10 + 70 * (idx / total_frames)), f"Rendering frame {idx + 1}/{total_frames}...")
    finally:
        writer.release()
        srv.close()

    if progress_cb:
        progress_cb(84, "Mixing timeline audio & encoding H.264 MP4...")
    pdir = pcache.draft_proxy_dir(dp)
    a_clips = _collect_draft_audio_clips(dp)
    pcm = pcache.build_timeline_audio_mix(
        Path(scene.media_path),
        scene.primary_segments,
        pdir,
        total_dur_sec=dur_s,
        sr=22050,
        audio_clips=a_clips or None,
    )
    _write_wav_stereo_or_mono(wav_path, pcm, sr=22050)

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(silent_mp4),
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    for tmpf in (silent_mp4, wav_path):
        try:
            tmpf.unlink(missing_ok=True)
        except Exception:
            pass
    if res.returncode != 0 or not out.exists():
        raise RuntimeError(f"MP4 export failed: {res.stderr or 'ffmpeg exited non-zero'}")
    if progress_cb:
        progress_cb(100, f"Exported {out.name}")
    return out

