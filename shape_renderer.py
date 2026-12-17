"""Parametric RGBA PNG shape generator for CapCut overlay graphics (Tier 1)."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


def _parse_hex_rgba(color_hex: str | None, alpha: float = 1.0) -> tuple[int, int, int, int] | None:
    s = str(color_hex or "").strip().lstrip("#")
    if not s or s.lower() in ("none", "transparent"):
        return None
    if len(s) == 6:
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
        a = max(0, min(255, int(round(max(0.0, min(1.0, float(alpha))) * 255.0))))
        return (r, g, b, a)
    if len(s) == 8:
        r, g, b, a0 = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16)
        a = max(0, min(255, int(round(a0 * max(0.0, min(1.0, float(alpha)))))))
        return (r, g, b, a)
    return (255, 255, 255, 255)


def render_shape_png(
    out_dir: Path,
    *,
    shape: str = "rounded_rect",
    width: int = 512,
    height: int = 512,
    fill_hex: str | None = "#FFFFFF",
    fill_alpha: float = 1.0,
    stroke_hex: str | None = None,
    stroke_width: int = 8,
    corner_radius: int = 44,
    progress_deg: float = 360.0,
    sides: int = 6,
    shadow_alpha: float = 0.0,
    shadow_blur: float = 16.0,
    shadow_offset: tuple[int, int] = (0, 10),
    dashed: bool = False,
) -> Path:
    """Render an anti-aliased RGBA shape PNG into ``out_dir`` and return its path."""
    w = max(32, min(2048, int(width)))
    h = max(32, min(2048, int(height)))
    sh = str(shape or "rounded_rect").strip().lower()
    fill = _parse_hex_rgba(fill_hex, fill_alpha)
    stroke = _parse_hex_rgba(stroke_hex, 1.0)
    sw = max(0, int(stroke_width)) if stroke is not None else 0

    pad = max(12, sw + int(shadow_blur * 2.2) + max(abs(shadow_offset[0]), abs(shadow_offset[1])) + 6)
    cw, ch = w + pad * 2, h + pad * 2

    sig = (
        f"{sh}|{w}x{h}|{fill}|{stroke}|{sw}|{corner_radius}|{progress_deg}|"
        f"{sides}|{shadow_alpha}|{shadow_blur}|{shadow_offset}|{dashed}"
    )
    hkey = hashlib.sha1(sig.encode("utf-8")).hexdigest()[:12]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"shape_{sh}_{hkey}.png"
    if out_path.exists() and out_path.stat().st_size > 128:
        return out_path

    # Oversample 2x for crisp anti-aliased edges
    ss = 2
    img = Image.new("RGBA", (cw * ss, ch * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    x0, y0 = pad * ss, pad * ss
    x1, y1 = (pad + w) * ss, (pad + h) * ss
    rad = max(0, min(min(w, h) * ss // 2, int(corner_radius) * ss))
    sw2 = sw * ss

    if sh in ("rect", "rectangle"):
        draw.rectangle([x0, y0, x1, y1], fill=fill, outline=stroke, width=sw2)
    elif sh in ("rounded_rect", "round_rect", "card", "pill"):
        r_eff = (min(w, h) * ss // 2) if sh == "pill" else rad
        draw.rounded_rectangle([x0, y0, x1, y1], radius=r_eff, fill=fill, outline=stroke, width=sw2)
    elif sh in ("circle", "ellipse"):
        draw.ellipse([x0, y0, x1, y1], fill=fill, outline=stroke, width=sw2)
    elif sh in ("ring", "arc"):
        ring_col = stroke or fill or (56, 189, 248, 255)
        ring_w = max(8 * ss, sw2 or int(min(w, h) * ss * 0.08))
        end_deg = -90.0 + max(1.0, min(360.0, float(progress_deg)))
        draw.arc([x0 + ring_w, y0 + ring_w, x1 - ring_w, y1 - ring_w], start=-90.0, end=end_deg, fill=ring_col, width=ring_w)
    elif sh in ("line", "dotted_line"):
        cy = (y0 + y1) // 2
        lcol = stroke or fill or (255, 255, 255, 255)
        lw = max(4 * ss, sw2 or 8 * ss)
        if dashed or sh == "dotted_line":
            step = max(lw * 2, 16 * ss)
            for px in range(x0, x1, step):
                draw.line([px, cy, min(x1, px + step // 2), cy], fill=lcol, width=lw)
        else:
            draw.line([x0, cy, x1, cy], fill=lcol, width=lw)
    elif sh == "arrow":
        cy = (y0 + y1) // 2
        acol = stroke or fill or (255, 214, 10, 255)
        lw = max(6 * ss, sw2 or 10 * ss)
        head_len = min((x1 - x0) // 3, int(min(w, h) * ss * 0.42))
        shaft_x1 = max(x0 + 10, x1 - head_len)
        draw.line([x0, cy, shaft_x1, cy], fill=acol, width=lw)
        head_h = max(lw * 2, head_len * 0.75)
        draw.polygon([(x1, cy), (shaft_x1, int(cy - head_h)), (shaft_x1, int(cy + head_h))], fill=acol)
    elif sh == "polygon":
        n_sides = max(3, min(16, int(sides)))
        cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        rx, ry = (x1 - x0) * 0.5, (y1 - y0) * 0.5
        pts = [
            (
                cx + rx * math.cos(-math.pi / 2.0 + 2.0 * math.pi * i / n_sides),
                cy + ry * math.sin(-math.pi / 2.0 + 2.0 * math.pi * i / n_sides),
            )
            for i in range(n_sides)
        ]
        draw.polygon(pts, fill=fill, outline=stroke, width=sw2)
    else:
        draw.rounded_rectangle([x0, y0, x1, y1], radius=rad, fill=fill, outline=stroke, width=sw2)

    fg = img.resize((cw, ch), Image.Resampling.LANCZOS)
    if float(shadow_alpha) > 0.01:
        alpha_mask = fg.split()[3].point(lambda p: int(p * max(0.0, min(1.0, float(shadow_alpha)))))
        sh_layer = Image.new("RGBA", fg.size, (0, 0, 0, 0))
        sh_fill = Image.new("RGBA", fg.size, (0, 0, 0, 255))
        sh_layer.paste(sh_fill, (int(shadow_offset[0]), int(shadow_offset[1])), alpha_mask)
        if shadow_blur > 0.2:
            sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=float(shadow_blur)))
        canvas = Image.alpha_composite(sh_layer, fg)
    else:
        canvas = fg

    canvas.save(out_path, format="PNG")
    return out_path
