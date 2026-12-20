"""Composable Motion FX Engine — 1-Frame Effect Map + Local-Time Dynamic Layers.

Composes ``over-the-shoulder-zoom`` from 5 editable, non-destructive layers:
  1. Camera Rig Keyframes (2.0x face/shoulder push-in + smooth settle on V1 + Cutout)
  2. Foreground Subject Cutout (fast 1-frame mask OR dynamic moving mask)
  3. Card 1 · Line Stat (dynamic GPU liquid-glass + emerald progressive draw + ticking counter)
  4. Card 2 · Bars Stat (dynamic GPU liquid-glass + staggered White->Green bars + counter)
  5. Optional Synced Motion SFX
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

import chart_renderer as cr
import pycapcut as cc
from body_tracker import (
    SubjectAnchorSample,
    render_single_frame_cutout_png,
    resolve_single_frame_anchors,
    track_subject_anchors,
)
from naifu_zoom_port import build_capcut_curved_kf_list
from pycapcut import ClipSettings, trange

ROOT = Path(__file__).resolve().parent
FX_DEFAULTS_FILE = ROOT / "presets" / "fx_defaults.json"

OTS_DEFAULT_PARAMS: dict[str, Any] = {
    "zoom_left": 2.00,
    "zoom_right": 2.00,
    "lx_norm": -0.17,
    "rx_norm": 0.19,
    "pan_y_norm": 0.0,
    "curve_profile": "Ease In-Out",
    "anchor_mode": "Single Frame (Fast)",
    "cutout_mode": "Live Video (No Freeze)",
    "relativity_scale": 1.0,
    "master_size": 1.0,
    "card1_title": "Views · this reel",
    "card1_value": "197K",
    "card1_data": "0.04,0.07,0.10,0.16,0.22,0.35,0.52,0.74,1.0",
    "card1_x": -0.14,
    "card1_y": 0.49,
    "card1_entrance": "Popup Spring",
    "card1_exit": "Fade Shrink",
    "card1_delay": 0.06,
    "card1_speed": 1.0,
    "card2_title": "Top reels · total",
    "card2_value": "672K",
    "card2_data": "1.0,0.71,0.63,0.42,0.25,0.20,0.19",
    "card2_x": 0.14,
    "card2_y": 0.49,
    "card2_entrance": "Popup Spring",
    "card2_exit": "Fade Shrink",
    "card2_delay": 0.04,
    "card2_speed": 1.0,
    "bar_order": "Left -> Right",
    "bar_stagger": 0.10,
    "bar_color_sweep": True,
    "bar_base_color": "#F8FAFC",
    "accent_color": "#34D366",
    "glass_blur": 7.0,
    "glass_refraction": 1.0,
    "auto_context": True,
    "include_sfx": True,
}


def load_effect_defaults(fx_id: str) -> dict[str, Any]:
    base = dict(OTS_DEFAULT_PARAMS) if str(fx_id).lower() == "over-the-shoulder-zoom" else {}
    if FX_DEFAULTS_FILE.exists():
        try:
            all_defs = json.loads(FX_DEFAULTS_FILE.read_text(encoding="utf-8"))
            saved = all_defs.get(str(fx_id).lower())
            if isinstance(saved, dict):
                base.update(saved)
        except Exception:
            pass
    return base


def save_effect_defaults(fx_id: str, params: dict[str, Any]) -> Path:
    FX_DEFAULTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    all_defs: dict[str, Any] = {}
    if FX_DEFAULTS_FILE.exists():
        try:
            raw = json.loads(FX_DEFAULTS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                all_defs = raw
        except Exception:
            all_defs = {}
    cur = dict(all_defs.get(str(fx_id).lower()) or {})
    cur.update({k: v for k, v in params.items() if k in OTS_DEFAULT_PARAMS or isinstance(v, (str, int, float, bool))})
    all_defs[str(fx_id).lower()] = cur
    FX_DEFAULTS_FILE.write_text(json.dumps(all_defs, indent=2), encoding="utf-8")
    return FX_DEFAULTS_FILE


def extract_context_for_fx(draft_dir: Path, start_sec: float, end_sec: float) -> dict[str, Any]:
    """Read caption/word cues in [start_sec, end_sec] and extract spoken numbers & labels."""
    import capcut_draft_ops as ops

    s_win = max(0.0, float(start_sec) - 0.6)
    e_win = max(s_win + 0.5, float(end_sec) + 0.6)
    words_in_win: list[str] = []

    try:
        info = ops.get_primary_video_info(draft_dir)
        media = info.get("media_path")
        if media:
            wf = Path(media).with_suffix(".words.json")
            if wf.exists():
                raw_w = json.loads(wf.read_text(encoding="utf-8"))
                norm_w = [
                    {
                        "w": str(w.get("w") or w.get("word") or w.get("text") or "").strip(),
                        "s": float(w.get("s", w.get("start", 0.0))),
                        "e": float(w.get("e", w.get("end", 0.0))),
                    }
                    for w in (raw_w if isinstance(raw_w, list) else [])
                    if isinstance(w, dict)
                ]
                tl_w = ops._map_source_words_to_timeline(norm_w, info.get("segments", []))
                for w in tl_w:
                    if float(w.get("e", 0.0)) >= s_win and float(w.get("s", 0.0)) <= e_win:
                        tok = str(w.get("w") or "").strip()
                        if tok:
                            words_in_win.append(tok)
    except Exception:
        pass

    words_file = draft_dir / ".words.json"
    if not words_in_win and words_file.exists():
        try:
            raw_words = json.loads(words_file.read_text(encoding="utf-8"))
            if isinstance(raw_words, list):
                for w in raw_words:
                    ws = float(w.get("s", w.get("start", 0.0)))
                    we = float(w.get("e", w.get("end", ws)))
                    if we >= s_win and ws <= e_win:
                        txt = str(w.get("w") or w.get("word") or w.get("text") or "").strip()
                        if txt:
                            words_in_win.append(txt)
        except Exception:
            pass

    if not words_in_win:
        try:
            data = ops._load_draft_json(draft_dir)
            text_mats = {
                str(m.get("id") or ""): str(m.get("base_content") or "")
                for m in ((data.get("materials") or {}).get("texts") or [])
            }
            for trk in data.get("tracks") or []:
                if trk.get("type") != "text" or str(trk.get("name") or "").startswith("studio_fx_"):
                    continue
                for seg in trk.get("segments") or []:
                    tr = seg.get("target_timerange") or {}
                    ss = float(tr.get("start", 0)) / 1_000_000.0
                    ee = ss + float(tr.get("duration", 0)) / 1_000_000.0
                    if ee >= s_win and ss <= e_win:
                        bc = text_mats.get(str(seg.get("material_id") or ""), "").strip()
                        if bc:
                            words_in_win.extend(bc.split())
        except Exception:
            pass

    joined = " ".join(words_in_win).strip()
    num_tokens = re.findall(r"[$₹€]?\d+(?:[.,]\d+)?\s*[kKmMbB%xX+]?", joined)
    cleaned_nums = [re.sub(r"\s+", "", tok).upper() for tok in num_tokens if tok.strip()]

    stop = {
        "the", "and", "that", "this", "with", "from", "your", "into", "about",
        "then", "when", "what", "have", "they", "will", "would", "could", "just",
        "like", "over", "here", "there", "more", "most", "very", "much", "also",
    }
    topic_words = [
        re.sub(r"[^A-Za-z0-9]", "", w)
        for w in words_in_win
        if len(re.sub(r"[^A-Za-z0-9]", "", w)) >= 4 and w.lower().strip(".,!?") not in stop and not re.match(r"^\d", w)
    ]

    out: dict[str, Any] = {"transcript": joined, "numbers": cleaned_nums, "topics": topic_words[:6]}
    if cleaned_nums:
        out["card1_value"] = cleaned_nums[0]
        if len(cleaned_nums) >= 2:
            out["card2_value"] = cleaned_nums[1]
        else:
            m = re.match(r"([$₹€]?)(\d+(?:\.\d+)?)(.*)", cleaned_nums[0])
            if m:
                out["card2_value"] = f"{m.group(1)}{round(float(m.group(2)) * 1.45, 1):g}{m.group(3)}"
    if topic_words:
        out["card1_title"] = f"{topic_words[0][:14]} · live"
        if len(topic_words) >= 2:
            out["card2_title"] = f"{topic_words[1][:14]} · total"
    return out


def _clamp_pan_for_zoom(pos_x: float, pos_y: float, zoom: float) -> tuple[float, float]:
    max_shift = max(0.0, float(zoom) - 1.0)
    return round(max(-max_shift, min(max_shift, float(pos_x))), 4), round(max(-max_shift, min(max_shift, float(pos_y))), 4)


def _merge_kf_window(
    existing_kfs: list[dict[str, Any]],
    prop_type: str,
    window_s_us: int,
    window_e_us: int,
    new_pts_us: list[tuple[int, float]],
    curve_profile: str,
) -> dict[str, Any]:
    kept: list[tuple[int, float]] = []
    for kf_track in existing_kfs or []:
        if kf_track.get("property_type") != prop_type:
            continue
        for pt in kf_track.get("keyframe_list") or []:
            t_off = int(pt.get("time_offset", 0))
            if t_off < window_s_us - 10_000 or t_off > window_e_us + 10_000:
                vals = pt.get("values") or [0.0]
                kept.append((t_off, float(vals[0])))
    merged = kept + [(int(t), float(v)) for t, v in new_pts_us]
    return build_capcut_curved_kf_list(prop_type, merged, curve_profile=curve_profile)


def _eval_ots_cam_points(start_sec: float, end_sec: float, rig: dict[str, Any]) -> list[tuple[float, float, float, float]]:
    """Exact `fx.py` 7-keyframe over-the-shoulder push-in curve (`2.0x` default)."""
    dur = max(0.5, float(end_sec) - float(start_sec))
    z_l = max(1.05, min(2.6, float(rig.get("zoom_left", 2.00))))
    z_r = max(1.05, min(2.6, float(rig.get("zoom_right", 2.00))))
    lx = float(rig.get("lx_norm", -0.17))
    rx = float(rig.get("rx_norm", 0.19))
    py = float(rig.get("pan_y_norm", 0.0))
    pan_l = _clamp_pan_for_zoom(-lx * z_l, -py * z_l, z_l)
    pan_r = _clamp_pan_for_zoom(-rx * z_r, -py * z_r, z_r)
    pan_c = _clamp_pan_for_zoom(-0.5 * (lx + rx) * 0.25, -py * 0.25, 1.05)

    schedule = [
        (0.00, 1.00, 0.0, 0.0),
        (0.30, 1.04, 0.0, 0.0),
        (0.46, z_l, pan_l[0], pan_l[1]),
        (0.66, round(z_l + 0.04, 4), pan_l[0], pan_l[1]),
        (0.76, 1.05, pan_c[0], pan_c[1]),
        (0.87, z_r, pan_r[0], pan_r[1]),
        (0.96, round(z_r + 0.04, 4), pan_r[0], pan_r[1]),
        (1.00, 1.00, 0.0, 0.0),
    ]
    return [(start_sec + p * dur, sc, px, p_y) for p, sc, px, p_y in schedule]


def apply_ots_camera_rig_to_segments(
    data: dict[str, Any],
    start_sec: float,
    end_sec: float,
    rig: dict[str, Any],
    cutout_seg_ids: set[str] | None = None,
) -> list[str]:
    s_us = max(0, int(round(float(start_sec) * 1_000_000)))
    e_us = max(s_us + 200_000, int(round(float(end_sec) * 1_000_000)))
    pts_tl = _eval_ots_cam_points(start_sec, end_sec, rig)
    curve_profile = str(rig.get("curve_profile") or "Ease In-Out")

    def _interp_at(tl_s: float) -> tuple[float, float, float]:
        if tl_s <= pts_tl[0][0]:
            return pts_tl[0][1], pts_tl[0][2], pts_tl[0][3]
        if tl_s >= pts_tl[-1][0]:
            return pts_tl[-1][1], pts_tl[-1][2], pts_tl[-1][3]
        for idx in range(len(pts_tl) - 1):
            t0, s0, x0, y0 = pts_tl[idx]
            t1, s1, x1, y1 = pts_tl[idx + 1]
            if t0 <= tl_s <= t1:
                u = (tl_s - t0) / max(1e-6, t1 - t0)
                return (s0 + (s1 - s0) * u, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)
        return 1.0, 0.0, 0.0

    affected_ids: list[str] = []
    for trk in data.get("tracks") or []:
        if trk.get("type") != "video":
            continue
        tname = str(trk.get("name") or "")
        is_primary = not tname.startswith("studio_") and tname != "subject_cutout_overlay"
        is_cutout_trk = tname.startswith("studio_fx_subject_cutout") or tname == "subject_cutout_overlay"
        for seg in trk.get("segments") or []:
            sid = str(seg.get("id") or "")
            if not is_primary and not (is_cutout_trk and (not cutout_seg_ids or sid in cutout_seg_ids)):
                continue
            tr = seg.get("target_timerange") or {}
            seg_s = int(tr.get("start", 0))
            seg_d = int(tr.get("duration", 0))
            seg_e = seg_s + seg_d
            if seg_e <= s_us + 20_000 or seg_s >= e_us - 20_000:
                continue

            win_s, win_e = max(seg_s, s_us), min(seg_e, e_us)
            rel_s, rel_e = win_s - seg_s, win_e - seg_s
            sx_pts, sy_pts, px_pts, py_pts = [], [], [], []

            if win_s > seg_s:
                sc0, x0, y0 = _interp_at(win_s / 1_000_000.0)
                sx_pts.append((rel_s, round(sc0, 4)))
                sy_pts.append((rel_s, round(sc0, 4)))
                px_pts.append((rel_s, round(x0, 4)))
                py_pts.append((rel_s, round(y0, 4)))
            for tl_s, sc, px, p_y in pts_tl:
                t_us = int(round(tl_s * 1_000_000))
                if win_s <= t_us <= win_e:
                    off = t_us - seg_s
                    sx_pts.append((off, round(sc, 4)))
                    sy_pts.append((off, round(sc, 4)))
                    px_pts.append((off, round(px, 4)))
                    py_pts.append((off, round(p_y, 4)))
            if win_e < seg_e:
                sc1, x1, y1 = _interp_at(win_e / 1_000_000.0)
                sx_pts.append((rel_e, round(sc1, 4)))
                sy_pts.append((rel_e, round(sc1, 4)))
                px_pts.append((rel_e, round(x1, 4)))
                py_pts.append((rel_e, round(y1, 4)))

            existing = list(seg.get("common_keyframes") or [])
            preserved = [k for k in existing if k.get("property_type") not in ("KFTypeScaleX", "KFTypeScaleY", "KFTypePositionX", "KFTypePositionY")]
            preserved.extend([
                _merge_kf_window(existing, "KFTypeScaleX", rel_s, rel_e, sx_pts, curve_profile),
                _merge_kf_window(existing, "KFTypeScaleY", rel_s, rel_e, sy_pts, curve_profile),
                _merge_kf_window(existing, "KFTypePositionX", rel_s, rel_e, px_pts, curve_profile),
                _merge_kf_window(existing, "KFTypePositionY", rel_s, rel_e, py_pts, curve_profile),
            ])
            seg["common_keyframes"] = preserved
            seg["uniform_scale"] = {"on": True, "value": 1.0}
            if is_primary:
                affected_ids.append(sid)
    return affected_ids


def _resolve_anchors_for_ots(
    media_path: Path,
    segments: list[dict[str, Any]],
    start_sec: float,
    end_sec: float,
    *,
    anchor_mode: str = "Single Frame (Fast)",
    anchors: list[SubjectAnchorSample] | None = None,
    target_anchor: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Read 1 frame (default <50ms) or follow subject anchors to compute face & shoulder map."""
    if target_anchor and "x" in target_anchor and "y" in target_anchor:
        tx = float(target_anchor["x"])
        ty = float(target_anchor["y"])
        return {
            "lx_norm": round(max(-0.65, tx - 0.17), 4),
            "rx_norm": round(min(0.65, tx + 0.19), 4),
            "pan_y_norm": round(ty * 0.45, 4),
            "relativity_scale": 1.0,
        }

    if str(anchor_mode).startswith("Single"):
        mid_t = 0.5 * (float(start_sec) + float(end_sec))
        s = resolve_single_frame_anchors(media_path, segments, mid_t) if media_path.exists() else None
        if s and s.has_face:
            return {
                "lx_norm": round(max(-0.55, s.head_cx - 0.17), 4),
                "rx_norm": round(min(0.55, s.head_cx + 0.19), 4),
                "pan_y_norm": round(max(-0.30, min(0.35, s.head_top_y - 0.12)), 4),
                "relativity_scale": round(max(0.75, min(1.45, s.face_scale_rel)), 3),
            }
        return {"lx_norm": -0.17, "rx_norm": 0.19, "pan_y_norm": 0.0, "relativity_scale": 1.0}

    samples = list(anchors or [])
    if not samples and media_path.exists():
        try:
            samples = track_subject_anchors(
                media_path, segments, sample_fps=4.0, time_windows=[(max(0.0, start_sec - 0.2), end_sec + 0.2)],
            )
        except Exception:
            samples = []
    win = [a for a in samples if start_sec - 0.3 <= a.t_sec <= end_sec + 0.3 and a.has_face]
    if not win:
        return {"lx_norm": -0.17, "rx_norm": 0.19, "pan_y_norm": 0.0, "relativity_scale": 1.0}
    fcx = sum(a.head_cx for a in win) / len(win)
    fcy = sum(a.head_top_y - 0.12 for a in win) / len(win)
    rel = sum(float(getattr(a, "face_scale_rel", 1.0)) for a in win) / len(win)
    return {
        "lx_norm": round(max(-0.55, fcx - 0.17), 4),
        "rx_norm": round(min(0.55, fcx + 0.19), 4),
        "pan_y_norm": round(max(-0.30, min(0.35, fcy)), 4),
        "relativity_scale": round(max(0.75, min(1.45, rel)), 3),
    }


def _attach_ots_cutout(
    draft_dir: Path,
    data: dict[str, Any],
    info: dict[str, Any],
    cutout_mode: str,
    s_t: float,
    e_t: float,
    replace_existing: bool,
) -> set[str]:
    import capcut_draft_ops as ops

    if not cutout_mode or str(cutout_mode).startswith(("Off", "Live")):
        return set()
    s_us = max(0, int(round(s_t * 1_000_000)))
    d_us = max(200_000, int(round((e_t - s_t) * 1_000_000)))
    media = info.get("media_path")
    if not media or not Path(media).exists():
        return set()

    if str(cutout_mode).startswith("Dynamic"):
        try:
            ops._attach_subject_cutout_to_data(
                draft_dir, data, info, max_width=720, time_window=(s_t, e_t),
                track_name="studio_fx_subject_cutout", replace_track=replace_existing,
            )
        except Exception:
            pass
    else:
        # Instant 1-Frame Subject Cutout PNG (~50 ms)
        try:
            out_dir = ROOT / "output" / draft_dir.name
            cut_png = out_dir / f"subject_cutout_{int(round(s_t * 100))}_{int(round(e_t * 100))}.png"
            render_single_frame_cutout_png(Path(media), info.get("segments", []), cut_png, target_tl_sec=0.5 * (s_t + e_t), max_width=720)
            vmat = cc.VideoMaterial(str(cut_png.resolve()))
            vseg = cc.VideoSegment(vmat, trange(s_us, d_us))
            mats = data.setdefault("materials", {})
            mats.setdefault("videos", []).append(vmat.export_json())
            mats.setdefault("speeds", []).append(vseg.speed.export_json())
            seg_json = vseg.export_json()
            seg_json["render_index"] = 14500
            seg_json["name"] = "Speaker Depth (1-Frame)"
            if replace_existing:
                data["tracks"] = [t for t in data.get("tracks", []) if t.get("name") != "studio_fx_subject_cutout"]
            ops._ensure_non_overlapping_track(data, "studio_fx_subject_cutout", "video", s_us, d_us)["segments"].append(seg_json)
        except Exception:
            pass

    cutout_ids: set[str] = set()
    e_us = s_us + d_us
    for trk in data.get("tracks") or []:
        if str(trk.get("name") or "").startswith("studio_fx_subject_cutout"):
            for seg in trk.get("segments") or []:
                tr = seg.get("target_timerange") or {}
                ss = int(tr.get("start", 0))
                ee = ss + int(tr.get("duration", 0))
                if ee > s_us and ss < e_us and seg.get("id"):
                    cutout_ids.add(str(seg["id"]))
    return cutout_ids


def _emit_ots_dynamic_card(
    draft_dir: Path,
    data: dict[str, Any],
    *,
    card_num: int,
    kind: str,
    spec: dict[str, Any],
    x_norm: float,
    y_norm: float,
    scale_card: float,
    start_sec: float,
    end_sec: float,
) -> list[str]:
    """Emit 1 dynamic local-time Liquid-Glass Card layer evaluated live by TimelineScene + GL shader."""
    import capcut_draft_ops as ops

    s_us = max(0, int(round(float(start_sec) * 1_000_000)))
    d_us = max(250_000, int(round((float(end_sec) - float(start_sec)) * 1_000_000)))
    marker_png = cr.render_chart_card_png(
        draft_dir / ".coffee_fx_cards",
        kind=kind,
        series_values=spec.get("series_values"),
        accent_hex=str(spec.get("accent_color") or "#34D366"),
        title_text=str(spec.get("label") or ""),
        value_text=str(spec.get("value") or ""),
    )

    mats = data.setdefault("materials", {})
    vmat = cc.VideoMaterial(str(marker_png.resolve()))
    vseg = cc.VideoSegment(
        vmat,
        trange(s_us, d_us),
        clip_settings=ClipSettings(transform_x=float(x_norm), transform_y=float(y_norm), scale_x=float(scale_card), scale_y=float(scale_card), alpha=1.0),
    )
    mats.setdefault("videos", []).append(vmat.export_json())
    mats.setdefault("speeds", []).append(vseg.speed.export_json())
    seg_json = vseg.export_json()
    seg_json["render_index"] = 14200 + (card_num - 1) * 10
    seg_json["name"] = f"Card {card_num} · {'Line Stat' if kind == 'line' else 'Bars Stat'}"
    seg_json["uniform_scale"] = {"on": True, "value": 1.0}
    seg_json["fx_card_spec"] = dict(spec)

    trk = ops._ensure_non_overlapping_track(data, f"studio_fx_ots_card{card_num}", "video", s_us, d_us)
    trk["segments"].append(seg_json)
    return [str(seg_json["id"])]


def compose_over_the_shoulder_zoom(
    draft_dir: Path,
    data: dict[str, Any],
    info: dict[str, Any],
    item: dict[str, Any],
    *,
    anchors: list[SubjectAnchorSample] | None = None,
    cutout_ready: bool = False,
    replace_existing: bool = True,
    progress_cb: Any = None,
) -> dict[str, Any]:
    """Compose Over-the-Shoulder Zoom using 1-frame coordinate mapping + dynamic glass cards."""
    import capcut_draft_ops as ops

    s_t = max(0.0, float(item.get("start", 0.0)))
    e_t = max(s_t + 0.8, float(item.get("end", s_t + 3.2)))
    dur = e_t - s_t

    params = load_effect_defaults("over-the-shoulder-zoom")
    for k, v in item.items():
        if v is not None and k in params:
            params[k] = v

    if bool(params.get("auto_context", True)) and not item.get("manual_values"):
        ctx = extract_context_for_fx(draft_dir, s_t, e_t)
        for k in ("card1_value", "card2_value", "card1_title", "card2_title"):
            if ctx.get(k) and not item.get(k):
                params[k] = ctx[k]

    raw_txt = str(item.get("text") or "").strip()
    if raw_txt and "|" in raw_txt:
        parts = [p.strip() for p in raw_txt.split("|") if p.strip()]
        if parts:
            params["card1_title"] = parts[0][:24]
        if len(parts) > 1:
            params["card2_title"] = parts[1][:24]

    media_p = Path(str(info.get("media_path") or ""))
    if progress_cb:
        progress_cb(f"Mapping 1-frame anchors ({s_t:.1f}s–{e_t:.1f}s)...")
    pose_info = _resolve_anchors_for_ots(
        media_p, info.get("segments") or [], s_t, e_t,
        anchor_mode=str(params.get("anchor_mode") or "Single Frame (Fast)"),
        anchors=anchors, target_anchor=item.get("target_anchor"),
    )
    for k in ("lx_norm", "rx_norm", "pan_y_norm"):
        if k not in item:
            params[k] = pose_info[k]
    rel_scale = float(item.get("relativity_scale") or pose_info["relativity_scale"] or 1.0)
    master_sz = float(item.get("master_size") or params.get("master_size") or 1.0)
    params["relativity_scale"] = round(rel_scale, 3)
    params["master_size"] = round(master_sz, 3)
    if item.get("color"):
        params["accent_color"] = str(item["color"])

    if cutout_ready:
        cutout_ids = set()
        s_us, e_us = int(round(s_t * 1_000_000)), int(round(e_t * 1_000_000))
        for trk in data.get("tracks") or []:
            if str(trk.get("name") or "").startswith("studio_fx_subject_cutout"):
                for seg in trk.get("segments") or []:
                    tr = seg.get("target_timerange") or {}
                    if int(tr.get("start", 0)) + int(tr.get("duration", 0)) > s_us and int(tr.get("start", 0)) < e_us and seg.get("id"):
                        cutout_ids.add(str(seg["id"]))
    else:
        cutout_ids = _attach_ots_cutout(draft_dir, data, info, str(params.get("cutout_mode") or "Live Video (No Freeze)"), s_t, e_t, replace_existing)

    primary_ids = apply_ots_camera_rig_to_segments(data, s_t, e_t, params, cutout_seg_ids=cutout_ids or None)

    card_scale = round(max(0.45, min(1.6, rel_scale * master_sz)), 3)
    c1_spec = {
        "kind": "line",
        "label": str(params["card1_title"]),
        "value": str(params["card1_value"]),
        "series_values": str(params["card1_data"]),
        "accent_color": str(params["accent_color"]),
        "glass_blur": float(params.get("glass_blur", 7.0)),
        "glass_refraction": float(params.get("glass_refraction", 1.0)),
        "entrance": str(params.get("card1_entrance", "Popup Spring")),
        "exit": str(params.get("card1_exit", "Fade Shrink")),
        "delay_sec": float(params.get("card1_delay", 0.06)),
        "internal_speed": float(params.get("card1_speed", 1.0)),
        "relativity_scale": rel_scale,
    }
    c2_spec = {
        "kind": "bars",
        "label": str(params["card2_title"]),
        "value": str(params["card2_value"]),
        "series_values": str(params["card2_data"]),
        "accent_color": str(params["accent_color"]),
        "bar_base_color": str(params.get("bar_base_color", "#F8FAFC")),
        "bar_color_sweep": bool(params.get("bar_color_sweep", True)),
        "bar_order": str(params.get("bar_order", "Left -> Right")),
        "bar_stagger": float(params.get("bar_stagger", 0.10)),
        "glass_blur": float(params.get("glass_blur", 7.0)),
        "glass_refraction": float(params.get("glass_refraction", 1.0)),
        "entrance": str(params.get("card2_entrance", "Popup Spring")),
        "exit": str(params.get("card2_exit", "Fade Shrink")),
        "delay_sec": float(params.get("card2_delay", 0.04)),
        "internal_speed": float(params.get("card2_speed", 1.0)),
        "relativity_scale": rel_scale,
    }

    c1_ids = _emit_ots_dynamic_card(
        draft_dir, data, card_num=1, kind="line", spec=c1_spec,
        x_norm=float(params["card1_x"]), y_norm=float(params["card1_y"]), scale_card=card_scale,
        start_sec=round(s_t + dur * 0.42, 3), end_sec=round(s_t + dur * 0.72, 3),
    )
    c2_ids = _emit_ots_dynamic_card(
        draft_dir, data, card_num=2, kind="bars", spec=c2_spec,
        x_norm=float(params["card2_x"]), y_norm=float(params["card2_y"]), scale_card=card_scale,
        start_sec=round(s_t + dur * 0.84, 3), end_sec=round(e_t, 3),
    )

    sfx_ids: list[str] = []
    if bool(params.get("include_sfx", True)):
        try:
            idx = ops.SFXKitIndex(ops.SFX_KIT_DIR)
            mats = data.setdefault("materials", {})
            for cue_t, cands in ((s_t + dur * 0.30, ("move-zoom-in", "pop", "whoosh")), (s_t + dur * 0.84, ("move-zoom-out", "pop", "click"))):
                snd = next((idx.sounds.get(nm) for nm in cands if nm in idx.sounds), None)
                if snd and Path(snd["path"]).exists():
                    amat = cc.AudioMaterial(str(snd["path"]))
                    cs_us = max(0, int(round(cue_t * 1_000_000)))
                    cd_us = max(80_000, min(1_200_000, int(amat.duration)))
                    aseg = cc.AudioSegment(amat, trange(cs_us, cd_us), volume=0.65)
                    mats.setdefault("audios", []).append(amat.export_json())
                    mats.setdefault("speeds", []).append(aseg.speed.export_json())
                    aseg_json = aseg.export_json()
                    aseg_json["name"] = f"SFX · {snd['id']}"
                    ops._ensure_non_overlapping_track(data, "studio_fx_ots_sfx", "audio", cs_us, cd_us)["segments"].append(aseg_json)
                    sfx_ids.append(str(aseg_json["id"]))
        except Exception:
            pass

    member_ids = list(dict.fromkeys(list(cutout_ids) + c1_ids + c2_ids + sfx_ids))
    return {"member_ids": member_ids, "primary_ids": primary_ids, "cutout_ids": list(cutout_ids), "params": params, "start": round(s_t, 4), "end": round(e_t, 4)}


def rebuild_ots_compound(draft_dir: Path, compound_id: str, patch: dict[str, Any]) -> dict[str, Any]:
    """Instantly rebuild dynamic OTS layers, keyframes, and cards (<25 ms)."""
    import capcut_draft_ops as ops

    groups = ops.load_compound_fx_groups(draft_dir)
    target_idx = next((i for i, g in enumerate(groups) if str(g.get("id")) == str(compound_id)), -1)
    if target_idx < 0:
        raise ValueError(f"Compound '{compound_id}' not found.")
    cmp_d = dict(groups[target_idx])
    old_members = {str(m) for m in (cmp_d.get("member_ids") or [])}
    merged_item = dict(cmp_d.get("camera_rig") or {})
    merged_item.update({k: v for k, v in patch.items() if v is not None})
    if any(k in patch for k in ("card1_value", "card2_value", "card1_title", "card2_title", "card1_data", "card2_data")):
        merged_item["manual_values"] = True
    s_t = float(patch.get("start", cmp_d.get("start", 0.0)))
    e_t = max(s_t + 0.8, float(patch.get("end", cmp_d.get("end", s_t + 3.2))))
    merged_item["start"] = s_t
    merged_item["end"] = e_t

    ops.save_snapshot(draft_dir, "before_edit_ots_compound")
    data = ops._load_draft_json(draft_dir)
    info = ops.get_primary_video_info(draft_dir)

    same_window = abs(s_t - float(cmp_d.get("start", s_t))) < 0.05 and abs(e_t - float(cmp_d.get("end", e_t))) < 0.05
    same_cut_mode = ("cutout_mode" not in patch) or (patch.get("cutout_mode") == (cmp_d.get("camera_rig") or {}).get("cutout_mode"))
    kept_cutout = False
    for trk in data.get("tracks") or []:
        tname = str(trk.get("name") or "")
        if same_window and same_cut_mode and tname.startswith("studio_fx_subject_cutout"):
            if any(str(seg.get("id") or "") in old_members for seg in (trk.get("segments") or [])):
                kept_cutout = True
                continue
        if trk.get("segments"):
            trk["segments"] = [seg for seg in trk["segments"] if str(seg.get("id") or "") not in old_members]
    data["tracks"] = [t for t in (data.get("tracks") or []) if (t.get("segments") or not str(t.get("name") or "").startswith("studio_fx_"))]

    result = compose_over_the_shoulder_zoom(draft_dir, data, info, merged_item, cutout_ready=kept_cutout, replace_existing=False)
    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)

    cmp_d["start"] = result["start"]
    cmp_d["end"] = result["end"]
    cmp_d["member_ids"] = result["member_ids"]
    cmp_d["camera_rig"] = result["params"]
    cmp_d["color"] = str(result["params"].get("accent_color") or "#34D366")
    cmp_d["relativity_scale"] = result["params"].get("relativity_scale", 1.0)
    cmp_d["master_size"] = result["params"].get("master_size", 1.0)
    groups[target_idx] = cmp_d
    ops.save_compound_fx_groups(draft_dir, groups)
    return cmp_d
