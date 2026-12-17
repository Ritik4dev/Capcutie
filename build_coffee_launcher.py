"""Build frameless Coffee Mug App Logo (pure transparent PNG + multi-res ICO) and Desktop/Start Menu shortcuts."""

from __future__ import annotations

import ctypes
import os
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
SRC_SVG = ASSETS / "coffee_mug_src.svg"
MUG_COLORED_SVG = ASSETS / "coffee_mug_logo_pure.svg"
LOGO_PNG = ASSETS / "coffee_app_logo.png"
LOGO_ICO = ASSETS / "coffee_app_logo.ico"


def _build_stylized_mug_svg() -> Path:
    """Create a sleek Chrome/Antigravity-grade standalone Coffee Mug SVG on pure transparent canvas."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="cupBody" x1="15%" y1="10%" x2="90%" y2="95%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="55%" stop-color="#E0F2FE"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
    <linearGradient id="cupRimShadow" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#94A3B8" stop-opacity="0.35"/>
      <stop offset="35%" stop-color="#FFFFFF" stop-opacity="0.0"/>
      <stop offset="100%" stop-color="#0284C7" stop-opacity="0.32"/>
    </linearGradient>
    <linearGradient id="handleGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E0F2FE"/>
      <stop offset="100%" stop-color="#0284C7"/>
    </linearGradient>
    <linearGradient id="coffeeLiquid" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#3E1F14"/>
      <stop offset="65%" stop-color="#7C4327"/>
      <stop offset="100%" stop-color="#D99B72"/>
    </linearGradient>
    <linearGradient id="steamLine" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#D99B72"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
  </defs>

  <!-- Graceful separated rising steam wisps -->
  <path d="M84 66 C74 52, 92 38, 82 22" fill="none" stroke="url(#steamLine)" stroke-width="11" stroke-linecap="round"/>
  <path d="M116 62 C104 44, 126 30, 114 12" fill="none" stroke="url(#steamLine)" stroke-width="12" stroke-linecap="round"/>
  <path d="M148 66 C138 52, 156 38, 146 22" fill="none" stroke="url(#steamLine)" stroke-width="11" stroke-linecap="round"/>

  <!-- Ergonomic handle loop -->
  <path d="M174 102 H200 C226 102, 240 120, 240 146 C240 172, 224 190, 198 190 H168"
        fill="none" stroke="#0F172A" stroke-width="26" stroke-linecap="round"/>
  <path d="M174 102 H200 C226 102, 240 120, 240 146 C240 172, 224 190, 198 190 H168"
        fill="none" stroke="url(#handleGrad)" stroke-width="16" stroke-linecap="round"/>

  <!-- Mug body -->
  <path d="M36 88 H184 L170 202 C166 228, 144 242, 114 242 H106 C76 242, 54 228, 50 202 Z"
        fill="url(#cupBody)" stroke="#0F172A" stroke-width="7" stroke-linejoin="round"/>
  <path d="M36 88 H184 L170 202 C166 228, 144 242, 114 242 H106 C76 242, 54 228, 50 202 Z"
        fill="url(#cupRimShadow)"/>

  <!-- Top coffee rim & rich roasted crema -->
  <ellipse cx="110" cy="90" rx="74" ry="18" fill="#F8FAFC" stroke="#0F172A" stroke-width="6"/>
  <ellipse cx="110" cy="91" rx="61" ry="12" fill="url(#coffeeLiquid)"/>
  <ellipse cx="102" cy="90" rx="34" ry="5" fill="#FDE68A" opacity="0.55"/>

  <!-- Sleek front specular highlight -->
  <path d="M58 118 L66 198 C68 212, 76 220, 86 223"
        fill="none" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" opacity="0.72"/>
</svg>"""
    MUG_COLORED_SVG.write_text(svg, encoding="utf-8")
    return MUG_COLORED_SVG


def build_coffee_app_logo() -> tuple[Path, Path]:
    """Render ONLY the Coffee Mug on a 100% transparent background tightly cropped to fill the icon."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _app = QApplication.instance() or QApplication([])
    ASSETS.mkdir(parents=True, exist_ok=True)

    svg_path = _build_stylized_mug_svg()
    hi_size = 512
    raw_img = QImage(hi_size, hi_size, QImage.Format.Format_RGBA8888)
    raw_img.fill(Qt.GlobalColor.transparent)

    p = QPainter(raw_img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    renderer = QSvgRenderer(str(svg_path))
    renderer.render(p, QRectF(16.0, 16.0, hi_size - 32.0, hi_size - 32.0))
    p.end()

    tmp_png = ASSETS / "_mug_tmp_raw.png"
    raw_img.save(str(tmp_png), "PNG")

    # Trim transparent padding tightly & scale mug cleanly to fill ~94% of a pure transparent 256x256 canvas
    pil = Image.open(tmp_png).convert("RGBA")
    tmp_png.unlink(missing_ok=True)
    bbox = pil.getbbox()
    if bbox:
        pil = pil.crop(bbox)

    target = 256
    pad = 8
    max_side = target - pad * 2
    scale = min(max_side / max(1, pil.width), max_side / max(1, pil.height))
    nw = max(1, int(round(pil.width * scale)))
    nh = max(1, int(round(pil.height * scale)))
    resized = pil.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (target, target), (0, 0, 0, 0))
    canvas.paste(resized, ((target - nw) // 2, (target - nh) // 2), resized)
    canvas.save(LOGO_PNG, "PNG")

    canvas.save(
        LOGO_ICO,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)],
    )
    return LOGO_PNG, LOGO_ICO


def _notify_shell_icon_refresh() -> None:
    try:
        # SHCNE_ASSOCCHANGED = 0x08000000, SHCNF_IDLIST = 0x0000
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
    except Exception:
        pass


def create_windows_shortcuts(*, include_desktop: bool = True, include_start_menu: bool = True) -> list[Path]:
    """Create native silent Windows .lnk launchers with the frameless Coffee Mug icon + Ctrl+Alt+C hotkey."""
    pyw = ROOT / ".venv" / "Scripts" / "pythonw.exe"
    target = str(pyw if pyw.exists() else Path(sys.executable))
    script = str(ROOT / "capcut_studio_dock.py")
    icon = str(LOGO_ICO)
    workdir = str(ROOT)

    dests: list[Path] = [ROOT / "Coffee Studio.lnk"]
    if include_start_menu:
        sm_dir = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        if sm_dir.exists():
            dests.append(sm_dir / "Coffee Studio.lnk")
    if include_desktop:
        candidates: list[Path] = []
        ps_desk = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        if ps_desk:
            candidates.append(Path(ps_desk))
        for alt in (Path.home() / "Desktop", Path.home() / "OneDrive" / "Desktop"):
            if alt.exists() and alt not in candidates:
                candidates.append(alt)
        for d in candidates:
            if d.exists():
                dests.append(d / "Coffee Studio.lnk")

    created: list[Path] = []
    seen: set[Path] = set()
    for lnk_path in dests:
        rp = lnk_path.resolve() if lnk_path.exists() else lnk_path
        if rp in seen:
            continue
        seen.add(rp)
        lnk_escaped = str(lnk_path).replace("'", "''")
        tgt_escaped = target.replace("'", "''")
        arg_escaped = f'"{script}"'.replace("'", "''")
        wrk_escaped = workdir.replace("'", "''")
        ico_escaped = icon.replace("'", "''")
        ps_cmd = (
            "$ws = New-Object -ComObject WScript.Shell; "
            f"$s = $ws.CreateShortcut('{lnk_escaped}'); "
            f"$s.TargetPath = '{tgt_escaped}'; "
            f"$s.Arguments = '{arg_escaped}'; "
            f"$s.WorkingDirectory = '{wrk_escaped}'; "
            f"$s.IconLocation = '{ico_escaped},0'; "
            "$s.Hotkey = 'CTRL+ALT+C'; "
            "$s.Description = 'Launch Coffee (AQUA PRO NLE Studio)'; "
            "$s.Save()"
        )
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and lnk_path.exists():
            created.append(lnk_path)

    _notify_shell_icon_refresh()
    return created


if __name__ == "__main__":
    png, ico = build_coffee_app_logo()
    print(f"[PASS] Built frameless Coffee Mug App Logo: {png} & {ico}")
    lnks = create_windows_shortcuts(include_desktop=True, include_start_menu=True)
    for lp in lnks:
        print(f"[PASS] Installed launcher shortcut (Ctrl+Alt+C): {lp}")
