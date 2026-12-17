"""CapCut Feature Pack Part 4 (#147-#160): 3D LUTs, 8-Band HSL, Curves, Color Wheels, Match Color & Scopes I-Line.

Implements:
  #147 3D .cube / .3dl LUT parser + vectorized trilinear evaluator & intensity slider
  #148 8-Band HSL Color Mixer (Red, Orange, Yellow, Green, Cyan, Blue, Purple, Magenta)
  #149 RGB & Luma Spline Color Curves (Master, R, G, B)
  #150 3-Way Color Wheels (Lift / Gamma / Gain)
  #151 Skin Tone Protection matte during HSL / saturation boosts
  #152 Match Color (Reinhard Lab transfer between reference frame and clip)
  #153 Vignette Feather & Roundness controls
  #154 Film Halation / Bloom Highlight Roll-off
  #155 Chromatic Aberration & Lens Barrel Distortion sliders
  #156 Auto White Balance Eyedropper gains
  #157 Instant Grade Compare toggle flag
  #158 Global Adjustment Layer clip on timeline
  #159 Vectorscope Skin-Tone I-Line (123 deg) reference vector
  #160 Export current grade pipeline to a standard 3D .cube LUT file
"""

from __future__ import annotations

import math
import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import capcut_draft_ops as ops


# 8 OpenCV Hue centers (H in [0..180)) & half-widths
HSL_8_BANDS: dict[str, tuple[float, float]] = {
    "Red": (0.0, 14.0),
    "Orange": (15.0, 12.0),
    "Yellow": (28.0, 14.0),
    "Green": (60.0, 22.0),
    "Cyan": (92.0, 16.0),
    "Blue": (118.0, 18.0),
    "Purple": (142.0, 16.0),
    "Magenta": (162.0, 14.0),
}


# #147 3D .cube / .3dl LUT Parser & Trilinear Evaluator
def parse_cube_lut(lut_path: Path) -> dict[str, Any]:
    """Parse a standard 3D .cube (or .3dl) LUT file into a normalized float32 RGB table."""
    p = Path(lut_path)
    if not p.is_file():
        raise FileNotFoundError(f"LUT file not found: {p}")
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    size = 0
    rows: list[list[float]] = []
    title = p.stem
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        if s.upper().startswith("TITLE"):
            title = s.split(None, 1)[-1].strip().strip('"')
            continue
        if s.upper().startswith("LUT_3D_SIZE"):
            size = int(s.split()[-1])
            continue
        if s.upper().startswith(("DOMAIN_MIN", "DOMAIN_MAX", "LUT_1D_SIZE", "LUT_1D_INPUT_RANGE")):
            continue
        parts = s.split()
        if len(parts) >= 3:
            try:
                vals = [float(parts[0]), float(parts[1]), float(parts[2])]
                rows.append(vals)
            except ValueError:
                continue

    if not rows:
        raise ValueError(f"No 3D LUT entries parsed from {p}")
    arr = np.asarray(rows, dtype=np.float32)
    if arr.max() > 1.5:
        # Handle .3dl integer 10/12-bit tables gracefully
        scale = 4095.0 if arr.max() > 1024.0 else 1023.0
        arr = arr / scale
    if size <= 1:
        est = round(len(rows) ** (1.0 / 3.0))
        if est ** 3 != len(rows):
            raise ValueError(f"Invalid 3D LUT size ({len(rows)} rows)")
        size = int(est)
    table = arr[: size**3].reshape((size, size, size, 3))  # [B, G, R, rgb] in .cube spec (R varies fastest)
    return {"title": title, "size": size, "table": np.clip(table, 0.0, 1.0)}


def apply_cube_lut_bgr(frame_bgr: np.ndarray, lut: dict[str, Any], *, intensity: float = 1.0) -> np.ndarray:
    """Apply parsed 3D .cube LUT with exact trilinear interpolation and 0..1 intensity mix."""
    amt = max(0.0, min(1.0, float(intensity)))
    if amt <= 0.005:
        return frame_bgr
    tbl = lut["table"]
    n = int(lut["size"])
    rgb = (frame_bgr[:, :, ::-1].astype(np.float32) / 255.0) * float(n - 1)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    r0 = np.clip(np.floor(r).astype(np.int32), 0, n - 2)
    g0 = np.clip(np.floor(g).astype(np.int32), 0, n - 2)
    b0 = np.clip(np.floor(b).astype(np.int32), 0, n - 2)
    fr = (r - r0)[..., None]
    fg = (g - g0)[..., None]
    fb = (b - b0)[..., None]

    c000 = tbl[b0, g0, r0]
    c001 = tbl[b0, g0, r0 + 1]
    c010 = tbl[b0, g0 + 1, r0]
    c011 = tbl[b0, g0 + 1, r0 + 1]
    c100 = tbl[b0 + 1, g0, r0]
    c101 = tbl[b0 + 1, g0, r0 + 1]
    c110 = tbl[b0 + 1, g0 + 1, r0]
    c111 = tbl[b0 + 1, g0 + 1, r0 + 1]

    c00 = c000 * (1.0 - fr) + c001 * fr
    c01 = c010 * (1.0 - fr) + c011 * fr
    c10 = c100 * (1.0 - fr) + c101 * fr
    c11 = c110 * (1.0 - fr) + c111 * fr
    c0 = c00 * (1.0 - fg) + c01 * fg
    c1 = c10 * (1.0 - fg) + c11 * fg
    mapped_rgb = np.clip(c0 * (1.0 - fb) + c1 * fb, 0.0, 1.0) * 255.0
    mapped_bgr = mapped_rgb[:, :, ::-1]
    out = frame_bgr.astype(np.float32) * (1.0 - amt) + mapped_bgr * amt
    return np.clip(out, 0, 255).astype(np.uint8)


# #151 Skin Tone Protection Matte
def skin_tone_protection_mask(frame_bgr: np.ndarray) -> np.ndarray:
    """Return float32 mask in [0..1] indicating skin-tone pixels (H in warm orange-red band)."""
    ycrcb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2YCrCb)
    raw = ((ycrcb[:, :, 1] >= 133) & (ycrcb[:, :, 1] <= 173) & (ycrcb[:, :, 2] >= 77) & (ycrcb[:, :, 2] <= 127)).astype(np.float32)
    return cv2.GaussianBlur(raw, (9, 9), 0)


# #148 8-Band HSL Color Mixer
def apply_8band_hsl_bgr(
    frame_bgr: np.ndarray,
    adjustments: dict[str, dict[str, float]],
    *,
    protect_skin: bool = False,
) -> np.ndarray:
    """Adjust Hue (-30..30), Sat (-1..1), Lum (-1..1) independently across 8 color bands."""
    if not adjustments:
        return frame_bgr
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    skin_protect = (1.0 - 0.75 * skin_tone_protection_mask(frame_bgr)) if protect_skin else 1.0

    for band_name, vals in adjustments.items():
        if band_name not in HSL_8_BANDS:
            continue
        dh = float(vals.get("h", 0.0))
        ds = float(vals.get("s", 0.0))
        dl = float(vals.get("l", 0.0))
        if abs(dh) < 1e-3 and abs(ds) < 1e-3 and abs(dl) < 1e-3:
            continue
        center, half_w = HSL_8_BANDS[band_name]
        dist = np.minimum(np.abs(h_ch - center), 180.0 - np.abs(h_ch - center))
        w = np.clip(1.0 - dist / max(1.0, half_w), 0.0, 1.0) * skin_protect
        h_ch = (h_ch + dh * 0.5 * w) % 180.0
        s_ch = np.clip(s_ch * (1.0 + ds * w), 0.0, 255.0)
        v_ch = np.clip(v_ch + (dl * 60.0 * w), 0.0, 255.0)

    out_hsv = np.stack([h_ch, s_ch, v_ch], axis=2).astype(np.uint8)
    return cv2.cvtColor(out_hsv, cv2.COLOR_HSV2BGR)


# #149 RGB & Luma Spline Color Curves
def build_curve_lut(points: list[tuple[float, float]]) -> np.ndarray:
    """Build 256-entry uint8 lookup curve from normalized [(x_0_1, y_0_1), ...] control points."""
    pts = sorted([(max(0.0, min(1.0, float(x))), max(0.0, min(1.0, float(y)))) for x, y in (points or [(0, 0), (1, 1)])], key=lambda p: p[0])
    if pts[0][0] > 0.0:
        pts.insert(0, (0.0, pts[0][1]))
    if pts[-1][0] < 1.0:
        pts.append((1.0, pts[-1][1]))
    xs = np.array([p[0] * 255.0 for p in pts], dtype=np.float32)
    ys = np.array([p[1] * 255.0 for p in pts], dtype=np.float32)
    lut = np.interp(np.arange(256, dtype=np.float32), xs, ys)
    return np.clip(np.round(lut), 0, 255).astype(np.uint8)


def apply_rgb_luma_curves_bgr(frame_bgr: np.ndarray, curves: dict[str, list[tuple[float, float]]]) -> np.ndarray:
    """Apply Master, R, G, and B curves onto frame_bgr."""
    if not curves:
        return frame_bgr
    b_l = build_curve_lut(curves.get("b", [(0, 0), (1, 1)]))
    g_l = build_curve_lut(curves.get("g", [(0, 0), (1, 1)]))
    r_l = build_curve_lut(curves.get("r", [(0, 0), (1, 1)]))
    out = frame_bgr.copy()
    out[:, :, 0] = cv2.LUT(out[:, :, 0], b_l)
    out[:, :, 1] = cv2.LUT(out[:, :, 1], g_l)
    out[:, :, 2] = cv2.LUT(out[:, :, 2], r_l)
    if "master" in curves:
        m_l = build_curve_lut(curves["master"])
        out = cv2.LUT(out, m_l)
    return out


# #150 3-Way Color Wheels (Lift / Gamma / Gain)
def apply_color_wheels_bgr(
    frame_bgr: np.ndarray,
    *,
    lift_rgb: tuple[float, float, float] = (0.0, 0.0, 0.0),
    gamma_rgb: tuple[float, float, float] = (0.0, 0.0, 0.0),
    gain_rgb: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """Apply Shadows Lift, Midtones Gamma, and Highlights Gain RGB wheel offsets in [-0.5, 0.5]."""
    img = frame_bgr[:, :, ::-1].astype(np.float32) / 255.0  # RGB float [0..1]
    l_off = np.array(lift_rgb, dtype=np.float32).reshape(1, 1, 3) * 0.45
    g_mul = np.clip(1.0 + np.array(gain_rgb, dtype=np.float32).reshape(1, 1, 3) * 0.75, 0.3, 2.2)
    gam = np.clip(1.0 - np.array(gamma_rgb, dtype=np.float32).reshape(1, 1, 3) * 0.65, 0.4, 2.2)

    # Smooth tonal masks so lift affects shadows cleanly without crushing highlights
    sh_w = np.clip(1.0 - img, 0.0, 1.0) ** 1.4
    hi_w = np.clip(img, 0.0, 1.0) ** 1.2
    img = img + l_off * sh_w
    img = np.clip(img, 0.0, 1.0) ** gam
    img = img * ((1.0 - hi_w) + g_mul * hi_w)
    out_rgb = np.clip(img * 255.0, 0, 255).astype(np.uint8)
    return out_rgb[:, :, ::-1]


# #152 Match Color (Reinhard Lab transfer)
def match_color_reinhard_bgr(
    target_bgr: np.ndarray,
    reference_bgr: np.ndarray,
    *,
    strength: float = 0.85,
) -> np.ndarray:
    """Match white balance, contrast, and saturation from reference_bgr to target_bgr in CIE Lab."""
    s_lab = cv2.cvtColor(target_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    r_lab = cv2.cvtColor(reference_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    out_lab = s_lab.copy()
    for ch in range(3):
        sm, ss = float(np.mean(s_lab[:, :, ch])), max(1.0, float(np.std(s_lab[:, :, ch])))
        rm, rs = float(np.mean(r_lab[:, :, ch])), max(1.0, float(np.std(r_lab[:, :, ch])))
        out_lab[:, :, ch] = ((s_lab[:, :, ch] - sm) * (rs / ss)) + rm
    amt = max(0.0, min(1.0, float(strength)))
    blended = np.clip(s_lab * (1.0 - amt) + out_lab * amt, 0, 255).astype(np.uint8)
    return cv2.cvtColor(blended, cv2.COLOR_LAB2BGR)


# #153 Vignette Feather & Roundness + #154 Film Halation + #155 Optics + #156 Auto WB
def apply_vignette_feather_roundness_bgr(
    frame_bgr: np.ndarray,
    *,
    amount: float = 0.35,
    feather: float = 0.55,
    roundness: float = 0.50,
) -> np.ndarray:
    h, w = frame_bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1.0, w - 1)) * 2.0 - 1.0
    ny = (yy / max(1.0, h - 1)) * 2.0 - 1.0
    aspect = float(w) / max(1.0, float(h))
    r_mix = max(0.0, min(1.0, float(roundness)))
    rx = nx * (1.0 - r_mix + r_mix * min(1.5, aspect))
    dist = np.sqrt(rx * rx + ny * ny)
    inner = max(0.15, 0.72 - 0.35 * float(feather))
    edge = np.clip((dist - inner) / max(0.15, 1.35 - inner), 0.0, 1.0)
    mask = 1.0 - max(0.0, min(1.0, float(amount))) * (edge ** 1.6)
    return np.clip(frame_bgr.astype(np.float32) * mask[:, :, None], 0, 255).astype(np.uint8)


def apply_film_halation_bgr(
    frame_bgr: np.ndarray,
    *,
    strength: float = 0.35,
    threshold: int = 205,
    radius: int = 19,
) -> np.ndarray:
    st = max(0.0, min(1.0, float(strength)))
    if st <= 0.01:
        return frame_bgr
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    hi = np.where((gray >= int(threshold))[:, :, None], frame_bgr, 0).astype(np.float32)
    k = max(3, int(radius) | 1)
    glow = cv2.GaussianBlur(hi, (k, k), 0)
    # Classic film halation leans warm amber-red
    warm = np.stack([glow[:, :, 0] * 0.45, glow[:, :, 1] * 0.75, glow[:, :, 2] * 1.15], axis=2)
    return np.clip(frame_bgr.astype(np.float32) + warm * st, 0, 255).astype(np.uint8)


def apply_optics_aberration_distortion_bgr(
    frame_bgr: np.ndarray,
    *,
    chroma_aberration: float = 0.008,
    lens_k1: float = 0.0,
) -> np.ndarray:
    h, w = frame_bgr.shape[:2]
    out = frame_bgr.copy()
    ca = float(chroma_aberration)
    if abs(ca) > 1e-4:
        cx, cy = w / 2.0, h / 2.0
        m_r = np.float32([[1.0 + ca, 0, -cx * ca], [0, 1.0 + ca, -cy * ca]])
        m_b = np.float32([[1.0 - ca, 0, cx * ca], [0, 1.0 - ca, cy * ca]])
        out[:, :, 2] = cv2.warpAffine(frame_bgr[:, :, 2], m_r, (w, h), borderMode=cv2.BORDER_REPLICATE)
        out[:, :, 0] = cv2.warpAffine(frame_bgr[:, :, 0], m_b, (w, h), borderMode=cv2.BORDER_REPLICATE)

    if abs(float(lens_k1)) > 1e-3:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx / max(1.0, w - 1)) * 2.0 - 1.0
        ny = (yy / max(1.0, h - 1)) * 2.0 - 1.0
        r2 = nx * nx + ny * ny
        factor = 1.0 + float(lens_k1) * r2
        map_x = ((nx * factor + 1.0) * 0.5) * (w - 1)
        map_y = ((ny * factor + 1.0) * 0.5) * (h - 1)
        out = cv2.remap(out, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out


def compute_wb_eyedropper_gains(sample_rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """Return R/G/B multipliers neutralizing a clicked grey/white reference pixel (#156)."""
    r, g, b = [max(1.0, float(v)) for v in sample_rgb]
    avg = (r + g + b) / 3.0
    return (
        round(min(2.2, max(0.4, avg / r)), 4),
        round(min(2.2, max(0.4, avg / g)), 4),
        round(min(2.2, max(0.4, avg / b)), 4),
    )


def apply_wb_gains_bgr(frame_bgr: np.ndarray, gains_rgb: tuple[float, float, float]) -> np.ndarray:
    gr, gg, gb = gains_rgb
    mul = np.array([gb, gg, gr], dtype=np.float32).reshape(1, 1, 3)
    return np.clip(frame_bgr.astype(np.float32) * mul, 0, 255).astype(np.uint8)


# Unified Color Pipeline + #157 Compare Flag + #160 Export .cube LUT + #158 Global Adjustment Layer
def evaluate_color_grade_bgr(frame_bgr: np.ndarray, spec: dict[str, Any]) -> np.ndarray:
    if not spec.get("grade_enabled", True):
        return frame_bgr
    out = frame_bgr
    if spec.get("wb_gains"):
        out = apply_wb_gains_bgr(out, tuple(spec["wb_gains"]))
    if spec.get("lut"):
        out = apply_cube_lut_bgr(out, spec["lut"], intensity=float(spec.get("lut_intensity", 1.0)))
    if any(k in spec for k in ("lift_rgb", "gamma_rgb", "gain_rgb")):
        out = apply_color_wheels_bgr(
            out,
            lift_rgb=tuple(spec.get("lift_rgb", (0, 0, 0))),
            gamma_rgb=tuple(spec.get("gamma_rgb", (0, 0, 0))),
            gain_rgb=tuple(spec.get("gain_rgb", (0, 0, 0))),
        )
    if spec.get("curves"):
        out = apply_rgb_luma_curves_bgr(out, spec["curves"])
    if spec.get("hsl"):
        out = apply_8band_hsl_bgr(out, spec["hsl"], protect_skin=bool(spec.get("protect_skin", False)))
    if float(spec.get("halation", 0.0)) > 0.01:
        out = apply_film_halation_bgr(out, strength=float(spec["halation"]))
    if float(spec.get("vignette_amt", 0.0)) > 0.01:
        out = apply_vignette_feather_roundness_bgr(
            out,
            amount=float(spec["vignette_amt"]),
            feather=float(spec.get("vignette_feather", 0.55)),
            roundness=float(spec.get("vignette_roundness", 0.50)),
        )
    if abs(float(spec.get("chroma_aberration", 0.0))) > 1e-4 or abs(float(spec.get("lens_k1", 0.0))) > 1e-3:
        out = apply_optics_aberration_distortion_bgr(
            out,
            chroma_aberration=float(spec.get("chroma_aberration", 0.0)),
            lens_k1=float(spec.get("lens_k1", 0.0)),
        )
    return out


def export_grade_to_cube_lut(out_cube_path: Path, grade_spec: dict[str, Any], *, size: int = 17, title: str = "Coffee Grade") -> Path:
    """Bake active color grade pipeline into a standard 3D .cube file (#160)."""
    n = max(9, min(33, int(size)))
    grid_vals = np.linspace(0.0, 255.0, n, dtype=np.float32)
    # Build (n^3, 1, 3) RGB test strip matching .cube B-major, G-mid, R-fastest loop order
    rows = []
    for b in grid_vals:
        for g in grid_vals:
            for r in grid_vals:
                rows.append([b, g, r])
    strip_bgr = np.asarray(rows, dtype=np.uint8).reshape((-1, 1, 3))
    graded_bgr = evaluate_color_grade_bgr(strip_bgr, {**grade_spec, "halation": 0.0, "vignette_amt": 0.0, "chroma_aberration": 0.0, "lens_k1": 0.0})
    rgb = graded_bgr.reshape((-1, 3))[:, ::-1].astype(np.float32) / 255.0

    out_lines = [f'TITLE "{title}"', f"LUT_3D_SIZE {n}", "DOMAIN_MIN 0.0 0.0 0.0", "DOMAIN_MAX 1.0 1.0 1.0"]
    for row in rgb:
        out_lines.append(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}")
    out_cube_path.parent.mkdir(parents=True, exist_ok=True)
    out_cube_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    return out_cube_path


def add_global_adjustment_layer_to_draft(
    draft_dir: Path,
    start_sec: float,
    end_sec: float,
    grade_spec: dict[str, Any],
    *,
    label: str = "Global LUT & Grade",
) -> dict[str, Any]:
    """Attach a Global Adjustment Layer clip spanning [start_sec, end_sec] (#158)."""
    ops.save_snapshot(draft_dir, "before_adjustment_layer")
    data = ops._load_draft_json(draft_dir)
    s_us = max(0, int(round(float(start_sec) * 1_000_000)))
    d_us = max(100_000, int(round((float(end_sec) - float(start_sec)) * 1_000_000)))
    eff_id = uuid.uuid4().hex
    seg_id = uuid.uuid4().hex
    # Strip non-JSON numpy LUT arrays, serialize path if present
    clean_spec = {k: v for k, v in grade_spec.items() if k != "lut"}
    data.setdefault("materials", {}).setdefault("effects", []).append(
        {
            "id": eff_id,
            "name": label,
            "type": "adjustment_layer",
            "category_name": "adjustment",
            "value": 1.0,
            "_studio_grade_spec": clean_spec,
        }
    )
    seg = {
        "id": seg_id,
        "material_id": eff_id,
        "target_timerange": {"start": s_us, "duration": d_us},
        "render_index": 13500,
        "visible": True,
        "_studio_grade_spec": clean_spec,
    }
    trk = next((t for t in data.get("tracks", []) if t.get("name") == "studio_adjustment_layer"), None)
    if trk is None:
        trk = {"attribute": 0, "flag": 0, "id": uuid.uuid4().hex, "is_default_name": False, "name": "studio_adjustment_layer", "segments": [], "type": "effect"}
        data.setdefault("tracks", []).append(trk)
    trk.setdefault("segments", []).append(seg)
    ops._save_draft_json(draft_dir, data)
    return {"segment_id": seg_id, "label": label, "start_sec": start_sec, "end_sec": start_sec + d_us / 1_000_000.0}


def skin_tone_iline_vector() -> tuple[float, float]:
    """Return normalized (x, y) direction vector along the 123-deg SMPTE Skin-Tone I-line (#159)."""
    rad = math.radians(123.0)
    return (round(math.cos(rad), 4), round(-math.sin(rad), 4))
