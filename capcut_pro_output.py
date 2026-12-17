"""CapCut Feature Pack Part 6 (#179-#200): Monitor Transforms, Collage, Relink & Multi-Format Output.

Implements:
  #179 PiP Preset Corners (Top-Left / Top-Right / Bottom-Left / Bottom-Right)
  #180 Canvas Flip H / Flip V & Rotate 90 CW
  #181 Aspect Ratio Preset Switcher (9:16, 16:9, 1:1, 4:5, 2.35:1)
  #182 Auto Blurry Edge Pillarboxes (Crop-to-Fill vs Blur BG)
  #183 Blend Mode Image Compositor (Normal, Multiply, Screen, Overlay, Darken, Lighten)
  #185 Split-Screen / Collage Grid Layouts (2-up Vertical, 3-up Split, Reaction Frame)
  #186 Replace Clip while keeping timing/FX/keyframes
  #187 Relink Missing Media Folder batch scanner
  #188 Snapshot History List with real on-disk byte diff sizes
  #189 Export Audio-Only (WAV / MP3 / AAC)
  #190 Export Transparent Alpha Video (ProRes 4444 / WebM VP9 / PNG Sequence)
  #191 Export Animated GIF / Loop Sticker from In-Out selection
  #192 Vertical Short Cover Editor (cover.jpg with bold cover headline)
  #193 Subtitle Export (SRT / VTT / ASS) directly from caption tracks
  #194 Hardware Encoder Benchmark (h264_qsv / h264_nvenc / libx264 FPS)
  #195 Pre-Cache Selection Range into _studio_backups/proxies/
  #196 Auto-Proxy on Import configuration flag
  #199 Watermark / Brand Bug Lock Layer
  #200 Batch Queue Exporter
"""

from __future__ import annotations

import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Callable

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import capcut_draft_ops as ops


ASPECT_RATIOS: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
    "2.35:1": (1920, 816),
}

PIP_CORNERS: dict[str, tuple[float, float, float]] = {
    "top_left": (-0.54, 0.56, 0.36),
    "top_right": (0.54, 0.56, 0.36),
    "bottom_left": (-0.54, -0.56, 0.36),
    "bottom_right": (0.54, -0.56, 0.36),
}


# #179 PiP Preset Corners & #180 Flip H/V & Rotate 90 CW
def apply_pip_corner_to_segment(draft_dir: Path, segment_id: str, corner: str) -> dict[str, Any]:
    if corner not in PIP_CORNERS:
        raise ValueError(f"Unknown PiP corner: {corner!r}")
    px, py, sc = PIP_CORNERS[corner]
    return ops.update_draft_layer_properties(draft_dir, segment_id, {"x": px, "y": py, "scale_x": sc, "scale_y": sc}, save_undo=True)


def apply_canvas_flip_or_rotate(
    draft_dir: Path,
    segment_id: str,
    *,
    flip_h: bool = False,
    flip_v: bool = False,
    rotate_delta_deg: float = 0.0,
) -> dict[str, Any]:
    cur = ops.get_draft_layer_details(draft_dir, segment_id)
    patch: dict[str, Any] = {}
    if flip_h:
        patch["scale_x"] = -float(cur.get("scale_x", 1.0) or 1.0)
    if flip_v:
        patch["scale_y"] = -float(cur.get("scale_y", 1.0) or 1.0)
    if abs(float(rotate_delta_deg)) > 1e-3:
        patch["rotation"] = (float(cur.get("rotation", 0.0) or 0.0) + float(rotate_delta_deg)) % 360.0
    if not patch:
        return cur
    return ops.update_draft_layer_properties(draft_dir, segment_id, patch, save_undo=True)


# #181 Aspect Ratio Preset Switcher
def set_draft_aspect_ratio(draft_dir: Path, ratio_label: str) -> dict[str, Any]:
    if ratio_label not in ASPECT_RATIOS:
        raise ValueError(f"Unsupported aspect ratio: {ratio_label!r}")
    w, h = ASPECT_RATIOS[ratio_label]
    ops.save_snapshot(draft_dir, f"before_aspect_{ratio_label}")
    data = ops._load_draft_json(draft_dir)
    data["canvas_config"] = {"width": int(w), "height": int(h), "ratio": ratio_label}
    ops._save_draft_json(draft_dir, data)
    return {"ratio": ratio_label, "width": w, "height": h}


# #182 Auto Blurry Edge Pillarboxes
def compose_blur_pillarbox_frame(frame_bgr: np.ndarray, target_w: int = 1080, target_h: int = 1920) -> np.ndarray:
    """Place horizontal/mismatched footage centered over a Gaussian-blurred fill background."""
    bg = cv2.resize(frame_bgr, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
    bg = cv2.GaussianBlur(bg, (55, 55), 0)
    bg = (bg.astype(np.float32) * 0.55).astype(np.uint8)

    fh, fw = frame_bgr.shape[:2]
    scale = min(float(target_w) / max(1, fw), float(target_h) / max(1, fh))
    nw = max(2, int(round(fw * scale)))
    nh = max(2, int(round(fh * scale)))
    fg = cv2.resize(frame_bgr, (nw, nh), interpolation=cv2.INTER_AREA)
    x0 = (target_w - nw) // 2
    y0 = (target_h - nh) // 2
    bg[y0 : y0 + nh, x0 : x0 + nw] = fg
    return bg


# #183 Blend Mode Compositor
def blend_images_bgr(
    base_bgr: np.ndarray,
    top_bgr: np.ndarray,
    *,
    mode: str = "normal",
    alpha: float = 1.0,
) -> np.ndarray:
    b = base_bgr.astype(np.float32) / 255.0
    t = cv2.resize(top_bgr, (base_bgr.shape[1], base_bgr.shape[0])).astype(np.float32) / 255.0
    m = str(mode or "normal").strip().lower()
    if m == "multiply":
        res = b * t
    elif m == "screen":
        res = 1.0 - (1.0 - b) * (1.0 - t)
    elif m == "overlay":
        res = np.where(b < 0.5, 2.0 * b * t, 1.0 - 2.0 * (1.0 - b) * (1.0 - t))
    elif m == "darken":
        res = np.minimum(b, t)
    elif m == "lighten":
        res = np.maximum(b, t)
    else:
        res = t
    amt = max(0.0, min(1.0, float(alpha)))
    out = b * (1.0 - amt) + res * amt
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


# #185 Split-Screen / Collage Grid Layouts
def build_collage_grid_layout(
    draft_dir: Path,
    image_paths: list[Path],
    *,
    layout: str = "2up_v",
    start_sec: float = 0.0,
    end_sec: float = 4.0,
) -> list[dict[str, Any]]:
    """Arrange 2–3 images into split-screen CapCut tracks ('2up_v', '3up', 'reaction') (#185)."""
    slots_map: dict[str, list[tuple[float, float, float]]] = {
        "2up_v": [(0.0, 0.48, 0.92), (0.0, -0.48, 0.92)],
        "3up": [(0.0, 0.58, 0.72), (0.0, 0.0, 0.72), (0.0, -0.58, 0.72)],
        "reaction": [(-0.42, 0.45, 0.44), (0.0, -0.25, 0.92)],
    }
    slots = slots_map.get(layout, slots_map["2up_v"])
    placed: list[dict[str, Any]] = []
    for idx, (img_p, (px, py, sc)) in enumerate(zip(image_paths, slots)):
        if Path(img_p).exists():
            res = ops.add_overlay_image_to_draft(
                draft_dir,
                Path(img_p),
                start_sec,
                end_sec,
                pos_x=px,
                pos_y=py,
                scale=sc,
                render_index=14300 + idx * 10,
                track_name=f"studio_collage_{idx}",
                replace_track=True,
            )
            placed.append(res)
    return placed


# #186 Replace Clip Preserving Keyframes/FX & #187 Relink Missing Media Folder
def replace_clip_preserve_fx(draft_dir: Path, segment_id: str, new_media_path: Path) -> dict[str, Any]:
    np_p = Path(new_media_path)
    if not np_p.exists():
        raise FileNotFoundError(f"Replacement clip not found: {np_p}")
    ops.save_snapshot(draft_dir, "before_replace_clip")
    data = ops._load_draft_json(draft_dir)
    target_mat_id = None
    for trk in data.get("tracks", []):
        for seg in trk.get("segments") or []:
            if seg.get("id") == segment_id:
                target_mat_id = seg.get("material_id")
                break
    if not target_mat_id:
        raise ValueError(f"Segment not found: {segment_id}")

    replaced = False
    for mat in (data.get("materials") or {}).get("videos", []) + (data.get("materials") or {}).get("audios", []):
        if mat.get("id") == target_mat_id:
            mat["path"] = str(np_p.resolve())
            mat["material_name"] = np_p.name
            replaced = True
            break
    ops._save_draft_json(draft_dir, data)
    return {"segment_id": segment_id, "material_id": target_mat_id, "new_path": str(np_p.resolve()), "replaced": replaced}


def relink_missing_media_from_folder(draft_dir: Path, search_folder: Path) -> dict[str, Any]:
    """Scan search_folder recursively and relink missing video/audio filenames in draft JSON (#187)."""
    sf = Path(search_folder)
    if not sf.is_dir():
        raise NotADirectoryError(f"Not a directory: {sf}")
    index: dict[str, Path] = {}
    for f in sf.rglob("*"):
        if f.is_file():
            index.setdefault(f.name.lower(), f.resolve())

    ops.save_snapshot(draft_dir, "before_relink_media")
    data = ops._load_draft_json(draft_dir)
    relinked: list[str] = []
    still_missing: list[str] = []
    for mat in (data.get("materials") or {}).get("videos", []) + (data.get("materials") or {}).get("audios", []):
        raw_p = str(mat.get("path") or "")
        if raw_p and Path(raw_p).exists():
            continue
        name_k = Path(raw_p or str(mat.get("material_name") or "")).name.lower()
        if name_k in index:
            mat["path"] = str(index[name_k])
            relinked.append(name_k)
        elif name_k:
            still_missing.append(name_k)
    ops._save_draft_json(draft_dir, data)
    return {"relinked_count": len(relinked), "relinked": relinked, "still_missing": still_missing}


# #188 Auto-Backup Snapshot Browser with Disk Diff Sizes
def list_snapshots_with_diff_size(draft_dir: Path) -> list[dict[str, Any]]:
    udir, _rdir = ops._history_dirs(draft_dir)
    out: list[dict[str, Any]] = []
    for snap in ops._sorted_snaps(udir):
        sz = sum(f.stat().st_size for f in snap.rglob("*") if f.is_file())
        out.append({"name": snap.name, "kb": round(sz / 1024.0, 1), "path": str(snap)})
    return out


# #189 Audio-Only, #190 Transparent Alpha Video, #191 Animated GIF, #192 Cover, #193 SRT/VTT/ASS Subtitles
def export_audio_only(draft_dir: Path, out_path: Path, *, fmt: str = "wav") -> Path:
    from proxy_cache import build_timeline_audio_mix, draft_proxy_dir

    info = ops.get_primary_video_info(draft_dir)
    sr = 44100
    pcm = build_timeline_audio_mix(
        info.get("media_path"),
        info.get("segments") or [],
        draft_proxy_dir(draft_dir),
        total_dur_sec=max(0.5, float(info.get("duration_sec") or 2.0)),
        sr=sr,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    wav_tmp = out_path if fmt.lower() == "wav" else out_path.with_suffix(".tmp.wav")
    import wave

    clipped = np.clip(pcm, -0.999, 0.999)
    pcm16 = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(wav_tmp), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm16.tobytes())
    if fmt.lower() == "wav":
        return out_path
    proc = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_tmp), str(out_path)],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if wav_tmp != out_path and wav_tmp.exists():
        wav_tmp.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Audio export failed: {proc.stderr.decode(errors='ignore')}")
    return out_path


def export_transparent_alpha_video(
    rgba_frames_or_cutout_mov: Path | list[np.ndarray],
    out_path: Path,
    *,
    codec: str = "prores_ks",
    fps: float = 30.0,
) -> Path:
    """Export RGBA frames or transparent .mov into ProRes 4444 / WebM VP9 / PNG Sequence (#190)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(rgba_frames_or_cutout_mov, (Path, str)):
        src = Path(rgba_frames_or_cutout_mov)
        if codec == "png_seq":
            out_dir = out_path.with_suffix("")
            out_dir.mkdir(parents=True, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), str(out_dir / "frame_%04d.png")], check=False)
            return out_dir
        vcodec = "libvpx-vp9" if codec == "libvpx-vp9" else "prores_ks"
        pix = "yuva420p" if codec == "libvpx-vp9" else "yuva444p10le"
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-c:v", vcodec, "-pix_fmt", pix, str(out_path)],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        return out_path

    frames = list(rgba_frames_or_cutout_mov)
    if codec == "png_seq":
        out_dir = out_path.with_suffix("")
        out_dir.mkdir(parents=True, exist_ok=True)
        for i, rgba in enumerate(frames):
            Image.fromarray(rgba, mode="RGBA").save(out_dir / f"frame_{i:04d}.png")
        return out_dir

    tmp_dir = out_path.parent / f".alpha_{uuid.uuid4().hex[:6]}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        for i, rgba in enumerate(frames):
            Image.fromarray(rgba, mode="RGBA").save(tmp_dir / f"f_{i:04d}.png")
        vcodec = "libvpx-vp9" if codec == "libvpx-vp9" else "prores_ks"
        pix = "yuva420p" if codec == "libvpx-vp9" else "yuva444p10le"
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp_dir / "f_%04d.png"), "-c:v", vcodec, "-pix_fmt", pix, str(out_path)],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    return out_path


def export_animated_gif(
    draft_dir: Path,
    out_gif: Path,
    *,
    start_sec: float = 0.0,
    end_sec: float = 2.5,
    fps: int = 12,
    max_width: int = 480,
) -> Path:
    info = ops.get_primary_video_info(draft_dir)
    mp = info.get("media_path")
    if not mp or not Path(mp).exists():
        raise FileNotFoundError(f"Primary media missing: {mp}")
    out_gif.parent.mkdir(parents=True, exist_ok=True)
    s0 = max(0.0, float(start_sec))
    dur = max(0.3, float(end_sec) - s0)
    vf = f"fps={max(4, min(24, int(fps)))},scale={int(max_width)}:-1:flags=lanczos"
    proc = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{s0:.3f}", "-t", f"{dur:.3f}", "-i", str(mp), "-vf", vf, str(out_gif)],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not out_gif.exists():
        raise RuntimeError(f"GIF export failed: {proc.stderr.decode(errors='ignore')}")
    return out_gif


def generate_short_cover_jpg(
    video_path: Path,
    time_sec: float,
    headline: str,
    out_jpg: Path,
) -> Path:
    """Extract frame at time_sec and stamp crisp Vertical Short Cover typography into cover.jpg (#192)."""
    cap = cv2.VideoCapture(str(video_path))
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, float(time_sec)) * 1000.0)
    ok, frm = cap.read()
    cap.release()
    if not ok or frm is None:
        raise RuntimeError(f"Could not read frame from {video_path}")
    pil = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).convert("RGBA")
    d = ImageDraw.Draw(pil)
    w, h = pil.size
    box_h = max(90, h // 6)
    d.rectangle([0, h // 2 - box_h // 2, w, h // 2 + box_h // 2], fill=(11, 15, 23, 210))
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size=max(28, w // 14))
    except Exception:
        font = ImageFont.load_default()
    d.text((w // 2, h // 2), str(headline or "WATCH THIS"), font=font, fill=(248, 250, 252, 255), anchor="mm")
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    pil.convert("RGB").save(out_jpg, quality=94)
    return out_jpg


def _fmt_srt_time(sec: float, sep: str = ",") -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh = ms // 3600000
    mm = (ms % 3600000) // 60000
    ss = (ms % 60000) // 1000
    rem = ms % 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d}{sep}{rem:03d}"


def export_subtitles_file(draft_dir: Path, out_path: Path, *, fmt: str = "srt") -> Path:
    """Export all caption/text segments cleanly as SRT, WebVTT, or ASS subtitles (#193)."""
    import json

    data = ops._load_draft_json(draft_dir)
    t_mats = {m.get("id"): m for m in (data.get("materials") or {}).get("texts", []) if m.get("id")}
    cues: list[tuple[float, float, str]] = []
    for tr in data.get("tracks", []):
        if tr.get("type") != "text":
            continue
        for seg in tr.get("segments") or []:
            trange = seg.get("target_timerange") or {}
            s0 = int(trange.get("start", 0)) / 1_000_000.0
            e0 = s0 + int(trange.get("duration", 0)) / 1_000_000.0
            mat = t_mats.get(seg.get("material_id")) or {}
            txt = str(mat.get("initial_text") or "")
            if not txt:
                try:
                    txt = str(json.loads(mat.get("content") or "{}").get("text") or "")
                except Exception:
                    txt = ""
            if txt.strip():
                cues.append((s0, e0, txt.strip()))
    cues.sort(key=lambda c: c[0])

    f = str(fmt or "srt").strip().lower()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if f == "vtt":
        lines = ["WEBVTT", ""]
        for s0, e0, txt in cues:
            lines.extend([f"{_fmt_srt_time(s0, '.')} --> {_fmt_srt_time(e0, '.')}", txt, ""])
    elif f == "ass":
        lines = [
            "[Script Info]",
            "ScriptType: v4.00+",
            "PlayResX: 1080",
            "PlayResY: 1920",
            "",
            "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        ]
        for s0, e0, txt in cues:
            lines.append(f"Dialogue: 0,{_fmt_srt_time(s0, '.')[:-1]},{_fmt_srt_time(e0, '.')[:-1]},Default,,0,0,0,,{txt.replace(chr(10), ' ')}")
    else:
        lines = []
        for idx, (s0, e0, txt) in enumerate(cues, 1):
            lines.extend([str(idx), f"{_fmt_srt_time(s0, ',')} --> {_fmt_srt_time(e0, ',')}", txt, ""])
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


# #194 Hardware Encoder Benchmark
def benchmark_video_encoders() -> list[dict[str, Any]]:
    """Measure live encode availability & FPS across QSV, NVENC, and libx264 (#194)."""
    results: list[dict[str, Any]] = []
    for codec, label in (("h264_qsv", "Intel QuickSync (H.264)"), ("h264_nvenc", "NVIDIA NVENC (H.264)"), ("libx264", "CPU libx264 (ultrafast)")):
        t0 = time.perf_counter()
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=0.8:size=640x360:rate=30",
            "-c:v", codec,
        ]
        if codec == "libx264":
            cmd.extend(["-preset", "ultrafast"])
        cmd.extend(["-f", "null", "-"])
        proc = subprocess.run(cmd, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)
        dt = max(0.01, time.perf_counter() - t0)
        ok = proc.returncode == 0
        results.append({"codec": codec, "label": label, "available": ok, "fps": round(24.0 / dt, 1) if ok else 0.0})
    return results


# #195 Pre-Cache Selection Range & #196 Auto-Proxy Flag
def precache_selection_range(draft_dir: Path, start_sec: float, end_sec: float) -> dict[str, Any]:
    from proxy_cache import draft_proxy_dir, ensure_video_proxy

    info = ops.get_primary_video_info(draft_dir)
    mp = info.get("media_path")
    if not mp or not Path(mp).exists():
        raise FileNotFoundError(f"Primary video missing: {mp}")
    px = ensure_video_proxy(Path(mp), draft_proxy_dir(draft_dir))
    return {"ok": True, "proxy_path": str(px), "range": [round(float(start_sec), 2), round(float(end_sec), 2)]}


def set_auto_proxy_on_import(draft_dir: Path, enabled: bool) -> Path:
    cfg = ops._backup_dir(draft_dir) / "studio_workflow.json"
    import json

    cur = json.loads(cfg.read_text(encoding="utf-8")) if cfg.exists() else {}
    cur["auto_proxy_on_import"] = bool(enabled)
    cfg.write_text(json.dumps(cur, indent=2), encoding="utf-8")
    return cfg


# #199 Watermark / Brand Bug Lock Layer
def add_watermark_brand_bug(
    draft_dir: Path,
    logo_png: Path,
    *,
    corner: str = "top_right",
    scale: float = 0.16,
    alpha: float = 0.82,
) -> dict[str, Any]:
    data = ops._load_draft_json(draft_dir)
    dur_sec = max(1.0, float(data.get("duration", 0)) / 1_000_000.0)
    pos_map = {"top_left": (-0.68, 0.72), "top_right": (0.68, 0.72), "bottom_left": (-0.68, -0.72), "bottom_right": (0.68, -0.72)}
    px, py = pos_map.get(corner, (0.68, 0.72))
    return ops.add_overlay_image_to_draft(
        draft_dir,
        Path(logo_png),
        0.0,
        dur_sec,
        pos_x=px,
        pos_y=py,
        scale=scale,
        alpha=alpha,
        render_index=14990,
        track_name="studio_watermark_bug",
        replace_track=True,
    )


# #200 Batch Queue Exporter
def run_batch_export_queue(
    jobs: list[dict[str, Any]],
    *,
    progress_cb: Callable[[str], None] | None = None,
) -> list[dict[str, Any]]:
    """Run queued exports sequentially across MP4 video, Audio-Only WAV, or Subtitles (#200)."""
    import studio_preview as sprev

    results: list[dict[str, Any]] = []
    for idx, job in enumerate(jobs):
        d = Path(job["draft_dir"])
        out_p = Path(job["out_path"])
        kind = str(job.get("kind") or "mp4").lower()
        if progress_cb:
            progress_cb(f"[{idx + 1}/{len(jobs)}] Exporting {d.name} ({kind}) -> {out_p.name}")
        try:
            if kind == "audio":
                res_p = export_audio_only(d, out_p, fmt=out_p.suffix.lstrip(".") or "wav")
            elif kind in ("srt", "vtt", "ass"):
                res_p = export_subtitles_file(d, out_p, fmt=kind)
            elif kind == "gif":
                res_p = export_animated_gif(d, out_p)
            else:
                res_p = sprev.export_draft_to_mp4(d, out_p, width=int(job.get("width", 1080)), height=int(job.get("height", 1920)), fps=int(job.get("fps", 30)))
            results.append({"ok": True, "draft": d.name, "out_path": str(res_p), "kind": kind})
        except Exception as exc:
            results.append({"ok": False, "draft": d.name, "error": str(exc), "kind": kind})
    return results
