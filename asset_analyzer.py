"""Smart Asset Analyzer & Auto-Placement Planner for CapCut Studio.

Inspects user-supplied visual and audio assets (PNG/WebP/JPG badges, cards,
full overlays, MP4/MOV B-roll & motion overlays, WAV/MP3 SFX & music beds),
detects low-clutter negative-space screen zones on the active video while
excluding speaker face/head/torso and active captions, plans synced CapCut
placements with human-readable rationales, and applies approved placements
onto an active CapCut Desktop draft.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import uuid
import wave
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps
import pycapcut as cc
from pycapcut import ClipSettings, trange
from pycapcut.segment import AudioFade

import body_tracker
import capcut_draft_ops
from naifu_zoom_port import build_capcut_curved_kf_list

ROOT = Path(__file__).resolve().parent

IMAGE_EXTENSIONS: frozenset[str] = frozenset({".png", ".webp", ".jpg", ".jpeg", ".bmp"})
VIDEO_EXTENSIONS: frozenset[str] = frozenset({".mp4", ".mov", ".mkv", ".webm"})
AUDIO_EXTENSIONS: frozenset[str] = frozenset({".wav", ".mp3", ".m4a", ".aac"})

LAYER_RENDER_INDEX: dict[str, int] = {
    "above_captions": 14200,
    "broll_pip": 14180,
    "behind_subject": 14150,
    "audio_sfx": 0,
}

# Candidate screen zones in normalized image coordinates (nx0, ny0, nx1, ny1)
# where image y=0 is top, y=1 is bottom.
# CapCut coordinates: X in [-1..1] (left..right), Y in [-1..1] (bottom..top).
_SCREEN_ZONES: tuple[tuple[str, tuple[float, float, float, float]], ...] = (
    ("top-left", (0.06, 0.08, 0.42, 0.34)),
    ("top-right", (0.58, 0.08, 0.94, 0.34)),
    ("top-center", (0.30, 0.06, 0.70, 0.28)),
    ("mid-left", (0.05, 0.34, 0.38, 0.64)),
    ("mid-right", (0.62, 0.34, 0.95, 0.64)),
    ("lower-third", (0.16, 0.66, 0.84, 0.88)),
)

_OCR_ENGINE: Any = None
_OCR_INIT_FAILED = False
_HAAR_CASCADE: Any = None


def _get_ocr_engine() -> Any:
    """Lazy-load RapidOCR with safe fallback if unavailable."""
    global _OCR_ENGINE, _OCR_INIT_FAILED
    if _OCR_INIT_FAILED:
        return None
    if _OCR_ENGINE is None:
        try:
            from rapidocr_onnxruntime import RapidOCR

            _OCR_ENGINE = RapidOCR()
        except Exception:
            _OCR_INIT_FAILED = True
            return None
    return _OCR_ENGINE


def _get_haar_cascade() -> Any:
    """Lazy-load OpenCV frontal face Haar cascade."""
    global _HAAR_CASCADE
    if _HAAR_CASCADE is None:
        try:
            cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
            if cascade_path.exists():
                det = cv2.CascadeClassifier(str(cascade_path))
                if not det.empty():
                    _HAAR_CASCADE = det
        except Exception:
            _HAAR_CASCADE = False
    return None if _HAAR_CASCADE is False else _HAAR_CASCADE


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        max(0, min(255, int(r))),
        max(0, min(255, int(g))),
        max(0, min(255, int(b))),
    )


def _clamp_capcut_coord(val: float, limit: float = 0.75) -> float:
    return round(max(-limit, min(limit, float(val))), 3)


def _norm_to_capcut_xy(nx: float, ny: float, limit: float = 0.75) -> tuple[float, float]:
    cx = _clamp_capcut_coord(nx * 2.0 - 1.0, limit=limit)
    cy = _clamp_capcut_coord(1.0 - ny * 2.0, limit=limit)
    return cx, cy


def _dominant_color_and_brightness(rgb_pixels: np.ndarray) -> tuple[str, float]:
    """Compute dominant hex color and perceptual luminance [0..1] from Nx3 uint8 RGB pixels."""
    if rgb_pixels.size == 0:
        return "#FFFFFF", 0.5

    pix_f = rgb_pixels.astype(np.float32)
    lum = (0.299 * pix_f[:, 0] + 0.587 * pix_f[:, 1] + 0.114 * pix_f[:, 2]) / 255.0
    brightness = round(float(np.mean(lum)), 3)

    # Quantize to 16 bins per channel to locate most representative color cluster
    quant = (rgb_pixels >> 4).astype(np.int32)
    keys = (quant[:, 0] << 8) | (quant[:, 1] << 4) | quant[:, 2]
    uniq, counts = np.unique(keys, return_counts=True)
    order = np.argsort(-counts)

    total = max(1, len(keys))
    chosen_key = int(uniq[order[0]])
    for k, cnt in zip(uniq[order], counts[order]):
        # Skip near-black / near-white outline/backdrop bins when vivid colors exist (>= 12%)
        qr = (int(k) >> 8) & 0xF
        qg = (int(k) >> 4) & 0xF
        qb = int(k) & 0xF
        is_extreme = (qr + qg + qb <= 3) or (qr + qg + qb >= 42)
        if not is_extreme and (cnt / total) >= 0.12:
            chosen_key = int(k)
            break

    cluster = rgb_pixels[keys == chosen_key]
    mean_rgb = np.mean(cluster, axis=0) if len(cluster) > 0 else np.mean(rgb_pixels, axis=0)
    return _rgb_to_hex(int(round(mean_rgb[0])), int(round(mean_rgb[1])), int(round(mean_rgb[2]))), brightness


def _run_ocr_on_rgb(rgb: np.ndarray, alpha: np.ndarray | None, brightness: float) -> str:
    """Run RapidOCR safely on an RGB/RGBA graphic and return clean text hint."""
    ocr = _get_ocr_engine()
    if ocr is None or rgb.size == 0:
        return ""
    try:
        if alpha is not None:
            # Composite transparent graphics against high-contrast backdrop for crisp OCR
            bg_val = 16 if brightness >= 0.45 else 240
            a = (alpha.astype(np.float32) / 255.0)[:, :, None]
            comp = (rgb.astype(np.float32) * a + bg_val * (1.0 - a)).astype(np.uint8)
        else:
            comp = rgb

        h, w = comp.shape[:2]
        max_dim = max(h, w)
        if max_dim > 1400:
            sc = 1400.0 / float(max_dim)
            comp = cv2.resize(comp, (max(1, int(w * sc)), max(1, int(h * sc))), interpolation=cv2.INTER_AREA)

        bgr = cv2.cvtColor(comp, cv2.COLOR_RGB2BGR)
        res, _ = ocr(bgr)
        if not res:
            return ""
        parts: list[str] = []
        for item in res:
            if not item or len(item) < 3:
                continue
            txt = str(item[1]).strip()
            score = float(item[2]) if item[2] is not None else 0.0
            if txt and score >= 0.45:
                parts.append(txt)
        joined = " ".join(" ".join(parts).split())
        return joined[:160]
    except Exception:
        return ""


def _inspect_image(path: Path) -> dict[str, Any]:
    with Image.open(path) as raw_im:
        im = ImageOps.exif_transpose(raw_im)
        has_alpha_channel = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        if has_alpha_channel:
            rgba = np.asarray(im.convert("RGBA"), dtype=np.uint8)
            rgb = rgba[:, :, :3]
            alpha = rgba[:, :, 3]
            alpha_ratio = float(np.mean(alpha < 250))
            has_alpha = alpha_ratio > 0.01
        else:
            rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
            alpha = None
            alpha_ratio = 0.0
            has_alpha = False

    h, w = rgb.shape[:2]
    aspect = round(float(w) / max(1.0, float(h)), 3)

    # Sample pixels (up to 64x64) for dominant color + brightness
    small_rgb = cv2.resize(rgb, (min(64, max(1, w)), min(64, max(1, h))), interpolation=cv2.INTER_AREA)
    if alpha is not None:
        small_a = cv2.resize(alpha, (small_rgb.shape[1], small_rgb.shape[0]), interpolation=cv2.INTER_NEAREST)
        vis_pixels = small_rgb[small_a > 128]
        if len(vis_pixels) < 10:
            vis_pixels = small_rgb.reshape(-1, 3)
    else:
        vis_pixels = small_rgb.reshape(-1, 3)

    dominant_hex, brightness = _dominant_color_and_brightness(vis_pixels)
    text_hint = _run_ocr_on_rgb(rgb, alpha if has_alpha else None, brightness)

    stem_low = path.stem.lower()
    badge_hints = ("arrow", "icon", "badge", "logo", "emoji", "star", "check", "popup", "sticker", "cursor", "pointer")
    banner_hints = ("banner", "card", "chart", "graph", "lower", "third", "stat", "quote", "tweet", "headline", "pill")

    is_full_16x9 = w >= 1280 and h >= 720 and alpha_ratio < 0.05 and not any(k in stem_low for k in banner_hints)
    if any(k in stem_low for k in badge_hints) and max(w, h) <= 1280 and 0.45 <= aspect <= 2.2:
        role = "badge_icon"
    elif aspect >= 1.55 and not is_full_16x9 and (h <= 760 or has_alpha or bool(text_hint) or any(k in stem_low for k in banner_hints)):
        role = "card_banner"
    elif max(w, h) <= 640 or (has_alpha and alpha_ratio >= 0.08 and 0.55 <= aspect <= 1.65 and max(w, h) <= 1280):
        role = "badge_icon"
    elif any(k in stem_low for k in banner_hints) and aspect >= 1.25:
        role = "card_banner"
    else:
        role = "full_overlay"

    return {
        "path": str(path.resolve()),
        "name": path.name,
        "stem": path.stem,
        "ext": path.suffix.lower(),
        "media_kind": "image",
        "width": int(w),
        "height": int(h),
        "aspect_ratio": aspect,
        "has_alpha": bool(has_alpha),
        "alpha_ratio": round(alpha_ratio, 4),
        "dominant_hex": dominant_hex,
        "brightness": brightness,
        "text_hint": text_hint,
        "role": role,
    }


def _probe_video_metadata(path: Path) -> dict[str, Any]:
    """Query ffprobe safely for pix_fmt, codec, and fallback duration/fps."""
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=pix_fmt,codec_name,width,height,r_frame_rate",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            return json.loads(proc.stdout)
    except Exception:
        pass
    return {}


def _inspect_video(path: Path) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video asset: {path}")

    dark_ratios: list[float] = []
    try:
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

        for frac in (0.15, 0.5, 0.85):
            if frame_count > 1:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_count * frac))
            ok, frm = cap.read()
            if ok and frm is not None and frm.size > 0:
                if w == 0 or h == 0:
                    h, w = frm.shape[:2]
                small = cv2.resize(frm, (min(160, frm.shape[1]), min(160, frm.shape[0])), interpolation=cv2.INTER_AREA)
                dark_ratios.append(float(np.mean(np.max(small, axis=2) < 18)))
    finally:
        cap.release()

    duration_sec = round(frame_count / fps, 3) if (fps > 0.0 and frame_count > 0) else 0.0
    probe = _probe_video_metadata(path)
    streams = probe.get("streams") or []
    stream0 = streams[0] if streams else {}
    pix_fmt = str(stream0.get("pix_fmt") or "").lower()
    codec_name = str(stream0.get("codec_name") or "").lower()

    if duration_sec <= 0.0:
        try:
            duration_sec = round(float((probe.get("format") or {}).get("duration") or 0.0), 3)
        except Exception:
            duration_sec = 0.0
    if fps <= 0.0:
        r_rate = str(stream0.get("r_frame_rate") or "")
        if "/" in r_rate:
            num, den = r_rate.split("/", 1)
            try:
                if float(den) > 0:
                    fps = round(float(num) / float(den), 3)
            except Exception:
                pass
    if w == 0:
        w = int(stream0.get("width") or 0)
    if h == 0:
        h = int(stream0.get("height") or 0)

    has_alpha_hint = (
        any(tag in pix_fmt for tag in ("yuva", "rgba", "argb", "bgra", "abgr", "gbrap"))
        or codec_name == "qtrle"
    )
    mean_dark = float(np.mean(dark_ratios)) if dark_ratios else 0.0
    stem_low = path.stem.lower()
    overlay_hints = ("overlay", "alpha", "matte", "confetti", "spark", "flare", "glitch", "grain", "dust", "hud", "transition", "vfx")
    is_overlay = has_alpha_hint or mean_dark >= 0.72 or any(k in stem_low for k in overlay_hints)
    role = "motion_overlay" if is_overlay else "broll_cutaway"

    return {
        "path": str(path.resolve()),
        "name": path.name,
        "stem": path.stem,
        "ext": path.suffix.lower(),
        "media_kind": "video",
        "width": int(w),
        "height": int(h),
        "fps": round(fps, 3),
        "duration_sec": duration_sec,
        "has_alpha_hint": bool(has_alpha_hint),
        "pix_fmt": pix_fmt,
        "role": role,
    }


def _decode_audio_pcm(path: Path) -> tuple[np.ndarray, int]:
    """Decode audio file to mono float32 PCM [-1, 1] using wave (for PCM WAV) or ffmpeg."""
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as wf:
                comptype = wf.getcomptype()
                sampwidth = wf.getsampwidth()
                nchannels = wf.getnchannels()
                framerate = wf.getframerate()
                nframes = wf.getnframes()
                if comptype == "NONE" and sampwidth in (1, 2, 4) and framerate > 0:
                    raw = wf.readframes(nframes)
                    if sampwidth == 1:
                        samples = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
                    elif sampwidth == 2:
                        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    else:
                        samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
                    if nchannels > 1 and samples.size >= nchannels:
                        usable = (samples.size // nchannels) * nchannels
                        samples = samples[:usable].reshape(-1, nchannels).mean(axis=1)
                    return samples, int(framerate)
        except Exception:
            pass

    proc = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "s16le",
            "pipe:1",
        ],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError(f"Could not decode audio asset via ffmpeg: {path}")
    samples = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return samples, 16000


def _inspect_audio(path: Path) -> dict[str, Any]:
    samples, sr = _decode_audio_pcm(path)
    duration_sec = round(float(len(samples)) / float(max(1, sr)), 3)
    if samples.size == 0:
        peak_db = -90.0
        rms_db = -90.0
    else:
        peak = float(np.max(np.abs(samples)))
        rms = float(np.sqrt(np.mean(samples * samples) + 1e-12))
        peak_db = round(max(-90.0, 20.0 * math.log10(peak + 1e-12)), 2)
        rms_db = round(max(-90.0, 20.0 * math.log10(rms + 1e-12)), 2)

    is_short_sfx = duration_sec <= 2.5
    role = "sfx_hit" if is_short_sfx else "music_bed"

    return {
        "path": str(path.resolve()),
        "name": path.name,
        "stem": path.stem,
        "ext": path.suffix.lower(),
        "media_kind": "audio",
        "sample_rate": int(sr),
        "duration_sec": duration_sec,
        "peak_db": peak_db,
        "rms_db": rms_db,
        "is_short_sfx": bool(is_short_sfx),
        "role": role,
    }


def analyze_asset(asset_path: Path) -> dict[str, Any]:
    """Inspect an image, video overlay, or audio/SFX file and classify its CapCut role."""
    p = Path(asset_path)
    if not p.exists():
        raise FileNotFoundError(f"Asset file not found: {p}")

    ext = p.suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return _inspect_image(p)
    if ext in VIDEO_EXTENSIONS:
        return _inspect_video(p)
    if ext in AUDIO_EXTENSIONS:
        return _inspect_audio(p)
    raise ValueError(f"Unsupported asset extension '{ext}' for {p.name}")


# ---------------------------------------------------------------------------
# 2. Open-Screen Negative-Space Zone Detector
# ---------------------------------------------------------------------------

def _detect_face_box_px(gray: np.ndarray) -> tuple[float, float, float, float] | None:
    cascade = _get_haar_cascade()
    if cascade is None or gray.size == 0:
        return None
    try:
        faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(24, 24))
        if len(faces) == 0:
            return None
        fx, fy, fw, fh = max(faces, key=lambda r: int(r[2]) * int(r[3]))
        return float(fx), float(fy), float(fw), float(fh)
    except Exception:
        return None


def _normalize_face_box_px(
    face_box: tuple[float, float, float, float] | None,
    frame_w: int,
    frame_h: int,
) -> tuple[float, float, float, float] | None:
    if face_box is None:
        return None
    fx, fy, fw, fh = [float(v) for v in face_box]
    # Support both normalized [0..1] boxes and pixel boxes
    if max(abs(fx), abs(fy), abs(fw), abs(fh)) <= 1.5 and fw > 0.0 and fh > 0.0:
        return fx * frame_w, fy * frame_h, fw * frame_w, fh * frame_h
    return fx, fy, fw, fh


def _rect_overlap_ratio(
    zone_rect: tuple[int, int, int, int],
    excl_rect: tuple[float, float, float, float],
) -> float:
    zx0, zy0, zx1, zy1 = zone_rect
    ex0, ey0, ex1, ey1 = excl_rect
    ix0 = max(float(zx0), ex0)
    iy0 = max(float(zy0), ey0)
    ix1 = min(float(zx1), ex1)
    iy1 = min(float(zy1), ey1)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    z_area = max(1.0, float((zx1 - zx0) * (zy1 - zy0)))
    return min(1.0, inter / z_area)


def score_screen_zones(
    frame_bgr: np.ndarray,
    face_box: tuple[float, float, float, float] | None = None,
    *,
    caption_y_pos: float | None = None,
    avoid_zones: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Score the 6 candidate screen zones for negative-space cleanliness and speaker clearance."""
    if frame_bgr is None or not isinstance(frame_bgr, np.ndarray) or frame_bgr.size == 0:
        raise ValueError("frame_bgr must be a non-empty numpy image array.")

    orig_h, orig_w = frame_bgr.shape[:2]
    target_w = min(480, max(64, orig_w))
    scale = float(target_w) / float(max(1, orig_w))
    target_h = max(64, int(round(orig_h * scale)))

    if frame_bgr.ndim == 2:
        gray_full = frame_bgr
    else:
        gray_full = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray_full, (target_w, target_h), interpolation=cv2.INTER_AREA)

    # Compute Sobel edge magnitude and Laplacian detail energy maps
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    sobel_mag = cv2.magnitude(gx, gy)
    lap_abs = np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3))
    gray_f = gray.astype(np.float32)

    fb_px = _normalize_face_box_px(face_box, orig_w, orig_h)
    if fb_px is None:
        fb_scaled = _detect_face_box_px(gray)
    else:
        fb_scaled = (fb_px[0] * scale, fb_px[1] * scale, fb_px[2] * scale, fb_px[3] * scale)

    excl_boxes: list[tuple[float, float, float, float]] = []
    if fb_scaled is not None:
        fx, fy, fw, fh = fb_scaled
        # Head/face halo exclusion
        excl_boxes.append((
            max(0.0, fx - fw * 0.35),
            max(0.0, fy - fh * 0.45),
            min(float(target_w), fx + fw * 1.35),
            min(float(target_h), fy + fh * 1.25),
        ))
        # Torso/shoulders exclusion below face
        excl_boxes.append((
            max(0.0, fx - fw * 0.85),
            min(float(target_h), fy + fh * 1.0),
            min(float(target_w), fx + fw * 1.85),
            float(target_h),
        ))

    scored: list[dict[str, Any]] = []
    for zone_name, (nx0, ny0, nx1, ny1) in _SCREEN_ZONES:
        px0 = max(0, min(target_w - 2, int(round(nx0 * target_w))))
        py0 = max(0, min(target_h - 2, int(round(ny0 * target_h))))
        px1 = max(px0 + 1, min(target_w, int(round(nx1 * target_w))))
        py1 = max(py0 + 1, min(target_h, int(round(ny1 * target_h))))

        s_patch = sobel_mag[py0:py1, px0:px1]
        l_patch = lap_abs[py0:py1, px0:px1]
        g_patch = gray_f[py0:py1, px0:px1]

        edge_energy = float(np.mean(s_patch)) if s_patch.size else 0.0
        lap_energy = float(np.mean(l_patch)) if l_patch.size else 0.0
        std_energy = float(np.std(g_patch)) if g_patch.size else 0.0

        clutter = 0.50 * edge_energy + 0.35 * lap_energy + 0.15 * std_energy

        overlap = 0.0
        for ebox in excl_boxes:
            overlap = max(overlap, _rect_overlap_ratio((px0, py0, px1, py1), ebox))

        # Strong penalty when zone overlaps speaker head/face/torso
        overlap_penalty = overlap * 420.0 + (220.0 if overlap >= 0.35 else 0.0)

        cx, cy = _norm_to_capcut_xy(0.5 * (nx0 + nx1), 0.5 * (ny0 + ny1), limit=0.75)

        caption_penalty = 0.0
        if caption_y_pos is not None and abs(cy - float(caption_y_pos)) < 0.28:
            caption_penalty = 140.0

        used_penalty = 180.0 if (avoid_zones and zone_name in avoid_zones) else 0.0

        total_score = clutter + overlap_penalty + caption_penalty + used_penalty
        scored.append(
            {
                "zone": zone_name,
                "capcut_x": cx,
                "capcut_y": cy,
                "clutter_score": round(clutter, 2),
                "overlap_ratio": round(overlap, 3),
                "total_score": round(total_score, 2),
            }
        )

    scored.sort(key=lambda z: (z["total_score"], z["clutter_score"]))
    return scored


def find_open_screen_zone(
    frame_bgr: np.ndarray,
    face_box: tuple[float, float, float, float] | None = None,
) -> tuple[float, float]:
    """Return the cleanest low-clutter CapCut coordinate (capcut_x, capcut_y) in [-0.75..0.75]."""
    ranked = score_screen_zones(frame_bgr, face_box=face_box)
    best = ranked[0]
    return float(best["capcut_x"]), float(best["capcut_y"])


# ---------------------------------------------------------------------------
# 3. Draft Context Loader & Auto-Placement Planner
# ---------------------------------------------------------------------------

def _load_timeline_word_cues(info: dict[str, Any]) -> list[dict[str, Any]]:
    media_path = info.get("media_path")
    if not media_path:
        return []
    words_file = Path(media_path).with_suffix(".words.json")
    if not words_file.exists():
        return []
    try:
        raw_words = json.loads(words_file.read_text(encoding="utf-8"))
        if not isinstance(raw_words, list):
            return []
        segments = info.get("segments") or []
        if segments:
            return capcut_draft_ops._map_source_words_to_timeline(raw_words, segments)
        return raw_words
    except Exception:
        return []


def _timeline_to_source_sec(t_tl: float, segments: list[dict[str, Any]]) -> float:
    for seg in segments:
        tr = seg.get("target_timerange") or {}
        sr = seg.get("source_timerange") or tr
        tl0 = int(tr.get("start", 0)) / 1_000_000.0
        tdur = int(tr.get("duration", 0)) / 1_000_000.0
        s0 = int(sr.get("start", 0)) / 1_000_000.0
        sdur = int(sr.get("duration", 0)) / 1_000_000.0
        if tdur > 0 and sdur > 0 and tl0 <= t_tl <= tl0 + tdur:
            speed = sdur / tdur
            return s0 + (t_tl - tl0) * speed
    return max(0.0, t_tl)


def _sample_video_frame_at(
    cap: Any,
    segments: list[dict[str, Any]],
    t_tl: float,
    cache: dict[int, np.ndarray],
) -> np.ndarray | None:
    if cap is None:
        return None
    bucket = int(round(t_tl * 2.0))
    if bucket in cache:
        return cache[bucket]
    t_src = _timeline_to_source_sec(t_tl, segments)
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, t_src * 1000.0))
    ok, frm = cap.read()
    if ok and frm is not None and frm.size > 0:
        cache[bucket] = frm
        return frm
    return None


def _tokens_from_text(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[a-z0-9]{2,}", text.lower())}


def _pick_sync_cue(
    asset_info: dict[str, Any],
    caption_targets: list[dict[str, Any]],
    word_cues: list[dict[str, Any]],
    timeline_events: list[dict[str, Any]],
    draft_dur: float,
    used_windows: list[tuple[float, float]],
    asset_idx: int,
) -> tuple[float, str, float | None]:
    """Select the strongest non-colliding timeline timestamp and descriptive sync cue."""
    role = asset_info["role"]
    asset_tokens = _tokens_from_text(f"{asset_info.get('stem', '')} {asset_info.get('text_hint', '')}")

    candidates: list[tuple[float, float, str, float | None]] = []

    # 1. Active draft captions (emphasis captions with digits/caps or lexical match)
    for cap_t in caption_targets:
        if cap_t.get("kind") != "Caption":
            continue
        txt = str(cap_t.get("text") or "").strip()
        t_s = float(cap_t.get("start_sec", 0.0))
        y_val = float(cap_t.get("y", -0.52))
        cap_tokens = _tokens_from_text(txt)
        overlap_toks = len(asset_tokens & cap_tokens)
        is_emphasis = bool(
            any(ch.isdigit() for ch in txt)
            or any(len(w) >= 2 and w.isalpha() and w.isupper() for w in txt.split())
        )
        score = 60.0 + overlap_toks * 35.0 + (22.0 if is_emphasis else 0.0)
        label = f"emphasis caption '{txt[:28]}'" if is_emphasis else f"caption '{txt[:28]}'"
        candidates.append((score, t_s, label, y_val))

    # 2. Word-level .words.json cues (great when draft captions aren't added yet)
    for w in word_cues:
        wtxt = str(w.get("w") or "").strip()
        t_s = float(w.get("s", 0.0))
        wtoks = _tokens_from_text(wtxt)
        overlap_toks = len(asset_tokens & wtoks)
        is_num_or_hook = bool(any(ch.isdigit() for ch in wtxt) or "%" in wtxt or "$" in wtxt)
        if overlap_toks > 0 or is_num_or_hook:
            score = 50.0 + overlap_toks * 35.0 + (18.0 if is_num_or_hook else 0.0)
            candidates.append((score, t_s, f"spoken keyword '{wtxt}'", None))

    # 3. Timeline cuts, transitions, and zoom peaks
    for ev in timeline_events:
        cat = str(ev.get("category") or "")
        t_s = float(ev.get("time_sec", 0.0))
        if role == "sfx_hit" and cat in ("Cut", "Zoom", "Effect"):
            score = 72.0 if ev.get("has_transition") or cat == "Zoom" else 58.0
            candidates.append((score, t_s, str(ev.get("label") or cat), None))
        elif role in ("broll_cutaway", "motion_overlay") and cat in ("Cut", "Zoom"):
            score = 66.0 if cat == "Cut" else 56.0
            candidates.append((score, t_s, str(ev.get("label") or cat), None))
        elif cat == "Zoom":
            candidates.append((54.0, t_s, str(ev.get("label") or "Zoom In"), None))

    # 4. Evenly spaced fallback anchors across the draft duration
    safe_dur = max(2.0, draft_dur)
    for k in range(1, 7):
        t_anchor = round((k / 7.0) * safe_dur, 2)
        candidates.append((10.0, t_anchor, f"timeline beat @ {t_anchor:.2f}s", None))

    # Penalize timestamps that overlap previously placed windows for same modality
    best_cand: tuple[float, float, str, float | None] | None = None
    best_eff = -1e9
    for base_score, t_s, label, cap_y in candidates:
        t_clamped = max(0.0, min(max(0.0, safe_dur - 0.35), t_s))
        collision_pen = 0.0
        for u0, u1 in used_windows:
            if u0 - 0.35 <= t_clamped <= u1 + 0.15:
                collision_pen += 55.0
        eff = base_score - collision_pen - (asset_idx * 0.01)
        if eff > best_eff:
            best_eff = eff
            best_cand = (base_score, t_clamped, label, cap_y)

    assert best_cand is not None
    return round(best_cand[1], 2), best_cand[2], best_cand[3]


def _default_duration_for_role(asset_info: dict[str, Any], draft_dur: float, ref_sheet: dict[str, Any] | None) -> float:
    role = asset_info["role"]
    max_cap_dur = float(((ref_sheet or {}).get("caption_style") or {}).get("max_dur_sec") or 1.8)
    if role == "badge_icon":
        return round(max(1.2, min(2.2, max_cap_dur)), 2)
    if role == "card_banner":
        return round(max(2.0, min(3.4, max_cap_dur * 1.45)), 2)
    if role == "full_overlay":
        return round(max(1.8, min(3.5, draft_dur * 0.28 if draft_dur > 4.0 else 2.4)), 2)
    if role in ("broll_cutaway", "motion_overlay"):
        vid_dur = float(asset_info.get("duration_sec") or 2.5)
        return round(max(0.8, min(vid_dur if vid_dur > 0 else 2.5, 3.5)), 2)
    if role == "sfx_hit":
        return round(max(0.2, float(asset_info.get("duration_sec") or 0.6)), 3)
    # music_bed
    bed_dur = float(asset_info.get("duration_sec") or draft_dur)
    return round(min(max(1.0, draft_dur), max(1.0, bed_dur)), 2)


def _select_entrance_anim(role: str, ref_sheet: dict[str, Any] | None) -> str:
    ref_anim = str(((ref_sheet or {}).get("caption_style") or {}).get("kf_anim") or "").strip()
    if role == "badge_icon":
        return ref_anim if ref_anim in ("pop-in", "snap-in", "wobble-in", "scale-in") else "pop-in"
    if role == "card_banner":
        return ref_anim if ref_anim in ("slide-in", "rise-in", "pop-in", "fade-in") else "slide-in"
    if role in ("full_overlay", "motion_overlay", "broll_cutaway"):
        return "fade-in"
    return "none"


def plan_asset_placements(
    draft_dir: Path,
    asset_paths: list[Path],
    *,
    ref_sheet: dict[str, Any] | None = None,
    user_overrides: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Plan synced timing, CapCut coords, scale, layer, entrance animation, and rationale for assets."""
    draft_path = Path(draft_dir)
    info = capcut_draft_ops.get_primary_video_info(draft_path)
    draft_dur = max(0.5, float(info.get("duration_sec") or 10.0))
    timeline_events = capcut_draft_ops.list_draft_timeline_events(draft_path)
    caption_targets = capcut_draft_ops.list_draft_zoom_targets(draft_path)
    word_cues = _load_timeline_word_cues(info)

    ref_cs = dict((ref_sheet or {}).get("caption_style") or {})
    ref_body = dict((ref_sheet or {}).get("body_engagement") or {})
    ref_trans = dict((ref_sheet or {}).get("transition_rules") or {})
    ref_body_mode = str(ref_body.get("mode") or "standard_overlay")
    ref_cap_y = float(ref_cs["y_pos"]) if "y_pos" in ref_cs else None

    media_path = info.get("media_path")
    segments = info.get("segments") or []
    cap = cv2.VideoCapture(str(media_path)) if (media_path and Path(media_path).exists()) else None
    frame_cache: dict[int, np.ndarray] = {}

    visual_windows: list[tuple[float, float]] = []
    audio_windows: list[tuple[float, float]] = []
    zone_history: list[tuple[float, float, str]] = []
    planned_visual_starts: list[tuple[float, str]] = []

    placements: list[dict[str, Any]] = []
    try:
        analyzed_items: list[tuple[Path, dict[str, Any]]] = []
        for ap in asset_paths:
            p = Path(ap)
            analyzed_items.append((p, analyze_asset(p)))

        # Plan visual assets first so SFX hits can optionally pair with visual entrances
        analyzed_items.sort(key=lambda pair: 1 if pair[1]["media_kind"] == "audio" else 0)

        for idx, (ap, asset_info) in enumerate(analyzed_items):
            role = asset_info["role"]
            kind = asset_info["media_kind"]
            overrides = {}
            if user_overrides:
                overrides = (
                    user_overrides.get(str(ap))
                    or user_overrides.get(ap.name)
                    or user_overrides.get(ap.stem)
                    or {}
                )

            # Timing selection
            if kind == "audio":
                if role == "music_bed":
                    start_sec = 0.0
                    sync_cue = f"full timeline bed ({draft_dur:.2f}s)"
                    cap_y = ref_cap_y
                elif planned_visual_starts:
                    # Pair SFX hit to an un-paired visual overlay entrance if available
                    paired_t, paired_name = planned_visual_starts[idx % len(planned_visual_starts)]
                    start_sec = paired_t
                    sync_cue = f"visual entrance '{paired_name}' @ {paired_t:.2f}s"
                    cap_y = ref_cap_y
                else:
                    start_sec, sync_cue, cap_y = _pick_sync_cue(
                        asset_info, caption_targets, word_cues, timeline_events, draft_dur, audio_windows, idx
                    )
            else:
                start_sec, sync_cue, cap_y = _pick_sync_cue(
                    asset_info, caption_targets, word_cues, timeline_events, draft_dur, visual_windows, idx
                )

            dur_sec = _default_duration_for_role(asset_info, draft_dur, ref_sheet)
            end_sec = round(min(draft_dur, start_sec + dur_sec), 2)
            if end_sec <= start_sec + 0.15 and role != "sfx_hit":
                start_sec = round(max(0.0, draft_dur - dur_sec), 2)
                end_sec = round(draft_dur, 2)

            if "start_sec" in overrides:
                start_sec = round(max(0.0, float(overrides["start_sec"])), 2)
            if "end_sec" in overrides:
                end_sec = round(max(start_sec + 0.15, float(overrides["end_sec"])), 2)

            # Layer & scale defaults
            if kind == "audio":
                layer = "audio_sfx"
                pos_x, pos_y, scale = 0.0, 0.0, 1.0
                zone_name = "audio_track"
            elif role in ("broll_cutaway", "motion_overlay"):
                layer = "broll_pip"
                scale = 0.58 if role == "broll_cutaway" else 1.0
                pos_x, pos_y = 0.0, 0.0
                zone_name = "full_frame" if scale >= 0.95 else "center"
            else:
                if ref_body_mode == "behind_subject" and role in ("full_overlay", "card_banner"):
                    layer = "behind_subject"
                else:
                    layer = "above_captions"

                if role == "full_overlay":
                    pos_x, pos_y, scale = 0.0, 0.0, 1.0
                    zone_name = "full_frame"
                else:
                    scale = 0.38 if role == "badge_icon" else 0.68
                    frm = _sample_video_frame_at(cap, segments, start_sec + 0.15, frame_cache)
                    avoid_z = {z for z0, z1, z in zone_history if not (end_sec <= z0 or start_sec >= z1)}
                    active_cap_y = cap_y if cap_y is not None else ref_cap_y
                    if frm is not None:
                        ranked = score_screen_zones(frm, caption_y_pos=active_cap_y, avoid_zones=avoid_z)
                        chosen = ranked[0]
                        zone_name = str(chosen["zone"])
                        pos_x = float(chosen["capcut_x"])
                        pos_y = float(chosen["capcut_y"])
                    else:
                        # Fallback safe zone avoiding caption Y
                        if active_cap_y is not None and active_cap_y < 0:
                            zone_name, pos_x, pos_y = "top-right", 0.52, 0.58
                        else:
                            zone_name, pos_x, pos_y = "lower-third", 0.0, -0.54

            # For broll_pip cutaway with PiP scale < 0.9, also find open zone
            if role == "broll_cutaway" and scale < 0.9 and "pos_x" not in overrides and "pos_y" not in overrides:
                frm = _sample_video_frame_at(cap, segments, start_sec + 0.15, frame_cache)
                avoid_z = {z for z0, z1, z in zone_history if not (end_sec <= z0 or start_sec >= z1)}
                if frm is not None:
                    ranked = score_screen_zones(frm, caption_y_pos=ref_cap_y, avoid_zones=avoid_z)
                    zone_name = str(ranked[0]["zone"])
                    pos_x = float(ranked[0]["capcut_x"])
                    pos_y = float(ranked[0]["capcut_y"])
                else:
                    zone_name, pos_x, pos_y = "top-right", 0.52, 0.58

            # Honor remaining user overrides
            if "pos_x" in overrides:
                pos_x = round(float(overrides["pos_x"]), 3)
            if "pos_y" in overrides:
                pos_y = round(float(overrides["pos_y"]), 3)
            if "scale" in overrides:
                scale = round(max(0.05, float(overrides["scale"])), 3)
            if "layer" in overrides:
                layer = str(overrides["layer"])

            entrance_anim = str(overrides.get("entrance_anim") or _select_entrance_anim(role, ref_sheet))
            render_index = LAYER_RENDER_INDEX.get(layer, 14200)

            # Track occupied windows
            if kind == "audio":
                audio_windows.append((start_sec, end_sec))
            else:
                visual_windows.append((start_sec, end_sec))
                zone_history.append((start_sec, end_sec, zone_name))
                planned_visual_starts.append((start_sec, ap.name))

            # Build clear human-readable rationale
            cue_clause = sync_cue if "@" in sync_cue else f"{sync_cue} @ {start_sec:.2f}s"
            if kind == "audio":
                kind_label = "SFX hit" if role == "sfx_hit" else "music bed"
                rationale = (
                    f"Placed {kind_label} '{ap.name}' ({asset_info['duration_sec']:.2f}s, "
                    f"peak {asset_info['peak_db']:.1f}dB) on audio track synced to {cue_clause}"
                )
            elif role == "full_overlay":
                rationale = (
                    f"Placed full-frame {asset_info['ext'].lstrip('.').upper()} overlay on '{layer}' "
                    f"(render {render_index}) synced to {cue_clause} ({start_sec:.2f}s–{end_sec:.2f}s)"
                )
            else:
                type_tag = (
                    "PNG badge" if role == "badge_icon" and asset_info["ext"] == ".png"
                    else role.replace("_", " ")
                )
                extra_ref = (
                    f" (ref transition '{ref_trans.get('dominant_type')}', body '{ref_body_mode}')"
                    if ref_sheet
                    else ""
                )
                rationale = (
                    f"Placed {type_tag} in low-clutter {zone_name} open space "
                    f"(x={pos_x:+.2f}, y={pos_y:+.2f}, scale={scale:.2f}) on '{layer}' "
                    f"synced to {cue_clause}{extra_ref}"
                )
            if overrides:
                rationale += " [user override applied]"

            placements.append(
                {
                    "asset_path": str(ap),
                    "asset_name": ap.name,
                    "role": role,
                    "media_kind": kind,
                    "start_sec": start_sec,
                    "end_sec": end_sec,
                    "pos_x": round(pos_x, 3),
                    "pos_y": round(pos_y, 3),
                    "scale": round(scale, 3),
                    "layer": layer,
                    "render_index": render_index,
                    "entrance_anim": entrance_anim,
                    "zone": zone_name,
                    "sync_cue": sync_cue,
                    "rationale": rationale,
                    "analysis": asset_info,
                }
            )
    finally:
        if cap is not None:
            cap.release()

    return placements


# ---------------------------------------------------------------------------
# 4. CapCut Draft Applier
# ---------------------------------------------------------------------------

def _build_overlay_entrance_kfs(
    entrance_anim: str,
    dur_us: int,
    pos_x: float,
    pos_y: float,
    scale: float,
) -> list[dict[str, Any]]:
    """Build CapCut-native entrance keyframes scaled around the segment's target transform."""
    if not entrance_anim or entrance_anim == "none" or dur_us < 120_000:
        return []
    anim_us = min(dur_us // 2, 240_000)
    kfs: list[dict[str, Any]] = []
    if entrance_anim in ("pop-in", "snap-in", "wobble-in"):
        peak = round(scale * (1.12 if entrance_anim != "snap-in" else 1.20), 4)
        kfs.append(
            build_capcut_curved_kf_list(
                "KFTypeScaleX",
                [(0, round(scale * 0.68, 4)), (anim_us // 2, peak), (anim_us, round(scale, 4))],
                "Snap Out (Smooth Settle)",
            )
        )
    elif entrance_anim == "scale-in":
        kfs.append(
            build_capcut_curved_kf_list(
                "KFTypeScaleX",
                [(0, round(scale * 0.78, 4)), (anim_us, round(scale, 4))],
                "Ease In-Out",
            )
        )
    elif entrance_anim == "slide-in":
        offset = -0.08 if pos_x <= 0.0 else 0.08
        kfs.append(
            build_capcut_curved_kf_list(
                "KFTypePositionX",
                [(0, round(pos_x + offset, 4)), (anim_us, round(pos_x, 4))],
                "Snap Out (Smooth Settle)",
            )
        )
        kfs.append(build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (anim_us, 1.0)], "Ease In-Out"))
    elif entrance_anim == "rise-in":
        kfs.append(
            build_capcut_curved_kf_list(
                "KFTypePositionY",
                [(0, round(pos_y - 0.06, 4)), (anim_us, round(pos_y, 4))],
                "Snap Out (Smooth Settle)",
            )
        )
        kfs.append(build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (anim_us, 1.0)], "Ease In-Out"))
    elif entrance_anim == "fade-in":
        kfs.append(build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (anim_us, 1.0)], "Ease In-Out"))
    return kfs


def _ensure_wav_for_capcut(audio_path: Path, draft_dir: Path) -> Path:
    """Convert non-WAV audio (mp3/m4a/aac) to a persistent WAV in draft output cache via ffmpeg."""
    if audio_path.suffix.lower() == ".wav":
        return audio_path
    cache_dir = ROOT / "output" / draft_dir.name / "asset_sfx_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    out_wav = cache_dir / f"{audio_path.stem}.wav"
    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(audio_path),
            "-ar",
            "44100",
            "-ac",
            "2",
            str(out_wav),
        ],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not out_wav.exists():
        raise RuntimeError(f"FFmpeg WAV conversion failed for {audio_path.name}")
    return out_wav


def _insert_video_overlay_segment(
    data: dict[str, Any],
    video_path: Path,
    start_sec: float,
    end_sec: float,
    *,
    pos_x: float,
    pos_y: float,
    scale: float,
    render_index: int,
    track_name: str,
    entrance_anim: str,
) -> dict[str, Any]:
    s_sec = max(0.0, float(start_sec))
    e_sec = max(s_sec + 0.15, float(end_sec))
    start_us = int(round(s_sec * 1_000_000))
    req_dur_us = int(round((e_sec - s_sec) * 1_000_000))

    vmat = cc.VideoMaterial(str(video_path))
    dur_us = min(req_dur_us, max(40_000, int(vmat.duration)))
    vseg = cc.VideoSegment(
        vmat,
        trange(start_us, dur_us),
        source_timerange=trange(0, dur_us),
        volume=0.0,
        clip_settings=ClipSettings(
            transform_x=float(pos_x),
            transform_y=float(pos_y),
            scale_x=float(scale),
            scale_y=float(scale),
        ),
    )

    mats = data.setdefault("materials", {})
    vmat_json = vmat.export_json()
    vmat_json["path"] = str(video_path.resolve()).replace("\\", "/")
    mats.setdefault("videos", []).append(vmat_json)
    mats.setdefault("speeds", []).append(vseg.speed.export_json())

    seg_json = vseg.export_json()
    seg_json["render_index"] = int(render_index)
    kfs = _build_overlay_entrance_kfs(entrance_anim, dur_us, pos_x, pos_y, scale)
    if kfs:
        seg_json["common_keyframes"] = kfs

    target_trk = None
    for trk in data.get("tracks", []):
        if trk.get("type") == "video" and str(trk.get("name") or "").startswith(track_name):
            overlaps = any(
                not (
                    start_us + dur_us <= s["target_timerange"]["start"]
                    or start_us >= s["target_timerange"]["start"] + s["target_timerange"]["duration"]
                )
                for s in trk.get("segments", [])
            )
            if not overlaps:
                target_trk = trk
                break

    if target_trk is None:
        target_trk = {
            "attribute": 0,
            "flag": 2,
            "id": uuid.uuid4().hex,
            "is_default_name": False,
            "name": track_name,
            "segments": [],
            "type": "video",
        }
        data.setdefault("tracks", []).append(target_trk)
    target_trk["segments"].append(seg_json)
    return {"asset": video_path.name, "start_sec": round(s_sec, 2), "end_sec": round(s_sec + dur_us / 1_000_000.0, 2), "track": target_trk["name"]}


def _insert_audio_asset_segment(
    data: dict[str, Any],
    wav_path: Path,
    start_sec: float,
    end_sec: float,
    *,
    role: str,
    volume: float | None = None,
) -> dict[str, Any]:
    s_sec = max(0.0, float(start_sec))
    e_sec = max(s_sec + 0.1, float(end_sec))
    start_us = int(round(s_sec * 1_000_000))
    req_dur_us = int(round((e_sec - s_sec) * 1_000_000))

    amat = cc.AudioMaterial(str(wav_path))
    dur_us = min(req_dur_us, max(20_000, int(amat.duration)))
    vol = float(volume) if volume is not None else (0.18 if role == "music_bed" else 0.78)
    aseg = cc.AudioSegment(
        amat,
        trange(start_us, dur_us),
        source_timerange=trange(0, dur_us),
        volume=round(max(0.0, min(1.5, vol)), 3),
    )

    mats = data.setdefault("materials", {})
    amat_json = aseg.material_instance.export_json()
    amat_json["path"] = str(wav_path.resolve()).replace("\\", "/")
    amat_json["check_flag"] = 1
    mats.setdefault("audios", []).append(amat_json)
    mats.setdefault("speeds", []).append(aseg.speed.export_json())

    seg_json = aseg.export_json()
    seg_json["render_index"] = 0

    if role == "music_bed":
        fade_us = min(250_000, dur_us // 4)
        af = AudioFade(fade_us, fade_us)
        mats.setdefault("audio_fades", []).append(af.export_json())
        seg_json.setdefault("extra_material_refs", []).append(af.fade_id)

    sfx_tracks = [
        t for t in data.get("tracks", []) if t.get("type") == "audio" and str(t.get("name", "")).startswith("sfx_")
    ]
    chosen_track = None
    for trk in sfx_tracks:
        overlaps = any(
            not (
                start_us + dur_us <= s["target_timerange"]["start"]
                or start_us >= s["target_timerange"]["start"] + s["target_timerange"]["duration"]
            )
            for s in trk.get("segments", [])
        )
        if not overlaps:
            chosen_track = trk
            break

    if chosen_track is None:
        chosen_track = {
            "attribute": 0,
            "flag": 0,
            "id": uuid.uuid4().hex,
            "is_default_name": False,
            "name": f"sfx_assets_{len(sfx_tracks) + 1}",
            "segments": [],
            "type": "audio",
        }
        data.setdefault("tracks", []).append(chosen_track)

    chosen_track["segments"].append(seg_json)
    return {"asset": wav_path.name, "start_sec": round(s_sec, 2), "end_sec": round(s_sec + dur_us / 1_000_000.0, 2), "track": chosen_track["name"]}


def apply_planned_assets_to_draft(
    draft_dir: Path,
    placements: list[dict[str, Any]],
) -> dict[str, Any]:
    """Apply approved asset placements (images, video overlays, SFX/audio, behind-subject cutout) to draft."""
    draft_path = Path(draft_dir)
    capcut_draft_ops.save_snapshot(draft_path, "before_smart_assets")

    images_added = 0
    videos_added = 0
    audio_added = 0
    needs_cutout = False
    applied_items: list[dict[str, Any]] = []
    errors: list[str] = []

    for item in placements:
        ap = Path(item["asset_path"])
        if not ap.exists():
            errors.append(f"Missing asset file: {ap}")
            continue

        ext = ap.suffix.lower()
        role = str(item.get("role") or "")
        layer = str(item.get("layer") or "above_captions")
        start_sec = float(item.get("start_sec", 0.0))
        end_sec = float(item.get("end_sec", start_sec + 1.5))
        pos_x = float(item.get("pos_x", 0.0))
        pos_y = float(item.get("pos_y", 0.0))
        scale = float(item.get("scale", 0.6))
        entrance_anim = str(item.get("entrance_anim") or "none")
        render_index = int(item.get("render_index") or LAYER_RENDER_INDEX.get(layer, 14200))

        if layer == "behind_subject":
            needs_cutout = True

        if ext in IMAGE_EXTENSIONS or role in ("badge_icon", "card_banner", "full_overlay"):
            track_name = "studio_bg_overlays" if layer == "behind_subject" else "studio_image_overlays"
            res = capcut_draft_ops.add_overlay_image_to_draft(
                draft_path,
                ap,
                start_sec,
                end_sec,
                pos_x=pos_x,
                pos_y=pos_y,
                scale=scale,
                render_index=render_index,
                track_name=track_name,
            )
            # Attach entrance keyframes onto the newly inserted segment when requested
            dur_us = int(round(max(0.15, end_sec - start_sec) * 1_000_000))
            kfs = _build_overlay_entrance_kfs(entrance_anim, dur_us, pos_x, pos_y, scale)
            if kfs:
                data = capcut_draft_ops._load_draft_json(draft_path)
                trk = next((t for t in data.get("tracks", []) if t.get("name") == track_name), None)
                if trk and trk.get("segments"):
                    trk["segments"][-1]["common_keyframes"] = kfs
                    capcut_draft_ops._save_draft_json(draft_path, data)
            images_added += 1
            applied_items.append({"kind": "image", **res, "layer": layer, "render_index": render_index})

        elif ext in VIDEO_EXTENSIONS or role in ("broll_cutaway", "motion_overlay"):
            data = capcut_draft_ops._load_draft_json(draft_path)
            track_name = "studio_broll_overlays" if layer == "broll_pip" else "studio_motion_overlays"
            res = _insert_video_overlay_segment(
                data,
                ap,
                start_sec,
                end_sec,
                pos_x=pos_x,
                pos_y=pos_y,
                scale=scale,
                render_index=render_index,
                track_name=track_name,
                entrance_anim=entrance_anim,
            )
            capcut_draft_ops._save_draft_json(draft_path, data)
            videos_added += 1
            applied_items.append({"kind": "video", **res, "layer": layer, "render_index": render_index})

        elif ext in AUDIO_EXTENSIONS or layer == "audio_sfx" or role in ("sfx_hit", "music_bed"):
            wav_path = _ensure_wav_for_capcut(ap, draft_path)
            data = capcut_draft_ops._load_draft_json(draft_path)
            res = _insert_audio_asset_segment(
                data,
                wav_path,
                start_sec,
                end_sec,
                role=role or "sfx_hit",
                volume=item.get("volume"),
            )
            capcut_draft_ops._save_draft_json(draft_path, data)
            audio_added += 1
            applied_items.append({"kind": "audio", **res, "layer": "audio_sfx"})

        else:
            errors.append(f"Unsupported asset type for placement: {ap.name}")

    cutout_path: Path | None = None
    if needs_cutout:
        attach_fn = getattr(body_tracker, "_attach_subject_cutout_to_data", None) or getattr(
            capcut_draft_ops, "_attach_subject_cutout_to_data", None
        )
        if attach_fn is not None:
            info = capcut_draft_ops.get_primary_video_info(draft_path)
            data = capcut_draft_ops._load_draft_json(draft_path)
            cutout_path = attach_fn(draft_path, data, info)
            if cutout_path is not None:
                capcut_draft_ops._save_draft_json(draft_path, data)

    return {
        "draft_dir": str(draft_path),
        "applied_count": images_added + videos_added + audio_added,
        "images_added": images_added,
        "videos_added": videos_added,
        "audio_added": audio_added,
        "behind_subject_cutout": cutout_path is not None,
        "subject_cutout_path": str(cutout_path) if cutout_path is not None else None,
        "items": applied_items,
        "errors": errors,
    }
