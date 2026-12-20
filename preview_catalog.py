"""Studio preview strip catalog, creator brand memory, SFX bookmarks, clone packs & zoom curve presets.

Provides four self-contained backend engines for CapCut Studio:
1. Fast Hover-Loop Preview Strip Catalog (`_studio_cache/loop_previews/<category>/<safe_id>.png`):
   - `1536x72` horizontal RGB sprite strips (12 frames of `128x72`) for instant QPixmap slicing.
   - Recognizable animated previews for all 56 `claude_fx`, caption presets/anims/spatial modes,
     zoom/reframe curves, CapCut FX/filters/masks/transitions, SFX waveforms, `.ref.json` & `.clonetpl.json`.
2. Self-Learning Creator Brand Memory (`BrandMemoryStore`):
   - Accumulates counts & weighted preferences across fonts, captions, spatial modes, zoom curves,
     SFX, filters, CapCut/Claude FX, and asset layers into `brand_memory.json`.
3. SFX Bookmarks & Pinned Defaults (`SFXBookmarkStore`):
   - Persists bookmarked SFX IDs and pinned caption/transition auto-apply defaults in `sfx_bookmarks.json`.
4. Multi-Clip Reusable Clone Packs (`ClonePackStore`) & Named Zoom Curve Presets (`ZoomCurvePresetStore`):
   - Extracts multi-beat `.clonetpl.json` packs with proportional relative keyframes & reapplies them via
     `capcut_draft_ops` helpers; manages built-in + custom Bezier zoom curve presets.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
import time
import uuid
from copy import deepcopy
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import capcut_draft_ops as ops
from naifu_zoom_port import CURVE_PROFILES, build_capcut_curved_kf_list

ROOT = Path(__file__).resolve().parent
LOOP_PREVIEW_DIR = ROOT / "_studio_cache" / "loop_previews"
SAMPLE_MEDIA_DIR = ROOT / "_studio_cache" / "sample_media"
CUSTOM_SAMPLE_CFG = SAMPLE_MEDIA_DIR / "custom_sample.json"
CAPCUT_COVERS_DIR = ROOT / "_studio_cache" / "capcut_covers"

FRAME_W: int = 128
FRAME_H: int = 72
FRAME_COUNT: int = 12
HI_W: int = 256
HI_H: int = 144

# Curated studio palette (never pure #000000 or pure #FFFFFF)
BG_DEEP: tuple[int, int, int] = (15, 17, 25)
BG_CARD: tuple[int, int, int] = (24, 28, 40)
BG_SLATE: tuple[int, int, int] = (34, 41, 58)
INK_OFFWHITE: tuple[int, int, int] = (244, 245, 248)
INK_MUTED: tuple[int, int, int] = (164, 174, 196)
INK_DARK: tuple[int, int, int] = (18, 20, 28)

ACCENT_CYAN: tuple[int, int, int] = (56, 189, 248)
ACCENT_AMBER: tuple[int, int, int] = (250, 204, 21)
ACCENT_CORAL: tuple[int, int, int] = (244, 63, 94)
ACCENT_EMERALD: tuple[int, int, int] = (52, 211, 153)
ACCENT_VIOLET: tuple[int, int, int] = (167, 139, 250)
ACCENT_ORANGE: tuple[int, int, int] = (251, 146, 60)
ACCENT_TEAL: tuple[int, int, int] = (45, 212, 191)
ACCENT_PINK: tuple[int, int, int] = (244, 114, 182)

_STOCK_FRAMES_CACHE: list[np.ndarray] | None = None
_STOCK_MASKS_CACHE: list[np.ndarray] | None = None
_STOCK_HI_CACHE: tuple[list[np.ndarray], list[np.ndarray], tuple[float, float, float]] | None = None
_FX_MOD_CACHE: Any = None
_SFX_WAVE_CACHE: dict[str, list[float]] = {}
_FONT_PIL_CACHE: dict[int, ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


# ---------------------------------------------------------------------------
# Shared Filesystem, Color & Font Helpers
# ---------------------------------------------------------------------------

def _default_user_presets_dir() -> Path:
    """Return `%USERPROFILE%/.capcut_studio_presets` safely across platforms."""
    home = os.environ.get("USERPROFILE") or str(Path.home())
    return Path(home) / ".capcut_studio_presets"


def _atomic_write_json(path: Path, payload: Any) -> None:
    """Write JSON atomically via sibling temp file to prevent half-written state."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def _safe_slug(value: str) -> str:
    """Convert arbitrary category or item IDs into safe deterministic filenames."""
    raw = str(value or "").strip()
    if not raw or raw in (".", ".."):
        return "item_" + hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:8]
    if re.fullmatch(r"[A-Za-z0-9._-]+", raw) and len(raw) <= 80 and not raw.startswith("."):
        return raw
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", raw).strip("._-")
    if not cleaned:
        cleaned = "item"
    digest = hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:8]
    return f"{cleaned[:56]}_{digest}"


def _parse_hex_rgb(hex_str: str | None, fallback: tuple[int, int, int] = INK_OFFWHITE) -> tuple[int, int, int]:
    """Parse `#RRGGBB` into an RGB tuple without raising on malformed strings."""
    if not hex_str:
        return fallback
    cleaned = str(hex_str).strip().lstrip("#")
    if len(cleaned) != 6:
        return fallback
    try:
        r = int(cleaned[0:2], 16)
        g = int(cleaned[2:4], 16)
        b = int(cleaned[4:6], 16)
        return (r, g, b)
    except ValueError:
        return fallback


def _get_pil_font(size: int = 12) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load and cache a crisp bold sans-serif font for mini preview strips."""
    sz = max(6, int(size))
    cached = _FONT_PIL_CACHE.get(sz)
    if cached is not None:
        return cached
    candidates = [
        ROOT / "repos" / "claude-video-effects" / "fonts" / "Montserrat-Bold.otf",
        ROOT / "repos" / "claude-video-effects" / "fonts" / "ArchivoBlack-Regular.ttf",
        Path("C:/Windows/Fonts/segoeuib.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/segoeui.ttf"),
    ]
    for fp in candidates:
        if fp.exists():
            try:
                fnt = ImageFont.truetype(str(fp), sz)
                _FONT_PIL_CACHE[sz] = fnt
                return fnt
            except Exception:
                continue
    fnt = ImageFont.load_default()
    _FONT_PIL_CACHE[sz] = fnt
    return fnt


def _eval_bezier_ease(u: float, curve_name: str = "Ease In-Out", handles: tuple[float, float] | None = None) -> float:
    """Evaluate normalized [0..1] easing progress for zoom & motion previews."""
    t = max(0.0, min(1.0, float(u)))
    spec = CURVE_PROFILES.get(curve_name)
    if handles is not None:
        out_r = max(0.0, min(0.95, float(handles[0])))
        in_r = max(0.0, min(0.95, float(handles[1])))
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

    best_y = t
    best_err = 999.0
    for i in range(49):
        s = i / 48.0
        mt = 1.0 - s
        bx = 3.0 * mt * mt * s * p1x + 3.0 * mt * s * s * p2x + s * s * s
        by = 3.0 * mt * mt * s * p1y + 3.0 * mt * s * s * p2y + s * s * s
        err = abs(bx - t)
        if err < best_err:
            best_err = err
            best_y = by
    return max(0.0, min(1.0, best_y))


def _apply_zoom_crop(frame: np.ndarray, scale: float, cx_norm: float = 0.0, cy_norm: float = 0.0) -> np.ndarray:
    """Zoom and pan a 128x72 RGB frame around normalized center offsets [-1..1]."""
    s = max(1.0, float(scale))
    if s <= 1.005 and abs(cx_norm) < 0.005 and abs(cy_norm) < 0.005:
        return frame.copy()
    cw = max(16.0, FRAME_W / s)
    ch = max(9.0, FRAME_H / s)
    center_x = FRAME_W * 0.5 + cx_norm * (FRAME_W - cw) * 0.5
    center_y = FRAME_H * 0.5 - cy_norm * (FRAME_H - ch) * 0.5
    x0 = max(0.0, min(FRAME_W - cw, center_x - cw * 0.5))
    y0 = max(0.0, min(FRAME_H - ch, center_y - ch * 0.5))
    src_pts = np.float32([[x0, y0], [x0 + cw, y0], [x0, y0 + ch]])
    dst_pts = np.float32([[0, 0], [FRAME_W, 0], [0, FRAME_H]])
    mat = cv2.getAffineTransform(src_pts, dst_pts)
    return cv2.warpAffine(frame, mat, (FRAME_W, FRAME_H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


# ---------------------------------------------------------------------------
# Engine 1: Fast Hover-Loop Preview Strip Catalog
# ---------------------------------------------------------------------------

def get_custom_sample_media() -> Path | None:
    if CUSTOM_SAMPLE_CFG.exists():
        try:
            raw = json.loads(CUSTOM_SAMPLE_CFG.read_text(encoding="utf-8"))
            p = Path(str(raw.get("path") or ""))
            if p.is_file():
                return p
        except Exception:
            pass
    return None


def set_custom_sample_media(media_path: Path | None) -> Path | None:
    """Save a user photo or video as the real sample scene for all Coffee effect/caption previews."""
    global _STOCK_FRAMES_CACHE, _STOCK_MASKS_CACHE, _STOCK_HI_CACHE
    SAMPLE_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    if media_path is None:
        if CUSTOM_SAMPLE_CFG.exists():
            CUSTOM_SAMPLE_CFG.unlink()
    else:
        p = Path(media_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Sample photo/video not found: {p}")
        _atomic_write_json(CUSTOM_SAMPLE_CFG, {"path": str(p)})
    _STOCK_FRAMES_CACHE = None
    _STOCK_MASKS_CACHE = None
    _STOCK_HI_CACHE = None
    cache_npz = SAMPLE_MEDIA_DIR / "sample_hi_cache.npz"
    if cache_npz.exists():
        try:
            cache_npz.unlink()
        except Exception:
            pass
    return media_path


def _find_best_real_sample_media() -> Path | None:
    custom = get_custom_sample_media()
    if custom is not None:
        return custom
    # Prefer sample media in input/ or non-preview output/ or CapCut drafts primary video
    for cand_dir in (ROOT / "input", SAMPLE_MEDIA_DIR):
        if cand_dir.is_dir():
            for ext in ("*.jpg", "*.jpeg", "*.png", "*.webp", "*.mp4", "*.mov"):
                for p in sorted(cand_dir.glob(ext)):
                    if p.is_file() and p.stat().st_size > 8000:
                        return p
    if (ROOT / "output").is_dir():
        for p in sorted((ROOT / "output").rglob("*.mp4")):
            nm = p.name.lower()
            if "preview" not in nm and "_fx_" not in nm and "test" not in nm and p.stat().st_size > 25000:
                return p
    try:
        for d in ops.list_capcut_drafts():
            if d.name.lower().startswith(("ux_", "deep_", "uni_")):
                continue
            info = ops.get_primary_video_info(d.path)
            mp = info.get("media_path")
            if mp and Path(mp).is_file() and Path(mp).stat().st_size > 25000:
                return Path(mp)
    except Exception:
        pass
    return None


def _fit_frame_rgb(bgr_or_rgb: np.ndarray, tw: int, th: int, *, is_bgr: bool = True) -> np.ndarray:
    img = cv2.cvtColor(bgr_or_rgb, cv2.COLOR_BGR2RGB) if is_bgr else bgr_or_rgb
    h, w = img.shape[:2]
    scale = max(tw / max(1, w), th / max(1, h))
    nw, nh = max(tw, int(round(w * scale))), max(th, int(round(h * scale)))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR)
    x0 = max(0, (nw - tw) // 2)
    y0 = max(0, (nh - th) // 2)
    return resized[y0 : y0 + th, x0 : x0 + tw].copy()


def _load_hi_res_real_sample() -> tuple[list[np.ndarray], list[np.ndarray], tuple[float, float, float]]:
    """Return (12 RGB 256x144 real sample frames, 12 foreground masks u8, (face_x, face_y, face_w))."""
    global _STOCK_HI_CACHE
    if _STOCK_HI_CACHE is not None:
        return _STOCK_HI_CACHE

    src_p = _find_best_real_sample_media()
    src_sig = f"{src_p}:{src_p.stat().st_mtime:.1f}" if src_p and src_p.exists() else "synth_photo_v2"
    npz_path = SAMPLE_MEDIA_DIR / "sample_hi_cache.npz"
    if npz_path.exists():
        try:
            arc = np.load(str(npz_path), allow_pickle=False)
            if str(arc["sig"].item()) == src_sig:
                frs = [arc["frames"][i] for i in range(FRAME_COUNT)]
                msks = [arc["masks"][i] for i in range(FRAME_COUNT)]
                fc = tuple(float(x) for x in arc["face"])
                _STOCK_HI_CACHE = (frs, msks, (fc[0], fc[1], fc[2]))
                return _STOCK_HI_CACHE
        except Exception:
            pass

    hi_frames: list[np.ndarray] = []
    if src_p is not None and src_p.exists():
        ext = src_p.suffix.lower()
        if ext in (".jpg", ".jpeg", ".png", ".webp"):
            raw = cv2.imread(str(src_p))
            if raw is not None:
                base = _fit_frame_rgb(raw, HI_W, HI_H, is_bgr=True)
                for i in range(FRAME_COUNT):
                    sc = 1.0 + 0.045 * (0.5 - 0.5 * math.cos(2.0 * math.pi * i / FRAME_COUNT))
                    crop = cv2.resize(base, (int(round(HI_W * sc)), int(round(HI_H * sc))), interpolation=cv2.INTER_LINEAR)
                    xo = max(0, (crop.shape[1] - HI_W) // 2)
                    yo = max(0, (crop.shape[0] - HI_H) // 2)
                    hi_frames.append(crop[yo : yo + HI_H, xo : xo + HI_W].copy())
        else:
            cap = cv2.VideoCapture(str(src_p))
            if cap.isOpened():
                try:
                    total_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
                    fps = max(1.0, float(cap.get(cv2.CAP_PROP_FPS) or 25.0))
                    span_f = min(total_f, int(fps * 3.5)) if total_f > 0 else int(fps * 3.0)
                    start_f = int(fps * 0.4) if total_f > int(fps * 1.2) else 0
                    for i in range(FRAME_COUNT):
                        fi = start_f + int((span_f - 1) * (i / float(FRAME_COUNT)))
                        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, fi))
                        ok, frm = cap.read()
                        if ok and frm is not None:
                            hi_frames.append(_fit_frame_rgb(frm, HI_W, HI_H, is_bgr=True))
                finally:
                    cap.release()

    if len(hi_frames) < FRAME_COUNT:
        # Rich photographic studio portrait & warm rim-lit scene fallback (zero cartoon stick-figures)
        yy, xx = np.mgrid[0:HI_H, 0:HI_W].astype(np.float32)
        bg_r = 28.0 + 36.0 * np.exp(-(((xx - 170.0) / 95.0) ** 2 + ((yy - 44.0) / 55.0) ** 2))
        bg_g = 34.0 + 28.0 * np.exp(-(((xx - 170.0) / 95.0) ** 2 + ((yy - 44.0) / 55.0) ** 2))
        bg_b = 48.0 + 42.0 * np.exp(-(((xx - 86.0) / 90.0) ** 2 + ((yy - 60.0) / 60.0) ** 2))
        # Subtle photographic bokeh circles in background
        base_bg = np.stack([bg_r, bg_g, bg_b], axis=-1)
        for bx, by, br, bc in ((44, 34, 14, (78, 130, 175)), (214, 38, 18, (215, 148, 86)), (192, 92, 11, (90, 165, 170))):
            b_glow = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (br * br)))[..., None]
            base_bg += b_glow * np.array(bc, dtype=np.float32) * 0.35
        base_bg = cv2.GaussianBlur(np.clip(base_bg, 14, 240).astype(np.uint8), (5, 5), 0)

        hi_frames = []
        hi_masks_synth: list[np.ndarray] = []
        for i in range(FRAME_COUNT):
            theta = 2.0 * math.pi * (i / float(FRAME_COUNT))
            hx = 128.0 + 3.0 * math.sin(theta)
            hy = 56.0 + 2.2 * math.cos(theta)
            # Soft studio shaded subject (realistic skin tone + warm rim lighting)
            dx = (xx - hx)
            dy = (yy - hy)
            torso = ((dx / 46.0) ** 2 + ((yy - (hy + 58.0)) / 42.0) ** 2) <= 1.0
            neck = (np.abs(dx) <= 11.0) & (yy >= hy + 18.0) & (yy <= hy + 34.0)
            head = ((dx / 21.0) ** 2 + (dy / 26.0) ** 2) <= 1.0
            fg_bool = torso | neck | head
            fg_mask = cv2.GaussianBlur(fg_bool.astype(np.float32), (5, 5), 1.2)
            # Realistic directional lighting across head/jacket
            light = np.clip(0.55 + 0.45 * ((xx - hx) / 28.0) - 0.25 * ((yy - hy) / 36.0), 0.2, 1.2)
            subj = np.zeros_like(base_bg, dtype=np.float32)
            # Jacket dark navy/charcoal
            subj[..., 0] = 36.0 * light + 12.0
            subj[..., 1] = 42.0 * light + 14.0
            subj[..., 2] = 56.0 * light + 18.0
            # Skin tone on head/neck
            skin_area = (head | neck)[..., None]
            skin = np.stack([186.0 * light, 142.0 * light, 118.0 * light], axis=-1)
            # Dark textured hair crown
            hair = (head & (dy < -8.0))[..., None]
            subj = np.where(skin_area, skin, subj)
            subj = np.where(hair, np.array([34.0, 28.0, 26.0], dtype=np.float32) * light[..., None], subj)
            a = fg_mask[..., None]
            comp = np.clip(base_bg.astype(np.float32) * (1.0 - a) + subj * a, 12, 245).astype(np.uint8)
            hi_frames.append(comp)
            hi_masks_synth.append((fg_mask * 255).astype(np.uint8))
        face_tuple = (128.0, 56.0, 42.0)
        _STOCK_HI_CACHE = (hi_frames, hi_masks_synth, face_tuple)
        return _STOCK_HI_CACHE

    # Real photo/video loaded: compute MediaPipe selfie segmentation mask + YuNet face coordinates once
    hi_masks: list[np.ndarray] = []
    face_coords: list[tuple[float, float, float]] = []
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions

        models_dir = ROOT / "repos" / "claude-video-effects" / "models"
        seg = vision.ImageSegmenter.create_from_options(
            vision.ImageSegmenterOptions(
                base_options=BaseOptions(model_asset_path=str(models_dir / "selfie_segmenter.tflite")),
                running_mode=vision.RunningMode.IMAGE,
                output_confidence_masks=True,
                output_category_mask=False,
            )
        )
        fd = cv2.FaceDetectorYN.create(str(models_dir / "yunet.onnx"), "", (HI_W, HI_H), 0.45, 0.3, 10)
        for rgb in hi_frames:
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            m_raw = seg.segment(mp_img).confidence_masks[-1].numpy_view().astype(np.float32)
            if m_raw.shape[:2] != (HI_H, HI_W):
                m_raw = cv2.resize(m_raw, (HI_W, HI_H))
            hi_masks.append((np.clip(m_raw, 0.0, 1.0) * 255).astype(np.uint8))
            _, faces_det = fd.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
            if faces_det is not None and len(faces_det):
                r = max(faces_det, key=lambda x: x[2] * x[3])
                face_coords.append((float(r[0] + r[2] * 0.5), float(r[1] + r[3] * 0.5), float(r[2])))
    except Exception:
        pass

    if len(hi_masks) != len(hi_frames):
        yy, xx = np.mgrid[0:HI_H, 0:HI_W].astype(np.float32)
        fb_m = (((xx - 128.0) / 48.0) ** 2 + ((yy - 76.0) / 56.0) ** 2) <= 1.0
        m_u8 = cv2.GaussianBlur(fb_m.astype(np.float32) * 255.0, (9, 9), 0).astype(np.uint8)
        hi_masks = [m_u8.copy() for _ in hi_frames]

    face_avg = (
        round(float(np.median([f[0] for f in face_coords])), 1),
        round(float(np.median([f[1] for f in face_coords])), 1),
        round(float(np.median([f[2] for f in face_coords])), 1),
    ) if face_coords else (HI_W * 0.5, HI_H * 0.36, HI_W * 0.16)

    try:
        SAMPLE_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            str(npz_path),
            sig=np.array(src_sig),
            frames=np.stack(hi_frames, axis=0),
            masks=np.stack(hi_masks, axis=0),
            face=np.array(face_avg, dtype=np.float32),
        )
    except Exception:
        pass

    _STOCK_HI_CACHE = (hi_frames, hi_masks, face_avg)
    return _STOCK_HI_CACHE


def _build_stock_frames_and_masks() -> tuple[list[np.ndarray], list[np.ndarray]]:
    """Return 12 cached `128x72` RGB frames & foreground masks from real user/sample imagery."""
    global _STOCK_FRAMES_CACHE, _STOCK_MASKS_CACHE
    if _STOCK_FRAMES_CACHE is not None and _STOCK_MASKS_CACHE is not None:
        return _STOCK_FRAMES_CACHE, _STOCK_MASKS_CACHE

    hi_frames, hi_masks, _ = _load_hi_res_real_sample()
    frames = [cv2.resize(f, (FRAME_W, FRAME_H), interpolation=cv2.INTER_AREA) for f in hi_frames]
    masks = [cv2.resize(m, (FRAME_W, FRAME_H), interpolation=cv2.INTER_AREA) for m in hi_masks]
    _STOCK_FRAMES_CACHE = frames
    _STOCK_MASKS_CACHE = masks
    return frames, masks


def ensure_stock_sample_frames() -> list[np.ndarray]:
    """Return 12 cached `128x72` RGB frames of a crisp dark studio talking-head silhouette."""
    frames, _ = _build_stock_frames_and_masks()
    return [f.copy() for f in frames]


def _ensure_stock_masks() -> list[np.ndarray]:
    _, masks = _build_stock_frames_and_masks()
    return masks


def _composite_behind_speaker(bg_rgb: np.ndarray, fg_rgb: np.ndarray, mask_u8: np.ndarray) -> np.ndarray:
    """Place `bg_rgb` behind the speaker silhouette extracted from `fg_rgb` via `mask_u8`."""
    alpha = (mask_u8.astype(np.float32) / 255.0)[..., None]
    out = bg_rgb.astype(np.float32) * (1.0 - alpha) + fg_rgb.astype(np.float32) * alpha
    return np.clip(out, 12, 246).astype(np.uint8)


def _draw_rgba_overlay(base_rgb: np.ndarray, draw_fn: Any) -> np.ndarray:
    """Invoke `draw_fn(ImageDraw)` on an RGBA overlay and alpha-composite onto `base_rgb`."""
    ov = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    draw_fn(draw, ov)
    ov_arr = np.asarray(ov, dtype=np.uint8)
    alpha = (ov_arr[..., 3:4].astype(np.float32)) / 255.0
    out = base_rgb.astype(np.float32) * (1.0 - alpha) + ov_arr[..., :3].astype(np.float32) * alpha
    return np.clip(out, 12, 246).astype(np.uint8)


def _draw_glow_text(
    img_rgba: Image.Image,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    fill: tuple[int, int, int],
    *,
    stroke_color: tuple[int, int, int] | None = INK_DARK,
    stroke_width: int = 1,
    glow_color: tuple[int, int, int] | None = None,
    glow_radius: float = 2.5,
    anchor: str = "mm",
) -> None:
    """Draw centered or anchored text with optional soft glow halo and clean stroke."""
    if glow_color is not None:
        g_layer = Image.new("RGBA", img_rgba.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g_layer)
        gd.text(pos, text, font=font, fill=(*glow_color, 210), anchor=anchor)
        g_layer = g_layer.filter(ImageFilter.GaussianBlur(radius=glow_radius))
        img_rgba.alpha_composite(g_layer)
    d = ImageDraw.Draw(img_rgba)
    if stroke_color and stroke_width > 0:
        d.text(
            pos,
            text,
            font=font,
            fill=(*fill, 255),
            stroke_width=stroke_width,
            stroke_fill=(*stroke_color, 255),
            anchor=anchor,
        )
    else:
        d.text(pos, text, font=font, fill=(*fill, 255), anchor=anchor)


def _render_claude_fx_frame(
    fx_name: str,
    idx: int,
    stock_frame: np.ndarray,
    speaker_mask: np.ndarray,
    meta: dict[str, Any],
) -> np.ndarray:
    """Render one frame `idx` of a recognizable animated preview for any of the 56 Claude FX."""
    t = idx / float(FRAME_COUNT - 1)
    theta = 2.0 * math.pi * (idx / float(FRAME_COUNT))
    f_sm = _get_pil_font(9)
    f_md = _get_pil_font(12)
    f_lg = _get_pil_font(18)
    f_xl = _get_pil_font(22)
    key = fx_name.strip().lower()

    def _behind(draw_bg: Any) -> np.ndarray:
        bg_frame = _draw_rgba_overlay(stock_frame, draw_bg)
        return _composite_behind_speaker(bg_frame, stock_frame, speaker_mask)

    if key == "noise":
        def _bg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            cols = [ACCENT_CYAN, ACCENT_AMBER, ACCENT_CORAL, ACCENT_VIOLET, ACCENT_EMERALD]
            count = 1 + (idx // 2)
            for k in range(count):
                rx = 22 + (k * 17) % 72
                ry = 10 + (k * 11) % 28
                d.rounded_rectangle([rx, ry, rx + 20, ry + 26], radius=2, fill=(*cols[k % len(cols)], 215), outline=(*INK_DARK, 220))
        return _behind(_bg)

    if key == "lineup":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            n_cards = 4
            spread = min(1.0, t * 1.4)
            for k in range(n_cards):
                ang = (-0.65 + k * 0.43) * spread
                cx = 64 + math.sin(ang) * 34
                cy = 24 - math.cos(ang) * 11
                d.rounded_rectangle([cx - 8, cy - 10, cx + 8, cy + 10], radius=2, fill=(*BG_SLATE, 240), outline=(*ACCENT_CYAN, 230))
                _draw_glow_text(ov, (cx, cy), str(k + 1), f_sm, INK_OFFWHITE, stroke_width=0)
        return _behind(_bg)

    if key == "locked-on":
        zoom_f = _apply_zoom_crop(stock_frame, 1.12 + 0.06 * math.sin(theta), cx_norm=0.05 * math.sin(theta), cy_norm=0.18)
        def _fg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            bx = 64 + 2.0 * math.sin(theta)
            by = 26 + 1.5 * math.cos(theta)
            r = 16 - int(4 * min(1.0, t * 1.5))
            c = (*ACCENT_CYAN, 245)
            for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                px, py = bx + sx * r, by + sy * r
                d.line([px, py, px - sx * 5, py], fill=c, width=2)
                d.line([px, py, px, py - sy * 5], fill=c, width=2)
        return _draw_rgba_overlay(zoom_f, _fg)

    if key in ("orbit", "carousel-spin", "logo-pop"):
        back_cards: list[tuple[float, float, float, tuple[int, int, int], str]] = []
        front_cards: list[tuple[float, float, float, tuple[int, int, int], str]] = []
        pal = [ACCENT_CYAN, ACCENT_CORAL, ACCENT_AMBER, ACCENT_VIOLET]
        labels = ["AI", "FX", "GO", "99"] if key == "logo-pop" else ["1", "2", "3", "4"]
        spin_angle = theta if key != "carousel-spin" else theta * (1.0 - 0.35 * t)
        for k in range(4):
            a = spin_angle + k * (math.pi * 0.5)
            cx = 64 + math.cos(a) * 38
            cy = 34 + math.sin(a) * 14
            depth = math.sin(a)
            sc = 0.72 + 0.35 * ((depth + 1.0) * 0.5)
            item = (cx, cy, sc, pal[k], labels[k])
            if depth < 0:
                back_cards.append(item)
            else:
                front_cards.append(item)

        def _draw_card(ov: Image.Image, d: ImageDraw.ImageDraw, item: tuple[float, float, float, tuple[int, int, int], str]) -> None:
            cx, cy, sc, col, lbl = item
            w, h = 9 * sc, 11 * sc
            fill_c = INK_OFFWHITE if key == "logo-pop" else col
            txt_c = INK_DARK if key == "logo-pop" else INK_OFFWHITE
            d.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], radius=2, fill=(*fill_c, 235), outline=(*col, 240))
            _draw_glow_text(ov, (cx, cy), lbl, f_sm, txt_c, stroke_width=0)

        bg_f = _draw_rgba_overlay(stock_frame, lambda d, ov: [_draw_card(ov, d, it) for it in back_cards])
        mid_f = _composite_behind_speaker(bg_f, stock_frame, speaker_mask)
        return _draw_rgba_overlay(mid_f, lambda d, ov: [_draw_card(ov, d, it) for it in front_cards])

    if key == "lean-in":
        sc = 1.0 + (0.34 if 3 <= idx <= 8 else 0.08 * t)
        zf = _apply_zoom_crop(stock_frame, sc, cy_norm=0.22)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            if 2 <= idx <= 9:
                _draw_glow_text(ov, (64, 54), "FOCUS", f_lg, ACCENT_AMBER, glow_color=ACCENT_ORANGE)
        return _draw_rgba_overlay(zf, _fg)

    if key in ("backdrop-word", "pastel-word", "huge-strike"):
        base = stock_frame.copy()
        if key == "pastel-word":
            tint = np.full_like(base, (196, 181, 253))
            base = np.clip(base.astype(np.float32) * 0.45 + tint.astype(np.float32) * 0.55, 12, 245).astype(np.uint8)
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            drop_y = 26 if key != "backdrop-word" else int(8 + 18 * _eval_bezier_ease(min(1.0, t * 1.8), "Snap Out (Smooth Settle)"))
            word = "BIG" if key == "huge-strike" else ("SOFT" if key == "pastel-word" else "DROP")
            col = ACCENT_CORAL if key == "huge-strike" else (INK_DARK if key == "pastel-word" else ACCENT_AMBER)
            _draw_glow_text(ov, (64, drop_y), word, f_xl, col, stroke_color=INK_DARK, stroke_width=1)
            if key == "huge-strike" and idx >= 5:
                prog = min(1.0, (idx - 4) / 4.0)
                d.line([20, 32, 20 + int(88 * prog), 22], fill=(*ACCENT_CORAL, 245), width=3)
            if key == "pastel-word":
                d.rounded_rectangle([84, 46, 120, 62], radius=4, fill=(*INK_OFFWHITE, 230))
                _draw_glow_text(ov, (102, 54), "Follow", f_sm, ACCENT_VIOLET, stroke_width=0)
        return _behind(_bg)

    if key in ("spotlight", "glitter-spotlight"):
        yy, xx = np.mgrid[0:FRAME_H, 0:FRAME_W].astype(np.float32)
        cx = 64.0 + 10.0 * math.sin(theta)
        cone = np.exp(-(((xx - cx) / 22.0) ** 2 + ((yy - 32.0) / 30.0) ** 2))
        mask = (0.14 + 0.92 * cone)[..., None]
        lit = np.clip(stock_frame.astype(np.float32) * mask, 12, 246).astype(np.uint8)
        def _fg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            d.polygon([(cx - 8, 0), (cx + 8, 0), (cx + 28, 72), (cx - 28, 72)], fill=(250, 235, 190, 28))
            if key == "glitter-spotlight":
                for k in range(6):
                    sx = int((k * 23 + idx * 9) % 120) + 4
                    sy = int((k * 17 + idx * 5) % 64) + 4
                    d.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=(*ACCENT_AMBER, 220))
        return _draw_rgba_overlay(lit, _fg)

    if key == "the-bill":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            h = 10 + min(34, idx * 4)
            d.rectangle([38, 4, 90, 4 + h], fill=(238, 236, 226, 240), outline=(140, 145, 160, 220))
            for row in range(max(1, h // 7)):
                ry = 8 + row * 7
                d.line([43, ry, 84, ry], fill=(40, 44, 56, 200), width=1)
        return _behind(_bg)

    if key == "moody":
        mood = stock_frame.astype(np.float32) * np.array([0.74, 0.92, 1.08], dtype=np.float32)
        yy, xx = np.mgrid[0:FRAME_H, 0:FRAME_W].astype(np.float32)
        vig = np.clip(1.05 - 0.55 * (((xx - 64) / 64) ** 2 + ((yy - 36) / 36) ** 2), 0.35, 1.0)[..., None]
        mood = np.clip(mood * vig * (0.94 + 0.06 * math.sin(theta)), 12, 245).astype(np.uint8)
        return mood

    if key == "swipe":
        split_x = int(16 + 96 * (0.5 - 0.5 * math.cos(theta)))
        warm = np.clip(stock_frame.astype(np.float32) * np.array([1.15, 1.03, 0.86]), 12, 246).astype(np.uint8)
        cool = np.clip(stock_frame.astype(np.float32) * np.array([0.82, 0.96, 1.16]), 12, 246).astype(np.uint8)
        out = cool.copy()
        out[:, :split_x] = warm[:, :split_x]
        return _draw_rgba_overlay(out, lambda d, _o: (
            d.line([split_x, 0, split_x, FRAME_H], fill=(*INK_OFFWHITE, 240), width=2),
            d.ellipse([split_x - 4, 32, split_x + 4, 40], fill=(*ACCENT_AMBER, 245)),
        ))

    if key in ("todo", "checklist"):
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            x0, y0 = (74, 10) if key == "todo" else (34, 42)
            d.rounded_rectangle([x0, y0, x0 + 48, y0 + 26], radius=3, fill=(*BG_CARD, 235), outline=(*ACCENT_EMERALD, 200))
            done = min(3, 1 + idx // 3)
            for r in range(3):
                ry = y0 + 5 + r * 7
                col = ACCENT_EMERALD if r < done else INK_MUTED
                d.rectangle([x0 + 4, ry, x0 + 9, ry + 5], fill=(*col, 240))
                d.line([x0 + 13, ry + 2, x0 + 42, ry + 2], fill=(*INK_OFFWHITE, 210), width=1)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "tap":
        flipped = idx >= 5
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            col = BG_SLATE if flipped else ACCENT_CORAL
            txt = "Following" if flipped else "Follow"
            sc = 0.85 if idx == 4 else 1.0
            hw = int(24 * sc)
            d.rounded_rectangle([64 - hw, 48, 64 + hw, 62], radius=5, fill=(*col, 245), outline=(*INK_OFFWHITE, 180))
            _draw_glow_text(ov, (64, 55), txt, f_sm, INK_OFFWHITE, stroke_width=0)
            if 4 <= idx <= 6:
                rr = 6 + (idx - 4) * 5
                d.ellipse([64 - rr, 55 - rr, 64 + rr, 55 + rr], outline=(*ACCENT_CYAN, 200), width=1)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "pause-point":
        frozen = _STOCK_FRAMES_CACHE[3] if _STOCK_FRAMES_CACHE else stock_frame
        muted = np.clip(frozen.astype(np.float32) * 0.78, 12, 245).astype(np.uint8)
        def _fg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            prog = min(1.0, idx / 6.0)
            d.line([24, 54, int(24 + 28 * prog), int(54 - 24 * prog)], fill=(*ACCENT_AMBER, 245), width=2)
            if prog > 0.7:
                d.ellipse([48, 22, 60, 34], outline=(*ACCENT_CORAL, 245), width=2)
            d.rectangle([8, 6, 11, 16], fill=(*INK_OFFWHITE, 220))
            d.rectangle([14, 6, 17, 16], fill=(*INK_OFFWHITE, 220))
        return _draw_rgba_overlay(muted, _fg)

    if key == "uninstall":
        out = stock_frame.copy()
        shift = int(8 * math.sin(idx * 1.7)) if idx >= 4 else 0
        if shift:
            out[18:30] = np.roll(out[18:30], shift, axis=1)
            out[42:52] = np.roll(out[42:52], -shift, axis=1)
            out[20:24, :, 0] = np.clip(out[20:24, :, 0].astype(np.int16) + 70, 12, 246).astype(np.uint8)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            d.rounded_rectangle([24, 50, 104, 64], radius=3, fill=(*BG_DEEP, 235), outline=(*ACCENT_CORAL, 220))
            d.rectangle([28, 56, 28 + int(72 * t), 60], fill=(*ACCENT_CORAL, 240))
        return _draw_rgba_overlay(out, _fg)

    if key == "reel-frame":
        canvas = np.full_like(stock_frame, BG_DEEP)
        sc = 1.0 - 0.35 * min(1.0, t * 1.4)
        rw, rh = int(42 * (1.0 if sc < 0.7 else 1.2)), int(64 * sc + 20 * (1 - sc))
        small = cv2.resize(stock_frame, (max(24, rw), max(36, rh)), interpolation=cv2.INTER_AREA)
        x0 = (FRAME_W - small.shape[1]) // 2
        y0 = (FRAME_H - small.shape[0]) // 2
        canvas[y0:y0 + small.shape[0], x0:x0 + small.shape[1]] = small
        return _draw_rgba_overlay(canvas, lambda d, _o: (
            d.rounded_rectangle([x0, y0, x0 + small.shape[1], y0 + small.shape[0]], radius=4, outline=(*INK_OFFWHITE, 220), width=1),
            d.ellipse([x0 + small.shape[1] - 8, y0 + small.shape[0] - 10, x0 + small.shape[1] - 3, y0 + small.shape[0] - 5], fill=(*ACCENT_CORAL, 240)),
        ))

    if key == "shortcut-rain":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            keys = ["K", "C", "V", "Z", "S"]
            for k in range(5):
                kx = 16 + k * 23
                ky = (idx * 8 + k * 14) % 72
                d.rounded_rectangle([kx - 7, ky - 6, kx + 7, ky + 6], radius=2, fill=(*BG_SLATE, 235), outline=(*ACCENT_CYAN, 200))
                _draw_glow_text(ov, (kx, ky), keys[k], f_sm, INK_OFFWHITE, stroke_width=0)
        return _behind(_bg)

    if key == "reject-stamp":
        slam = min(1.0, t * 2.2)
        shake_x = 2 if idx in (4, 5) else 0
        base = np.roll(stock_frame, shake_x, axis=1)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            if idx >= 3:
                d.rounded_rectangle([26, 24, 102, 48], radius=3, fill=(244, 63, 94, 48), outline=(*ACCENT_CORAL, 245), width=2)
                _draw_glow_text(ov, (64, 36), "REJECTED", f_md, ACCENT_CORAL, stroke_color=INK_DARK, stroke_width=1)
        return _draw_rgba_overlay(base, _fg)

    if key == "countdown-flip":
        num = "3" if idx < 4 else ("2" if idx < 8 else "1")
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            d.rounded_rectangle([52, 4, 76, 22], radius=3, fill=(*BG_DEEP, 240), outline=(*ACCENT_AMBER, 220))
            d.line([52, 13, 76, 13], fill=(*INK_DARK, 220), width=1)
            _draw_glow_text(ov, (64, 13), num, f_md, ACCENT_AMBER, stroke_width=0)
        return _behind(_bg)

    if key == "rabbit-hole":
        out = stock_frame.copy()
        for layer in range(1, 5):
            sc = max(0.28, 1.0 - 0.17 * layer - 0.04 * (idx % 3))
            small = cv2.resize(stock_frame, (int(FRAME_W * sc), int(FRAME_H * sc)), interpolation=cv2.INTER_AREA)
            x0 = (FRAME_W - small.shape[1]) // 2
            y0 = (FRAME_H - small.shape[0]) // 2
            out[y0:y0 + small.shape[0], x0:x0 + small.shape[1]] = small
        return _draw_rgba_overlay(out, lambda d, _o: d.rectangle([28, 16, 100, 56], outline=(*ACCENT_VIOLET, 210), width=1))

    if key == "cover-star":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (64, 13), "VOGUE", f_lg, ACCENT_CORAL, stroke_color=INK_DARK, stroke_width=1)
        mid = _behind(_bg)
        return _draw_rgba_overlay(mid, lambda d, _o: (
            d.rectangle([3, 3, FRAME_W - 4, FRAME_H - 4], outline=(*INK_OFFWHITE, 215), width=2),
            d.rectangle([10, 54, 28, 64], fill=(*INK_OFFWHITE, 220)),
        ))

    if key == "scribble":
        def _fg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            pts = [(26, 44), (36, 18), (64, 8), (94, 18), (104, 44)]
            lim = max(2, int(2 + 3 * t))
            d.line(pts[:lim], fill=(*ACCENT_AMBER, 240), width=2)
            d.arc([20, 10, 108, 60], start=190, end=190 + int(160 * t), fill=(*ACCENT_CYAN, 230), width=2)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "red-collage":
        gray = cv2.cvtColor(cv2.cvtColor(stock_frame, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (64, 24), "BOLD", f_xl, ACCENT_CORAL, stroke_color=INK_DARK, stroke_width=1)
            d.rectangle([6, 40, 38, 49], fill=(*INK_OFFWHITE, 235))
            d.rectangle([6, 52, 34, 61], fill=(*ACCENT_CORAL, 235))
        bg_f = _draw_rgba_overlay(gray, _bg)
        return _composite_behind_speaker(bg_f, gray, speaker_mask)

    if key == "split-headline":
        slide = int(28 * _eval_bezier_ease(min(1.0, t * 1.6), "Snap Out (Smooth Settle)"))
        out = stock_frame.copy()
        shifted = np.roll(out, slide // 2, axis=0)
        return _draw_rgba_overlay(shifted, lambda d, ov: (
            d.rectangle([0, 0, FRAME_W, slide], fill=(*INK_OFFWHITE, 245)),
            _draw_glow_text(ov, (64, max(6, slide // 2)), "HEADLINE", f_md, INK_DARK, stroke_width=0) if slide > 10 else None,
        ))

    if key == "check-pills":
        grid_bg = np.full_like(stock_frame, (24, 32, 48))
        grid_bg[::8, :, :] = (38, 52, 78)
        grid_bg[:, ::8, :] = (38, 52, 78)
        comp = _composite_behind_speaker(grid_bg, stock_frame, speaker_mask)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            for k in range(3):
                px = 10 + k * 38
                active = k <= int(t * 2.9)
                col = ACCENT_CYAN if active else BG_SLATE
                d.rounded_rectangle([px, 50, px + 32, 62], radius=5, fill=(*col, 235), outline=(*INK_OFFWHITE, 180))
                _draw_glow_text(ov, (px + 16, 56), "OK" if active else "...", f_sm, INK_DARK if active else INK_MUTED, stroke_width=0)
        return _draw_rgba_overlay(comp, _fg)

    if key == "headline-box":
        zf = _apply_zoom_crop(stock_frame, 1.0 + 0.14 * t, cy_norm=0.1)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (64, 44), "TOP LINE", f_sm, INK_OFFWHITE)
            d.rounded_rectangle([26, 51, 102, 65], radius=2, fill=(*INK_OFFWHITE, 245))
            _draw_glow_text(ov, (64, 58), "BOXED HOOK", f_sm, INK_DARK, stroke_width=0)
        return _draw_rgba_overlay(zf, _fg)

    if key == "profile-wall":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            for r in range(3):
                for c in range(4):
                    x0, y0 = 6 + c * 30, 4 + r * 22
                    d.rounded_rectangle([x0, y0, x0 + 26, y0 + 18], radius=2, fill=(*BG_SLATE, 225), outline=(*ACCENT_CYAN, 120))
        mid = _behind(_bg)
        return _draw_rgba_overlay(mid, lambda d, ov: (
            d.rounded_rectangle([40, 52, 88, 66], radius=4, fill=(*BG_DEEP, 240), outline=(*ACCENT_AMBER, 220)),
            _draw_glow_text(ov, (64, 59), f"{120 + idx * 45}K", f_sm, ACCENT_AMBER, stroke_width=0),
        ))

    if key == "tier-list":
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            tiers = [("S", ACCENT_CORAL), ("A", ACCENT_ORANGE), ("B", ACCENT_AMBER)]
            for r, (lbl, col) in enumerate(tiers):
                y0 = 14 + r * 16
                d.rectangle([16, y0, 30, y0 + 13], fill=(*col, 240))
                d.rectangle([30, y0, 112, y0 + 13], fill=(*BG_CARD, 220), outline=(*BG_SLATE, 200))
                _draw_glow_text(ov, (23, y0 + 6), lbl, f_sm, INK_DARK, stroke_width=0)
            bx = int(95 - 50 * min(1.0, t * 1.4))
            by = int(52 - 31 * min(1.0, t * 1.4))
            d.rounded_rectangle([bx - 8, by - 5, bx + 8, by + 5], radius=2, fill=(*ACCENT_CYAN, 245))
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "broll-split":
        out = stock_frame.copy()
        top_b = np.full((34, FRAME_W, 3), (30, 44, 68), dtype=np.uint8)
        top_b[:, ::16] = (46, 68, 102)
        out[:34, :] = top_b
        return _draw_rgba_overlay(out, lambda d, ov: (
            d.line([0, 34, FRAME_W, 34], fill=(*INK_OFFWHITE, 230), width=2),
            d.rounded_rectangle([84, 8, 120, 22], radius=3, fill=(*ACCENT_AMBER, 245)),
            _draw_glow_text(ov, (102, 15), "$99", f_sm, INK_DARK, stroke_width=0),
        ))

    if key == "phone-fan":
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (64, 12), "THREE REELS", f_sm, INK_OFFWHITE)
            for k in range(3):
                ang = (-1 + k) * (0.28 + 0.1 * math.sin(theta))
                cx = 64 + int(ang * 44)
                cy = 44 + abs(k - 1) * 4
                d.rounded_rectangle([cx - 12, cy - 18, cx + 12, cy + 18], radius=3, fill=(*BG_CARD, 240), outline=(*ACCENT_CYAN, 220), width=1)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "dot-reveal":
        if idx >= 8:
            return stock_frame.copy()
        dots = np.full_like(stock_frame, BG_DEEP)
        step = max(2, 6 - idx // 2)
        dots[::step, ::step] = stock_frame[::step, ::step]
        return cv2.GaussianBlur(dots, (3, 3), 0) if idx < 5 else dots

    if key == "headline-wall":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            for r in range(min(5, 1 + idx // 2)):
                y0 = 6 + r * 11
                d.rectangle([10 + (r % 2) * 8, y0, 110, y0 + 8], fill=(*INK_OFFWHITE, 220))
        mid = _behind(_bg)
        return _draw_rgba_overlay(mid, lambda d, ov: (
            _draw_glow_text(ov, (64, 54), "2.4M VIEWS", f_md, ACCENT_AMBER, glow_color=ACCENT_ORANGE) if idx >= 6 else None
        ))

    if key == "glass-widgets":
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            dy = int(2 * math.sin(theta))
            d.rounded_rectangle([8, 12 + dy, 44, 34 + dy], radius=4, fill=(220, 232, 248, 56), outline=(*INK_OFFWHITE, 175))
            d.rounded_rectangle([84, 14 - dy, 120, 36 - dy], radius=4, fill=(220, 232, 248, 56), outline=(*ACCENT_CYAN, 185))
            d.rounded_rectangle([38, 52, 90, 64], radius=5, fill=(*BG_CARD, 215), outline=(*ACCENT_VIOLET, 220))
            _draw_glow_text(ov, (64, 58), "Claude FX", f_sm, INK_OFFWHITE, stroke_width=0)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "timeline":
        graded = np.clip(stock_frame.astype(np.float32) * np.array([1.15, 0.72, 0.72]), 12, 245).astype(np.uint8)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            d.ellipse([8, 7, 13, 12], fill=(*ACCENT_CORAL, 245))
            _draw_glow_text(ov, (26, 10), "REC", f_sm, ACCENT_CORAL, stroke_width=0)
            d.rectangle([4, 48, 124, 68], fill=(*BG_DEEP, 230))
            d.rounded_rectangle([10, 52, 48, 60], radius=2, fill=(*ACCENT_CYAN, 215))
            d.rounded_rectangle([52, 52, 94, 60], radius=2, fill=(*ACCENT_AMBER, 215))
            ph = int(12 + 104 * t)
            d.line([ph, 46, ph, 70], fill=(*ACCENT_CORAL, 245), width=2)
        return _draw_rgba_overlay(graded, _fg)

    if key == "comment-box":
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            d.rounded_rectangle([24, 4, 104, 24], radius=4, fill=(*INK_OFFWHITE, 238))
            _draw_glow_text(ov, (56, 14), "Nice edit!", f_sm, INK_DARK, stroke_width=0)
            if idx >= 5:
                d.ellipse([90, 10, 99, 19], fill=(*ACCENT_CORAL, 245))
        return _draw_rgba_overlay(stock_frame, _fg)

    if key in ("liquid-glass-graph", "over-the-shoulder-zoom"):
        frame = stock_frame
        if key == "over-the-shoulder-zoom":
            cx = -0.32 if idx < 6 else 0.32
            frame = _apply_zoom_crop(stock_frame, 1.24, cx_norm=cx, cy_norm=0.22)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            x0, y0 = (26, 40) if key == "liquid-glass-graph" else (74 if idx < 6 else 10, 14)
            d.rounded_rectangle([x0, y0, x0 + 46, y0 + 26], radius=4, fill=(220, 236, 250, 58), outline=(*ACCENT_CYAN, 200))
            pts = [(x0 + 5 + k * 9, y0 + 21 - int((k + 1) * 3.5 * min(1.0, t * 1.3 + 0.25))) for k in range(5)]
            d.line(pts, fill=(*ACCENT_EMERALD, 245), width=2)
        return _draw_rgba_overlay(frame, _fg)

    if key == "apple-toggles":
        def _fg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            d.rounded_rectangle([28, 42, 100, 68], radius=4, fill=(*BG_CARD, 238), outline=(*INK_MUTED, 160))
            for r in range(2):
                y0 = 46 + r * 11
                on = (r == 0 and idx >= 3) or (r == 1 and idx >= 7)
                d.line([34, y0 + 4, 68, y0 + 4], fill=(*INK_OFFWHITE, 210), width=2)
                d.rounded_rectangle([76, y0, 94, y0 + 8], radius=4, fill=(*(ACCENT_EMERALD if on else BG_SLATE), 245))
                kx = 89 if on else 80
                d.ellipse([kx - 3, y0 + 1, kx + 3, y0 + 7], fill=(*INK_OFFWHITE, 250))
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "led-sign":
        dim = np.clip(stock_frame.astype(np.float32) * 0.45, 12, 245).astype(np.uint8)
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            d.rounded_rectangle([14, 8, 114, 28], radius=2, fill=(*INK_DARK, 245), outline=(*ACCENT_ORANGE, 210))
            msg = "LIVE NOW"[: max(2, int(2 + 6 * t))]
            _draw_glow_text(ov, (64, 18), msg, f_md, ACCENT_ORANGE, glow_color=ACCENT_CORAL, stroke_width=0)
        return _composite_behind_speaker(_draw_rgba_overlay(dim, _bg), dim, speaker_mask)

    if key == "slow-push":
        sc = 1.0 + 0.36 * _eval_bezier_ease(t, "Ease In-Out")
        zf = _apply_zoom_crop(stock_frame, sc, cy_norm=0.22)
        if idx >= 4:
            blur_zf = cv2.GaussianBlur(zf, (5, 5), 0)
            return _composite_behind_speaker(blur_zf, zf, speaker_mask)
        return zf

    if key == "messages":
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            n_msg = 1 + min(2, idx // 3)
            for m in range(n_msg):
                y0 = 54 - m * 14
                d.rounded_rectangle([20, y0, 108, y0 + 11], radius=4, fill=(242, 240, 232, 235), outline=(*ACCENT_CYAN, 170))
                _draw_glow_text(ov, (64, y0 + 5), f"New alert #{m + 1}", f_sm, INK_DARK, stroke_width=0)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "place-in-grid":
        canvas = np.full_like(stock_frame, BG_DEEP)
        tile_w, tile_h = 34, 20
        thumb = cv2.resize(stock_frame, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        show_n = min(8, idx)
        pals = [ACCENT_CYAN, ACCENT_CORAL, ACCENT_AMBER, ACCENT_VIOLET, ACCENT_EMERALD, ACCENT_ORANGE, ACCENT_TEAL, ACCENT_PINK]
        k = 0
        for r in range(3):
            for c in range(3):
                x0, y0 = 10 + c * 37, 4 + r * 22
                if r == 1 and c == 1:
                    canvas[y0:y0 + tile_h, x0:x0 + tile_w] = thumb
                else:
                    if k < show_n:
                        canvas[y0:y0 + tile_h, x0:x0 + tile_w] = np.clip(np.array(pals[k]) * 0.45 + 24, 16, 220).astype(np.uint8)
                    k += 1
        return canvas

    if key == "tape-label":
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            if idx >= 2:
                d.polygon([(38, 49), (92, 45), (93, 59), (39, 63)], fill=(*ACCENT_AMBER, 240))
                _draw_glow_text(ov, (65, 54), "STEP 01", f_sm, INK_DARK, stroke_width=0)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "select-resize":
        pad = int(6 * t)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            x0, y0, x1, y1 = 40 - pad, 42 - pad // 2, 88 + pad, 60 + pad // 2
            d.rectangle([x0, y0, x1, y1], outline=(*ACCENT_CYAN, 245), width=1)
            for hx, hy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                d.rectangle([hx - 2, hy - 2, hx + 2, hy + 2], fill=(*INK_OFFWHITE, 250), outline=(*ACCENT_CYAN, 245))
            _draw_glow_text(ov, (64, 51), f"{10 + idx * 8}%", f_sm, INK_OFFWHITE)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "wave-trim":
        def _fg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            d.rounded_rectangle([12, 48, 116, 66], radius=3, fill=(*BG_DEEP, 230), outline=(*BG_SLATE, 220))
            gap = max(2, int(18 * (1.0 - t)))
            for b in range(18):
                bx = 18 + b * 5 - (gap if b > 8 else 0)
                if 16 <= bx <= 112:
                    bh = 3 + ((b * 7) % 10)
                    col = ACCENT_TEAL if b not in (7, 8) else ACCENT_CORAL
                    d.line([bx, 57 - bh // 2, bx, 57 + bh // 2], fill=(*col, 240), width=2)
        return _draw_rgba_overlay(stock_frame, _fg)

    if key == "crayon-write":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (64, 18), "DRAW"[: max(1, int(1 + 3 * t))], f_lg, ACCENT_CORAL, stroke_width=0)
            if idx >= 5:
                prog = min(1.0, (idx - 4) / 5.0)
                d.line([30, 29, 30 + int(68 * prog), 29], fill=(*ACCENT_CORAL, 235), width=2)
        return _behind(_bg)

    if key == "fan-build":
        def _bg(d: ImageDraw.ImageDraw, _ov: Image.Image) -> None:
            n = 1 + min(4, idx // 2)
            pals = [ACCENT_CYAN, ACCENT_AMBER, ACCENT_CORAL, ACCENT_VIOLET, ACCENT_EMERALD]
            for k in range(n):
                cx = 36 + k * 14
                cy = 24 + abs(k - 2) * 3
                d.rounded_rectangle([cx - 9, cy - 12, cx + 9, cy + 12], radius=2, fill=(*pals[k], 235), outline=(*INK_DARK, 220))
        return _behind(_bg)

    if key == "fire-word":
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (60, 22), "FIRE", f_lg, INK_OFFWHITE, glow_color=ACCENT_ORANGE, glow_radius=3.0)
            fx, fy = 98, 22 - (idx % 3)
            d.polygon([(fx, fy - 12), (fx + 7, fy + 2), (fx - 7, fy + 2)], fill=(*ACCENT_ORANGE, 235))
            d.polygon([(fx, fy - 7), (fx + 4, fy + 2), (fx - 4, fy + 2)], fill=(*ACCENT_AMBER, 245))
        return _behind(_bg)

    if key == "knockout-text":
        block = np.full_like(stock_frame, ACCENT_CORAL)
        mask_img = Image.new("L", (FRAME_W, FRAME_H), 0)
        md = ImageDraw.Draw(mask_img)
        md.text((64, 36), "CUT", font=f_xl, fill=255, anchor="mm")
        m_arr = (np.asarray(mask_img, dtype=np.float32) / 255.0)[..., None]
        band = np.zeros_like(m_arr)
        band[20:52, 12:116] = 1.0
        comp = stock_frame.astype(np.float32) * (1.0 - band * (1.0 - m_arr)) + block.astype(np.float32) * (band * (1.0 - m_arr))
        return np.clip(comp, 12, 245).astype(np.uint8)

    if key == "confetti-slam":
        pals = [ACCENT_AMBER, ACCENT_CYAN, ACCENT_CORAL, ACCENT_EMERALD, ACCENT_VIOLET]
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            _draw_glow_text(ov, (64, 15), "BOOM!", f_lg, ACCENT_AMBER)
            for k in range(8):
                cx = int((64 + math.cos(k * 0.9) * (12 + idx * 5)) % FRAME_W)
                cy = int((22 + math.sin(k * 1.1) * (8 + idx * 3)) % FRAME_H)
                d.rectangle([cx - 2, cy - 1, cx + 2, cy + 1], fill=(*pals[k % len(pals)], 230))
        mid = _behind(_bg)
        return _draw_rgba_overlay(mid, lambda d, _o: [
            d.rectangle([int((64 + math.cos(k * 1.3 + 0.5) * (14 + idx * 4)) % FRAME_W) - 2, int((26 + idx * 3 + k * 4) % FRAME_H) - 1,
                         int((64 + math.cos(k * 1.3 + 0.5) * (14 + idx * 4)) % FRAME_W) + 2, int((26 + idx * 3 + k * 4) % FRAME_H) + 1],
                        fill=(*pals[k % len(pals)], 240))
            for k in range(6)
        ])

    if key == "speed-ramp":
        pulse = math.sin(math.pi * t) ** 2
        zf = _apply_zoom_crop(stock_frame, 1.0 + 0.28 * pulse, cy_norm=0.15)
        def _fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            d.rounded_rectangle([32, 5, 96, 22], radius=3, fill=(*BG_DEEP, 225), outline=(*ACCENT_CYAN, 200))
            pts = [(38 + k * 10, 18 - int(8 * math.sin(math.pi * (k / 5.0)))) for k in range(6)]
            d.line(pts, fill=(*ACCENT_AMBER, 240), width=2)
            _draw_glow_text(ov, (64, 13), f"{1.0 + 3.0 * pulse:.1f}x", f_sm, ACCENT_CYAN, stroke_width=0)
        return _draw_rgba_overlay(zf, _fg)

    if key == "match-cut":
        pals = [(232, 226, 212), (210, 224, 240), (242, 220, 220), (220, 236, 224)]
        def _bg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            bg_c = pals[idx % len(pals)]
            d.rectangle([10, 6, 118, 36], fill=(*bg_c, 225), outline=(*INK_DARK, 180))
            _draw_glow_text(ov, (64, 21), "NEWS", f_lg, INK_DARK, stroke_width=0)
        return _behind(_bg)

    # Generic kinetic badge fallback for any custom/future fx
    desc = str(meta.get("description") or fx_name).strip()
    label = fx_name.replace("-", " ").upper()[:12]
    def _generic(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
        d.rounded_rectangle([14, 46, 114, 66], radius=4, fill=(*BG_DEEP, 235), outline=(*ACCENT_CYAN, 220))
        bar_w = int(90 * (0.2 + 0.8 * (0.5 - 0.5 * math.cos(theta))))
        d.rectangle([19, 61, 19 + bar_w, 63], fill=(*ACCENT_AMBER, 235))
        _draw_glow_text(ov, (64, 54), label or desc[:10], f_sm, INK_OFFWHITE, stroke_width=0)
    return _draw_rgba_overlay(stock_frame, _generic)


def _render_caption_or_spatial_frame(
    category: str,
    item_id: str,
    idx: int,
    stock_frame: np.ndarray,
    speaker_mask: np.ndarray,
    meta: dict[str, Any],
) -> np.ndarray:
    """Render caption presets, intro/outro/loop animations, spatial body-tracking modes, ref/clone packs."""
    t = idx / float(FRAME_COUNT - 1)
    theta = 2.0 * math.pi * (idx / float(FRAME_COUNT))
    preset = dict(ops.CAPTION_PRESETS.get(item_id, {})) if category == "caption_preset" else {}
    merged = {**preset, **meta}

    # Resolve colors cleanly from preset or ref_style/clone_pack
    cs = dict(merged.get("caption_style") or {})
    beats = list(merged.get("beats") or [])
    beat0 = dict(beats[0]) if beats and isinstance(beats[0], dict) else {}
    primary_rgb = _parse_hex_rgb(
        cs.get("primary_color_hex") or merged.get("primary_color_hex") or beat0.get("text_color"),
        INK_OFFWHITE,
    )
    if "color" in preset and isinstance(preset["color"], (tuple, list)) and len(preset["color"]) >= 3:
        primary_rgb = tuple(max(12, min(248, int(round(float(c) * 255)))) for c in preset["color"][:3])
    hl_rgb = _parse_hex_rgb(
        cs.get("highlight_color_hex") or merged.get("highlight_color_hex") or beat0.get("highlight_color"),
        ACCENT_AMBER,
    )
    glow_hex = str(cs.get("glow_color_hex") or merged.get("glow_color_hex") or beat0.get("glow_color") or "").strip()
    glow_rgb = _parse_hex_rgb(glow_hex) if glow_hex else None
    border_hex = str(cs.get("border_color_hex") or merged.get("border_color_hex") or beat0.get("border_color") or "").strip()
    border_rgb = _parse_hex_rgb(border_hex, INK_DARK) if border_hex or preset.get("border_color") is not None else INK_DARK
    bg_hex = str(cs.get("bg_color_hex") or merged.get("bg_color_hex") or preset.get("bg_color") or beat0.get("bg_color") or "").strip()

    f_cap = _get_pil_font(12)
    f_sm = _get_pil_font(9)
    low = item_id.lower()
    be = dict(merged.get("body_engagement") or {})
    spatial_mode = item_id if category == "spatial_mode" else str(be.get("mode") or merged.get("body_mode") or "standard_overlay")
    kf_anim = str(cs.get("kf_anim") or merged.get("kf_anim") or "pop-in").lower()

    # Spatial mode anchors + motion behavior
    cx, cy = 64.0, 56.0
    scale = 1.0
    alpha_mult = 1.0
    behind = False

    if category in ("caption_intro", "caption_outro", "caption_loop") or kf_anim:
        if "fade" in low or kf_anim == "fade-in" or category == "caption_outro" and "fade" in low:
            alpha_mult = min(1.0, t * 2.0) if category != "caption_outro" else max(0.15, 1.0 - t)
        elif "slide" in low or "rise" in low or kf_anim in ("rise-in", "slide-in"):
            cy += (1.0 - _eval_bezier_ease(min(1.0, t * 1.7), "Snap Out (Smooth Settle)")) * 14.0
        elif "type" in low or "word" in low:
            pass
        elif "wave" in low or "bounce" in low or "pop" in low or category == "caption_loop":
            scale = 0.85 + 0.22 * math.sin(theta * 2.0 if category == "caption_loop" else min(math.pi, t * math.pi * 1.4))
            cy += 2.5 * math.sin(theta)
        elif "glitch" in low:
            cx += 3.5 * math.sin(idx * 2.4) if (idx % 3 == 0) else 0.0
        elif "spin" in low or "flip" in low or "zoom" in low or "scale" in low:
            scale = 0.45 + 0.55 * _eval_bezier_ease(min(1.0, t * 1.7), "Ease In-Out")

    if spatial_mode == "above_head":
        cx = 64.0 + 1.5 * math.sin(theta)
        cy = 11.0 + 1.1 * math.cos(theta)
    elif spatial_mode == "head_arc":
        cx = 64.0 + 1.5 * math.sin(theta)
        cy = 13.0
    elif spatial_mode == "mouth_origin":
        p = _eval_bezier_ease(min(1.0, t * 1.5), "Snap Out (Smooth Settle)")
        cx = 64.0 + p * 18.0
        cy = 31.0 - p * 12.0
        scale = 0.45 + 0.55 * p
    elif spatial_mode == "hand_origin":
        p = _eval_bezier_ease(min(1.0, t * 1.5), "Snap Out (Smooth Settle)")
        hx = 87.0 + 1.4 * math.cos(theta)
        hy = 48.0 - 3.2 * math.sin(theta)
        cx = hx - p * 16.0
        cy = hy - p * 22.0
        scale = 0.40 + 0.60 * p
    elif spatial_mode == "face_side":
        cx = 26.0
        cy = 28.0 + 1.2 * math.cos(theta)
    elif spatial_mode == "chest_torso":
        cx = 64.0 + 1.2 * math.sin(theta)
        cy = 50.0
    elif spatial_mode == "empty_space":
        cx = 26.0
        cy = 18.0
    elif spatial_mode == "custom_point":
        p = _eval_bezier_ease(min(1.0, t * 1.6), "Snap Out (Smooth Settle)")
        cx = 28.0 + p * 36.0
        cy = 24.0 + p * 28.0
        scale = 0.4 + 0.6 * p
    elif spatial_mode == "behind_subject":
        cx = 64.0
        cy = 28.0
        behind = True

    ov = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if spatial_mode in ("hand_origin", "mouth_origin", "custom_point"):
        ox, oy = (87, 48) if spatial_mode == "hand_origin" else ((64, 31) if spatial_mode == "mouth_origin" else (28, 24))
        d.ellipse([ox - 3, oy - 3, ox + 3, oy + 3], outline=(*ACCENT_CYAN, 220), width=1)

    if bg_hex:
        bg_c = _parse_hex_rgb(bg_hex, BG_CARD)
        d.rounded_rectangle([cx - 38, cy - 9, cx + 38, cy + 9], radius=4, fill=(*bg_c, 215))

    if spatial_mode == "head_arc":
        letters = list("ARC TEXT")
        for li, ch in enumerate(letters):
            ang = -0.65 + (li / max(1, len(letters) - 1)) * 1.30
            lx = cx + math.sin(ang) * 26.0
            ly = 24.0 - math.cos(ang) * 14.0 + 1.5 * math.sin(theta + li * 0.5)
            _draw_glow_text(ov, (lx, ly), ch, f_sm, hl_rgb if li >= 4 else primary_rgb, stroke_color=border_rgb, glow_color=glow_rgb)
    elif behind:
        _draw_glow_text(ov, (cx, cy), "BEHIND", _get_pil_font(20), hl_rgb, stroke_color=border_rgb, stroke_width=1, glow_color=glow_rgb)
    else:
        full_w1, full_w2 = "HOOK", "NOW"
        if "type" in low or "word" in low:
            vis = max(1, int(round((len(full_w1) + len(full_w2)) * min(1.0, t * 1.25))))
            joined = (full_w1 + " " + full_w2)[:vis]
            _draw_glow_text(ov, (cx, cy), joined, f_cap, primary_rgb, stroke_color=border_rgb, glow_color=glow_rgb)
        else:
            sz_eff = max(8, min(18, int(round(12 * scale))))
            f_dyn = _get_pil_font(sz_eff)
            _draw_glow_text(ov, (cx - 17, cy), full_w1, f_dyn, primary_rgb, stroke_color=border_rgb, glow_color=glow_rgb)
            _draw_glow_text(ov, (cx + 18, cy), full_w2, f_dyn, hl_rgb, stroke_color=border_rgb, glow_color=glow_rgb or hl_rgb)

    if category in ("ref_style", "clone_pack"):
        badge = "CLONE" if category == "clone_pack" else "REF"
        d.rounded_rectangle([4, 4, 34, 15], radius=2, fill=(*BG_DEEP, 220), outline=(*ACCENT_CYAN, 200))
        _draw_glow_text(ov, (19, 9), badge, _get_pil_font(7), ACCENT_CYAN, stroke_width=0)
        if beats:
            d.rounded_rectangle([96, 4, 124, 15], radius=2, fill=(*BG_DEEP, 220), outline=(*ACCENT_AMBER, 200))
            _draw_glow_text(ov, (110, 9), f"{len(beats)}B", _get_pil_font(7), ACCENT_AMBER, stroke_width=0)

    ov_arr = np.asarray(ov, dtype=np.uint8)
    alpha = (ov_arr[..., 3:4].astype(np.float32) / 255.0) * alpha_mult
    comp = stock_frame.astype(np.float32) * (1.0 - alpha) + ov_arr[..., :3].astype(np.float32) * alpha
    out = np.clip(comp, 12, 246).astype(np.uint8)
    if behind:
        return _composite_behind_speaker(out, stock_frame, speaker_mask)
    return out


def _render_zoom_or_reframe_frame(
    category: str,
    item_id: str,
    idx: int,
    stock_frame: np.ndarray,
    meta: dict[str, Any],
) -> np.ndarray:
    """Render animated zoom reticle / crop window & velocity trace at exact curve speed."""
    t = idx / float(FRAME_COUNT - 1)
    low = item_id.lower()
    out_r = meta.get("out_r")
    in_r = meta.get("in_r")
    handles = (float(out_r), float(in_r)) if (out_r is not None and in_r is not None) else None
    amt_pct = float(meta.get("amount_pct", 128.0))
    max_scale = max(1.08, min(1.85, amt_pct / 100.0))

    curve_name = item_id if item_id in CURVE_PROFILES else str(meta.get("curve_profile") or "Ease In-Out")
    if "whip" in low and handles is None:
        curve_name = "Whip (Steep Snappy)"
    elif "snap" in low and handles is None:
        curve_name = "Snap Out (Smooth Settle)"
    elif "slow" in low and handles is None:
        curve_name = "Slow Start (Whip In)"

    ease = _eval_bezier_ease(t, curve_name, handles=handles)
    cx_off, cy_off = 0.0, 0.14
    if "stair" in low:
        ease = math.floor(t * 3.0) / 3.0
    elif "punch" in low:
        ease = 1.0 if 2 <= idx <= 8 else 0.0
    elif "pan" in low or "sweep" in low:
        cx_off = -0.55 + 1.10 * ease
        ease = 0.55

    if category == "reframe_style":
        cx_off = 0.25 * math.sin(2.0 * math.pi * t)
        aspect_map = {"9:16": (36, 64), "4:5": (50, 62), "1:1": (58, 58), "16:9": (96, 54)}
        bw, bh = (72, 48)
        for ak, dims in aspect_map.items():
            if ak in item_id:
                bw, bh = dims
                break
        def _reframe_fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
            x0 = int(64 + cx_off * 24 - bw // 2)
            y0 = int(36 - bh // 2)
            d.rectangle([0, 0, FRAME_W, FRAME_H], fill=(*BG_DEEP, 115))
            d.rectangle([x0, y0, x0 + bw, y0 + bh], outline=(*ACCENT_CYAN, 245), width=2)
            _draw_glow_text(ov, (x0 + bw // 2, y0 + 8), item_id[:8], _get_pil_font(8), ACCENT_AMBER, stroke_width=0)
        return _draw_rgba_overlay(stock_frame, _reframe_fg)

    cur_scale = 1.0 + (max_scale - 1.0) * ease
    zoomed = _apply_zoom_crop(stock_frame, cur_scale, cx_norm=cx_off, cy_norm=cy_off)
    def _zoom_fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
        rw = int((FRAME_W / cur_scale) * 0.62)
        rh = int((FRAME_H / cur_scale) * 0.62)
        cx, cy = int(64 + cx_off * 18), int(32 - cy_off * 10)
        d.rectangle([cx - rw // 2, cy - rh // 2, cx + rw // 2, cy + rh // 2], outline=(*ACCENT_AMBER, 220), width=1)
        d.line([cx - 5, cy, cx + 5, cy], fill=(*ACCENT_CYAN, 240), width=1)
        d.line([cx, cy - 5, cx, cy + 5], fill=(*ACCENT_CYAN, 240), width=1)
        # Mini velocity curve inset at bottom-left
        d.rounded_rectangle([4, 48, 38, 68], radius=2, fill=(*BG_DEEP, 225), outline=(*BG_SLATE, 220))
        pts = [(7 + k * 5, 65 - int(13 * _eval_bezier_ease(k / 5.0, curve_name, handles=handles))) for k in range(6)]
        d.line(pts, fill=(*ACCENT_CYAN, 235), width=1)
        px = 7 + int(25 * t)
        py = 65 - int(13 * ease)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(*ACCENT_AMBER, 250))
    return _draw_rgba_overlay(zoomed, _zoom_fg)


def _render_capcut_fx_filter_mask_transition(
    category: str,
    item_id: str,
    idx: int,
    stock_frame: np.ndarray,
    meta: dict[str, Any],
) -> np.ndarray:
    """Render animated color tint, vignette, split-wipe, mask cutout, or glow ring previews."""
    t = idx / float(FRAME_COUNT - 1)
    theta = 2.0 * math.pi * (idx / float(FRAME_COUNT))
    low = item_id.lower()

    if category == "filter":
        if "warm" in low or "gold" in low or "sunset" in low or "amber" in low:
            mul = np.array([1.22, 1.04, 0.80], dtype=np.float32)
        elif "noir" in low or "bw" in low or "mono" in low:
            gray = cv2.cvtColor(cv2.cvtColor(stock_frame, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB)
            mul = np.array([1.0, 1.0, 1.0], dtype=np.float32)
            stock_frame = gray
        elif "teal" in low or "cyber" in low or "cool" in low or "blue" in low:
            mul = np.array([0.80, 1.04, 1.24], dtype=np.float32)
        else:
            mul = np.array([1.08, 0.96, 1.18], dtype=np.float32)
        graded = np.clip(stock_frame.astype(np.float32) * mul, 12, 246).astype(np.uint8)
        split = int(FRAME_W * (0.2 + 0.65 * (0.5 - 0.5 * math.cos(theta))))
        out = stock_frame.copy()
        out[:, :split] = graded[:, :split]
        return _draw_rgba_overlay(out, lambda d, _o: d.line([split, 0, split, FRAME_H], fill=(*ACCENT_AMBER, 220), width=1))

    if category == "mask":
        bg = np.full_like(stock_frame, BG_DEEP)
        bg[::6, :] = BG_SLATE
        mask = np.zeros((FRAME_H, FRAME_W), dtype=np.uint8)
        if "circle" in low or "radial" in low or "oval" in low:
            r = int(12 + 24 * (0.5 - 0.5 * math.cos(theta)))
            cv2.circle(mask, (64, 34), r, 255, -1)
        elif "split" in low or "line" in low or "mirror" in low:
            w = int(18 + 80 * (0.5 - 0.5 * math.cos(theta)))
            cv2.rectangle(mask, (64 - w // 2, 0), (64 + w // 2, FRAME_H), 255, -1)
        else:
            sz = int(14 + 22 * (0.5 - 0.5 * math.cos(theta)))
            cv2.rectangle(mask, (64 - sz, 36 - sz // 2), (64 + sz, 36 + sz // 2), 255, -1)
        m = (mask.astype(np.float32) / 255.0)[..., None]
        out = np.clip(bg.astype(np.float32) * (1.0 - m) + stock_frame.astype(np.float32) * m, 12, 246).astype(np.uint8)
        return out

    if category == "transition":
        scene_a = stock_frame.copy()
        scene_b = np.clip(stock_frame.astype(np.float32) * np.array([1.22, 0.96, 0.78]), 12, 246).astype(np.uint8)
        p = _eval_bezier_ease(t, "Ease In-Out")
        if "zoom" in low or "pull" in low:
            return _apply_zoom_crop(scene_a if p < 0.5 else scene_b, 1.0 + 0.55 * math.sin(math.pi * p))
        if "fade" in low or "dissolve" in low or "mix" in low:
            return np.clip(scene_a.astype(np.float32) * (1.0 - p) + scene_b.astype(np.float32) * p, 12, 246).astype(np.uint8)
        wipe = int(FRAME_W * p)
        out = scene_a.copy()
        out[:, :wipe] = scene_b[:, :wipe]
        return _draw_rgba_overlay(out, lambda d, _o: d.line([wipe, 0, wipe, FRAME_H], fill=(*ACCENT_CYAN, 240), width=2))

    # capcut_fx: animated glow ring + shimmer sweep
    def _fx_fg(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
        r = 16 + int(8 * math.sin(theta))
        d.ellipse([64 - r, 34 - r, 64 + r, 34 + r], outline=(*ACCENT_CYAN, 210), width=2)
        sx = int(12 + 104 * t)
        d.line([sx, 0, sx - 16, FRAME_H], fill=(*ACCENT_AMBER, 130), width=4)
        _draw_glow_text(ov, (64, 60), item_id[:12].upper(), _get_pil_font(8), ACCENT_CYAN)
    return _draw_rgba_overlay(stock_frame, _fx_fg)


def _compute_real_sfx_bars(item_id: str, meta: dict[str, Any], n_bars: int = 26) -> list[float] | None:
    """Compute true RMS waveform envelope from the real WAV/MP3 sound file."""
    cached = _SFX_WAVE_CACHE.get(item_id)
    if cached is not None:
        return cached
    raw_p = meta.get("wav_path") or meta.get("abs_path") or meta.get("file")
    cand = None
    if raw_p:
        p = Path(str(raw_p))
        if not p.is_absolute():
            p = (ROOT / "repos" / "sfx-kit" / p).resolve()
        if p.is_file():
            cand = p
    if cand is None:
        try:
            from sfx_planner import SFXKitIndex
            idx = SFXKitIndex(ROOT / "repos" / "sfx-kit")
            ent = idx.get(item_id)
            if ent:
                cand = idx.resolve_audio_path(ent)
        except Exception:
            cand = None
    if cand is None or not cand.is_file():
        return None
    try:
        import wave
        from sfx_planner import ensure_wav_for_playback

        wav_p = ensure_wav_for_playback(cand)
        with wave.open(str(wav_p), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            sw = wf.getsampwidth()
            n_ch = max(1, wf.getnchannels())
        if sw == 2 and raw:
            arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        else:
            return None
        if n_ch > 1 and arr.size >= n_ch:
            arr = arr[: (arr.size // n_ch) * n_ch].reshape(-1, n_ch).mean(axis=1)
        if arr.size < n_bars:
            return None
        chunks = np.array_split(np.abs(arr), n_bars)
        rms = [float(np.sqrt(np.mean(c * c))) for c in chunks]
        peak = max(rms) or 1.0
        norm = [max(0.08, min(1.0, v / peak)) for v in rms]
        _SFX_WAVE_CACHE[item_id] = norm
        return norm
    except Exception:
        return None


def _render_sfx_frame(item_id: str, idx: int, meta: dict[str, Any]) -> np.ndarray:
    """Render real PCM audio waveform bars + duration badge (fallback envelope if no file)."""
    t = idx / float(FRAME_COUNT - 1)
    canvas = np.full((FRAME_H, FRAME_W, 3), BG_DEEP, dtype=np.uint8)
    canvas[38, :] = BG_SLATE
    canvas[:, ::16] = np.clip(canvas[:, ::16].astype(np.int16) + 8, 12, 240).astype(np.uint8)

    low = item_id.lower()
    cat_label = str(meta.get("category") or low.split("-")[0]).replace("trendy/", "").upper()[:10]
    dur_s = float(meta.get("duration", 0.0) or 0.0)
    real_bars = _compute_real_sfx_bars(item_id, meta, n_bars=26)
    seed = sum(ord(ch) for ch in item_id) % 97

    def _draw_wave(d: ImageDraw.ImageDraw, ov: Image.Image) -> None:
        n_bars = 26
        playhead_b = int(t * (n_bars - 1))
        for b in range(n_bars):
            if real_bars is not None:
                env = real_bars[b]
            else:
                u = b / float(n_bars - 1)
                if "whoosh" in low or "riser" in low or "swish" in low:
                    env = math.sin(math.pi * u) ** 1.3
                elif "impact" in low or "boom" in low or "pop" in low or "click" in low:
                    env = math.exp(-abs(u - 0.25) * 6.5)
                else:
                    env = 0.35 + 0.65 * abs(math.sin((u * 3.0 + seed * 0.1) * math.pi))
                env *= (0.7 + 0.3 * math.sin(b * 1.9 + seed))
            h = max(2, int(23 * env))
            x = 10 + b * 4
            col = ACCENT_AMBER if b <= playhead_b else ACCENT_TEAL
            d.line([x, 38 - h, x, 38 + h], fill=(*col, 240), width=2)
        px = 10 + playhead_b * 4
        d.line([px, 16, px, 64], fill=(*INK_OFFWHITE, 220), width=1)
        d.rounded_rectangle([6, 4, 68, 16], radius=3, fill=(*BG_CARD, 240), outline=(*ACCENT_TEAL, 210))
        _draw_glow_text(ov, (37, 10), cat_label or "SFX", _get_pil_font(8), ACCENT_AMBER, stroke_width=0)
        if dur_s > 0:
            _draw_glow_text(ov, (108, 10), f"{dur_s:.2f}s", _get_pil_font(8), INK_MUTED, stroke_width=0)

    return _draw_rgba_overlay(canvas, _draw_wave)


def _strip_file_path(category: str, item_id: str, cache_dir: Path | None = None) -> Path:
    root = cache_dir if cache_dir is not None else LOOP_PREVIEW_DIR
    return root / _safe_slug(category) / f"{_safe_slug(item_id)}.png"


def ensure_real_preview_cache_version(cache_dir: Path | None = None) -> None:
    """Refresh stale synthetic strips automatically once real-image renderer v2 is active."""
    root = cache_dir if cache_dir is not None else LOOP_PREVIEW_DIR
    ver_file = root / ".preview_version"
    target_ver = "real_v2"
    if ver_file.exists() and ver_file.read_text(encoding="utf-8", errors="ignore").strip() == target_ver:
        return
    if root.exists():
        import shutil
        for sub in ("claude_fx", "capcut_fx", "capcut_official", "caption_preset", "spatial_mode", "zoom_move", "reframe_style", "filter", "mask", "sfx"):
            sp = root / sub
            if sp.is_dir():
                shutil.rmtree(sp, ignore_errors=True)
    root.mkdir(parents=True, exist_ok=True)
    ver_file.write_text(target_ver, encoding="utf-8")


def get_cached_strip_path(category: str, item_id: str, *, cache_dir: Path | None = None) -> Path | None:
    """Return the cached `1536x72` sprite strip PNG path if present on disk, else None."""
    p = _strip_file_path(category, item_id, cache_dir=cache_dir)
    if p.is_file() and p.stat().st_size > 0:
        return p
    return None


def _get_fx_engine_module():
    global _FX_MOD_CACHE
    if _FX_MOD_CACHE is not None:
        return _FX_MOD_CACHE
    scripts_dir = str(ROOT / "repos" / "claude-video-effects" / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import fx as fx_mod
    _FX_MOD_CACHE = fx_mod
    return fx_mod


def _render_real_claude_fx_frames(fx_name: str, info: dict[str, Any]) -> list[np.ndarray] | None:
    """Run real claude-video-effects pixel renderer on the 12 256x144 real sample frames."""
    try:
        fx_mod = _get_fx_engine_module()
    except Exception:
        return None
    key = fx_mod.ALIASES.get(fx_name.strip().lower().lstrip("/"), fx_name.strip().lower().lstrip("/"))
    look_override = None
    if key in getattr(fx_mod, "LOOK_NAMES", {}):
        key, look_override = fx_mod.LOOK_NAMES[key]
    if key not in fx_mod.EFFECTS:
        return None

    hi_frames, hi_masks, (fx_x, fx_y, fx_w) = _load_hi_res_real_sample()
    d: dict[str, Any] = {"fx": key, "start": 0.0, "end": 2.4}
    if look_override:
        d["look"] = look_override
    if fx_name.strip().lower() in ("headline-box", "backdrop-word", "pastel-word", "huge-strike", "the-bill", "todo", "comment-box", "tier-list", "split-headline", "check-pills"):
        d.setdefault("text", "COFFEE|STUDIO")
    try:
        e = fx_mod.Fx(d, 12.0)
        if key in fx_mod.CARD_FX:
            e.cards = [
                Image.fromarray(hi_frames[0]),
                Image.fromarray(np.roll(hi_frames[3], 40, axis=1)),
                Image.fromarray(cv2.applyColorMap(cv2.cvtColor(hi_frames[6], cv2.COLOR_RGB2GRAY), cv2.COLORMAP_OCEAN)),
                Image.fromarray(cv2.convertScaleAbs(hi_frames[9], alpha=1.15, beta=12)),
            ]
        out: list[np.ndarray] = []
        fn = fx_mod.EFFECTS[key][0]
        for idx in range(FRAME_COUNT):
            c = fx_mod.Ctx()
            c.W, c.H = HI_W, HI_H
            c.t = idx * (2.2 / float(FRAME_COUNT - 1))
            c.lt = c.t
            c.fps = 12.0
            c.img = hi_frames[idx].astype(np.float32) / 255.0
            c.m = hi_masks[idx].astype(np.float32) / 255.0
            c.fx, c.fy, c.fw = float(fx_x), float(fx_y), max(float(fx_w), HI_W * 0.14)
            fn(c, e)
            rgb_hi = (np.clip(c.img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
            out.append(cv2.resize(rgb_hi, (FRAME_W, FRAME_H), interpolation=cv2.INTER_AREA))
        return out
    except Exception:
        return None


def _try_fetch_official_capcut_cover_frames(item_id: str, info: dict[str, Any]) -> list[np.ndarray] | None:
    """Download & slice official CapCut Desktop GIF/PNG effect cover into 12x 128x72 RGB frames."""
    cover_url = str(info.get("cover_url") or "").strip()
    if not cover_url:
        try:
            import capcut_catalog as cat
            cover_url = cat.lookup_official_capcut_cover(item_id) or ""
        except Exception:
            cover_url = ""
    if not cover_url.startswith("http"):
        return None

    CAPCUT_COVERS_DIR.mkdir(parents=True, exist_ok=True)
    slug = hashlib.sha1(cover_url.encode("utf-8", errors="ignore")).hexdigest()[:16]
    ext = ".gif" if ".gif" in cover_url.lower() else (".webp" if ".webp" in cover_url.lower() else ".png")
    local_cover = CAPCUT_COVERS_DIR / f"{slug}{ext}"
    if not local_cover.is_file() or local_cover.stat().st_size < 128:
        try:
            import urllib.request
            req = urllib.request.Request(cover_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = resp.read()
            if len(data) >= 128:
                local_cover.write_bytes(data)
        except Exception:
            return None

    if not local_cover.is_file() or local_cover.stat().st_size < 128:
        return None
    try:
        from PIL import ImageSequence

        im = Image.open(local_cover)
        raw_frames = [np.asarray(fr.convert("RGB"), dtype=np.uint8) for fr in ImageSequence.Iterator(im)]
        if not raw_frames:
            return None
        out: list[np.ndarray] = []
        for idx in range(FRAME_COUNT):
            if len(raw_frames) > 1:
                src = raw_frames[int((idx / float(FRAME_COUNT)) * len(raw_frames)) % len(raw_frames)]
                out.append(_fit_frame_rgb(src, FRAME_W, FRAME_H, is_bgr=False))
            else:
                # Single official static preview: subtle gentle shimmer zoom
                sc = 1.0 + 0.06 * math.sin(math.pi * idx / float(FRAME_COUNT - 1))
                fitted = _fit_frame_rgb(raw_frames[0], FRAME_W, FRAME_H, is_bgr=False)
                out.append(_apply_zoom_crop(fitted, sc))
        return out
    except Exception:
        return None


def bake_preview_strip(
    category: str,
    item_id: str,
    meta: dict[str, Any] | None = None,
    *,
    force: bool = False,
    cache_dir: Path | None = None,
) -> Path:
    """Render and atomically save a `1536x72` RGB PNG hover-loop strip for `category`/`item_id`."""
    out_path = _strip_file_path(category, item_id, cache_dir=cache_dir)
    if not force and out_path.is_file() and out_path.stat().st_size > 0:
        return out_path

    info = dict(meta or {})
    cat = category.strip().lower()

    rendered: list[np.ndarray] | None = None
    if cat == "claude_fx":
        rendered = _render_real_claude_fx_frames(item_id, info)
    elif cat in ("capcut_fx", "capcut_official", "filter", "transition") and os.environ.get("QT_QPA_PLATFORM") != "offscreen":
        rendered = _try_fetch_official_capcut_cover_frames(item_id, info)

    if rendered is None:
        stock = ensure_stock_sample_frames()
        masks = _ensure_stock_masks()
        rendered = []
        for idx in range(FRAME_COUNT):
            if cat == "claude_fx":
                fr = _render_claude_fx_frame(item_id, idx, stock[idx], masks[idx], info)
            elif cat in ("caption_preset", "caption_intro", "caption_outro", "caption_loop", "spatial_mode", "ref_style", "clone_pack"):
                fr = _render_caption_or_spatial_frame(cat, item_id, idx, stock[idx], masks[idx], info)
            elif cat in ("zoom_move", "reframe_style"):
                fr = _render_zoom_or_reframe_frame(cat, item_id, idx, stock[idx], info)
            elif cat in ("capcut_fx", "capcut_official", "filter", "mask", "transition"):
                fr = _render_capcut_fx_filter_mask_transition(cat, item_id, idx, stock[idx], info)
            elif cat == "sfx":
                fr = _render_sfx_frame(item_id, idx, info)
            else:
                fr = _render_claude_fx_frame(item_id, idx, stock[idx], masks[idx], info)
            rendered.append(fr)

    strip = np.concatenate(rendered, axis=1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(f"{out_path.stem}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp.png")
    Image.fromarray(strip, mode="RGB").save(tmp, format="PNG", optimize=False, compress_level=3)
    os.replace(tmp, out_path)
    return out_path


def bake_category_items(
    category: str,
    items: list[dict[str, Any]],
    max_items: int | None = None,
    *,
    force: bool = False,
    cache_dir: Path | None = None,
) -> dict[str, Path]:
    """Batch-bake preview strips for a list of catalog dicts and return `{item_id: strip_path}`."""
    results: dict[str, Path] = {}
    subset = items[:max_items] if max_items is not None else items
    for item in subset:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id") or item.get("item_id") or item.get("name") or item.get("fx_name") or "").strip()
        if not item_id:
            continue
        results[item_id] = bake_preview_strip(category, item_id, item, force=force, cache_dir=cache_dir)
    return results


# ---------------------------------------------------------------------------
# Engine 2: Self-Learning Creator Brand Memory (`BrandMemoryStore`)
# ---------------------------------------------------------------------------

MEMORY_BUCKETS: tuple[str, ...] = (
    "fonts",
    "caption_presets",
    "glow_colors",
    "spatial_modes",
    "fallback_modes",
    "zoom_curves",
    "zoom_handles",
    "director_modes",
    "sfx_bookmarks",
    "filters",
    "capcut_fx",
    "claude_fx",
    "asset_layers",
)


class BrandMemoryStore:
    """Self-learning creator style memory persisted in `%USERPROFILE%/.capcut_studio_presets/brand_memory.json`."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir: Path = Path(base_dir) if base_dir is not None else _default_user_presets_dir()
        self.path: Path = self.base_dir / "brand_memory.json"

    def _empty_state(self) -> dict[str, Any]:
        buckets = {b: {} for b in MEMORY_BUCKETS}
        buckets.update(
            {
                "primary_colors": {},
                "highlight_colors": {},
                "sfx_tones": {},
                "reframe_aspects": {},
            }
        )
        return {
            "schema_version": 1,
            "sample_count": 0,
            "updated_at": "",
            "event_counts": {},
            "buckets": buckets,
            "recent_events": [],
        }

    def load(self) -> dict[str, Any]:
        """Load persisted brand memory state, initializing missing buckets safely."""
        if not self.path.exists():
            return self._empty_state()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return self._empty_state()
        state = self._empty_state()
        state["sample_count"] = int(data.get("sample_count", 0) or 0)
        state["updated_at"] = str(data.get("updated_at") or "")
        state["event_counts"] = dict(data.get("event_counts") or {})
        state["recent_events"] = list(data.get("recent_events") or [])[-50:]
        loaded_buckets = data.get("buckets") or {}
        for b in state["buckets"]:
            if isinstance(loaded_buckets.get(b), dict):
                state["buckets"][b] = deepcopy(loaded_buckets[b])
        return state

    @staticmethod
    def _as_items(val: Any) -> list[Any]:
        if val is None:
            return []
        if isinstance(val, (list, tuple, set)):
            return [x for x in val if x is not None and str(x).strip() != ""]
        if isinstance(val, dict):
            return [val] if val else []
        s = str(val).strip()
        return [s] if s and s != "(None)" else []

    def _bump_bucket(self, buckets: dict[str, Any], bucket_name: str, raw_item: Any, weight: float, ts: str) -> None:
        bucket = buckets.setdefault(bucket_name, {})
        structured_val: dict[str, Any] | None = None
        if bucket_name == "zoom_handles" and isinstance(raw_item, dict):
            out_r = round(max(0.0, min(0.95, float(raw_item.get("out_r", 0.35)))), 3)
            in_r = round(max(0.0, min(0.95, float(raw_item.get("in_r", 0.35)))), 3)
            amt = round(float(raw_item.get("amount_pct", 115.0)), 1)
            mode = str(raw_item.get("move_mode") or "smart")
            key = f"out={out_r:.2f}|in={in_r:.2f}|amt={amt:.0f}|mode={mode}"
            structured_val = {"out_r": out_r, "in_r": in_r, "amount_pct": amt, "move_mode": mode}
        elif bucket_name == "zoom_handles" and isinstance(raw_item, (list, tuple)) and len(raw_item) >= 2:
            out_r = round(max(0.0, min(0.95, float(raw_item[0]))), 3)
            in_r = round(max(0.0, min(0.95, float(raw_item[1]))), 3)
            key = f"out={out_r:.2f}|in={in_r:.2f}|amt=115|mode=smart"
            structured_val = {"out_r": out_r, "in_r": in_r, "amount_pct": 115.0, "move_mode": "smart"}
        else:
            key = str(raw_item).strip()
            if not key or key == "(None)":
                return
            if bucket_name in ("glow_colors", "primary_colors", "highlight_colors") and key.startswith("#"):
                key = key.upper()

        entry = bucket.get(key) or {"count": 0, "score": 0.0, "last_seen": ts}
        entry["count"] = int(entry.get("count", 0)) + 1
        entry["score"] = round(float(entry.get("score", 0.0)) + weight, 4)
        entry["last_seen"] = ts
        if structured_val is not None:
            entry["value"] = structured_val
        bucket[key] = entry

    def record_observation(self, event_type: str, data: dict[str, Any]) -> dict[str, Any]:
        """Record a creator action/observation and update weighted style scores."""
        state = self.load()
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        ev_name = str(event_type or "action").strip() or "action"
        default_w = 0.4 if "preview" in ev_name.lower() else 1.0
        weight = max(0.05, float(data.get("weight", default_w)))

        state["sample_count"] = int(state.get("sample_count", 0)) + 1
        state["updated_at"] = ts
        ev_counts = state.setdefault("event_counts", {})
        ev_counts[ev_name] = int(ev_counts.get(ev_name, 0)) + 1

        # Map flexible singular/plural input keys into the 13 canonical memory buckets
        key_aliases: dict[str, tuple[str, ...]] = {
            "fonts": ("fonts", "font", "font_file", "font_path"),
            "caption_presets": ("caption_presets", "caption_preset", "preset_name"),
            "glow_colors": ("glow_colors", "glow_color", "glow_color_hex"),
            "spatial_modes": ("spatial_modes", "spatial_mode", "body_engagement", "body_mode"),
            "fallback_modes": ("fallback_modes", "fallback_mode"),
            "zoom_curves": ("zoom_curves", "zoom_curve", "curve_profile"),
            "zoom_handles": ("zoom_handles", "zoom_handle", "custom_handles"),
            "director_modes": ("director_modes", "director_mode"),
            "sfx_bookmarks": ("sfx_bookmarks", "sfx_bookmark", "sfx_id", "sfx_ids"),
            "filters": ("filters", "filter"),
            "capcut_fx": ("capcut_fx", "capcut_effects", "character_effect", "scene_effect"),
            "claude_fx": ("claude_fx", "claude_effects", "fx_name"),
            "asset_layers": ("asset_layers", "asset_layer", "asset"),
            "primary_colors": ("primary_colors", "primary_color_hex", "text_color"),
            "highlight_colors": ("highlight_colors", "highlight_color_hex"),
            "sfx_tones": ("sfx_tones", "sfx_tone", "tone"),
            "reframe_aspects": ("reframe_aspects", "reframe_aspect", "aspect"),
        }

        buckets = state["buckets"]
        for bucket_name, aliases in key_aliases.items():
            for alias in aliases:
                if alias not in data:
                    continue
                val = data[alias]
                if bucket_name == "zoom_handles" and isinstance(val, dict):
                    self._bump_bucket(buckets, bucket_name, val, weight, ts)
                else:
                    for item in self._as_items(val):
                        self._bump_bucket(buckets, bucket_name, item, weight, ts)

        recent = list(state.get("recent_events") or [])
        recent.append({"ts": ts, "event_type": ev_name, "weight": weight})
        state["recent_events"] = recent[-50:]

        _atomic_write_json(self.path, state)
        return state

    @staticmethod
    def _top_keys(bucket: dict[str, Any], limit: int = 5) -> list[tuple[str, dict[str, Any]]]:
        ranked = sorted(
            bucket.items(),
            key=lambda kv: (float(kv[1].get("score", 0.0)), int(kv[1].get("count", 0)), str(kv[1].get("last_seen", ""))),
            reverse=True,
        )
        return ranked[:limit]

    def get_brand_signature(self) -> dict[str, Any]:
        """Synthesize an Auto-Edit in My Learned Style sheet from accumulated observations."""
        state = self.load()
        buckets = state["buckets"]
        samples = int(state.get("sample_count", 0))

        top_font = self._top_keys(buckets["fonts"], 1)
        top_preset = self._top_keys(buckets["caption_presets"], 1)
        top_glow = self._top_keys(buckets["glow_colors"], 1)
        top_primary = self._top_keys(buckets["primary_colors"], 1)
        top_hl = self._top_keys(buckets["highlight_colors"], 1)

        top_spatial = self._top_keys(buckets["spatial_modes"], 1)
        top_fallback = self._top_keys(buckets["fallback_modes"], 1)

        top_curve = self._top_keys(buckets["zoom_curves"], 1)
        top_handles = self._top_keys(buckets["zoom_handles"], 1)
        top_director = self._top_keys(buckets["director_modes"], 1)
        top_reframe = self._top_keys(buckets["reframe_aspects"], 1)

        top_sfx = [k for k, _ in self._top_keys(buckets["sfx_bookmarks"], 5)]
        top_tone = self._top_keys(buckets["sfx_tones"], 1)

        top_claude = [k for k, _ in self._top_keys(buckets["claude_fx"], 5)]
        top_capcut = [k for k, _ in self._top_keys(buckets["capcut_fx"], 5)]
        top_filters = [k for k, _ in self._top_keys(buckets["filters"], 5)]
        top_assets = [k for k, _ in self._top_keys(buckets["asset_layers"], 5)]

        caption_style = {
            "preset_name": top_preset[0][0] if top_preset else "TS Pop Bold (White + Black Stroke)",
            "font_file": top_font[0][0] if top_font else "Anton-Regular.ttf",
            "glow_color_hex": top_glow[0][0] if top_glow else "",
            "primary_color_hex": top_primary[0][0] if top_primary else "#F4F5F8",
            "highlight_color_hex": top_hl[0][0] if top_hl else "#FACC15",
        }
        body_engagement = {
            "mode": top_spatial[0][0] if top_spatial else "standard_overlay",
            "fallback_mode": top_fallback[0][0] if top_fallback else "empty_space",
        }
        zoom_style = {
            "curve_profile": top_curve[0][0] if top_curve else "Ease In-Out",
            "zoom_handles": top_handles[0][1].get("value") if top_handles else None,
            "director_mode": top_director[0][0] if top_director else "Smart Director (Auto-Mix)",
            "reframe_aspect": top_reframe[0][0] if top_reframe else "9:16",
        }
        sfx_rules = {
            "preferred_sfx": top_sfx,
            "primary_sfx": top_sfx[0] if top_sfx else "",
            "tone": top_tone[0][0] if top_tone else "Bold",
        }
        recommended_fx = {
            "claude_fx": top_claude,
            "capcut_fx": top_capcut,
            "filters": top_filters,
            "asset_layers": top_assets,
        }

        if samples == 0:
            summary = "No creator observations recorded yet — using balanced studio defaults."
        else:
            parts = [
                f"{samples} obs",
                f"Font={Path(caption_style['font_file']).name}",
                f"Space={body_engagement['mode']}",
                f"Zoom={zoom_style['curve_profile']}",
            ]
            if top_claude:
                parts.append(f"FX={','.join(top_claude[:2])}")
            if top_sfx:
                parts.append(f"SFX={top_sfx[0]}")
            summary = " | ".join(parts)

        return {
            "caption_style": caption_style,
            "body_engagement": body_engagement,
            "zoom_style": zoom_style,
            "sfx_rules": sfx_rules,
            "recommended_fx": recommended_fx,
            "sample_count": samples,
            "summary_text": summary,
        }


# ---------------------------------------------------------------------------
# Engine 3: SFX Bookmarks & Pinned Caption/Transition Defaults
# ---------------------------------------------------------------------------

class EffectStyleMemoryStore:
    """One explicit reusable FX default per creator-selected asset class."""

    CATEGORIES = ("general", "caption", "popup", "sticker", "icon")

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = Path(base_dir) if base_dir is not None else _default_user_presets_dir()
        self.path = self.base_dir / "effect_style_memory.json"

    def _load(self) -> dict[str, Any]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        except Exception:
            data = {}
        styles = data.get("styles") if isinstance(data, dict) else {}
        return {"schema_version": 1, "styles": dict(styles) if isinstance(styles, dict) else {}}

    def load(self) -> dict[str, Any]:
        return self._load()

    def get_default(self, category: str) -> dict[str, Any] | None:
        key = str(category or "").strip().lower()
        value = self._load()["styles"].get(key)
        return dict(value) if isinstance(value, dict) else None

    def set_default(self, category: str, style: dict[str, Any]) -> None:
        key = str(category or "").strip().lower()
        if key not in self.CATEGORIES:
            raise ValueError(f"Unsupported effect style category: {category!r}")
        payload = dict(style)
        if not payload.get("fx"):
            raise ValueError("An effect recipe is required for a remembered style.")
        data = self._load()
        data["styles"][key] = payload
        _atomic_write_json(self.path, data)

    def remove_default(self, category: str) -> bool:
        key = str(category or "").strip().lower()
        data = self._load()
        removed = data["styles"].pop(key, None) is not None
        if removed:
            _atomic_write_json(self.path, data)
        return removed


class SFXBookmarkStore:
    """Manage bookmarked SFX IDs and pinned caption/transition auto-apply defaults."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir: Path = Path(base_dir) if base_dir is not None else _default_user_presets_dir()
        self.path: Path = self.base_dir / "sfx_bookmarks.json"

    def _default_data(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "bookmarks": [],
            "pinned_defaults": {
                "caption_sfx": "",
                "transition_sfx": "",
                "always_apply_caption_sfx": False,
                "always_apply_transition_sfx": False,
                "caption_sfx_pool": [],
                "caption_sfx_mode": "single",
            },
        }

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self._default_data()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return self._default_data()
        out = self._default_data()
        out["bookmarks"] = [str(x).strip() for x in (raw.get("bookmarks") or []) if str(x).strip()]
        pd = raw.get("pinned_defaults") or {}
        out["pinned_defaults"].update(
            {
                "caption_sfx": str(pd.get("caption_sfx") or "").strip(),
                "transition_sfx": str(pd.get("transition_sfx") or "").strip(),
                "always_apply_caption_sfx": bool(pd.get("always_apply_caption_sfx", False)),
                "always_apply_transition_sfx": bool(pd.get("always_apply_transition_sfx", False)),
                "caption_sfx_pool": [str(x).strip() for x in (pd.get("caption_sfx_pool") or []) if str(x).strip()][:5],
                "caption_sfx_mode": str(pd.get("caption_sfx_mode") or "single"),
            }
        )
        return out

    def list_bookmarks(self) -> list[str]:
        """Return ordered list of bookmarked SFX IDs."""
        return list(self._load()["bookmarks"])

    def is_bookmarked(self, sfx_id: str) -> bool:
        """Return True if `sfx_id` is currently bookmarked."""
        sid = str(sfx_id or "").strip()
        return bool(sid and sid in self._load()["bookmarks"])

    def toggle_bookmark(self, sfx_id: str) -> bool:
        """Toggle bookmark state for `sfx_id` and return the resulting boolean state."""
        sid = str(sfx_id or "").strip()
        if not sid:
            raise ValueError("sfx_id cannot be empty.")
        data = self._load()
        bms: list[str] = data["bookmarks"]
        if sid in bms:
            data["bookmarks"] = [x for x in bms if x != sid]
            added = False
        else:
            bms.append(sid)
            added = True
        _atomic_write_json(self.path, data)
        return added

    def get_pinned_defaults(self) -> dict[str, Any]:
        """Return pinned caption/transition SFX IDs and always-apply flags."""
        return dict(self._load()["pinned_defaults"])

    def set_pinned_default(self, slot: str, sfx_id: str, always_apply: bool | None = None) -> dict[str, Any]:
        """Update pinned SFX for `caption` (`caption_sfx`) or `transition` (`transition_sfx`)."""
        norm = str(slot or "").strip().lower()
        if norm in ("caption", "caption_sfx"):
            sfx_key, flag_key = "caption_sfx", "always_apply_caption_sfx"
        elif norm in ("transition", "transition_sfx"):
            sfx_key, flag_key = "transition_sfx", "always_apply_transition_sfx"
        else:
            raise ValueError(f"Unsupported pinned SFX slot: {slot!r}")

        data = self._load()
        pd = data["pinned_defaults"]
        pd[sfx_key] = str(sfx_id or "").strip()
        if always_apply is not None:
            pd[flag_key] = bool(always_apply)
        _atomic_write_json(self.path, data)
        return dict(pd)

    def set_caption_sfx_pool(self, sfx_ids: list[str], mode: str = "random_pool") -> dict[str, Any]:
        """Store up to 5 non-repeating SFX IDs for caption cues ('single' vs 'random_pool')."""
        clean_pool = [str(x).strip() for x in sfx_ids if str(x).strip()][:5]
        data = self._load()
        pd = data["pinned_defaults"]
        pd["caption_sfx_pool"] = clean_pool
        pd["caption_sfx_mode"] = "random_pool" if mode == "random_pool" else "single"
        _atomic_write_json(self.path, data)
        return dict(pd)

    def pick_next_caption_sfx(self, cue_idx: int, prev_id: str = "") -> str:
        """Select a non-repeating SFX ID from caption_sfx_pool (falling back to bookmarks or caption_sfx)."""
        pd = self.get_pinned_defaults()
        mode = str(pd.get("caption_sfx_mode") or "single")
        pool = [str(x).strip() for x in (pd.get("caption_sfx_pool") or []) if str(x).strip()]
        if mode != "random_pool":
            return str(pd.get("caption_sfx") or "")
        if not pool:
            pool = self.list_bookmarks()[:5]
        if not pool:
            return str(pd.get("caption_sfx") or "")
        if len(pool) == 1:
            return pool[0]
        candidates = [x for x in pool if x != prev_id] or pool
        return candidates[int(cue_idx) % len(candidates)]


# ---------------------------------------------------------------------------
# Engine 4A: Multi-Clip Reusable Clone Packs (`ClonePackStore`)
# ---------------------------------------------------------------------------

def _unit_rgb_to_hex(rgb: Any, default: str = "") -> str:
    if not isinstance(rgb, (list, tuple)) or len(rgb) < 3:
        return default
    r = max(0, min(255, int(round(float(rgb[0]) * 255.0))))
    g = max(0, min(255, int(round(float(rgb[1]) * 255.0))))
    b = max(0, min(255, int(round(float(rgb[2]) * 255.0))))
    return f"#{r:02X}{g:02X}{b:02X}"


def _extract_relative_keyframes(common_kfs: list[dict[str, Any]] | None, dur_us: int) -> list[dict[str, Any]]:
    """Normalize `common_keyframes` time offsets into `[0..1]` proportional points."""
    out: list[dict[str, Any]] = []
    span = max(1, int(dur_us))
    for kfl in common_kfs or []:
        if not isinstance(kfl, dict):
            continue
        prop = str(kfl.get("property_type") or "").strip()
        pts_raw = kfl.get("keyframe_list") or []
        if not prop or not pts_raw:
            continue
        norm_pts: list[dict[str, Any]] = []
        for idx, pt in enumerate(pts_raw):
            if not isinstance(pt, dict):
                continue
            t_us = int(pt.get("time_offset", 0) or 0)
            t_norm = round(max(0.0, min(1.0, t_us / float(span))), 5)
            vals = list(pt.get("values") or [0.0])
            val = float(vals[0]) if vals else 0.0
            prev_t = int(pts_raw[idx - 1].get("time_offset", 0) or 0) if idx > 0 else t_us
            next_t = int(pts_raw[idx + 1].get("time_offset", 0) or 0) if idx < len(pts_raw) - 1 else t_us
            lc_x = float(((pt.get("left_control") or {}).get("x", 0.0)) or 0.0)
            rc_x = float(((pt.get("right_control") or {}).get("x", 0.0)) or 0.0)
            in_r = round(min(0.95, max(0.0, abs(lc_x) / max(1, t_us - prev_t))), 3) if idx > 0 and t_us > prev_t else 0.35
            out_r = round(min(0.95, max(0.0, abs(rc_x) / max(1, next_t - t_us))), 3) if idx < len(pts_raw) - 1 and next_t > t_us else 0.35
            norm_pts.append(
                {
                    "t_norm": t_norm,
                    "value": round(val, 5),
                    "curveType": str(pt.get("curveType") or "FreeCurveInOut"),
                    "out_r": out_r,
                    "in_r": in_r,
                }
            )
        if norm_pts:
            out.append({"property_type": prop, "points": norm_pts})
    return out


def _replay_relative_keyframes(rel_kfs: list[dict[str, Any]], dur_us: int) -> list[dict[str, Any]]:
    """Rebuild CapCut native curved `common_keyframes` scaled proportionally to `dur_us`."""
    built: list[dict[str, Any]] = []
    for rk in rel_kfs or []:
        prop = str(rk.get("property_type") or "").strip()
        pts = rk.get("points") or []
        if not prop or not pts:
            continue
        us_pts: list[tuple[int, float]] = []
        last_t = -1
        out_r_sum = 0.0
        in_r_sum = 0.0
        ctype = "FreeCurveInOut"
        for p in pts:
            t_us = int(round(max(0.0, min(1.0, float(p.get("t_norm", 0.0)))) * dur_us))
            if t_us <= last_t:
                t_us = min(dur_us, last_t + 1_000)
            us_pts.append((t_us, float(p.get("value", 0.0))))
            last_t = t_us
            out_r_sum += float(p.get("out_r", 0.35))
            in_r_sum += float(p.get("in_r", 0.35))
            ctype = str(p.get("curveType") or ctype)
        avg_out = out_r_sum / len(pts)
        avg_in = in_r_sum / len(pts)
        profile = "Linear" if ctype == "Line" else ("Snap Out (Smooth Settle)" if ctype == "FreeCurveOut" else ("Slow Start (Whip In)" if ctype == "FreeCurveIn" else "Ease In-Out"))
        handles = None if ctype == "Line" else (avg_out, avg_in)
        built.append(build_capcut_curved_kf_list(prop, us_pts, profile, custom_handles=handles))
    return built


class ClonePackStore:
    """Save and apply multi-beat `.clonetpl.json` caption packs with proportional keyframes."""

    def __init__(self, presets_dir: Path | None = None, *, preview_cache_dir: Path | None = None) -> None:
        self.presets_dir: Path = Path(presets_dir) if presets_dir is not None else ops.PRESETS_DIR
        self.clone_packs_dir: Path = self.presets_dir / "clone_packs"
        self.preview_cache_dir: Path | None = preview_cache_dir

    def save_clone_pack(
        self,
        name: str,
        draft_dir: Path,
        clip_indices: list[int] | None = None,
    ) -> Path:
        """Extract styling, colors, glow, stroke & relative keyframes from up to 6 text clips into `.clonetpl.json`."""
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("Clone pack name cannot be empty.")

        data = ops._load_draft_json(Path(draft_dir))
        text_mats = {m["id"]: m for m in (data.get("materials", {}).get("texts") or []) if isinstance(m, dict) and m.get("id")}
        ref_lookup = ops._index_template_refs(data)

        candidates: list[tuple[int, int, dict[str, Any], dict[str, Any], str]] = []
        for ti, trk in enumerate(data.get("tracks") or []):
            if trk.get("type") != "text":
                continue
            for si, seg in enumerate(trk.get("segments") or []):
                tmat = text_mats.get(seg.get("material_id"))
                if not tmat:
                    continue
                txt = ""
                try:
                    txt = str(json.loads(tmat.get("content") or "{}").get("text", "")).replace("\n", " ").strip()
                except Exception:
                    txt = ""
                if not txt:
                    txt = str(tmat.get("base_content") or "").replace("\n", " ").strip()
                candidates.append((ti, si, seg, tmat, txt))

        if not candidates:
            raise ValueError("No text clips found in source draft.")

        if clip_indices is not None:
            selected = [candidates[i] for i in clip_indices if 0 <= i < len(candidates)]
            if not selected:
                raise ValueError("None of the requested clip_indices matched text clips in draft.")
        else:
            non_empty = [c for c in candidates if c[4]]
            selected = (non_empty or candidates)[:6]

        beats: list[dict[str, Any]] = []
        for ti, si, seg, tmat, txt in selected:
            dur_us = int((seg.get("target_timerange") or {}).get("duration", 1_000_000) or 1_000_000)
            tf = (seg.get("clip") or {}).get("transform") or {}
            sc = (seg.get("clip") or {}).get("scale") or {}
            rot = float((seg.get("clip") or {}).get("rotation", 0.0) or 0.0)

            primary_hex = str(tmat.get("text_color") or "#F4F5F8")
            if not primary_hex.startswith("#"):
                primary_hex = "#" + primary_hex.lstrip("#")
            border_hex = ""
            border_width = 0.0
            glow_hex = ""
            glow_diffuse = 0.0
            shadow_alpha = 0.0
            bg_hex = str(tmat.get("background_color") or "")
            font_path = str(tmat.get("font_path") or "")
            font_size = float(tmat.get("font_size", 8.5) or 8.5)

            try:
                cobj = json.loads(tmat.get("content") or "{}")
                st0 = (cobj.get("styles") or [{}])[0]
                if isinstance(st0, dict):
                    font_size = float(st0.get("size", font_size) or font_size)
                    fill_rgb = (((st0.get("fill") or {}).get("content") or {}).get("solid") or {}).get("color")
                    if fill_rgb:
                        primary_hex = _unit_rgb_to_hex(fill_rgb, primary_hex)
                    if isinstance(st0.get("font"), dict) and st0["font"].get("path"):
                        font_path = str(st0["font"]["path"])
                    stks = st0.get("strokes") or []
                    if stks and isinstance(stks[0], dict):
                        border_width = float(stks[0].get("width", 52.0) or 52.0)
                        stk_rgb = (((stks[0].get("content") or {}).get("solid")) or {}).get("color")
                        border_hex = _unit_rgb_to_hex(stk_rgb, "")
                    shds = st0.get("shadows") or []
                    if shds and isinstance(shds[0], dict):
                        sh_dist = float(shds[0].get("distance", 5.0) or 0.0)
                        sh_diff = float(shds[0].get("diffuse", 0.0) or 0.0)
                        shadow_alpha = float(shds[0].get("alpha", 0.55) or 0.55)
                        sh_rgb = (((shds[0].get("content") or {}).get("solid")) or {}).get("color")
                        if sh_dist <= 1.2 and sh_diff >= 0.05:
                            glow_hex = _unit_rgb_to_hex(sh_rgb, "")
                            glow_diffuse = sh_diff
            except Exception:
                pass

            tpl_refs: dict[str, dict[str, Any]] = {}
            for ref_id in seg.get("extra_material_refs") or []:
                found = ref_lookup.get(ref_id)
                if found:
                    bucket, obj = found
                    tpl_refs[ref_id] = {"bucket": bucket, "obj": deepcopy(obj)}

            beats.append(
                {
                    "track_index": ti,
                    "seg_index": si,
                    "sample_text": txt or "(empty)",
                    "duration_us": dur_us,
                    "font_size": font_size,
                    "font_path": font_path,
                    "text_color": primary_hex.upper(),
                    "border_color": border_hex.upper() if border_hex else "",
                    "border_width": border_width,
                    "bg_color": bg_hex.upper() if bg_hex.startswith("#") else "",
                    "glow_color": glow_hex.upper() if glow_hex else "",
                    "glow_diffuse": glow_diffuse,
                    "shadow_alpha": shadow_alpha,
                    "x_pos": round(float(tf.get("x", 0.0) or 0.0), 4),
                    "y_pos": round(float(tf.get("y", -0.52) or -0.52), 4),
                    "scale_x": round(float(sc.get("x", 1.0) or 1.0), 4),
                    "scale_y": round(float(sc.get("y", 1.0) or 1.0), 4),
                    "rotation": round(rot, 3),
                    "relative_keyframes": _extract_relative_keyframes(seg.get("common_keyframes"), dur_us),
                    "tpl_seg": deepcopy(seg),
                    "tpl_tmat": deepcopy(tmat),
                    "tpl_refs": tpl_refs,
                }
            )

        pack: dict[str, Any] = {
            "schema_version": 1,
            "name": clean_name,
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "source_draft": Path(draft_dir).name,
            "beat_count": len(beats),
            "primary_color_hex": beats[0]["text_color"],
            "highlight_color_hex": beats[1]["text_color"] if len(beats) > 1 else beats[0]["text_color"],
            "glow_color_hex": next((b["glow_color"] for b in beats if b["glow_color"]), ""),
            "font_path": beats[0]["font_path"],
            "beats": beats,
        }

        safe = _safe_slug(clean_name)
        out_path = self.clone_packs_dir / f"{safe}.clonetpl.json"
        _atomic_write_json(out_path, pack)
        bake_preview_strip("clone_pack", clean_name, pack, force=True, cache_dir=self.preview_cache_dir)
        return out_path

    def list_clone_packs(self) -> list[dict[str, Any]]:
        """Return lightweight summaries for all saved `.clonetpl.json` clone packs."""
        if not self.clone_packs_dir.exists():
            return []
        packs: list[dict[str, Any]] = []
        for fp in sorted(self.clone_packs_dir.glob("*.clonetpl.json")):
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            pname = str(data.get("name") or fp.name.replace(".clonetpl.json", ""))
            strip = get_cached_strip_path("clone_pack", pname, cache_dir=self.preview_cache_dir)
            packs.append(
                {
                    "name": pname,
                    "path": str(fp),
                    "beat_count": int(data.get("beat_count") or len(data.get("beats") or [])),
                    "primary_color_hex": str(data.get("primary_color_hex") or "#F4F5F8"),
                    "highlight_color_hex": str(data.get("highlight_color_hex") or "#FACC15"),
                    "glow_color_hex": str(data.get("glow_color_hex") or ""),
                    "created_at": str(data.get("created_at") or ""),
                    "preview_strip_path": str(strip) if strip else "",
                }
            )
        return packs

    def load_clone_pack(self, name_or_path: str | Path) -> dict[str, Any]:
        """Load a `.clonetpl.json` clone pack by pack name or explicit file path."""
        cand = Path(name_or_path)
        if cand.is_file():
            return json.loads(cand.read_text(encoding="utf-8"))
        name_str = str(name_or_path or "").strip()
        direct = self.clone_packs_dir / f"{_safe_slug(name_str)}.clonetpl.json"
        if direct.is_file():
            return json.loads(direct.read_text(encoding="utf-8"))
        if self.clone_packs_dir.exists():
            for fp in self.clone_packs_dir.glob("*.clonetpl.json"):
                try:
                    data = json.loads(fp.read_text(encoding="utf-8"))
                    if str(data.get("name") or "").strip().lower() == name_str.lower():
                        return data
                except Exception:
                    continue
        raise FileNotFoundError(f"Clone pack not found: {name_or_path!r}")

    def apply_clone_pack_to_draft(
        self,
        dst_draft_dir: Path,
        pack: dict[str, Any],
        cues: list[Any],
        *,
        behind_subject: bool = False,
        origin_point: tuple[float, float] | None = None,
    ) -> int:
        """Apply a multi-beat clone pack cyclically across `cues` onto `dst_draft_dir`."""
        beats = list(pack.get("beats") or [])
        if not beats:
            raise ValueError("Clone pack contains no beats.")
        if not cues:
            raise ValueError("No cues provided to apply clone pack.")

        norm_input: list[ops.SRTCue] = []
        for idx, c in enumerate(cues):
            if isinstance(c, ops.SRTCue):
                norm_input.append(c)
            elif isinstance(c, dict):
                norm_input.append(
                    ops.SRTCue(
                        index=int(c.get("index", idx + 1)),
                        start_sec=float(c.get("start_sec", 0.0)),
                        end_sec=float(c.get("end_sec", 1.0)),
                        text=str(c.get("text", "")),
                    )
                )
        final_cues = ops._normalize_non_overlapping_cues(norm_input)
        if not final_cues:
            raise ValueError("No non-empty caption cues to apply.")

        dst = Path(dst_draft_dir)
        ops.save_snapshot(dst, "before_clone_pack")
        data = ops._load_draft_json(dst)
        data["tracks"] = [t for t in data.get("tracks", []) if t.get("name") not in ("studio_captions", "subject_cutout_overlay")]

        cap_track: dict[str, Any] = {
            "attribute": 0,
            "flag": 0,
            "id": uuid.uuid4().hex,
            "is_default_name": False,
            "name": "studio_captions",
            "segments": [],
            "type": "text",
        }
        mats = data.setdefault("materials", {})
        texts_mat = mats.setdefault("texts", [])

        for idx, cue in enumerate(final_cues):
            beat = beats[idx % len(beats)]
            dur_us = int(round(max(0.05, cue.end_sec - cue.start_sec) * 1_000_000))

            if isinstance(beat.get("tpl_seg"), dict) and isinstance(beat.get("tpl_tmat"), dict):
                ref_lookup = {
                    rid: (str(rv["bucket"]), rv["obj"])
                    for rid, rv in (beat.get("tpl_refs") or {}).items()
                    if isinstance(rv, dict) and "bucket" in rv and "obj" in rv
                }
                new_seg, new_tmat = ops._clone_single_capcut_text_cue(
                    cue=cue,
                    tpl_seg=beat["tpl_seg"],
                    tpl_tmat=beat["tpl_tmat"],
                    ref_lookup=ref_lookup,
                    mats=mats,
                    override_size=None,
                    override_y=None,
                    override_color_hex=None,
                )
                rel_kfs = beat.get("relative_keyframes") or []
                if rel_kfs:
                    new_seg["common_keyframes"] = _replay_relative_keyframes(rel_kfs, dur_us)
            else:
                # Minimal beat fallback delegated cleanly through pycapcut + curved keyframe builders
                start_us = int(round(max(0.0, cue.start_sec) * 1_000_000))
                col_rgb = tuple(ops._hex_to_rgb_unit(str(beat.get("text_color") or "#F4F5F8")))
                border_hex = str(beat.get("border_color") or "")
                border = ops.TextBorder(color=tuple(ops._hex_to_rgb_unit(border_hex)), width=float(beat.get("border_width", 52.0) or 52.0)) if border_hex else None
                glow_hex = str(beat.get("glow_color") or "")
                shadow = (
                    ops.TextShadow(color=tuple(ops._hex_to_rgb_unit(glow_hex)), alpha=0.92, distance=0.0, diffuse=float(beat.get("glow_diffuse", 52.0) or 52.0))
                    if glow_hex
                    else None
                )
                tseg = ops.TextSegment(
                    cue.text,
                    ops.trange(start_us, dur_us),
                    font=ops.FontType.Anton,
                    style=ops.TextStyle(size=float(beat.get("font_size", 8.5)), bold=True, color=col_rgb, align=1),
                    border=border,
                    shadow=shadow,
                    clip_settings=ops.ClipSettings(transform_x=float(beat.get("x_pos", 0.0)), transform_y=float(beat.get("y_pos", -0.52))),
                )
                new_tmat = tseg.export_material()
                new_seg = tseg.export_json()
                mats.setdefault("speeds", []).append(tseg.speed.export_json())
                rel_kfs = beat.get("relative_keyframes") or []
                if rel_kfs:
                    new_seg["common_keyframes"] = _replay_relative_keyframes(rel_kfs, dur_us)

            if origin_point is not None and not new_seg.get("common_keyframes"):
                anim_u = min(dur_us // 2, 220_000)
                dest_y = float(((new_seg.get("clip") or {}).get("transform") or {}).get("y", -0.52))
                ox, oy = origin_point
                new_seg["common_keyframes"] = [
                    build_capcut_curved_kf_list("KFTypePositionX", [(0, ox), (anim_u, 0.0)], "Snap Out (Smooth Settle)"),
                    build_capcut_curved_kf_list("KFTypePositionY", [(0, oy), (anim_u, dest_y)], "Snap Out (Smooth Settle)"),
                    build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.28), (anim_u, 1.0)], "Snap Out (Smooth Settle)"),
                ]

            new_seg["render_index"] = 14000
            texts_mat.append(new_tmat)
            cap_track["segments"].append(new_seg)

        data.setdefault("tracks", []).append(cap_track)
        if behind_subject:
            try:
                info = ops.get_primary_video_info(dst)
                ops._attach_subject_cutout_to_data(dst, data, info)
            except Exception:
                pass
        ops._gc_unreferenced_materials(data)
        ops._save_draft_json(dst, data)
        return len(final_cues)


# ---------------------------------------------------------------------------
# Engine 4B: Named Zoom Curve Presets (`ZoomCurvePresetStore`)
# ---------------------------------------------------------------------------

class ZoomCurvePresetStore:
    """Manage built-in 4 Bezier zoom curves + user-saved custom presets in `zoom_curve_presets.json`."""

    def __init__(self, presets_dir: Path | None = None) -> None:
        self.presets_dir: Path = Path(presets_dir) if presets_dir is not None else ops.PRESETS_DIR
        self.path: Path = self.presets_dir / "zoom_curve_presets.json"

    @staticmethod
    def _builtin_presets() -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for name, (ctype, out_r, in_r) in CURVE_PROFILES.items():
            if ctype == "Line":
                continue
            out[name] = {
                "name": name,
                "out_r": float(out_r),
                "in_r": float(in_r),
                "amount_pct": 118.0 if "Whip" in name else 115.0,
                "move_mode": "whip" if "Whip" in name else "smart",
                "curve_type": ctype,
                "builtin": True,
            }
        return out

    def _load_custom(self) -> dict[str, dict[str, Any]]:
        if not self.path.exists():
            return {}
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return {}
        if not isinstance(raw, dict):
            return {}
        cleaned: dict[str, dict[str, Any]] = {}
        for k, v in raw.items():
            if isinstance(v, dict):
                cleaned[str(k)] = {
                    "name": str(v.get("name") or k),
                    "out_r": float(v.get("out_r", 0.35)),
                    "in_r": float(v.get("in_r", 0.35)),
                    "amount_pct": float(v.get("amount_pct", 115.0)),
                    "move_mode": str(v.get("move_mode") or "smart"),
                    "curve_type": str(v.get("curve_type") or "FreeCurveInOut"),
                    "builtin": False,
                }
        return cleaned

    def list_presets(self) -> dict[str, dict[str, Any]]:
        """Return built-in 4 Bezier zoom curves merged with user-saved custom presets."""
        merged = self._builtin_presets()
        merged.update(self._load_custom())
        return merged

    def save_preset(
        self,
        name: str,
        out_r: float,
        in_r: float,
        amount_pct: float = 115.0,
        move_mode: str = "smart",
    ) -> dict[str, Any]:
        """Save or update a named custom Bezier zoom curve preset in `zoom_curve_presets.json`."""
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("Zoom curve preset name cannot be empty.")
        custom = self._load_custom()
        entry: dict[str, Any] = {
            "name": clean_name,
            "out_r": round(max(0.0, min(0.95, float(out_r))), 4),
            "in_r": round(max(0.0, min(0.95, float(in_r))), 4),
            "amount_pct": round(max(100.0, min(300.0, float(amount_pct))), 2),
            "move_mode": str(move_mode or "smart").strip() or "smart",
            "curve_type": "FreeCurveInOut",
            "builtin": False,
        }
        custom[clean_name] = entry
        _atomic_write_json(self.path, custom)
        return entry


class StyleKitStore:
    """Composable versioned StyleKit exporter/importer unifying BrandMemory + EffectStyleMemory."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir: Path = Path(base_dir) if base_dir is not None else _default_user_presets_dir()
        self.kits_dir: Path = self.base_dir / "style_kits"
        self.kits_dir.mkdir(parents=True, exist_ok=True)

    def export_kit(
        self,
        name: str,
        *,
        brand_store: BrandMemoryStore | None = None,
        fx_store: "EffectStyleMemoryStore | None" = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        clean = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in str(name or "default")).strip("_") or "default"
        bs = brand_store or BrandMemoryStore(self.base_dir)
        fs = fx_store or EffectStyleMemoryStore(self.base_dir)
        fx_payload = fs.load() if hasattr(fs, "load") else fs._load()
        kit = {
            "schema": 1,
            "name": str(name or clean),
            "brand_memory": bs.load(),
            "effect_defaults": fx_payload,
            "extra": dict(extra or {}),
        }
        out_p = self.kits_dir / f"{clean}.stylekit.json"
        _atomic_write_json(out_p, kit)
        return {"path": str(out_p), "kit": kit}

    def list_kits(self) -> list[str]:
        return sorted(p.stem.replace(".stylekit", "") for p in self.kits_dir.glob("*.stylekit.json"))

    def load_kit(self, name: str) -> dict[str, Any]:
        clean = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in str(name or "")).strip("_")
        p = self.kits_dir / f"{clean}.stylekit.json"
        if not p.exists():
            raise FileNotFoundError(f"StyleKit not found: {p}")
        return dict(json.loads(p.read_text(encoding="utf-8")))
