"""Viewcci font pairs: load the 12 font templates and resolve real font paths.

The pairs were read from three @viewcci reels (see font_templates.json "source").
A template gives the hook font and the support font for one caption look.
Resolution never fails silently: a font that is missing falls back and is reported.

Usage:
    from font_templates import list_templates, apply_template
    apply_template("druk-helvetica")
    # -> {"font_file": ".../ArchivoBlack-Regular.ttf", "highlight_font_file": ".../Anton-Regular.ttf", ...}
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
TEMPLATES_PATH = ROOT / "font_templates.json"

# Fonts this project ships in repos/claude-video-effects/fonts.
SHIPPED_FONTS_DIR = ROOT / "repos" / "claude-video-effects" / "fonts"

# Last-resort order when a requested file is missing.
FALLBACK_FONTS = [
    "CapCutSansText-Bold.otf",
    "Anton-Regular.ttf",
    "ArchivoBlack-Regular.ttf",
    "Inter.ttf",
]


def load_templates(path: Path | None = None) -> dict[str, Any]:
    with open(path or TEMPLATES_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    data.setdefault("templates", [])
    return data


def list_templates() -> list[dict[str, Any]]:
    return load_templates()["templates"]


def get_template(template_id: str) -> dict[str, Any]:
    for tpl in list_templates():
        if tpl["id"] == template_id:
            return tpl
    known = ", ".join(t["id"] for t in list_templates())
    raise KeyError(f"Unknown font template {template_id!r}. Known: {known}")


def _font_index() -> dict[str, str]:
    """Map lower-case file stem -> absolute path, using the app's own font scan when possible."""
    index: dict[str, str] = {}
    try:  # reuse the dock/ops scan so CapCut system fonts are found too
        from capcut_draft_ops import list_available_local_fonts

        for _name, path in list_available_local_fonts():
            index.setdefault(Path(path).stem.lower(), path)
    except Exception:
        pass
    if SHIPPED_FONTS_DIR.is_dir():
        for path in sorted(SHIPPED_FONTS_DIR.iterdir()):
            if path.suffix.lower() in (".ttf", ".otf"):
                index.setdefault(path.stem.lower(), str(path).replace("\\", "/"))
    return index


def resolve_font(font_file: str, index: dict[str, str] | None = None) -> tuple[str, bool]:
    """Return (path, found). found=False means a fallback was used."""
    index = index if index is not None else _font_index()
    stem = Path(font_file).stem.lower()
    if stem in index:
        return index[stem], True
    for name in FALLBACK_FONTS:
        if Path(name).stem.lower() in index:
            return index[Path(name).stem.lower()], False
    return "", False


def apply_template(template_id: str) -> dict[str, Any]:
    """Turn one template into caption settings the app can use.

    The hook font becomes the main caption font, the support font becomes the
    highlight font. Both font paths are real paths, or "" when nothing is found.
    """
    tpl = get_template(template_id)
    index = _font_index()
    hook_path, hook_ok = resolve_font(tpl["hook"]["our_font_file"], index)
    support_path, support_ok = resolve_font(tpl["support"]["our_font_file"], index)
    return {
        "template": tpl["label"],
        "mood": tpl["mood"],
        "font_file": hook_path,
        "highlight_font_file": support_path,
        "size": tpl["hook"]["size"],
        "highlight_size": tpl["support"]["size"],
        "border_width": tpl["hook"].get("border_width", 0.0),
        "bg_color": tpl.get("bg_color"),
        "kf_anim": tpl.get("kf_anim", "pop-in"),
        "missing": [
            name
            for name, ok in ((tpl["hook"]["our_font_file"], hook_ok), (tpl["support"]["our_font_file"], support_ok))
            if not ok
        ],
    }


if __name__ == "__main__":
    index = _font_index()
    print(f"fonts found: {len(index)}")
    for tpl in list_templates():
        row = apply_template(tpl["id"])
        flag = f"  MISSING -> {row['missing']}" if row["missing"] else ""
        print(f"{tpl['id']:<22} {Path(row['font_file']).name or '-'} + {Path(row['highlight_font_file']).name or '-'}{flag}")
