"""Deep Reference Video Analyzer & Reusable Stylesheet Builder for CapCut Studio.

Analyzes any reference MP4 locally using:
  - RapidOCR (ONNXRuntime) + OpenCV ROI visual tracking for frame-by-frame
    caption timing curves (enter/overshoot/settle/exit), colors, inline
    highlights, strokes, backdrop pills, Y-position, and size.
  - FFmpeg 16kHz PCM + NumPy STFT spectral flux & wyzowl/sfx-kit acoustic
    matching (`analysis.json` + `sounds.json`) for caption-to-SFX and
    transition-to-SFX lock discovery.
  - PySceneDetect / HSV histogram tracking for cut cadence & transition profiling.
  - YuNet / Haar face detection + selfie segmentation (`selfie_segmenter.tflite`)
    for body/head/mouth/behind-subject spatial relationship classification.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from sfx_planner import DEFAULT_SFX_MAP, SFXKitIndex, TONE_PROFILES

ROOT = Path(__file__).resolve().parent
SFX_KIT_DIR = ROOT / "repos" / "sfx-kit"
MODELS_DIR = ROOT / "repos" / "claude-video-effects" / "models"
REFERENCES_DIR = Path.home() / ".capcut_studio_presets" / "references"


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return "#{:02X}{:02X}{:02X}".format(max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def _safe_ref_name(name: str) -> str:
    return "".join(ch for ch in name if ch.isalnum() or ch in (" ", "-", "_")).strip() or "ReferenceStyle"


def list_reference_styles() -> list[str]:
    """Return sorted saved reference stylesheet names."""
    REFERENCES_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.name[:-9] for p in REFERENCES_DIR.glob("*.ref.json"))


def save_reference_style(sheet: dict[str, Any], name: str | None = None) -> Path:
    """Persist a Reference Stylesheet dictionary to ~/.capcut_studio_presets/references/."""
    REFERENCES_DIR.mkdir(parents=True, exist_ok=True)
    safe = _safe_ref_name(name or str(sheet.get("name") or "ReferenceStyle"))
    sheet["name"] = safe
    path = REFERENCES_DIR / f"{safe}.ref.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(sheet, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return path


def load_reference_style(name: str) -> dict[str, Any]:
    path = REFERENCES_DIR / f"{_safe_ref_name(name)}.ref.json"
    if not path.exists():
        raise FileNotFoundError(f"Reference stylesheet not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def delete_reference_style(name: str) -> bool:
    path = REFERENCES_DIR / f"{_safe_ref_name(name)}.ref.json"
    if path.exists():
        path.unlink()
        return True
    return False


# ---------------------------------------------------------------------------
# 1. Acoustic SFX Onset & Spectral Kit Matching
# ---------------------------------------------------------------------------

def _decode_pcm_16k(video_path: Path) -> np.ndarray:
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "pipe:1"],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def _load_sfx_spectral_index() -> list[dict[str, Any]]:
    """Load acoustic fingerprints from wyzowl/sfx-kit analysis.json + sounds.json."""
    an_file = SFX_KIT_DIR / "analysis.json"
    sn_file = SFX_KIT_DIR / "sounds.json"
    if not an_file.exists() or not sn_file.exists():
        return []
    an_data = json.loads(an_file.read_text(encoding="utf-8")).get("sounds", {})
    sn_data = {s["id"]: s for s in json.loads(sn_file.read_text(encoding="utf-8")).get("sounds", [])}
    out: list[dict[str, Any]] = []
    allowed_cats = {
        "whooshes", "swishes-and-zips", "pops", "interface", "impacts",
        "risers-and-fallers", "shimmers", "booms-and-bass", "bounce-spin-zoom",
    }
    for sid, s in sn_data.items():
        if s.get("category") not in allowed_cats:
            continue
        spec = (an_data.get(sid) or {}).get("spectrum") or {}
        if not spec:
            continue
        out.append(
            {
                "id": sid,
                "category": s["category"],
                "duration": float(s.get("duration", 0.3)),
                "centroid_hz": float(spec.get("centroid_hz", 1800.0)),
                "flatness": float(spec.get("flatness", 0.25)),
            }
        )
    return out


def _match_sfx_fingerprint(
    centroid_hz: float,
    flatness: float,
    event_dur_sec: float,
    spectral_index: list[dict[str, Any]],
) -> str:
    if not spectral_index:
        return "whoosh-fast-soft" if event_dur_sec > 0.22 else "pop-small-in"
    best_id = "pop-small-in"
    best_dist = 1e9
    for item in spectral_index:
        dc = abs(math.log2(max(80.0, centroid_hz) / max(80.0, item["centroid_hz"])))
        df = abs(flatness - item["flatness"]) * 2.4
        dd = abs(event_dur_sec - item["duration"]) * 1.1
        dist = dc + df + dd
        if dist < best_dist:
            best_dist = dist
            best_id = item["id"]
    return best_id


def _detect_audio_transients(
    pcm: np.ndarray,
    spectral_index: list[dict[str, Any]],
    sr: int = 16000,
) -> list[dict[str, Any]]:
    """Detect crisp SFX/percussive acoustic onsets & spectral signatures from 16kHz PCM."""
    if len(pcm) < 2048:
        return []
    win = 512
    hop = 320  # 20ms
    n_frames = (len(pcm) - win) // hop
    if n_frames < 6:
        return []

    hann = np.hanning(win).astype(np.float32)
    freqs = np.fft.rfftfreq(win, d=1.0 / sr)
    mags = np.empty((n_frames, len(freqs)), dtype=np.float32)
    rms = np.empty(n_frames, dtype=np.float32)

    for i in range(n_frames):
        seg = pcm[i * hop : i * hop + win]
        rms[i] = float(np.sqrt(np.mean(seg * seg)) + 1e-8)
        mags[i] = np.abs(np.fft.rfft(seg * hann))

    flux = np.zeros(n_frames, dtype=np.float32)
    diff = np.maximum(0.0, mags[1:] - mags[:-1])
    flux[1:] = np.sum(diff, axis=1)

    thr = float(np.mean(flux) + 1.9 * np.std(flux))
    min_rms = float(np.percentile(rms, 35)) * 1.4
    events: list[dict[str, Any]] = []
    last_t = -1.0

    for i in range(1, n_frames - 1):
        if flux[i] > thr and flux[i] >= flux[i - 1] and flux[i] >= flux[i + 1] and rms[i] > min_rms:
            t_sec = round(i * hop / float(sr), 3)
            if t_sec - last_t < 0.28:
                continue
            spec = mags[i] + 1e-9
            centroid = float(np.sum(freqs * spec) / np.sum(spec))
            geom = float(np.exp(np.mean(np.log(spec))))
            arith = float(np.mean(spec))
            flatness = min(1.0, max(0.0, geom / max(arith, 1e-9)))
            # Measure decay tail in 20ms frames
            end_k = i
            peak_r = rms[i]
            while end_k + 1 < n_frames and rms[end_k + 1] > peak_r * 0.25 and (end_k - i) < 35:
                end_k += 1
            dur_s = max(0.08, (end_k - i + 1) * (hop / float(sr)))
            matched = _match_sfx_fingerprint(centroid, flatness, dur_s, spectral_index)
            events.append(
                {
                    "time_sec": t_sec,
                    "centroid_hz": round(centroid, 1),
                    "flatness": round(flatness, 3),
                    "dur_sec": round(dur_s, 3),
                    "matched_sfx": matched,
                }
            )
            last_t = t_sec
    return events


# ---------------------------------------------------------------------------
# 2. Shot Cuts & Transition Detector
# ---------------------------------------------------------------------------

def _detect_cuts_and_transitions(video_path: Path) -> list[dict[str, Any]]:
    """Identify hard cuts and soft transitions (dissolve/flash/zoom whip) with durations."""
    cuts: list[dict[str, Any]] = []
    # Fast histogram + luma delta scan via OpenCV (always works locally, detects transition spans too)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return cuts
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    prev_hist = None
    prev_luma = 0.0
    high_run: list[tuple[float, float, float]] = []

    def _flush_run() -> None:
        if not high_run:
            return
        t0 = high_run[0][0]
        t1 = high_run[-1][0]
        span_ms = int(round((t1 - t0 + 1.0 / max(fps, 1.0)) * 1000.0))
        peak_luma = max(x[2] for x in high_run)
        kind = "hard_cut" if len(high_run) <= 2 else ("White_Flash" if peak_luma > 215 else "Cross_Dissolve")
        cuts.append(
            {
                "time_sec": round(t0, 3),
                "kind": kind,
                "duration_ms": min(850, max(120, span_ms)) if len(high_run) > 2 else 0,
            }
        )
        high_run.clear()

    idx = 0
    try:
        step = max(1, int(round(fps / 12.0)))  # ~12Hz precision
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            if idx % step == 0:
                small = cv2.resize(frame, (160, 90))
                hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
                hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
                cv2.normalize(hist, hist)
                luma = float(np.mean(small))
                if prev_hist is not None:
                    bhatt = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
                    if bhatt > 0.34 or abs(luma - prev_luma) > 38.0:
                        high_run.append((idx / fps, bhatt, luma))
                    else:
                        _flush_run()
                prev_hist = hist
                prev_luma = luma
            idx += 1
        _flush_run()
    finally:
        cap.release()
    return cuts


# ---------------------------------------------------------------------------
# 3. Visual Caption Tracker + Motion Curve & Style Extractor
# ---------------------------------------------------------------------------

_OCR_ENGINE: Any = None


def _get_ocr_engine() -> Any:
    global _OCR_ENGINE
    if _OCR_ENGINE is not None:
        return _OCR_ENGINE
    try:
        from rapidocr_onnxruntime import RapidOCR

        _OCR_ENGINE = RapidOCR()
    except Exception:
        _OCR_ENGINE = False
    return _OCR_ENGINE


def _classify_roi_visual_style(
    roi_bgr: np.ndarray,
    full_h: int,
    cy: float,
    font_hint: str = "",
) -> dict[str, Any]:
    """Extract fill hex, inline multi-color highlight hex, stroke, pill box, shadow & size from caption crop."""
    if roi_bgr.size == 0:
        return {
            "primary_hex": "#FFFFFF",
            "highlight_hex": None,
            "border_hex": "#000000",
            "border_width": 50.0,
            "bg_hex": None,
            "shadow_alpha": 0.55,
            "size": 8.2,
            "y_pos": round(max(-0.9, min(0.9, 1.0 - 2.0 * (cy / max(1, full_h)))), 2),
        }

    rh, rw = roi_bgr.shape[:2]
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    # Bright text glyphs vs dark stroke / box backdrop
    thresh_val = max(145, int(np.percentile(gray, 78)))
    fg_mask = gray >= thresh_val
    if int(np.sum(fg_mask)) < max(8, rh * rw * 0.03):
        # Fallback Otsu in case dark text on light pill
        otsu_v, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        fg_mask = (bw > 0) if np.mean(gray[bw > 0]) > np.mean(gray[bw == 0]) else (bw == 0)

    fg_bgr = roi_bgr[fg_mask]
    primary_hex = "#FFFFFF"
    highlight_hex = None
    if len(fg_bgr) >= 6:
        # Quantize roughly to find primary vs secondary inline highlight color
        fg_rgb = fg_bgr[:, ::-1].astype(np.float32)
        sat = np.max(fg_rgb, axis=1) - np.min(fg_rgb, axis=1)
        white_pts = fg_rgb[sat < 42]
        chroma_pts = fg_rgb[sat >= 42]
        if len(white_pts) > len(fg_rgb) * 0.35 and len(chroma_pts) > len(fg_rgb) * 0.10:
            med_w = np.median(white_pts, axis=0)
            med_c = np.median(chroma_pts, axis=0)
            primary_hex = _rgb_to_hex(*med_w)
            highlight_hex = _rgb_to_hex(*med_c)
        else:
            med = np.median(fg_rgb, axis=0)
            primary_hex = _rgb_to_hex(*med)

    # Stroke detection: immediate 2px ring around foreground glyphs
    kernel = np.ones((3, 3), np.uint8)
    dil = cv2.dilate(fg_mask.astype(np.uint8), kernel, iterations=1) > 0
    ring_mask = dil & (~fg_mask)
    border_hex = None
    border_width = 0.0
    if np.any(ring_mask):
        ring_luma = float(np.median(gray[ring_mask]))
        if ring_luma < 65:
            ring_rgb = np.median(roi_bgr[ring_mask][:, ::-1], axis=0)
            border_hex = _rgb_to_hex(*ring_rgb)
            border_width = 52.0

    # Outer glow halo detection: chromatic aura extending 1..8px outside bright glyph cores
    glow_hex = None
    glow_diffuse = 0.0
    roi_f = roi_bgr[:, :, ::-1].astype(np.float32)
    roi_sat = np.max(roi_f, axis=2) - np.min(roi_f, axis=2)
    white_core = (gray >= 225) & (roi_sat < 55.0)
    base_core = white_core if int(np.sum(white_core)) >= max(12, int(np.sum(fg_mask) * 0.25)) else fg_mask
    dil_outer = cv2.dilate(base_core.astype(np.uint8), np.ones((9, 9), np.uint8), iterations=2) > 0
    halo_mask = dil_outer & (~base_core)
    core_area = max(1, int(np.sum(base_core)))
    if int(np.sum(halo_mask)) >= 12:
        halo_rgb = roi_f[halo_mask]
        halo_sat = np.max(halo_rgb, axis=1) - np.min(halo_rgb, axis=1)
        halo_bright = np.mean(halo_rgb, axis=1)
        vivid = halo_rgb[(halo_sat >= 42.0) & (halo_bright >= 65.0)]
        if len(vivid) >= max(18, int(core_area * 0.05)):
            glow_hex = _rgb_to_hex(*np.median(vivid, axis=0))
            glow_diffuse = 54.0

    # Backdrop pill box detection: check outer border pixels of ROI for uniform solid color
    border_px = np.concatenate([roi_bgr[0, :], roi_bgr[-1, :], roi_bgr[:, 0], roi_bgr[:, -1]], axis=0)
    bg_hex = None
    if len(border_px) >= 8:
        std_rgb = float(np.mean(np.std(border_px.astype(np.float32), axis=0)))
        med_bg = np.median(border_px[:, ::-1], axis=0)
        if std_rgb < 14.0 and np.mean(med_bg) < 75.0:
            bg_hex = _rgb_to_hex(*med_bg)

    capcut_sz = round(max(5.5, min(13.5, (rh / max(1.0, float(full_h))) * 115.0)), 1)
    y_norm = round(max(-0.90, min(0.90, 1.0 - 2.0 * (cy / max(1.0, float(full_h))))), 2)
    return {
        "primary_hex": primary_hex,
        "highlight_hex": highlight_hex,
        "border_hex": border_hex,
        "border_width": border_width,
        "glow_hex": glow_hex,
        "glow_diffuse": glow_diffuse,
        "bg_hex": bg_hex,
        "shadow_alpha": 0.55 if border_hex or bg_hex else 0.70,
        "size": capcut_sz,
        "y_pos": y_norm,
    }


def _rdp_simplify(pts: list[tuple[float, float]], eps: float) -> list[tuple[float, float]]:
    """Ramer-Douglas-Peucker polyline simplification keeping exact curve extrema."""
    if len(pts) <= 2:
        return list(pts)
    x1, y1 = pts[0]
    x2, y2 = pts[-1]
    dx = x2 - x1
    dy = y2 - y1
    denom = math.hypot(dx, dy)
    max_d = -1.0
    max_idx = 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = math.hypot(px - x1, py - y1) if denom < 1e-9 else abs(dy * px - dx * py + x2 * y1 - y2 * x1) / denom
        if d > max_d:
            max_d = d
            max_idx = i
    if max_d > eps:
        left = _rdp_simplify(pts[: max_idx + 1], eps)
        right = _rdp_simplify(pts[max_idx:], eps)
        return left[:-1] + right
    return [pts[0], pts[-1]]


def _extract_raw_keyframes(samples: list[dict[str, Any]], frame_w: int, frame_h: int) -> dict[str, Any]:
    """Extract RDP-simplified normalized [0..1 time] raw curves for exact CapCut keyframe cloning."""
    if len(samples) < 2:
        return {}
    t0 = samples[0]["t"]
    t_span = max(0.05, samples[-1]["t"] - t0)
    mid_lo = len(samples) // 4
    mid_hi = max(mid_lo + 1, (len(samples) * 3) // 4)
    w_settle = max(4.0, float(np.median([s["w"] for s in samples[mid_lo:mid_hi]])))
    h_settle = max(4.0, float(np.median([s["h"] for s in samples[mid_lo:mid_hi]])))
    cx_settle = float(np.median([s["cx"] for s in samples[mid_lo:mid_hi]]))
    cy_settle = float(np.median([s["cy"] for s in samples[mid_lo:mid_hi]]))
    luma_settle = max(40.0, float(np.median([s.get("luma", 220.0) for s in samples[mid_lo:mid_hi]])))

    sx_pts: list[tuple[float, float]] = []
    sy_pts: list[tuple[float, float]] = []
    px_pts: list[tuple[float, float]] = []
    py_pts: list[tuple[float, float]] = []
    rot_pts: list[tuple[float, float]] = []
    alp_pts: list[tuple[float, float]] = []

    for s in samples:
        tn = round(max(0.0, min(1.0, (s["t"] - t0) / t_span)), 4)
        sx = round(max(0.15, min(2.2, float(s["w"]) / w_settle)), 3)
        sy = round(max(0.15, min(2.2, float(s["h"]) / h_settle)), 3)
        dx = round((float(s["cx"]) - cx_settle) / max(1.0, float(frame_w) * 0.5), 4)
        dy = round((cy_settle - float(s["cy"])) / max(1.0, float(frame_h) * 0.5), 4)
        rot = round(max(-45.0, min(45.0, float(s.get("rot_deg", 0.0)))), 2)
        alp = round(max(0.08, min(1.0, float(s.get("luma", luma_settle)) / luma_settle)), 3)
        sx_pts.append((tn, sx))
        sy_pts.append((tn, sy))
        px_pts.append((tn, dx))
        py_pts.append((tn, dy))
        rot_pts.append((tn, rot))
        alp_pts.append((tn, alp))

    def _pack(pts: list[tuple[float, float]], eps: float, round_v: int = 3) -> list[list[float]]:
        simp = _rdp_simplify(pts, eps)[:14]
        return [[round(t, 4), round(v, round_v)] for t, v in simp]

    return {
        "scale_x": _pack(sx_pts, 0.025, 3),
        "scale_y": _pack(sy_pts, 0.025, 3),
        "pos_x": _pack(px_pts, 0.012, 4),
        "pos_y": _pack(py_pts, 0.012, 4),
        "rotation": _pack(rot_pts, 0.9, 2),
        "alpha": _pack(alp_pts, 0.05, 3),
        "duration_ms": int(round(t_span * 1000.0)),
    }


def _fit_caption_motion(samples: list[dict[str, Any]], frame_w: int, frame_h: int) -> dict[str, Any]:
    """Fit animation type (pop-in/snap-in/slam-in/rise-in/slide-in/scale-in/fade-in) & exact ms curves."""
    if len(samples) < 2:
        return {"kf_anim": "pop-in", "enter_ms": 140, "overshoot_ratio": 1.08, "settle_ms": 220, "exit_ms": 0, "ease_profile": "Snap Out (Smooth Settle)", "raw_keyframes": {}}

    t0 = samples[0]["t"]
    heights = [s["h"] for s in samples]
    cxs = [s["cx"] for s in samples]
    cys = [s["cy"] for s in samples]

    mid_lo = len(heights) // 4
    mid_hi = max(mid_lo + 1, (len(heights) * 3) // 4)
    h_settle = float(np.median(heights[mid_lo:mid_hi]))
    h_0 = float(heights[0])
    h_peak = float(max(heights[: min(len(heights), 8)]))
    peak_idx = heights[: min(len(heights), 8)].index(h_peak)

    overshoot = round(h_peak / max(h_settle, 1.0), 3)
    enter_ms = max(60, min(420, int(round((samples[peak_idx]["t"] - t0) * 1000.0)) or 130))
    dy = (cys[0] - float(np.median(cys[mid_lo:mid_hi]))) / max(1.0, float(frame_h))
    dx = (cxs[0] - float(np.median(cxs[mid_lo:mid_hi]))) / max(1.0, float(frame_w))

    if overshoot >= 1.05 and h_0 < h_settle * 0.94:
        kf_anim = "pop-in"
        ease = "Snap Out (Smooth Settle)"
    elif h_0 > h_settle * 1.09:
        kf_anim = "slam-in" if abs(dy) > 0.014 else "snap-in"
        ease = "Whip (Steep Snappy)"
    elif abs(dy) > 0.018:
        kf_anim = "rise-in"
        ease = "Snap Out (Smooth Settle)"
    elif abs(dx) > 0.022:
        kf_anim = "slide-in"
        ease = "Snap Out (Smooth Settle)"
    elif h_0 < h_settle * 0.92:
        kf_anim = "scale-in"
        ease = "Ease In-Out"
    else:
        kf_anim = "fade-in"
        ease = "Ease In-Out"

    exit_drop = heights[-1] < h_settle * 0.90
    raw_kfs = _extract_raw_keyframes(samples, frame_w, frame_h)
    return {
        "kf_anim": kf_anim,
        "enter_ms": enter_ms,
        "overshoot_ratio": overshoot,
        "settle_ms": min(450, enter_ms + 90),
        "exit_ms": 120 if exit_drop else 0,
        "ease_profile": ease,
        "raw_keyframes": raw_kfs,
    }


def _detect_face_box(frame_bgr: np.ndarray, cascade: Any) -> tuple[int, int, int, int] | None:
    if cascade is None:
        return None
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    faces = cascade.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(36, 36))
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda r: int(r[2]) * int(r[3]))
    return int(x), int(y), int(w), int(h)


def _infer_font_choice(style_info: dict[str, Any], words_per_line: int) -> tuple[str, str]:
    if style_info.get("bg_hex"):
        return "Inter.ttf", "CleanPillSans"
    if style_info.get("border_width", 0.0) >= 48.0 and words_per_line <= 3:
        return "Anton-Regular.ttf", "HeavyCondensed"
    if style_info.get("border_width", 0.0) == 0.0:
        return "PlayfairDisplay-Italic.ttf", "EditorialSerif"
    return "Montserrat-Bold.otf", "ModernGeometric"


def analyze_reference_video(
    video_path: Path,
    *,
    preset_name: str | None = None,
    sample_fps: float = 10.0,
    frame_step: int | None = None,
    refine_full_fps: bool = True,
) -> dict[str, Any]:
    """Perform deep multimodal analysis of a reference video -> reusable CapCut Stylesheet dict.

    Set `frame_step=1` to scan literally every single native frame, or choose `sample_fps`
    (`1.0`, `12.0`, `24.0`, etc.) with `refine_full_fps=True` to refine caption entrances/exits at 1-frame fidelity.
    """
    vpath = Path(video_path)
    if not vpath.exists():
        raise FileNotFoundError(f"Reference video not found: {vpath}")

    cap = cv2.VideoCapture(str(vpath))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open reference video: {vpath}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1080)
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1920)
    dur_sec = round(total_frames / max(fps, 1.0), 3) if total_frames > 0 else 0.0

    spectral_idx = _load_sfx_spectral_index()
    pcm = _decode_pcm_16k(vpath)
    if dur_sec <= 0.0 and len(pcm) > 0:
        dur_sec = round(len(pcm) / 16000.0, 3)

    sfx_transients = _detect_audio_transients(pcm, spectral_idx)
    cuts = _detect_cuts_and_transitions(vpath)
    ocr = _get_ocr_engine()

    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(str(cascade_path)) if cascade_path.exists() else None
    try:
        from body_tracker import _init_mp_landmarkers
        mp_mod, _flm, hand_lm, _plm = _init_mp_landmarkers()
    except Exception:
        mp_mod, hand_lm = None, None

    # Sample frames at user-requested precision (frame_step=1 -> every single frame)
    if frame_step is not None and int(frame_step) >= 1:
        eff_step = int(frame_step)
    else:
        eff_step = max(1, int(round(fps / max(1.0, min(60.0, float(sample_fps))))))
    scan_label = "Every 1 Frame" if eff_step == 1 else f"{round(fps / eff_step, 1)} FPS (step={eff_step})"
    raw_caption_frames: list[dict[str, Any]] = []
    f_idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            if f_idx % eff_step == 0:
                t_sec = f_idx / max(fps, 1.0)
                det_text = ""
                det_box: tuple[int, int, int, int] | None = None
                det_rot = 0.0
                if ocr and ocr is not False:
                    res, _ = ocr(frame)
                    if res:
                        # Prefer prominent lower-middle or wide headline text bands
                        scored: list[tuple[float, str, tuple[int, int, int, int], float]] = []
                        for poly, txt, conf in res:
                            clean_t = " ".join(str(txt).split()).strip()
                            if float(conf) < 0.52 or len(clean_t) < 2:
                                continue
                            xs = [float(p[0]) for p in poly]
                            ys = [float(p[1]) for p in poly]
                            x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
                            bh = max(4, y1 - y0)
                            if bh < frame_h * 0.022:
                                continue
                            ang = math.degrees(math.atan2(float(poly[1][1]) - float(poly[0][1]), float(poly[1][0]) - float(poly[0][0])))
                            ang = ((ang + 180.0) % 360.0) - 180.0
                            score = bh * (1.25 if (frame_h * 0.15 < y0 < frame_h * 0.90) else 0.8)
                            scored.append((score, clean_t, (x0, y0, x1, y1), ang))
                        if scored:
                            scored.sort(key=lambda s: -s[0])
                            _, det_text, det_box, det_rot = scored[0]
                if det_box is not None and det_text:
                    x0, y0, x1, y1 = det_box
                    pad = 12
                    roi = frame[max(0, y0 - pad) : min(frame_h, y1 + pad), max(0, x0 - pad) : min(frame_w, x1 + pad)]
                    roi_luma = float(np.percentile(cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY), 88)) if roi.size > 0 else 220.0
                    face_box = _detect_face_box(frame, cascade)
                    hand_pt: tuple[float, float] | None = None
                    if hand_lm is not None and mp_mod is not None:
                        try:
                            rgb_f = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                            h_res = hand_lm.detect(mp_mod.Image(image_format=mp_mod.ImageFormat.SRGB, data=rgb_f))
                            if h_res.hand_landmarks:
                                bh = min(h_res.hand_landmarks, key=lambda hl: hl[8].y)
                                hand_pt = (bh[8].x * frame_w, bh[8].y * frame_h)
                        except Exception:
                            hand_pt = None
                    raw_caption_frames.append(
                        {
                            "f": f_idx,
                            "t": round(t_sec, 4),
                            "text": det_text,
                            "norm": re.sub(r"[^a-z0-9]+", "", det_text.lower()),
                            "x0": x0,
                            "y0": y0,
                            "x1": x1,
                            "y1": y1,
                            "w": max(4, x1 - x0),
                            "h": max(4, y1 - y0),
                            "cx": 0.5 * (x0 + x1),
                            "cy": 0.5 * (y0 + y1),
                            "rot_deg": det_rot if abs(det_rot) <= 45.0 else 0.0,
                            "luma": roi_luma,
                            "roi": roi,
                            "face": face_box,
                            "hand_pt": hand_pt,
                        }
                    )
            f_idx += 1
    finally:
        cap.release()
        if hand_lm is not None:
            try:
                hand_lm.close()
            except Exception:
                pass

    # Cluster consecutive caption frames into distinct Caption Events
    events: list[list[dict[str, Any]]] = []
    max_gap_sec = max(0.28, (eff_step / max(fps, 1.0)) * 2.2)
    for item in raw_caption_frames:
        if (
            events
            and item["t"] - events[-1][-1]["t"] <= max_gap_sec
            and (
                item["norm"] == events[-1][-1]["norm"]
                or item["norm"] in events[-1][-1]["norm"]
                or events[-1][-1]["norm"] in item["norm"]
            )
        ):
            events[-1].append(item)
        else:
            events.append([item])

    # Pass 2: Full-FPS 1-frame window refinement around caption entrances & exits when macro scanning was used
    if refine_full_fps and eff_step > 1 and events and ocr and ocr is not False:
        cap2 = cv2.VideoCapture(str(vpath))
        if cap2.isOpened():
            try:
                pad_f = max(4, int(round(fps * 0.25)))
                for ev in events[:10]:
                    f_lo = max(0, int(ev[0]["f"]) - pad_f)
                    f_hi = min(max(0, total_frames - 1), int(ev[-1]["f"]) + max(2, eff_step))
                    # Focus refinement on entrance + early settle + exit frames
                    ref_indices = set(range(f_lo, min(f_hi + 1, int(ev[0]["f"]) + pad_f * 2)))
                    if len(ev) > 1:
                        ref_indices.update(range(max(f_lo, int(ev[-1]["f"]) - pad_f // 2), f_hi + 1))
                    bx0 = max(0, min(s["x0"] for s in ev) - 70)
                    by0 = max(0, min(s["y0"] for s in ev) - 70)
                    bx1 = min(frame_w, max(s["x1"] for s in ev) + 70)
                    by1 = min(frame_h, max(s["y1"] for s in ev) + 70)
                    seen_f = {int(s["f"]) for s in ev}
                    for rf in sorted(ref_indices):
                        if rf in seen_f:
                            continue
                        cap2.set(cv2.CAP_PROP_POS_FRAMES, rf)
                        ok2, frm2 = cap2.read()
                        if not ok2 or frm2 is None:
                            continue
                        crop = frm2[by0:by1, bx0:bx1]
                        if crop.size == 0:
                            continue
                        res2, _ = ocr(crop)
                        if not res2:
                            continue
                        best2 = max(res2, key=lambda r: max(p[1] for p in r[0]) - min(p[1] for p in r[0]))
                        poly2, txt2, conf2 = best2
                        if float(conf2) < 0.48:
                            continue
                        norm2 = re.sub(r"[^a-z0-9]+", "", str(txt2).lower())
                        if not norm2 or (norm2 != ev[0]["norm"] and norm2 not in ev[0]["norm"] and ev[0]["norm"] not in norm2):
                            continue
                        xs2 = [bx0 + float(p[0]) for p in poly2]
                        ys2 = [by0 + float(p[1]) for p in poly2]
                        nx0, ny0, nx1, ny1 = int(min(xs2)), int(min(ys2)), int(max(xs2)), int(max(ys2))
                        ang2 = math.degrees(math.atan2(float(poly2[1][1]) - float(poly2[0][1]), float(poly2[1][0]) - float(poly2[0][0])))
                        ang2 = ((ang2 + 180.0) % 360.0) - 180.0
                        nroi = frm2[max(0, ny0 - 8) : min(frame_h, ny1 + 8), max(0, nx0 - 8) : min(frame_w, nx1 + 8)]
                        ev.append(
                            {
                                "f": rf,
                                "t": round(rf / max(fps, 1.0), 4),
                                "text": " ".join(str(txt2).split()).strip(),
                                "norm": norm2,
                                "x0": nx0,
                                "y0": ny0,
                                "x1": nx1,
                                "y1": ny1,
                                "w": max(4, nx1 - nx0),
                                "h": max(4, ny1 - ny0),
                                "cx": 0.5 * (nx0 + nx1),
                                "cy": 0.5 * (ny0 + ny1),
                                "rot_deg": ang2 if abs(ang2) <= 45.0 else 0.0,
                                "luma": float(np.percentile(cv2.cvtColor(nroi, cv2.COLOR_BGR2GRAY), 88)) if nroi.size > 0 else 220.0,
                                "roi": nroi,
                                "face": ev[0].get("face"),
                            }
                        )
                    ev.sort(key=lambda s: s["f"])
            finally:
                cap2.release()

    # Summarize visual styles, animation curves, body engagement & SFX locks
    word_counts: list[int] = []
    durs: list[float] = []
    anim_votes: list[str] = []
    ease_votes: list[str] = []
    enter_ms_list: list[int] = []
    overshoot_list: list[float] = []
    sizes: list[float] = []
    y_positions: list[float] = []
    primary_colors: list[str] = []
    highlight_colors: list[str] = []
    border_colors: list[str] = []
    glow_colors: list[str] = []
    glow_diffuses: list[float] = []
    raw_kfs_list: list[dict[str, Any]] = []
    bg_colors: list[str] = []
    body_modes: list[str] = []
    anchor_dxs: list[float] = []
    anchor_dys: list[float] = []
    matched_cap_sfxs: list[str] = []
    lock_offsets_ms: list[int] = []
    observations: list[dict[str, Any]] = []
    per_caption_specs: list[dict[str, Any]] = []

    for ev_frames in events:
        if len(ev_frames) < 1:
            continue
        t_start = ev_frames[0]["t"]
        t_end = ev_frames[-1]["t"] + (1.0 / max(4.0, sample_fps))
        best_frame = ev_frames[len(ev_frames) // 2]
        motion = _fit_caption_motion(ev_frames, frame_w, frame_h)
        vis = _classify_roi_visual_style(best_frame["roi"], frame_h, best_frame["cy"])

        words = best_frame["text"].split()
        word_counts.append(len(words))
        durs.append(round(max(0.25, t_end - t_start), 2))
        anim_votes.append(motion["kf_anim"])
        ease_votes.append(motion["ease_profile"])
        enter_ms_list.append(motion["enter_ms"])
        overshoot_list.append(motion["overshoot_ratio"])
        if motion.get("raw_keyframes"):
            raw_kfs_list.append(motion["raw_keyframes"])
        sizes.append(vis["size"])
        y_positions.append(vis["y_pos"])
        primary_colors.append(vis["primary_hex"])
        if vis["highlight_hex"]:
            highlight_colors.append(vis["highlight_hex"])
        if vis["border_hex"]:
            border_colors.append(vis["border_hex"])
        if vis.get("glow_hex"):
            glow_colors.append(vis["glow_hex"])
            glow_diffuses.append(float(vis.get("glow_diffuse", 52.0)))
        if vis["bg_hex"]:
            bg_colors.append(vis["bg_hex"])

        # Spatial Perspective Engagement: hand / face crown / mouth / side / torso / empty_space
        fb = best_frame.get("face")
        hp0 = ev_frames[0].get("hand_pt") or best_frame.get("hand_pt")
        bmode = "empty_space"
        if hp0 is not None and math.hypot(ev_frames[0]["cx"] - hp0[0], ev_frames[0]["cy"] - hp0[1]) <= frame_w * 0.22:
            bmode = "hand_origin"
        elif fb is not None:
            fx, fy, fw, fh = fb
            fcx = fx + fw * 0.5
            fcy = fy + fh * 0.5
            cy = best_frame["cy"]
            cx = best_frame["cx"]
            anchor_dxs.append((cx - fcx) / max(1.0, float(frame_w)))
            anchor_dys.append((cy - fcy) / max(1.0, float(frame_h)))
            if best_frame["y1"] <= fy + fh * 0.12:
                bmode = "head_arc" if abs(cx - fcx) > fw * 0.25 else "above_head"
            elif fy + fh * 0.45 <= cy <= fy + fh * 1.15 and abs(cx - fcx) < fw * 0.85:
                bmode = "mouth_origin"
            elif fy <= cy <= fy + fh and abs(cx - fcx) > fw * 0.65:
                bmode = "face_side"
            elif cy > fy + fh * 1.15 and abs(cx - fcx) < fw * 0.72 and best_frame["y1"] < frame_h * 0.78:
                bmode = "chest_torso"
        body_modes.append(bmode)

        # Match closest audio transient SFX locked to caption appearance
        near_sfx = min(sfx_transients, key=lambda s: abs(s["time_sec"] - t_start), default=None)
        sfx_match = ""
        if near_sfx and abs(near_sfx["time_sec"] - t_start) <= 0.22:
            sfx_match = near_sfx["matched_sfx"]
            matched_cap_sfxs.append(sfx_match)
            lock_offsets_ms.append(int(round((near_sfx["time_sec"] - t_start) * 1000.0)))

        per_caption_specs.append(
            {
                "start_sec": round(t_start, 2),
                "end_sec": round(t_end, 2),
                "text": best_frame["text"][:80],
                "words": len(words),
                "size": float(vis["size"]),
                "y_pos": float(vis["y_pos"]),
                "primary_color_hex": str(vis["primary_hex"]),
                "highlight_color_hex": str(vis.get("highlight_hex") or ""),
                "border_color_hex": str(vis.get("border_hex") or ""),
                "glow_color_hex": str(vis.get("glow_hex") or ""),
                "bg_color_hex": str(vis.get("bg_hex") or ""),
                "kf_anim": str(motion["kf_anim"]),
                "enter_ms": int(motion["enter_ms"]),
                "overshoot_ratio": float(motion["overshoot_ratio"]),
                "ease_profile": str(motion["ease_profile"]),
                "body_mode": bmode,
                "has_face": fb is not None,
                "matched_sfx": sfx_match,
            }
        )

        observations.append(
            {
                "time_sec": round(t_start, 2),
                "end_sec": round(t_end, 2),
                "kind": "Caption",
                "text": best_frame["text"][:48],
                "curve": f"{motion['kf_anim']} ({motion['enter_ms']}ms, {motion['overshoot_ratio']}x)",
                "body_anchor": bmode,
                "matched_sfx": sfx_match or "—",
            }
        )

    # Also match SFX locked to cuts & transitions
    matched_cut_sfxs: list[str] = []
    for c in cuts[:40]:
        near = min(sfx_transients, key=lambda s: abs(s["time_sec"] - c["time_sec"]), default=None)
        sfx_id = near["matched_sfx"] if (near and abs(near["time_sec"] - c["time_sec"]) <= 0.22) else ""
        if sfx_id:
            matched_cut_sfxs.append(sfx_id)
        observations.append(
            {
                "time_sec": c["time_sec"],
                "end_sec": round(c["time_sec"] + c["duration_ms"] / 1000.0, 2),
                "kind": "Cut/Trans",
                "text": f"{c['kind']} ({c['duration_ms']}ms)",
                "curve": c["kind"],
                "body_anchor": "—",
                "matched_sfx": sfx_id or "—",
            }
        )
    observations.sort(key=lambda o: o["time_sec"])

    def _mode(lst: list[Any], default: Any) -> Any:
        return max(set(lst), key=lst.count) if lst else default

    words_per_line = max(1, min(8, int(round(np.median(word_counts))))) if word_counts else 3
    dom_primary = _mode(primary_colors, "#FFFFFF")
    dom_hl = _mode(highlight_colors, "#FFD60A")
    dom_border = _mode(border_colors, "#000000") if len(border_colors) >= max(1, len(events) // 3) else None
    dom_glow = _mode(glow_colors, "") if len(glow_colors) >= max(1, len(events) // 3) else ""
    dom_glow_diff = round(float(np.median(glow_diffuses)), 1) if glow_diffuses else (52.0 if dom_glow else 0.0)
    rep_raw_kfs = max(raw_kfs_list, key=lambda r: len(r.get("scale_x", [])) + len(r.get("rotation", []))) if raw_kfs_list else {}
    dom_bg = _mode(bg_colors, None)
    rep_style = {"bg_hex": dom_bg, "border_width": 52.0 if dom_border else 0.0}
    font_file, font_cat = _infer_font_choice(rep_style, words_per_line)

    sfx_per_30 = (len(sfx_transients) / max(dur_sec, 1.0)) * 30.0
    if sfx_per_30 < 0.8:
        inferred_tone = "Tender"
    elif sfx_per_30 < 2.2:
        inferred_tone = "Clean"
    elif sfx_per_30 < 3.4:
        inferred_tone = "Casual"
    elif sfx_per_30 < 4.8:
        inferred_tone = "Bold"
    else:
        inferred_tone = "Playful"

    dom_cap_sfx = _mode(matched_cap_sfxs, DEFAULT_SFX_MAP.get("caption_pop", "pop-small-in"))
    dom_cut_sfx = _mode(matched_cut_sfxs, DEFAULT_SFX_MAP.get("transition", "whoosh-fast-soft"))
    palette = []
    for sid in [dom_cap_sfx, dom_cut_sfx, "move-zoom-in"]:
        if sid and sid not in palette:
            palette.append(sid)

    dom_body = _mode(body_modes, "empty_space")
    fallback_body = "empty_space" if dom_body in ("hand_origin", "above_head", "head_arc", "mouth_origin", "face_side", "chest_torso") else "standard_overlay"
    soft_cuts = [c for c in cuts if c["kind"] != "hard_cut"]
    dom_trans = _mode([c["kind"] for c in soft_cuts], "hard_cut")
    avg_tr_ms = int(round(np.mean([c["duration_ms"] for c in soft_cuts]))) if soft_cuts else 0

    name_clean = _safe_ref_name(preset_name or vpath.stem)
    sheet: dict[str, Any] = {
        "schema_version": 3,
        "name": name_clean,
        "source_video": str(vpath.resolve()),
        "analyzed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "duration_sec": dur_sec,
        "resolution": f"{frame_w}x{frame_h}",
        "scan_mode": scan_label,
        "caption_style": {
            "words_per_line": words_per_line,
            "max_dur_sec": round(float(np.median(durs)), 2) if durs else 1.8,
            "word_by_word": words_per_line == 1,
            "inline_word_highlights": bool(highlight_colors) and words_per_line >= 2,
            "font_file": font_file,
            "font_category": font_cat,
            "size": round(float(np.median(sizes)), 1) if sizes else 8.5,
            "y_pos": round(float(np.median(y_positions)), 2) if y_positions else -0.52,
            "primary_color_hex": dom_primary,
            "highlight_color_hex": dom_hl,
            "highlight_scale_mult": 1.18,
            "border_color_hex": dom_border or "",
            "border_width": 52.0 if dom_border else 0.0,
            "glow_color_hex": dom_glow,
            "glow_diffuse": dom_glow_diff,
            "bg_color_hex": dom_bg or "",
            "shadow_alpha": 0.55,
            "kf_anim": _mode(anim_votes, "pop-in"),
            "enter_ms": int(round(np.median(enter_ms_list))) if enter_ms_list else 140,
            "overshoot_ratio": round(float(np.median(overshoot_list)), 3) if overshoot_list else 1.08,
            "ease_profile": _mode(ease_votes, "Snap Out (Smooth Settle)"),
            "raw_keyframes": rep_raw_kfs,
        },
        "body_engagement": {
            "mode": dom_body,
            "fallback_mode": fallback_body,
            "anchor_offset_x": round(float(np.median(anchor_dxs)), 3) if anchor_dxs else 0.0,
            "anchor_offset_y": round(float(np.median(anchor_dys)), 3) if anchor_dys else 0.0,
            "tracked_frames_count": len(anchor_dxs),
        },
        "sfx_rules": {
            "tone": inferred_tone,
            "palette": palette,
            "caption_enter_sfx": dom_cap_sfx,
            "caption_highlight_sfx": dom_cap_sfx if dom_cap_sfx else "click-tap-soft",
            "transition_sfx": dom_cut_sfx,
            "zoom_sfx": "move-zoom-in",
            "lock_offset_ms": int(round(np.median(lock_offsets_ms))) if lock_offsets_ms else 0,
            "caption_sfx_rate": round(len(matched_cap_sfxs) / max(1, len(events)), 2),
        },
        "transition_rules": {
            "cuts_per_min": round((len(cuts) / max(dur_sec, 1.0)) * 60.0, 1),
            "dominant_type": dom_trans,
            "avg_transition_ms": avg_tr_ms,
        },
        "observations": observations[:120],
    }
    try:
        import capcut_catalog as cat
        bundle = cat.recommend_capcut_bundle_from_stylesheet(sheet)
        sheet["caption_style"].setdefault("native_intro", bundle.get("native_intro", "(None)"))
        sheet["caption_style"].setdefault("native_outro", bundle.get("native_outro", "(None)"))
        sheet["caption_style"].setdefault("native_loop", bundle.get("native_loop", "(None)"))
        sheet["capcut_native_effects"] = {
            "character_effect": bundle.get("character_effect"),
            "scene_effect": bundle.get("scene_effect"),
            "filter": bundle.get("filter"),
            "rationale": bundle.get("rationale", ""),
        }
    except Exception:
        pass
    sheet["master_preset"] = build_master_reel_preset(sheet, caption_events=per_caption_specs)
    return sheet


def fuse_reference_styles(
    motion_sheet: dict[str, Any],
    color_font_sheet: dict[str, Any],
    sfx_trans_sheet: dict[str, Any] | None = None,
    *,
    name: str | None = None,
) -> dict[str, Any]:
    """Fuse 2 or 3 saved Reference Stylesheets cleanly:
      - Motion, timing curves, words/line, native anims & body-tracking from `motion_sheet`
      - Fonts, colors, stroke, backdrop pill, size & Y-position from `color_font_sheet`
      - SFX palette, tone, lock offset & transition pacing from `sfx_trans_sheet` (or `color_font_sheet`)
    """
    m_cs = dict(motion_sheet.get("caption_style") or {})
    c_cs = dict(color_font_sheet.get("caption_style") or {})
    sfx_src = sfx_trans_sheet or color_font_sheet
    s_rules = dict(sfx_src.get("sfx_rules") or {})
    tr_rules = dict(sfx_src.get("transition_rules") or {})
    body_eng = dict(motion_sheet.get("body_engagement") or {})

    fused_cs = {
        "words_per_line": m_cs.get("words_per_line", 3),
        "max_dur_sec": m_cs.get("max_dur_sec", 1.8),
        "word_by_word": m_cs.get("word_by_word", False),
        "inline_word_highlights": c_cs.get("inline_word_highlights", m_cs.get("inline_word_highlights", True)),
        "font_file": c_cs.get("font_file", "Anton-Regular.ttf"),
        "font_category": c_cs.get("font_category", "Custom"),
        "size": c_cs.get("size", 8.5),
        "y_pos": c_cs.get("y_pos", -0.52),
        "primary_color_hex": c_cs.get("primary_color_hex", "#FFFFFF"),
        "highlight_color_hex": c_cs.get("highlight_color_hex", "#FFD60A"),
        "highlight_scale_mult": c_cs.get("highlight_scale_mult", 1.18),
        "border_color_hex": c_cs.get("border_color_hex", "#000000"),
        "border_width": c_cs.get("border_width", 52.0),
        "glow_color_hex": c_cs.get("glow_color_hex", ""),
        "glow_diffuse": c_cs.get("glow_diffuse", 52.0 if c_cs.get("glow_color_hex") else 0.0),
        "bg_color_hex": c_cs.get("bg_color_hex", ""),
        "shadow_alpha": c_cs.get("shadow_alpha", 0.55),
        "kf_anim": m_cs.get("kf_anim", "pop-in"),
        "enter_ms": m_cs.get("enter_ms", 140),
        "overshoot_ratio": m_cs.get("overshoot_ratio", 1.10),
        "ease_profile": m_cs.get("ease_profile", "Snap Out (Smooth Settle)"),
        "raw_keyframes": m_cs.get("raw_keyframes", {}),
        "native_intro": m_cs.get("native_intro", "(None)"),
        "native_outro": m_cs.get("native_outro", "(None)"),
        "native_loop": m_cs.get("native_loop", "(None)"),
    }

    m_name = str(motion_sheet.get("name") or "RefA")
    c_name = str(color_font_sheet.get("name") or "RefB")
    s_name = str(sfx_src.get("name") or "RefC")
    fused_name = _safe_ref_name(name or f"Fusion_{m_name[:8]}_{c_name[:8]}")

    return {
        "schema_version": 2,
        "name": fused_name,
        "source_video": f"fused:{m_name}+{c_name}+{s_name}",
        "analyzed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "duration_sec": max(float(motion_sheet.get("duration_sec", 0.0)), float(color_font_sheet.get("duration_sec", 0.0))),
        "resolution": color_font_sheet.get("resolution") or motion_sheet.get("resolution") or "1080x1920",
        "fused_from": {"motion": m_name, "color_font": c_name, "sfx_cuts": s_name},
        "caption_style": fused_cs,
        "body_engagement": body_eng,
        "sfx_rules": s_rules,
        "transition_rules": tr_rules,
        "observations": [
            {
                "time_sec": 0.0,
                "end_sec": 0.0,
                "kind": "Fusion",
                "text": f"Motion={m_name} | Colors/Font={c_name} | SFX={s_name}",
                "curve": f"{fused_cs['kf_anim']} ({fused_cs['enter_ms']}ms)",
                "body_anchor": str(body_eng.get("mode", "standard_overlay")),
                "matched_sfx": str(s_rules.get("caption_enter_sfx", "pop-small-in")),
            }
        ],
    }


def export_antigravity_vision_pack(
    video_path: Path,
    sheet: dict[str, Any],
    out_dir: Path | None = None,
) -> Path:
    """Export an Antigravity Vision Pack for deep multimodal inspection + asset generation in chat.

    Produces:
      - `storyboard_grid.png`   (annotated 3x4 timestamped contact sheet of caption & cut keyframes)
      - `caption_crops/`        (crisp zoomed crops around each key caption appearance)
      - `stylesheet.ref.json`   (editable CapCut Stylesheet schema)
      - `ANTIGRAVITY_BRIEF.md`  (drop-in prompt telling Antigravity how to refine curves/glow/SFX & generate overlays)
    """
    vpath = Path(video_path)
    name = _safe_ref_name(str(sheet.get("name") or (vpath.stem if vpath.exists() else "VisionPack")))
    pack_dir = Path(out_dir) if out_dir else (REFERENCES_DIR / f"{name}_vision_pack")
    crops_dir = pack_dir / "caption_crops"
    pack_dir.mkdir(parents=True, exist_ok=True)
    crops_dir.mkdir(parents=True, exist_ok=True)

    # Save clean stylesheet JSON
    ref_json_path = pack_dir / "stylesheet.ref.json"
    ref_json_path.write_text(json.dumps(sheet, indent=2), encoding="utf-8")

    # Gather up to 12 target timestamps: caption observations first, then cuts, then even spacing
    obs = [o for o in (sheet.get("observations") or []) if o.get("kind") == "Caption"]
    dur = max(0.5, float(sheet.get("duration_sec") or 5.0))
    target_times: list[tuple[float, str]] = []
    for i, o in enumerate(obs[:9]):
        t_mid = min(dur - 0.05, max(0.0, float(o.get("time_sec", 0.0)) + 0.14))
        target_times.append((t_mid, f"#{i+1} {o.get('text', '')[:18]}"))
    while len(target_times) < 9:
        frac = (len(target_times) + 0.5) / 9.0
        target_times.append((round(frac * dur, 2), f"Sample {frac*dur:.2f}s"))

    tiles: list[np.ndarray] = []
    tile_w, tile_h = 360, 480
    if vpath.exists():
        cap = cv2.VideoCapture(str(vpath))
        if cap.isOpened():
            try:
                fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
                total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                for idx, (t_sec, label) in enumerate(target_times[:9]):
                    f_num = max(0, min(max(0, total_f - 1), int(round(t_sec * fps)))) if total_f > 0 else int(round(t_sec * fps))
                    cap.set(cv2.CAP_PROP_POS_FRAMES, f_num)
                    ok, frm = cap.read()
                    if not ok or frm is None:
                        tile = np.full((tile_h, tile_w, 3), 24, dtype=np.uint8)
                    else:
                        fh, fw = frm.shape[:2]
                        scale = min(tile_w / max(1, fw), tile_h / max(1, fh))
                        nw, nh = max(1, int(fw * scale)), max(1, int(fh * scale))
                        resized = cv2.resize(frm, (nw, nh), interpolation=cv2.INTER_AREA)
                        tile = np.full((tile_h, tile_w, 3), 18, dtype=np.uint8)
                        xo = (tile_w - nw) // 2
                        yo = (tile_h - nh) // 2
                        tile[yo : yo + nh, xo : xo + nw] = resized
                        if idx < 6:
                            cv2.imwrite(str(crops_dir / f"frame_{idx+1:02d}_{t_sec:.2f}s.png"), frm)
                    cv2.rectangle(tile, (0, 0), (tile_w, 32), (12, 12, 16), -1)
                    cv2.putText(tile, f"{t_sec:.2f}s | {label}"[:34], (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 220, 80), 1, cv2.LINE_AA)
                    tiles.append(tile)
            finally:
                cap.release()

    if not tiles:
        tiles = [np.full((tile_h, tile_w, 3), 24, dtype=np.uint8) for _ in range(9)]

    while len(tiles) < 9:
        tiles.append(np.full((tile_h, tile_w, 3), 24, dtype=np.uint8))

    rows = [np.hstack(tiles[r * 3 : r * 3 + 3]) for r in range(3)]
    grid = np.vstack(rows)
    grid_path = pack_dir / "storyboard_grid.png"
    cv2.imwrite(str(grid_path), grid)

    cs = sheet.get("caption_style") or {}
    brief_md = f"""# Antigravity Reference Vision Pack — `{name}`

Drop this folder (or `storyboard_grid.png` + `stylesheet.ref.json` + the source video) to **Antigravity** in chat to inspect the exact visual styling, motion nuance, custom graphics, and CapCut parameters.

## Attached Assets
- **Storyboard Contact Sheet:** `{grid_path}`
- **Full-Resolution Keyframes (`caption_crops/`):** `{crops_dir}`
- **Initial Machine Stylesheet (`.ref.json`):** `{ref_json_path}`
- **Source Reference Video:** `{sheet.get('source_video', str(vpath))}`

## Current Auto-Detected Parameters ({sheet.get('scan_mode', 'standard')})
- **Font:** `{cs.get('font_file')}` (size `{cs.get('size')}`, y_pos `{cs.get('y_pos')}`)
- **Colors & Glow:** primary `{cs.get('primary_color_hex')}`, highlight `{cs.get('highlight_color_hex')}`, stroke `{cs.get('border_color_hex')}`, **glow** `{cs.get('glow_color_hex') or 'none'}` (`diffuse={cs.get('glow_diffuse', 0)}`)
- **Motion:** `{cs.get('kf_anim')}` (`enter_ms={cs.get('enter_ms')}`, `overshoot={cs.get('overshoot_ratio')}x`, `ease={cs.get('ease_profile')}`)
- **Body Tracking Mode:** `{sheet.get('body_engagement', {}).get('mode')}`

## What to Ask Antigravity
1. *"Read `{grid_path}` and `{ref_json_path}` — refine exact font vibe, glow hex/diffuse, squash-and-stretch `raw_keyframes`, per-word pacing, and `body_engagement.mode`, then update `stylesheet.ref.json`."*
2. *"Generate matching glassmorphic cards, starbursts, or arrow PNG badges using `image-generator` and add them to my CapCut draft with `add_overlay_image_to_draft` (or via TS Caps -> `+ Image Overlay...`)."*
"""
    (pack_dir / "ANTIGRAVITY_BRIEF.md").write_text(brief_md, encoding="utf-8")
    return pack_dir


# ---------------------------------------------------------------------------
# 4. Direct Reel URL Downloader, Master Reel Preset & Topic Asset Swapper
# ---------------------------------------------------------------------------

_TOPIC_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "you", "your", "are", "was",
    "were", "have", "has", "had", "not", "but", "what", "when", "where", "how", "why",
    "just", "very", "like", "into", "over", "under", "then", "now", "here", "there",
    "about", "will", "would", "could", "should", "can", "all", "one", "two", "more",
}


def download_reference_video(url: str, out_dir: Path | None = None, *, timeout_sec: int = 90) -> Path:
    """Download an Instagram Reel, YouTube Short, TikTok, or direct MP4 URL to a local MP4."""
    u = str(url or "").strip()
    if not u or not (u.startswith("http://") or u.startswith("https://")):
        raise ValueError(f"Enter a valid http(s) Reel or video URL (got {url!r}).")

    target_dir = Path(out_dir) if out_dir is not None else (REFERENCES_DIR / "downloads")
    target_dir.mkdir(parents=True, exist_ok=True)
    import hashlib
    slug = hashlib.sha1(u.encode("utf-8", errors="ignore")).hexdigest()[:12]

    # 1) Prefer yt-dlp (supports Instagram Reels, YouTube Shorts, TikTok, X, Reddit, etc.)
    try:
        import yt_dlp

        out_tmpl = str(target_dir / f"reel_{slug}_%(title).40s.%(ext)s")
        ydl_opts = {
            "outtmpl": out_tmpl,
            "format": "bv*[ext=mp4][height<=1080]+ba[ext=m4a]/b[ext=mp4][height<=1080]/b",
            "merge_output_format": "mp4",
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "socket_timeout": min(30, timeout_sec),
        }
        cookie_file = ROOT / "cookies.txt"
        if cookie_file.is_file():
            ydl_opts["cookiefile"] = str(cookie_file)
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(u, download=True)
            fpath = Path(ydl.prepare_filename(info))
            mp4_cand = fpath.with_suffix(".mp4")
            if mp4_cand.is_file() and mp4_cand.stat().st_size > 4096:
                return mp4_cand
            if fpath.is_file() and fpath.stat().st_size > 4096:
                return fpath
    except ImportError:
        pass
    except Exception as ydl_exc:
        # Fallback to direct HTTP/OG-video fetch below if link is a raw file or open-graph page
        last_err = str(ydl_exc)
    else:
        last_err = ""

    # 2) Direct MP4 download or HTML <meta property="og:video"> extraction
    import urllib.request
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    try:
        with urllib.request.urlopen(req, timeout=min(30, timeout_sec)) as resp:
            ctype = str(resp.headers.get("Content-Type") or "").lower()
            raw = resp.read()
        if "video/" in ctype or u.lower().split("?")[0].endswith((".mp4", ".mov", ".webm", ".m4v")):
            out_p = target_dir / f"reel_{slug}.mp4"
            out_p.write_bytes(raw)
            return out_p
        html = raw.decode("utf-8", errors="ignore")
        m = re.search(r'<meta[^>]+property=["\']og:video(?::secure_url)?["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
        if not m:
            m = re.search(r'"video_url"\s*:\s*"(https:[^"]+)"', html)
        if m:
            vid_url = m.group(1).replace("\\u0026", "&").replace("\\/", "/")
            req2 = urllib.request.Request(vid_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req2, timeout=min(30, timeout_sec)) as r2:
                out_p = target_dir / f"reel_{slug}.mp4"
                out_p.write_bytes(r2.read())
                return out_p
    except Exception as exc:
        raise RuntimeError(f"Failed to download video from {u}: {last_err or exc}") from exc
    raise RuntimeError(f"Could not extract video from {u}. Install/update yt-dlp or paste a public direct video link.")


def _extract_entity_phrase(text: str) -> str:
    """Extract the most topic-like noun/entity phrase from a caption cue."""
    cleaned = re.sub(r"[^A-Za-z0-9\s-]", " ", str(text or "")).strip()
    words = [w for w in cleaned.split() if len(w) >= 3 and w.lower() not in _TOPIC_STOPWORDS]
    if not words:
        return ""
    if len(words) >= 2:
        # Prefer consecutive non-stopword bigram (e.g. "petrol pump", "coffee shop")
        return " ".join(words[:2])
    return words[0]


def build_master_reel_preset(
    sheet: dict[str, Any],
    caption_events: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Break a Reference Stylesheet into one unified Master Reel Preset with sub-styles, motions & swappable topic slots."""
    base_cs = dict(sheet.get("caption_style") or {})
    obs = list(sheet.get("observations") or [])
    events = list(caption_events or [])
    if not events:
        # Reconstruct synthetic caption events from saved observations when called on legacy sheets
        for o in obs:
            if o.get("kind") == "Caption":
                curve = str(o.get("curve") or "pop-in (140ms)")
                kf = curve.split("(")[0].strip() or str(base_cs.get("kf_anim", "pop-in"))
                events.append(
                    {
                        "start_sec": float(o.get("time_sec", 0.0)),
                        "end_sec": float(o.get("end_sec", float(o.get("time_sec", 0.0)) + 1.2)),
                        "text": str(o.get("text") or ""),
                        "size": float(base_cs.get("size", 8.5)),
                        "y_pos": float(base_cs.get("y_pos", -0.52)),
                        "primary_color_hex": str(base_cs.get("primary_color_hex", "#FFFFFF")),
                        "highlight_color_hex": str(base_cs.get("highlight_color_hex", "#FFD60A")),
                        "border_color_hex": str(base_cs.get("border_color_hex", "#000000")),
                        "glow_color_hex": str(base_cs.get("glow_color_hex", "")),
                        "bg_color_hex": str(base_cs.get("bg_color_hex", "")),
                        "kf_anim": kf,
                        "enter_ms": int(base_cs.get("enter_ms", 140)),
                        "overshoot_ratio": float(base_cs.get("overshoot_ratio", 1.10)),
                        "body_mode": str(o.get("body_anchor") or "empty_space"),
                        "has_face": str(o.get("body_anchor") or "") not in ("empty_space", "standard_overlay", "—"),
                        "matched_sfx": str(o.get("matched_sfx") or "").replace("—", ""),
                    }
                )

    # 1) Cluster distinct caption styles inside the reel into named mini-styles ("tiny effects")
    clusters: dict[tuple[Any, ...], dict[str, Any]] = {}
    for idx_e, ev in enumerate(events):
        sz_b = round(float(ev.get("size", 8.5)) / 1.5) * 1.5
        y_b = round(float(ev.get("y_pos", -0.52)) * 4.0) / 4.0
        sig = (
            sz_b,
            y_b,
            str(ev.get("primary_color_hex", "#FFFFFF")).upper(),
            str(ev.get("bg_color_hex", "")).upper(),
            str(ev.get("glow_color_hex", "")).upper(),
            str(ev.get("kf_anim", "pop-in")).lower(),
        )
        grp = clusters.get(sig)
        if grp is None:
            idx_c = len(clusters)
            role = "hook" if idx_e == 0 else ("emphasis" if (ev.get("glow_color_hex") or ev.get("bg_color_hex") or ev.get("overshoot_ratio", 1.0) >= 1.12 or idx_c > 0) else "body")
            role_label = {"hook": "Hook Hero", "emphasis": "Emphasis Pop", "body": "Body Clean"}.get(role, f"Style {idx_c + 1}")
            effects_tags = [str(ev.get("kf_anim", "pop-in"))]
            if ev.get("glow_color_hex"):
                effects_tags.append(f"Glow {ev['glow_color_hex']}")
            if ev.get("bg_color_hex"):
                effects_tags.append(f"Pill {ev['bg_color_hex']}")
            if ev.get("body_mode") and ev["body_mode"] != "empty_space":
                effects_tags.append(str(ev["body_mode"]))
            grp = {
                "style_id": f"substyle_{idx_c + 1}",
                "name": f"{role_label} ({str(ev.get('kf_anim', 'pop-in'))})",
                "role": role,
                "size": round(float(ev.get("size", base_cs.get("size", 8.5))), 1),
                "y_pos": round(float(ev.get("y_pos", base_cs.get("y_pos", -0.52))), 2),
                "primary_color_hex": str(ev.get("primary_color_hex", "#FFFFFF")),
                "highlight_color_hex": str(ev.get("highlight_color_hex") or base_cs.get("highlight_color_hex", "#FFD60A")),
                "border_color_hex": str(ev.get("border_color_hex", "#000000")),
                "glow_color_hex": str(ev.get("glow_color_hex", "")),
                "bg_color_hex": str(ev.get("bg_color_hex", "")),
                "kf_anim": str(ev.get("kf_anim", "pop-in")),
                "enter_ms": int(ev.get("enter_ms", 140)),
                "overshoot_ratio": round(float(ev.get("overshoot_ratio", 1.10)), 2),
                "body_mode": str(ev.get("body_mode", "empty_space")),
                "tiny_effects": effects_tags,
                "cue_indices": [],
                "sample_text": str(ev.get("text", ""))[:40],
            }
            clusters[sig] = grp
        grp["cue_indices"].append(idx_e + 1)

    sub_styles = list(clusters.values())
    if not sub_styles:
        sub_styles = [
            {
                "style_id": "substyle_1",
                "name": f"Primary ({base_cs.get('kf_anim', 'pop-in')})",
                "role": "body",
                "size": float(base_cs.get("size", 8.5)),
                "y_pos": float(base_cs.get("y_pos", -0.52)),
                "primary_color_hex": str(base_cs.get("primary_color_hex", "#FFFFFF")),
                "highlight_color_hex": str(base_cs.get("highlight_color_hex", "#FFD60A")),
                "border_color_hex": str(base_cs.get("border_color_hex", "#000000")),
                "glow_color_hex": str(base_cs.get("glow_color_hex", "")),
                "bg_color_hex": str(base_cs.get("bg_color_hex", "")),
                "kf_anim": str(base_cs.get("kf_anim", "pop-in")),
                "enter_ms": int(base_cs.get("enter_ms", 140)),
                "overshoot_ratio": float(base_cs.get("overshoot_ratio", 1.10)),
                "body_mode": str((sheet.get("body_engagement") or {}).get("mode", "empty_space")),
                "tiny_effects": [str(base_cs.get("kf_anim", "pop-in"))],
                "cue_indices": [1],
                "sample_text": "",
            }
        ]

    # 2) Motion timeline (cuts, emphasis zoom punches, overshoot beats)
    motion_timeline: list[dict[str, Any]] = []
    for o in obs:
        if o.get("kind") == "Cut/Trans":
            motion_timeline.append(
                {
                    "time_sec": float(o.get("time_sec", 0.0)),
                    "end_sec": float(o.get("end_sec", 0.5)),
                    "motion_type": "cut_zoom_punch",
                    "move_style": "whip",
                    "amount_pct": 118.0,
                    "detail": str(o.get("text") or "Cut Beat"),
                }
            )
    for ev in events:
        if float(ev.get("overshoot_ratio", 1.0)) >= 1.11 or ev.get("kf_anim") in ("slam-in", "pop-in", "snap-in"):
            t0 = float(ev.get("start_sec", 0.0))
            if not any(abs(m["time_sec"] - t0) < 0.8 for m in motion_timeline):
                motion_timeline.append(
                    {
                        "time_sec": round(t0, 2),
                        "end_sec": round(min(float(ev.get("end_sec", t0 + 1.2)), t0 + 1.4), 2),
                        "motion_type": "caption_emphasis_zoom",
                        "move_style": "punch" if ev.get("kf_anim") == "slam-in" else "smart",
                        "amount_pct": 115.0,
                        "detail": f"{ev.get('kf_anim')} @ '{str(ev.get('text', ''))[:24]}'",
                    }
                )
    motion_timeline.sort(key=lambda m: m["time_sec"])

    # 3) Swappable Visual / Topic Entity Slots (e.g. "petrol pump" graphics -> "WhatsApp")
    entity_slots: list[dict[str, Any]] = []
    seen_kw: set[str] = set()
    for ev in events:
        kw = _extract_entity_phrase(str(ev.get("text") or ""))
        if not kw:
            continue
        k_low = kw.lower()
        if k_low in seen_kw:
            continue
        seen_kw.add(k_low)
        is_broll_slot = (not ev.get("has_face", True)) or float(ev.get("size", 8.5)) >= 9.0 or bool(ev.get("glow_color_hex"))
        if is_broll_slot or len(entity_slots) < 4:
            entity_slots.append(
                {
                    "slot_id": f"slot_{len(entity_slots) + 1}",
                    "source_keyword": kw,
                    "target_keyword": kw,
                    "context_caption": str(ev.get("text") or "")[:48],
                    "start_sec": float(ev.get("start_sec", 0.0)),
                    "end_sec": float(ev.get("end_sec", 1.5)),
                    "pos_x": 0.0,
                    "pos_y": 0.30,
                    "scale": 0.56,
                    "replacement_asset": "",
                    "role": "broll_graphic" if not ev.get("has_face", True) else "topic_callout",
                }
            )
            if len(entity_slots) >= 8:
                break

    return {
        "schema_version": 1,
        "master_name": str(sheet.get("name") or "MasterReel"),
        "source_video": str(sheet.get("source_video") or ""),
        "sub_styles": sub_styles,
        "motion_timeline": motion_timeline[:24],
        "entity_asset_slots": entity_slots,
        "topic": entity_slots[0]["source_keyword"] if entity_slots else "",
    }


def generate_topic_badge_png(label: str, out_png: Path, *, accent_hex: str = "#38BDF8") -> Path:
    """Create a crisp transparent glassmorphic topic graphic badge PNG for swapped slots."""
    from PIL import Image, ImageDraw, ImageFont

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    w, h = 640, 220
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    hex_c = accent_hex.strip().lstrip("#")
    ac = (int(hex_c[0:2], 16), int(hex_c[2:4], 16), int(hex_c[4:6], 16)) if len(hex_c) == 6 else (56, 189, 248)

    d.rounded_rectangle([14, 18, w - 14, h - 18], radius=28, fill=(22, 26, 36, 236), outline=(*ac, 245), width=4)
    d.rounded_rectangle([34, 42, 54, h - 42], radius=8, fill=(*ac, 255))

    txt = (str(label or "TOPIC").strip() or "TOPIC")[:26].upper()
    fnt = None
    for fp in (
        ROOT / "repos" / "claude-video-effects" / "fonts" / "Montserrat-Bold.otf",
        Path("C:/Windows/Fonts/segoeuib.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
    ):
        if fp.exists():
            try:
                fnt = ImageFont.truetype(str(fp), 46)
                break
            except Exception:
                pass
    if fnt is None:
        fnt = ImageFont.load_default()
    d.text((78, h // 2), txt, font=fnt, fill=(244, 246, 250, 255), anchor="lm")
    im.save(out_png, format="PNG")
    return out_png


def remap_master_preset_for_topic(
    sheet: dict[str, Any],
    new_topic: str = "",
    *,
    slot_overrides: dict[str, str] | None = None,
    assets_folder: Path | None = None,
    target_cues: list[Any] | None = None,
) -> dict[str, Any]:
    """Remap Master Reel Preset entity asset slots to `new_topic` / replacement assets and build per-cue overrides."""
    master = dict(sheet.get("master_preset") or build_master_reel_preset(sheet))
    sub_styles = list(master.get("sub_styles") or [])
    raw_slots = [dict(s) for s in (master.get("entity_asset_slots") or [])]
    overrides = dict(slot_overrides or {})
    topic_clean = str(new_topic or "").strip()

    # Gather local assets in assets_folder if supplied
    folder_files: list[Path] = []
    if assets_folder and Path(assets_folder).is_dir():
        folder_files = [
            p for p in sorted(Path(assets_folder).rglob("*"))
            if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mov")
        ]

    accent_hex = str((sheet.get("caption_style") or {}).get("highlight_color_hex") or "#38BDF8")
    badges_dir = REFERENCES_DIR / "topic_badges"
    remapped_slots: list[dict[str, Any]] = []
    for idx_s, sl in enumerate(raw_slots):
        sid = str(sl.get("slot_id") or f"slot_{idx_s + 1}")
        src_kw = str(sl.get("source_keyword") or "")
        explicit = overrides.get(sid) or overrides.get(src_kw) or ""
        new_kw = topic_clean if (topic_clean and idx_s == 0) else (f"{topic_clean} #{idx_s + 1}" if topic_clean else src_kw)
        asset_p = ""

        if explicit:
            cand_p = Path(explicit)
            if cand_p.is_file():
                asset_p = str(cand_p.resolve())
                new_kw = cand_p.stem.replace("_", " ")
            else:
                new_kw = str(explicit).strip()
        if not asset_p and folder_files and new_kw:
            kw_toks = [t for t in new_kw.lower().split() if len(t) >= 3]
            for fp in folder_files:
                fn_low = fp.stem.lower()
                if any(tok in fn_low for tok in kw_toks):
                    asset_p = str(fp.resolve())
                    break
            if not asset_p and topic_clean and idx_s < len(folder_files):
                asset_p = str(folder_files[idx_s].resolve())
        if not asset_p and (topic_clean or explicit):
            slug = _safe_ref_name(f"{new_kw}_{sid}")
            asset_p = str(generate_topic_badge_png(new_kw, badges_dir / f"{slug}.png", accent_hex=accent_hex))

        sl["target_keyword"] = new_kw
        sl["replacement_asset"] = asset_p
        remapped_slots.append(sl)

    # If reference had zero OCR entity slots but user specified a new_topic, synthesize 1 hero slot
    if not remapped_slots and topic_clean:
        asset_p = str(folder_files[0].resolve()) if folder_files else str(
            generate_topic_badge_png(topic_clean, badges_dir / f"{_safe_ref_name(topic_clean)}_hero.png", accent_hex=accent_hex)
        )
        remapped_slots.append(
            {
                "slot_id": "slot_1",
                "source_keyword": "topic",
                "target_keyword": topic_clean,
                "context_caption": topic_clean,
                "start_sec": 0.4,
                "end_sec": 2.4,
                "pos_x": 0.0,
                "pos_y": 0.30,
                "scale": 0.56,
                "replacement_asset": asset_p,
                "role": "topic_callout",
            }
        )

    # Map sub-styles cleanly onto target cues (cue 1 -> Hook style, emphasis cues -> Emphasis, rest -> Body)
    cue_overrides: list[dict[str, Any]] = []
    if target_cues and sub_styles:
        hook_st = next((s for s in sub_styles if s.get("role") == "hook"), sub_styles[0])
        emph_st = next((s for s in sub_styles if s.get("role") == "emphasis"), sub_styles[min(1, len(sub_styles) - 1)])
        body_st = next((s for s in sub_styles if s.get("role") == "body"), sub_styles[-1])
        for pos, cue in enumerate(target_cues):
            c_idx = getattr(cue, "index", pos + 1)
            c_txt = str(getattr(cue, "text", ""))
            has_num_or_caps = bool(re.search(r"\d", c_txt) or any(len(w) >= 3 and w.isupper() for w in c_txt.split()))
            chosen = hook_st if pos == 0 else (emph_st if has_num_or_caps or (pos % 4 == 2 and len(sub_styles) > 1) else body_st)
            cue_overrides.append(
                {
                    "cue_index": c_idx,
                    "size": float(chosen.get("size", 8.5)),
                    "y_pos": float(chosen.get("y_pos", -0.52)),
                    "color_hex": str(chosen.get("primary_color_hex", "#FFFFFF")),
                    "body_engagement": str(chosen.get("body_mode") or "empty_space"),
                }
            )

    master["topic"] = topic_clean or master.get("topic", "")
    master["entity_asset_slots"] = remapped_slots
    return {
        "master_preset": master,
        "remapped_slots": remapped_slots,
        "cue_overrides": cue_overrides,
        "motion_timeline": list(master.get("motion_timeline") or []),
    }
