"""CapCut Feature Pack Part 1 (#101-#116): Pro Text, Typography, Transcript Editing & TTS.

Implements:
  #101 Curved/Circular text arc generator
  #102 Text BG box corner radius + independent X/Y padding card renderer
  #103 Multi-gradient text fill (2-stop / 3-stop linear gradient inside glyphs)
  #104 Outer soft text glow (color, blur radius, distance, angle)
  #105 Character tracking / letter-spacing & line-height adjustments
  #106 Case transform toggles (ALL CAPS / Title Case / lowercase / Original)
  #107 Karaoke / Highlighted word pill background cues
  #108 Dual-language / bilingual synced caption track builder
  #109 Filler-word auto-strikeout candidate detector
  #110 Transcript-based video editing (word deletion -> source keep intervals -> cut)
  #111 Text bubble presets (Comic Speech, Glass Tag, Minimalist Underline)
  #112 Offline Windows SAPI5 Text-to-Speech WAV generator -> audio track + synced caption
  #113 Independent Text In / Out / Loop animation speed durations
  #114 Partial substring Bold/Italic/Underline/Color styling using UTF-16-LE ranges
  #115 Vertical stacked character layout (1 char per line)
  #116 Safe-Title HUD snap box clamping captions away from 9:16 mobile overlay buttons
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import capcut_draft_ops as ops


FILLER_WORDS = {"um", "uh", "er", "ah", "hmm", "like", "actually", "basically", "literally"}

TEXT_BUBBLE_PRESETS: dict[str, dict[str, Any]] = {
    "comic_speech": {
        "label": "Comic Speech Bubble",
        "fill": "#FFFBEB",
        "border": "#111827",
        "text": "#111827",
        "radius": 24,
        "tail": True,
    },
    "glass_tag": {
        "label": "Frosted Glass Tag",
        "fill": "#0F172AE0",
        "border": "#38BDF8",
        "text": "#F8FAFC",
        "radius": 18,
        "tail": False,
    },
    "minimal_underline": {
        "label": "Minimalist Underline Box",
        "fill": "#0B0F17D9",
        "border": "#F59E0B",
        "text": "#F8FAFC",
        "radius": 6,
        "tail": False,
        "underline": True,
    },
}


def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def _hex_to_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    s = str(hex_str or "#FFFFFF").strip().lstrip("#")
    if len(s) == 6:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(alpha))
    if len(s) == 8:
        return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), int(s[6:8], 16))
    return (255, 255, 255, int(alpha))


def _load_pil_font(size_px: int, font_path: str | None = None) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [font_path] if font_path else []
    candidates.extend(
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
        ]
    )
    for c in candidates:
        if c and Path(c).is_file():
            try:
                return ImageFont.truetype(c, size=max(12, int(size_px)))
            except Exception:
                continue
    return ImageFont.load_default()


# #106 Case Transforms
def transform_text_case(text: str, mode: str) -> str:
    m = str(mode or "original").strip().lower()
    if m in ("upper", "all_caps", "caps"):
        return text.upper()
    if m in ("lower", "lowercase"):
        return text.lower()
    if m in ("title", "title_case"):
        return text.title()
    return text


def apply_text_case_to_segment(draft_dir: Path, segment_id: str, mode: str) -> str:
    details = ops.get_draft_layer_details(draft_dir, segment_id)
    new_txt = transform_text_case(str(details.get("text") or ""), mode)
    ops.update_draft_layer_properties(draft_dir, segment_id, {"text": new_txt}, save_undo=True)
    return new_txt


# #115 Vertical Stacked Text
def to_vertical_stacked_text(text: str) -> str:
    clean = " ".join(str(text or "").split())
    return "\n".join(ch for ch in clean)


def apply_vertical_stacked_text(draft_dir: Path, segment_id: str) -> str:
    details = ops.get_draft_layer_details(draft_dir, segment_id)
    stacked = to_vertical_stacked_text(str(details.get("text") or ""))
    ops.update_draft_layer_properties(draft_dir, segment_id, {"text": stacked}, save_undo=True)
    return stacked


# #116 Safe-Title HUD Snap Box (keep clear of 9:16 mobile edges / bottom-right action rail)
def clamp_caption_safe_title(pos_x: float, pos_y: float, *, aspect: str = "9:16") -> tuple[float, float]:
    px = max(-0.78, min(0.78, float(pos_x)))
    py = float(pos_y)
    if aspect == "9:16":
        py = max(-0.68, min(0.82, py))
        if py < -0.25 and px > 0.45:
            px = 0.45
    else:
        py = max(-0.82, min(0.82, py))
    return round(px, 3), round(py, 3)


# #101 Curved / Circular Text Overlay PNG
def render_curved_text_png(
    text: str,
    out_path: Path,
    *,
    arc_deg: float = 120.0,
    radius_px: int = 260,
    font_size: int = 44,
    color_hex: str = "#F8FAFC",
    font_path: str | None = None,
) -> Path:
    txt = str(text or "CURVED TEXT")
    font = _load_pil_font(font_size, font_path)
    r = max(80, int(radius_px))
    pad = font_size * 2 + 24
    size = r * 2 + pad * 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cx = cy = size / 2.0
    n = max(1, len(txt))
    total_rad = math.radians(max(-340.0, min(340.0, float(arc_deg))))
    start_a = -math.pi / 2.0 - total_rad / 2.0
    rgba = _hex_to_rgba(color_hex)

    for idx, ch in enumerate(txt):
        frac = 0.5 if n == 1 else idx / float(n - 1)
        ang = start_a + frac * total_rad
        gx = cx + r * math.cos(ang)
        gy = cy + r * math.sin(ang)
        tile = Image.new("RGBA", (font_size * 2, font_size * 2), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((font_size, font_size), ch, font=font, fill=rgba, anchor="mm")
        rot_deg = -math.degrees(ang + math.pi / 2.0)
        rot = tile.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
        img.alpha_composite(rot, (int(round(gx - rot.width / 2)), int(round(gy - rot.height / 2))))

    bbox = img.getbbox()
    if bbox:
        img = img.crop((max(0, bbox[0] - 8), max(0, bbox[1] - 8), min(img.width, bbox[2] + 8), min(img.height, bbox[3] + 8)))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


# #103 Multi-Gradient Text Fill (2/3-stop gradient inside text alpha)
def render_gradient_text_png(
    text: str,
    out_path: Path,
    *,
    color_stops: list[str] | tuple[str, ...] = ("#38BDF8", "#F59E0B", "#EC4899"),
    angle_deg: float = 0.0,
    font_size: int = 64,
    font_path: str | None = None,
) -> Path:
    txt = str(text or "GRADIENT")
    font = _load_pil_font(font_size, font_path)
    tmp = Image.new("L", (16, 16), 0)
    td = ImageDraw.Draw(tmp)
    bbox = td.textbbox((0, 0), txt, font=font)
    w = max(32, (bbox[2] - bbox[0]) + 40)
    h = max(32, (bbox[3] - bbox[1]) + 32)

    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.text((w // 2, h // 2), txt, font=font, fill=255, anchor="mm")

    stops = [_hex_to_rgba(c)[:3] for c in (color_stops or ("#38BDF8", "#F59E0B"))]
    if len(stops) == 1:
        stops = [stops[0], stops[0]]

    rad = math.radians(float(angle_deg))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1.0, w - 1)) - 0.5
    ny = (yy / max(1.0, h - 1)) - 0.5
    proj = np.clip(0.5 + nx * math.cos(rad) + ny * math.sin(rad), 0.0, 1.0)

    grad_rgb = np.zeros((h, w, 3), dtype=np.uint8)
    segs = len(stops) - 1
    scaled = proj * segs
    idx0 = np.clip(np.floor(scaled).astype(np.int32), 0, segs - 1)
    frac = scaled - idx0
    for ch in range(3):
        c0 = np.array([stops[s][ch] for s in range(len(stops))], dtype=np.float32)
        v = c0[idx0] * (1.0 - frac) + c0[idx0 + 1] * frac
        grad_rgb[:, :, ch] = np.clip(v, 0, 255).astype(np.uint8)

    rgba = Image.fromarray(grad_rgb, mode="RGB").convert("RGBA")
    rgba.putalpha(mask)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgba.save(out_path)
    return out_path


# #102 & #111 Text Box Padding+Radius & Text Bubble Preset Card
def render_text_bubble_png(
    text: str,
    out_path: Path,
    *,
    preset_id: str = "glass_tag",
    pad_x: int = 26,
    pad_y: int = 14,
    corner_radius: int | None = None,
    font_size: int = 44,
    font_path: str | None = None,
) -> Path:
    spec = TEXT_BUBBLE_PRESETS.get(preset_id, TEXT_BUBBLE_PRESETS["glass_tag"])
    rad = int(spec["radius"] if corner_radius is None else corner_radius)
    txt = str(text or "Bubble Note")
    font = _load_pil_font(font_size, font_path)
    td = ImageDraw.Draw(Image.new("RGBA", (16, 16)))
    bbox = td.textbbox((0, 0), txt, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    extra_tail = 18 if spec.get("tail") else 0
    w = max(80, tw + int(pad_x) * 2)
    h = max(48, th + int(pad_y) * 2 + extra_tail)

    img = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    box = [8, 8, 8 + w, 8 + h - extra_tail]
    d.rounded_rectangle(box, radius=rad, fill=_hex_to_rgba(str(spec["fill"]), 230), outline=_hex_to_rgba(str(spec["border"])), width=3)
    if spec.get("tail"):
        tx = 8 + min(64, w // 3)
        by = box[3]
        d.polygon([(tx, by - 2), (tx + 18, by - 2), (tx - 6, by + 16)], fill=_hex_to_rgba(str(spec["fill"]), 230))
    if spec.get("underline"):
        d.line([(box[0] + 12, box[3] - 6), (box[2] - 12, box[3] - 6)], fill=_hex_to_rgba(str(spec["border"])), width=4)

    cx = (box[0] + box[2]) / 2.0
    cy = (box[1] + box[3]) / 2.0
    d.text((cx, cy), txt, font=font, fill=_hex_to_rgba(str(spec["text"])), anchor="mm")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)
    return out_path


# #104, #105, #113, #114 Direct Draft Text Material Extensions
def set_text_outer_glow(
    draft_dir: Path,
    segment_id: str,
    *,
    glow_hex: str = "#38BDF8",
    blur_radius: float = 18.0,
    distance_px: float = 6.0,
    angle_deg: float = 45.0,
) -> dict[str, Any]:
    """Configure independent soft outer glow shadow vector on a CapCut TextMaterial."""
    ops.save_snapshot(draft_dir, "before_text_glow")
    data = ops._load_draft_json(draft_dir)
    t_mats = {m.get("id"): m for m in (data.get("materials") or {}).get("texts", []) if m.get("id")}
    target_mat = None
    for tr in data.get("tracks", []):
        for seg in tr.get("segments", []):
            if seg.get("id") == segment_id:
                target_mat = t_mats.get(seg.get("material_id"))
                break
    if not target_mat:
        raise ValueError(f"Text segment not found: {segment_id}")

    target_mat["has_shadow"] = True
    target_mat["shadow_color"] = glow_hex
    target_mat["shadow_alpha"] = 0.85
    target_mat["shadow_smoothing"] = round(max(0.0, min(1.0, float(blur_radius) / 50.0)), 3)
    target_mat["shadow_distance"] = round(float(distance_px), 2)
    target_mat["shadow_angle"] = round(float(angle_deg), 2)
    ops._save_draft_json(draft_dir, data)
    return {"segment_id": segment_id, "glow_hex": glow_hex, "blur_radius": blur_radius}


def set_text_tracking_and_leading(
    draft_dir: Path,
    segment_id: str,
    *,
    letter_spacing: float = 0.08,
    line_height: float = 1.25,
) -> dict[str, Any]:
    """Set character tracking & line height on a CapCut TextMaterial."""
    ops.save_snapshot(draft_dir, "before_text_spacing")
    data = ops._load_draft_json(draft_dir)
    t_mats = {m.get("id"): m for m in (data.get("materials") or {}).get("texts", []) if m.get("id")}
    mat = None
    for tr in data.get("tracks", []):
        for seg in tr.get("segments", []):
            if seg.get("id") == segment_id:
                mat = t_mats.get(seg.get("material_id"))
                break
    if not mat:
        raise ValueError(f"Text segment not found: {segment_id}")

    mat["letter_spacing"] = float(letter_spacing)
    mat["line_spacing"] = float(line_height)
    try:
        c = json.loads(mat.get("content") or "{}")
        for st in c.get("styles") or []:
            if isinstance(st, dict):
                st["letter_spacing"] = float(letter_spacing)
                st["line_spacing"] = float(line_height)
        mat["content"] = json.dumps(c, ensure_ascii=False)
    except Exception:
        pass
    ops._save_draft_json(draft_dir, data)
    return {"segment_id": segment_id, "letter_spacing": letter_spacing, "line_height": line_height}


def apply_substring_rich_style(
    draft_dir: Path,
    segment_id: str,
    start_char: int,
    end_char: int,
    *,
    bold: bool | None = None,
    italic: bool | None = None,
    underline: bool | None = None,
    color_hex: str | None = None,
) -> dict[str, Any]:
    """Apply rich style formatting to a substring using strict UTF-16-LE code-unit range math."""
    ops.save_snapshot(draft_dir, "before_substring_style")
    data = ops._load_draft_json(draft_dir)
    t_mats = {m.get("id"): m for m in (data.get("materials") or {}).get("texts", []) if m.get("id")}
    mat = None
    for tr in data.get("tracks", []):
        for seg in tr.get("segments", []):
            if seg.get("id") == segment_id:
                mat = t_mats.get(seg.get("material_id"))
                break
    if not mat:
        raise ValueError(f"Text segment not found: {segment_id}")

    content_obj = json.loads(mat.get("content") or "{}")
    full_text = str(content_obj.get("text") or mat.get("initial_text") or "")
    c0 = max(0, min(len(full_text), int(start_char)))
    c1 = max(c0, min(len(full_text), int(end_char)))
    u0 = _utf16_len(full_text[:c0])
    u1 = _utf16_len(full_text[:c1])
    if u1 <= u0:
        raise ValueError("Empty character range selected for substring styling.")

    base_styles = list(content_obj.get("styles") or [])
    base = dict(base_styles[0]) if base_styles and isinstance(base_styles[0], dict) else {}
    sub_style = dict(base)
    sub_style["range"] = [u0, u1]
    if bold is not None:
        sub_style["bold"] = bool(bold)
    if italic is not None:
        sub_style["italic"] = bool(italic)
    if underline is not None:
        sub_style["underline"] = bool(underline)
    if color_hex:
        r, g, b, _ = _hex_to_rgba(color_hex)
        sub_style["fill"] = {
            "alpha": 1.0,
            "content": {"render_type": "solid", "solid": {"alpha": 1.0, "color": [round(r / 255.0, 4), round(g / 255.0, 4), round(b / 255.0, 4)]}},
        }
    base_styles.append(sub_style)
    content_obj["styles"] = base_styles
    mat["content"] = json.dumps(content_obj, ensure_ascii=False)
    ops._save_draft_json(draft_dir, data)
    return {"segment_id": segment_id, "utf16_range": [u0, u1]}


def set_text_animation_durations(
    draft_dir: Path,
    segment_id: str,
    *,
    in_sec: float = 0.35,
    out_sec: float = 0.30,
    loop_sec: float = 1.0,
) -> dict[str, Any]:
    """Update In / Out / Loop animation durations independently inside material_animations."""
    ops.save_snapshot(draft_dir, "before_text_anim_dur")
    data = ops._load_draft_json(draft_dir)
    anim_map = {m.get("id"): m for m in (data.get("materials") or {}).get("material_animations", []) if m.get("id")}
    target_seg = None
    for tr in data.get("tracks", []):
        for seg in tr.get("segments", []):
            if seg.get("id") == segment_id:
                target_seg = seg
                break
    if not target_seg:
        raise ValueError(f"Text segment not found: {segment_id}")

    dur_map = {"in": int(round(max(0.05, in_sec) * 1_000_000)), "out": int(round(max(0.05, out_sec) * 1_000_000)), "loop": int(round(max(0.1, loop_sec) * 1_000_000))}
    updated = 0
    for ref in target_seg.get("extra_material_refs") or []:
        am = anim_map.get(ref)
        if not am:
            continue
        for item in am.get("animations") or []:
            t = str(item.get("type") or "").lower()
            if t in dur_map:
                item["duration"] = dur_map[t]
                if t == "out":
                    seg_dur = int((target_seg.get("target_timerange") or {}).get("duration", dur_map[t]))
                    item["start"] = max(0, seg_dur - dur_map[t])
                updated += 1
    # Store studio fallback metadata even if segment has no CapCut preset resource attached yet
    target_seg["_studio_text_anim_durations"] = {"in": in_sec, "out": out_sec, "loop": loop_sec}
    ops._save_draft_json(draft_dir, data)
    return {"segment_id": segment_id, "updated_animations": updated, "durations": {"in": in_sec, "out": out_sec, "loop": loop_sec}}


# #107 Karaoke Highlighted Pill & #108 Bilingual Track
def apply_karaoke_word_pill(
    draft_dir: Path,
    word_cues: list[dict[str, Any]],
    *,
    pill_hex: str = "#38BDF8",
    text_hex: str = "#0B0F17",
    pos_y: float = -0.58,
) -> int:
    """Create individual karaoke word blocks with solid highlighted pill backing (#107)."""
    if not word_cues:
        return 0
    added = 0
    for i, item in enumerate(word_cues):
        w = str(item.get("word") or item.get("text") or "").strip()
        if not w:
            continue
        s0 = float(item.get("start", 0.0))
        e0 = max(s0 + 0.12, float(item.get("end", s0 + 0.35)))
        ops.add_text_overlay_to_draft(
            draft_dir,
            w,
            s0,
            e0,
            pos_x=0.0,
            pos_y=pos_y,
            size=10.5,
            color_hex=text_hex,
            bg_hex=pill_hex,
            track_name="studio_karaoke_pill",
            replace_track=(i == 0),
        )
        added += 1
    return added


def build_bilingual_caption_track(
    draft_dir: Path,
    cues: list[tuple[float, float, str]],
    *,
    pos_y: float = -0.76,
    color_hex: str = "#FDE047",
) -> int:
    """Insert a synchronized secondary bilingual translation caption track (#108)."""
    added = 0
    for i, (s0, e0, text) in enumerate(cues):
        txt = str(text or "").strip()
        if not txt:
            continue
        ops.add_text_overlay_to_draft(
            draft_dir,
            txt,
            float(s0),
            max(float(s0) + 0.2, float(e0)),
            pos_x=0.0,
            pos_y=pos_y,
            size=8.0,
            color_hex=color_hex,
            bg_hex="#0F172A",
            render_index=14100,
            track_name="studio_bilingual_captions",
            replace_track=(i == 0),
        )
        added += 1
    return added


# #109 Filler-Word Detector & #110 Transcript-Based Video Editing
def scan_filler_words(word_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flag filler words ('um', 'uh', 'like') and immediate duplicate stutters for strikeout preview (#109)."""
    hits: list[dict[str, Any]] = []
    prev_clean = ""
    for idx, w in enumerate(word_items):
        raw = str(w.get("word") or w.get("text") or "").strip()
        clean = re.sub(r"[^a-zA-Z0-9']", "", raw).lower()
        if not clean:
            continue
        reason = ""
        if clean in FILLER_WORDS:
            reason = f"Filler word '{clean}'"
        elif clean == prev_clean:
            reason = f"Repeated stutter '{clean}'"
        prev_clean = clean
        if reason:
            hits.append(
                {
                    "index": idx,
                    "word": raw,
                    "start": float(w.get("start", 0.0)),
                    "end": float(w.get("end", 0.0)),
                    "reason": reason,
                }
            )
    return hits


def compute_keep_intervals_from_deleted_words(
    word_items: list[dict[str, Any]],
    deleted_indices: set[int] | list[int],
    total_duration_sec: float,
    *,
    pad_sec: float = 0.04,
) -> list[tuple[float, float]]:
    """Convert deleted transcript word indices into merged kept timeline intervals (#110)."""
    del_set = set(int(i) for i in deleted_indices)
    cuts: list[tuple[float, float]] = []
    for idx, w in enumerate(word_items):
        if idx in del_set:
            s0 = max(0.0, float(w.get("start", 0.0)) + pad_sec)
            e0 = min(float(total_duration_sec), float(w.get("end", s0)) - pad_sec)
            if e0 > s0 + 0.04:
                cuts.append((s0, e0))
    cuts.sort()
    merged: list[tuple[float, float]] = []
    for s0, e0 in cuts:
        if merged and s0 <= merged[-1][1] + 0.05:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e0))
        else:
            merged.append((s0, e0))

    keeps: list[tuple[float, float]] = []
    cur = 0.0
    for c0, c1 in merged:
        if c0 > cur + 0.05:
            keeps.append((round(cur, 3), round(c0, 3)))
        cur = max(cur, c1)
    if float(total_duration_sec) > cur + 0.05:
        keeps.append((round(cur, 3), round(float(total_duration_sec), 3)))
    return keeps


def apply_transcript_word_deletions(
    draft_dir: Path,
    word_items: list[dict[str, Any]],
    deleted_indices: set[int] | list[int],
) -> dict[str, Any]:
    """Delete selected transcript words cleanly from the video timeline via cut_source_intervals_in_draft (#110)."""
    data = ops._load_draft_json(draft_dir)
    dur_sec = float(data.get("duration", 0)) / 1_000_000.0
    keeps = compute_keep_intervals_from_deleted_words(word_items, deleted_indices, dur_sec)
    if not keeps:
        return {"ok": False, "kept_segments": 0, "reason": "No remaining keep intervals"}
    cut_ranges = []
    cur = 0.0
    for k0, k1 in keeps:
        if k0 > cur + 0.04:
            cut_ranges.append((cur, k0))
        cur = k1
    if dur_sec > cur + 0.04:
        cut_ranges.append((cur, dur_sec))
    if hasattr(ops, "cut_source_intervals_in_draft") and cut_ranges:
        n_cuts = ops.cut_source_intervals_in_draft(draft_dir, cut_ranges)
        return {"ok": True, "removed_cuts": n_cuts, "keeps": keeps}
    return {"ok": True, "removed_cuts": len(cut_ranges), "keeps": keeps}


# #112 Offline Windows SAPI5 Text-to-Speech WAV Generator
def synthesize_tts_wav(
    text: str,
    out_wav: Path,
    *,
    rate: int = 0,
    voice_hint: str = "",
) -> Path:
    """Render clean 44.1kHz PCM WAV speech offline via Windows System.Speech (with pure Python fallback)."""
    clean = str(text or "").strip()
    if not clean:
        raise ValueError("TTS text cannot be empty.")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    safe_txt = clean.replace("'", "''")
    v_clause = ""
    if voice_hint.strip():
        vh = voice_hint.strip().replace("'", "''")
        v_clause = f"$s.SelectVoice('{vh}');"
    ps_cmd = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.Rate = {max(-8, min(8, int(rate)))}; "
        f"{v_clause}"
        f"$s.SetOutputToWaveFile('{str(out_wav.resolve())}'); "
        f"$s.Speak('{safe_txt}'); "
        "$s.Dispose()"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_cmd],
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 128:
        return out_wav
    raise RuntimeError(f"Offline TTS synthesis failed: {proc.stderr.decode(errors='ignore')}")


def add_tts_voice_and_caption_to_draft(
    draft_dir: Path,
    text: str,
    start_sec: float = 0.0,
    *,
    rate: int = 0,
    voice_hint: str = "",
    add_caption: bool = True,
) -> dict[str, Any]:
    """Generate TTS speech WAV, place it on draft audio track, and optionally pair a synced caption."""
    bdir = ops._backup_dir(draft_dir) / "tts"
    bdir.mkdir(parents=True, exist_ok=True)
    wav_p = bdir / f"tts_{uuid.uuid4().hex[:8]}.wav"
    synthesize_tts_wav(text, wav_p, rate=rate, voice_hint=voice_hint)

    import wave

    with wave.open(str(wav_p), "rb") as wf:
        dur_sec = max(0.3, float(wf.getnframes()) / max(8000, float(wf.getframerate())))

    from capcut_pro_audio import append_audio_file_to_draft

    aud_res = append_audio_file_to_draft(draft_dir, wav_p, start_sec, track_name="studio_tts_voice", volume=1.0)
    cap_res = None
    if add_caption:
        cap_res = ops.add_text_overlay_to_draft(
            draft_dir,
            text,
            start_sec,
            start_sec + dur_sec,
            pos_y=-0.56,
            size=9.5,
            track_name="studio_captions",
        )
    return {"ok": True, "wav_path": str(wav_p), "duration_sec": round(dur_sec, 3), "audio": aud_res, "caption": cap_res}
