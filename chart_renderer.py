"""Dynamic Liquid-Glass Chart Card Renderer & Local-Time Motion Evaluator.

Replaces static PNG card baking with exact `fx.py` progressive vector/chart drawing:
  - Smooth `0 -> value` animated numeric counter
  - Emerald `#34D366` (or custom) Gaussian-blurred glow + progressive line draw + tip dot
  - Staggered rising bars with optional White (`#F8FAFC`) -> Green (`#34D366`) color sweep
  - Independent stackable Entrance / Exit animations, Delay, Internal Speed & Bar Order
  - Exact `liquid_glass` ROI refraction + specular rim (for CPU MP4 export; GPU shader mirrors live)
"""

from __future__ import annotations

import os
import re
from collections import OrderedDict
from pathlib import Path
from typing import Any, Iterable

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
FX_FONTS_DIR = ROOT / "repos" / "claude-video-effects" / "fonts"

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}
_FG_FRAME_CACHE: OrderedDict[str, np.ndarray] = OrderedDict()
_MAX_FG_CACHE = 96


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, float(x)))


def ease_out(x: float) -> float:
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def ease_inout(x: float) -> float:
    x = clamp(x)
    return 3.0 * x * x - 2.0 * x * x * x


def ease_back(x: float) -> float:
    x = clamp(x)
    s = 1.7
    x -= 1.0
    return x * x * ((s + 1.0) * x + s) + 1.0


def _hex_to_rgb(hx: str, default: tuple[int, int, int] = (52, 211, 102)) -> tuple[int, int, int]:
    s = str(hx or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return default
    try:
        return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    except ValueError:
        return default


def parse_series_values(raw: str | Iterable[float] | None, fallback: list[float]) -> list[float]:
    if raw is None:
        return list(fallback)
    if isinstance(raw, str):
        vals: list[float] = []
        for p in raw.replace(";", ",").replace("|", ",").split(","):
            p = p.strip()
            if p:
                try:
                    vals.append(float(p))
                except ValueError:
                    pass
        return vals if len(vals) >= 2 else list(fallback)
    vals = []
    for item in raw:
        try:
            vals.append(float(item))
        except (TypeError, ValueError):
            pass
    return vals if len(vals) >= 2 else list(fallback)


def split_num_parts(val_str: str) -> tuple[str, float, str, int]:
    """Parse '$600K' / '197K' / '82%' / '1.2M' -> (prefix, number, suffix, decimals)."""
    s = str(val_str or "0").strip()
    m = re.match(r"^\s*([$₹€]?)\s*([\d.,]+)\s*(.*)$", s)
    if not m:
        return "", 0.0, s, 0
    pref = m.group(1) or ""
    num_raw = m.group(2).replace(",", "")
    suf = m.group(3) or ""
    dec = len(num_raw.split(".")[1]) if "." in num_raw else 0
    try:
        return pref, float(num_raw), suf, dec
    except ValueError:
        return "", 0.0, s, 0


def _load_fx_font(kind: str, size: float) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    sz = max(8, int(round(size)))
    key = (kind, sz)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    inter_p = FX_FONTS_DIR / "Inter.ttf"
    wght = {"uim": (24, 540), "uib": (32, 860)}.get(kind)
    if inter_p.exists():
        try:
            f = ImageFont.truetype(str(inter_p), sz)
            if wght:
                try:
                    f.set_variation_by_axes(list(wght))
                except Exception:
                    pass
            _FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    for cand in ("arialbd.ttf" if kind == "uib" else "arial.ttf", "DejaVuSans.ttf"):
        try:
            f = ImageFont.truetype(cand, sz)
            _FONT_CACHE[key] = f
            return f
        except Exception:
            pass
    f_def = ImageFont.load_default()
    _FONT_CACHE[key] = f_def
    return f_def


def compute_card_layer_motion(
    ov: dict[str, Any],
    tl_sec: float,
    canvas_w: int = 1080,
    canvas_h: int = 1920,
) -> dict[str, Any]:
    """Evaluate local-time animation, entrance/exit motion, and GPU glass screen box."""
    spec = ov.get("fx_card_spec") or {}
    st_s = float(ov.get("start_sec", 0.0))
    en_s = float(ov.get("end_sec", st_s + 1.0))
    dur = max(0.15, en_s - st_s)
    local_t = max(0.0, min(dur, float(tl_sec) - st_s))
    rem_t = max(0.0, en_s - float(tl_sec))

    ent_name = str(spec.get("entrance") or "Popup Spring")
    ex_name = str(spec.get("exit") or "Fade Shrink")
    ent_dur = min(dur * 0.36, max(0.12, float(spec.get("entrance_dur", 0.24))))
    ex_dur = min(dur * 0.28, max(0.10, float(spec.get("exit_dur", 0.18))))
    delay = max(0.0, min(dur * 0.55, float(spec.get("delay_sec", 0.06))))
    int_speed = max(0.25, min(3.5, float(spec.get("internal_speed", 1.0))))

    k_in = clamp(local_t / ent_dur)
    k_out = clamp(rem_t / ex_dur) if ex_name != "None" else 1.0

    sx_mul, sy_mul = 1.0, 1.0
    dx_off, dy_off = 0.0, 0.0
    alpha = 1.0
    blur_extra = 0.0

    if ent_name == "Popup Spring":
        sc = 0.82 + 0.18 * ease_back(k_in)
        sx_mul *= sc
        sy_mul *= sc
        dy_off -= (40.0 / max(1.0, float(canvas_h))) * 2.0 * (1.0 - k_in)
        alpha *= clamp(k_in * 2.2)
    elif ent_name == "Open Unfold":
        sx_mul *= 0.88 + 0.12 * ease_out(k_in)
        sy_mul *= max(0.04, ease_out(k_in))
        alpha *= clamp(k_in * 2.4)
    elif ent_name == "Drop In":
        dy_off += 0.22 * (1.0 - ease_back(k_in))
        alpha *= clamp(k_in * 2.4)
    elif ent_name == "Slide Left":
        dx_off += 0.28 * (1.0 - ease_out(k_in))
        alpha *= clamp(k_in * 2.4)
    elif ent_name == "Blur Resolve":
        sc = 0.94 + 0.06 * ease_out(k_in)
        sx_mul *= sc
        sy_mul *= sc
        alpha *= ease_out(k_in)
        blur_extra = (1.0 - ease_out(k_in)) * 10.0

    if ex_name == "Fade Shrink":
        eo = ease_out(k_out)
        alpha *= eo
        sc_o = 0.84 + 0.16 * eo
        sx_mul *= sc_o
        sy_mul *= sc_o
    elif ex_name == "Slide Out":
        eo = ease_out(k_out)
        alpha *= eo
        dx_off += 0.26 * (1.0 - eo)
    elif ex_name == "Collapse":
        eo = ease_out(k_out)
        alpha *= eo
        sy_mul *= max(0.04, eo)

    base_x = float(ov.get("x_norm", 0.0)) + dx_off
    base_y = float(ov.get("y_norm", 0.0)) + dy_off
    base_sx = max(0.05, float(ov.get("scale_x", 1.0))) * sx_mul
    base_sy = max(0.05, float(ov.get("scale_y", 1.0))) * sy_mul
    eff_alpha = clamp(float(ov.get("alpha", 1.0)) * alpha)

    # Exact fx.py liquid_glass dimensions scaled cleanly for portrait/landscape canvas
    u = (float(canvas_w) / 2160.0) * float(spec.get("relativity_scale", 1.0))
    w_px = 1760.0 * u * base_sx
    h_px = 1056.0 * u * base_sy
    cx_uv = (base_x + 1.0) * 0.5
    cy_uv = (1.0 - base_y) * 0.5
    hw_uv = (w_px / max(1.0, float(canvas_w))) * 0.5
    hh_uv = (h_px / max(1.0, float(canvas_h))) * 0.5
    rad_uv = (72.0 * u * min(sx_mul, sy_mul)) / max(1.0, float(min(canvas_w, canvas_h)))

    chart_span = max(0.12, (dur - delay) * 0.65 / int_speed)
    prog = clamp((local_t - delay) / chart_span)

    return {
        "x_norm": base_x,
        "y_norm": base_y,
        "scale_x": base_sx,
        "scale_y": base_sy,
        "alpha": eff_alpha,
        "prog": prog,
        "blur_extra": blur_extra,
        "w_px": int(max(48, round(w_px))),
        "h_px": int(max(36, round(h_px))),
        "glass_rect": {
            "cx_uv": cx_uv,
            "cy_uv": cy_uv,
            "hw_uv": hw_uv,
            "hh_uv": hh_uv,
            "radius_uv": max(0.005, min(0.12, rad_uv)),
            "blur_px": max(1.0, float(spec.get("glass_blur", 7.0)) + blur_extra),
            "refract": float(spec.get("glass_refraction", 1.0)),
            "tint_alpha": clamp(float(spec.get("glass_tint_alpha", 0.22)) * eff_alpha),
            "alpha": eff_alpha,
        },
    }


def render_glass_card_fg_rgba(
    spec: dict[str, Any],
    prog: float,
    w_px: int = 880,
    h_px: int = 528,
) -> np.ndarray:
    """Render exact `fx.py` progressive chart + glow + ticking counter onto transparent RGBA."""
    kind = "bars" if str(spec.get("kind") or "").lower() in ("bar", "bars") else "line"
    label = str(spec.get("label") or ("Views · this reel" if kind == "line" else "Top reels · total"))
    target_val = str(spec.get("value") or ("197K" if kind == "line" else "672K"))
    accent = _hex_to_rgb(str(spec.get("accent_color") or "#34D366"), (52, 211, 102))
    bar_base = _hex_to_rgb(str(spec.get("bar_base_color") or "#F8FAFC"), (248, 250, 252))
    bar_sweep = bool(spec.get("bar_color_sweep", True))
    bar_order = str(spec.get("bar_order") or "Left -> Right")
    bar_stagger = max(0.0, min(0.25, float(spec.get("bar_stagger", 0.10))))
    default_pts = [0.04, 0.07, 0.10, 0.16, 0.22, 0.35, 0.52, 0.74, 1.0] if kind == "line" else [1.0, 0.71, 0.63, 0.42, 0.25, 0.20, 0.19]
    vals = parse_series_values(spec.get("series_values"), default_pts)

    w = max(120, int(w_px))
    h = max(80, int(h_px))
    q_prog = round(clamp(prog) * 60) / 60.0
    cache_key = (
        f"{kind}|{label}|{target_val}|{accent}|{bar_base}|{bar_sweep}|{bar_order}|"
        f"{bar_stagger:.2f}|{vals}|{w}x{h}|{q_prog:.3f}"
    )
    if cache_key in _FG_FRAME_CACHE:
        _FG_FRAME_CACHE.move_to_end(cache_key)
        return _FG_FRAME_CACHE[cache_key]

    pad = 16
    v = float(w) / 1500.0
    cw, ch = w + 2 * pad, h + 2 * pad

    lay = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    halo = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)

    lab_f = _load_fx_font("uim", 44.0 * v)
    big_f = _load_fx_font("uib", 170.0 * v)

    pref, num, suf, dec = split_num_parts(target_val)
    cur_num = num * ease_out(q_prog)
    num_txt = f"{pref}{cur_num:.{dec}f}{suf}"

    # Spaced-caps uppercase label top-left + big counting readout top-right
    xx = pad + 64.0 * v
    for chh in label.upper():
        d.text((xx, pad + 64.0 * v), chh, font=lab_f, fill=(255, 255, 255, 235))
        hd.text((xx, pad + 64.0 * v), chh, font=lab_f, fill=(0, 0, 0, 150))
        xx += float(lab_f.getlength(chh)) + 9.0 * v

    val_w = float(big_f.getlength(num_txt))
    vx = pad + w - 70.0 * v - val_w
    d.text((vx, pad + 40.0 * v), num_txt, font=big_f, fill=(255, 255, 255, 255))
    hd.text((vx, pad + 40.0 * v), num_txt, font=big_f, fill=(0, 0, 0, 150))

    gx0, gx1 = pad + 64.0 * v, pad + w - 64.0 * v
    gy0, gy1 = pad + 290.0 * v, pad + h - 80.0 * v
    for j in range(3):
        yy = gy0 + (gy1 - gy0) * j / 2.0
        d.line([(gx0, yy), (gx1, yy)], fill=(255, 255, 255, 70), width=max(1, int(3.0 * v)))

    base = halo.filter(ImageFilter.GaussianBlur(max(1.0, 10.0 * v)))
    chart = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(chart)

    vmin = min(0.0, min(vals))
    vmax = max(1e-5, max(vals))
    norm_vals = [clamp((val - vmin) / max(1e-5, vmax - vmin), 0.04, 1.0) for val in vals]

    if kind == "line":
        n = max(0.02, (len(norm_vals) - 1) * ease_out(q_prog))
        pts: list[tuple[float, float]] = []
        for i in range(int(n) + 1):
            t_idx = min(float(i), n)
            i0 = min(int(t_idx), len(norm_vals) - 2)
            frac = t_idx - i0
            yv = norm_vals[i0] + (norm_vals[i0 + 1] - norm_vals[i0]) * frac
            px = gx0 + (gx1 - gx0) * (t_idx / max(1, len(norm_vals) - 1))
            py = gy1 - (gy1 - gy0) * yv
            pts.append((px, py))
        if len(pts) > 1:
            cd.polygon(pts + [(pts[-1][0], gy1), (pts[0][0], gy1)], fill=accent + (70,))
            gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            ImageDraw.Draw(gl).line(pts, fill=accent + (255,), width=max(4, int(60.0 * v)), joint="curve")
            chart.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2.0, 26.0 * v))))
            cd = ImageDraw.Draw(chart)
            cd.line(pts, fill=accent + (255,), width=max(2, int(20.0 * v)), joint="curve")
            ex, ey = pts[-1]
            r_glow = max(6.0, 30.0 * v)
            r_dot = max(3.0, 15.0 * v)
            cd.ellipse([ex - r_glow, ey - r_glow, ex + r_glow, ey + r_glow], fill=accent + (95,))
            cd.ellipse([ex - r_dot, ey - r_dot, ex + r_dot, ey + r_dot], fill=(235, 255, 240, 255))
    else:
        nb = len(norm_vals)
        bw = (gx1 - gx0) / max(1, nb)
        peak_i = max(range(nb), key=lambda idx: norm_vals[idx])
        mid_i = 0.5 * (nb - 1)
        for i, val in enumerate(norm_vals):
            if bar_order == "Right -> Left":
                ord_i = (nb - 1) - i
            elif bar_order == "Center Out":
                ord_i = abs(i - mid_i)
            elif bar_order == "All Together":
                ord_i = 0.0
            else:
                ord_i = float(i)
            g = ease_out(clamp(q_prog * 1.6 - ord_i * bar_stagger))
            if g <= 0.01:
                continue
            top = gy1 - (gy1 - gy0) * val * g
            bx0 = gx0 + i * bw + bw * 0.16
            bx1 = bx0 + bw * 0.68
            if bar_sweep:
                # Smooth White (#F8FAFC) -> Emerald Green (#34D366) sweep as bar grows
                mix_f = clamp(g * 1.05 if i == peak_i else g * 0.72)
                bar_col = (
                    int(round(bar_base[0] + (accent[0] - bar_base[0]) * mix_f)),
                    int(round(bar_base[1] + (accent[1] - bar_base[1]) * mix_f)),
                    int(round(bar_base[2] + (accent[2] - bar_base[2]) * mix_f)),
                )
            else:
                bar_col = accent
            bar_alpha = 235 if i == peak_i else (195 if bar_sweep else 125)
            rad_b = max(3, int(round(18.0 * v)))
            if i == peak_i:
                gl = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                ImageDraw.Draw(gl).rounded_rectangle([bx0, top, bx1, gy1], rad_b, fill=accent + (230,))
                chart.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2.0, 22.0 * v))))
                cd = ImageDraw.Draw(chart)
            cd.rounded_rectangle([bx0, top, bx1, gy1], rad_b, fill=bar_col + (bar_alpha,))

    base.alpha_composite(chart)
    base.alpha_composite(lay)
    arr = np.asarray(base, dtype=np.uint8)
    _FG_FRAME_CACHE[cache_key] = arr
    while len(_FG_FRAME_CACHE) > _MAX_FG_CACHE:
        _FG_FRAME_CACHE.popitem(last=False)
    return arr


def apply_liquid_glass_roi_rgb(
    rgb: np.ndarray,
    glass_rect: dict[str, Any],
) -> np.ndarray:
    """Apply exact `fx.py` SDF liquid-glass refraction over an RGB uint8 frame (MP4 export parity)."""
    H, W = int(rgb.shape[0]), int(rgb.shape[1])
    alp_eff = clamp(float(glass_rect.get("alpha", 1.0)))
    if alp_eff <= 0.01:
        return rgb
    cx = float(glass_rect["cx_uv"]) * W
    cy = float(glass_rect["cy_uv"]) * H
    hw = max(8.0, float(glass_rect["hw_uv"]) * W)
    hh = max(8.0, float(glass_rect["hh_uv"]) * H)
    x0, y0, x1, y1 = int(round(cx - hw)), int(round(cy - hh)), int(round(cx + hw)), int(round(cy + hh))
    w, h = x1 - x0, y1 - y0
    if w < 8 or h < 8:
        return rgb

    u = float(W) / 2160.0
    r = max(4.0, float(glass_rect.get("radius_uv", 0.03)) * min(W, H))
    M = int(round(140.0 * u))
    X0, Y0, X1, Y1 = max(0, x0 - M), max(0, y0 - M), min(W, x1 + M), min(H, y1 + M)
    if X1 <= X0 or Y1 <= Y0:
        return rgb

    img_f = rgb.astype(np.float32) / 255.0
    blur_sig = max(0.8, float(glass_rect.get("blur_px", 7.0)) * u)
    tex = cv2.GaussianBlur(img_f[Y0:Y1, X0:X1], (0, 0), blur_sig)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    q = np.stack([np.abs(xx - w * 0.5) - (w * 0.5 - r), np.abs(yy - h * 0.5) - (h * 0.5 - r)], axis=-1)
    sdf = np.linalg.norm(np.maximum(q, 0.0), axis=-1) + np.minimum(np.maximum(q[..., 0], q[..., 1]), 0.0) - r
    d = np.maximum(-sdf, 0.0) / max(1e-3, u)
    nx, ny = xx - w * 0.5, yy - h * 0.5
    nl = np.sqrt(nx * nx + ny * ny) + 1e-3
    nx /= nl
    ny /= nl
    refract = float(glass_rect.get("refract", 1.0))
    k = (70.0 * np.exp(-d / 14.0) + 34.0 * np.exp(-d / 70.0) + 10.0 * np.exp(-d / 260.0)) * u * refract
    refrac_out = np.zeros((h, w, 3), dtype=np.float32)
    for ch, fr in enumerate((1.10, 1.0, 0.90)):
        mx = np.clip(xx + x0 - X0 + nx * k * fr, 0.0, max(0, X1 - X0 - 1)).astype(np.float32)
        my = np.clip(yy + y0 - Y0 + ny * k * fr, 0.0, max(0, Y1 - Y0 - 1)).astype(np.float32)
        refrac_out[..., ch] = cv2.remap(tex[..., ch], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    refrac_out = refrac_out * 0.86 + 0.06 * (1.0 - 0.30 * (yy / max(1, h)))[..., None] - 0.05
    spec = np.exp(-d / 5.0) * np.clip(0.55 - 0.45 * (nx * 0.6 + ny * 0.8), 0.0, 1.0)
    refrac_out = np.clip(refrac_out + (spec * 0.85 + np.exp(-d / 30.0) * 0.10)[..., None], 0.0, 1.0)
    a = np.clip(0.5 - sdf, 0.0, 1.0)[..., None] * alp_eff

    gx0, gy0, gx1, gy1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if gx1 > gx0 and gy1 > gy0:
        sl = (slice(gy0 - y0, gy1 - y0), slice(gx0 - x0, gx1 - x0))
        dst = img_f[gy0:gy1, gx0:gx1]
        img_f[gy0:gy1, gx0:gx1] = dst * (1.0 - a[sl]) + refrac_out[sl] * a[sl]
    return (np.clip(img_f, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def render_chart_card_png(
    out_dir: Path,
    *,
    kind: str = "line",
    series_values: list[float] | str | None = None,
    accent_hex: str = "#34D366",
    bg_alpha: float = 0.86,
    width: int = 560,
    height: int = 380,
    title_text: str = "",
    value_text: str = "",
    omit_text: bool = False,
) -> Path:
    """Render a standalone transparent chart marker PNG (used when material path is required)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_p = out_dir / f"ots_card_marker_{kind}.png"
    arr = render_glass_card_fg_rgba(
        {
            "kind": kind,
            "series_values": series_values,
            "accent_color": accent_hex,
            "label": "" if omit_text else (title_text or "Views · this reel"),
            "value": "" if omit_text else (value_text or "197K"),
        },
        prog=1.0,
        w_px=width,
        h_px=height,
    )
    Image.fromarray(arr, "RGBA").save(out_p, "PNG")
    return out_p
