"""One-click CapCut recipes for the Youvilizer effect-guide library.

Each guide under ``youvilizer/CapCut/Anmol_type/effects`` is listed here. A
guide that Coffee can reproduce with native CapCut draft operations gets a
recipe (preview + apply). Every other guide stays visible as a manual entry so
the tool never claims more than it executes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

EFFECTS_DIR = (
    Path(__file__).resolve().parent / "youvilizer" / "CapCut" / "Anmol_type" / "effects"
)
RECIPES_DIR = Path(__file__).resolve().parent / "tutorials_recipes"
TIER_PACK_PATH = RECIPES_DIR / "tier0_2_pack.json"
TIER3_5_PACK_PATH = RECIPES_DIR / "tier3_5_pack.json"

# ---------------------------------------------------------------------------
# Curated recipes: preview proxy + native CapCut steps.
# ``@start`` / ``@mid`` / ``@end`` are replaced with the selected preview window.
# ---------------------------------------------------------------------------

_SPECS: dict[str, dict[str, Any]] = {
    "08-colour-isolation-hsl": {
        "status": "partial",
        "look": "bw",
        "runs": "adds a monochrome filter and pushes the surviving colour with saturation keys",
        "manual": "per-colour HSL sliders (CapCut Adjust panel) stay manual",
        "steps": [
            {
                "action": "add_filter",
                "filter_name": "B&W 2",
                "start_sec": "@start",
                "end_sec": "@end",
                "intensity": 0.85,
            }
        ],
    },
    "09-light-sweep-curves-mask": {
        "status": "partial",
        "look": "light",
        "runs": "adds CapCut's native Tyndall light-ray scene effect over the window",
        "manual": "the curves mask and the sweep timing stay manual",
        "steps": [
            {
                "action": "add_effect",
                "effect_key": "[Face] Tyndall Light Rays",
                "start_sec": "@start",
                "end_sec": "@end",
            }
        ],
    },
    "10-spotlight-mask-text": {
        "status": "partial",
        "look": "circle",
        "runs": "applies a soft Circle mask to video clip 0, which gives the spotlight shape",
        "manual": "the text layer and its animated reveal stay manual",
        "steps": [
            {
                "action": "add_mask",
                "clip_index": 0,
                "mask_type_name": "Circle",
                "center_x": 0.0,
                "center_y": 0.0,
                "size": 0.52,
                "feather": 0.3,
            }
        ],
    },
    "28-cinematic-chroma-title": {
        "status": "partial",
        "look": "cool",
        "runs": "adds the Cyberpunk colour filter over the selected window",
        "manual": "the title text, chroma split and beat timing stay manual",
        "steps": [
            {
                "action": "add_filter",
                "filter_name": "Cyberpunk",
                "start_sec": "@start",
                "end_sec": "@end",
                "intensity": 0.6,
            }
        ],
    },
    "29-moving-border-frame": {
        "status": "partial",
        "look": "rectangle",
        "runs": "applies a feathered Rectangle mask to video clip 0 to make the frame cut-out",
        "manual": "the moving border graphic and its keyframes stay manual",
        "steps": [
            {
                "action": "add_mask",
                "clip_index": 0,
                "mask_type_name": "Rectangle",
                "center_x": 0.0,
                "center_y": 0.0,
                "size": 0.78,
                "feather": 0.12,
            }
        ],
    },
    "31-blink-glitch-text": {
        "status": "partial",
        "look": "glitch",
        "runs": "adds CapCut's Glitch outline effect across the window",
        "manual": "the text layer and the blink keyframes stay manual",
        "steps": [
            {
                "action": "add_effect",
                "effect_key": "Glitch",
                "start_sec": "@start",
                "end_sec": "@end",
            }
        ],
    },
    "36-moving-gradient-background": {
        "status": "partial",
        "look": "cool",
        "runs": "adds the Vaporwave colour filter over the selected window",
        "manual": "the gradient plate and its drift keyframes stay manual",
        "steps": [
            {
                "action": "add_filter",
                "filter_name": "Vaporwave",
                "start_sec": "@start",
                "end_sec": "@end",
                "intensity": 0.55,
            }
        ],
    },
    "38-intentional-zoom-hook": {
        "status": "ready",
        "look": "zoom",
        "runs": "writes eased Cubic Out zoom keyframes and one slow whoosh on the zoom start",
        "manual": "guides, the eye-line framing and the extra blur-in stay manual",
        "steps": [
            {
                "action": "zoom",
                "moments": [
                    {
                        "start": "@start",
                        "end": "@end",
                        "words": "effect hook",
                        "move_style": "punch",
                        "target_kind": "tutorial",
                    }
                ],
                "amount_pct": 128.0,
                "ramp_sec": 0.4,
                "curve_profile": "Cubic Out",
                "axis_mode": "Uniform (X+Y)",
                "camera_pull": False,
                "director_mode": "punch",
            },
            {
                "action": "add_sfx",
                "sound_id": "whoosh-slow-medium",
                "moment_sec": "@start",
                "volume": 0.8,
                "rate": 0.85,
            },
        ],
    },
    "41-full-frame-circle-hook": {
        "status": "partial",
        "look": "circle",
        "runs": "applies a tight Circle mask to video clip 0 for the round frame",
        "manual": "the full-frame reveal, logo cut and easing stay manual",
        "steps": [
            {
                "action": "add_mask",
                "clip_index": 0,
                "mask_type_name": "Circle",
                "center_x": 0.0,
                "center_y": 0.0,
                "size": 0.62,
                "feather": 0.06,
            }
        ],
    },
    "43-blur-instead-of-glow": {
        "status": "partial",
        "look": "blur",
        "runs": "adds CapCut's Blur effect over the selected window",
        "manual": "the duplicated text layer and its 40 percent opacity stay manual",
        "steps": [
            {
                "action": "add_effect",
                "effect_key": "Blur",
                "start_sec": "@start",
                "end_sec": "@end",
            }
        ],
    },
}

_PLACEHOLDERS = {"@start", "@mid", "@end"}


def _load_pack_effects() -> dict[str, dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for p in (TIER_PACK_PATH, TIER3_5_PACK_PATH):
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                merged.update(dict(raw.get("effects") or {}))
            except Exception:
                pass
    return merged


def _all_specs() -> dict[str, dict[str, Any]]:
    merged = dict(_SPECS)
    merged.update(_load_pack_effects())
    return merged


def _window_value(token: str, start: float, end: float) -> float:
    if token == "@start":
        return round(start, 3)
    if token == "@mid":
        return round((start + end) * 0.5, 3)
    if token.startswith("@t+"):
        try:
            delta = float(token[3:])
            return round(min(end - 0.05 if end - start > 0.25 else end, start + delta), 3)
        except ValueError:
            pass
    return round(end, 3)


def _materialize(value: Any, start: float, end: float) -> Any:
    if isinstance(value, str):
        if value in _PLACEHOLDERS or value.startswith("@t+"):
            return _window_value(value, start, end)
        return value
    if isinstance(value, dict):
        return {key: _materialize(item, start, end) for key, item in value.items()}
    if isinstance(value, list):
        return [_materialize(item, start, end) for item in value]
    return value


def _doc_title(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return path.stem
    match = re.search(r"(?m)^#\s+(.+?)\s*$", text)
    if match:
        return match.group(1).strip()
    return path.stem


def _doc_summary(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return ""
    match = re.search(r"(?ms)^##\s+Result\s*\n(.*?)(?=^##\s|\Z)", text)
    if not match:
        return ""
    body = " ".join(line.strip() for line in match.group(1).splitlines() if line.strip())
    body = re.sub(r"[*_`]", "", body)
    return body[:300]


def list_effects() -> list[dict[str, Any]]:
    """Return every effect guide, with its preview/apply status."""
    if not EFFECTS_DIR.is_dir():
        raise FileNotFoundError(f"Effect guide library not found: {EFFECTS_DIR}")
    specs = _all_specs()
    items: list[dict[str, Any]] = []
    for path in sorted(EFFECTS_DIR.glob("*.md"), key=lambda item: item.name.casefold()):
        spec = specs.get(path.stem)
        title = _doc_title(path)
        if spec:
            label = title if spec["status"] == "ready" else f"{title} (partial)"
            description = f"Automates {spec['runs']}. {spec['manual']}."
            preview_note = (
                f"Approximate {spec['look']} proxy of your own footage, not a CapCut render; "
                "confirm the result in CapCut."
            )
            status = spec["status"]
        else:
            label = f"{title} (manual)"
            description = (
                "MANUAL GUIDE: Coffee has no validated one-click recipe for this effect yet, "
                "so it will not change your draft. The written steps stay available in the guide."
            )
            preview_note = "No automated preview for this guide."
            status = "manual"
        items.append(
            {
                "id": f"effect:{path.stem}",
                "kind": "effect",
                "stem": path.stem,
                "title": f"[EFFECT] {label}",
                "status": status,
                "description": description,
                "preview_note": preview_note,
                "source": str(path),
                "summary": _doc_summary(path),
            }
        )
    return items


def get_effect(effect_id: str) -> dict[str, Any]:
    key = str(effect_id)
    if not key.startswith("effect:"):
        raise ValueError(f"Not an effect guide id: {effect_id!r}")
    stem = key.split(":", 1)[1]
    if not stem or Path(stem).name != stem:
        raise ValueError(f"Invalid effect guide id: {effect_id!r}")
    for item in list_effects():
        if item["stem"] == stem:
            return item
    raise ValueError(f"Effect guide not found: {stem!r}")


def build_effect_recipe(
    effect_id: str,
    *,
    start_sec: float,
    duration_sec: float,
) -> list[dict[str, Any]]:
    """Turn one guide into concrete CapCut steps for the selected window."""
    start = max(0.0, float(start_sec))
    duration = float(duration_sec)
    if duration < 0.6:
        raise ValueError("Choose a preview window of at least 0.6 seconds.")
    end = start + duration

    guide = get_effect(effect_id)
    spec = _all_specs().get(guide["stem"])
    if not spec:
        raise ValueError(
            f"{guide['title']} is a manual guide: {guide['preview_note']} "
            "No draft changes were made."
        )
    steps = _materialize(spec["steps"], start, end)
    if not isinstance(steps, list) or not steps:
        raise ValueError(f"Effect guide {guide['stem']} has no recipe steps.")
    return steps


__all__ = ["build_effect_recipe", "get_effect", "list_effects"]
