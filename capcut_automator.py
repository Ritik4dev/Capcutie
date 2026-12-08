"""Universal CapCut 9.9 Draft Automation Engine built on pycapcut & capcut_draft_ops."""

from __future__ import annotations

import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pycapcut as cc
from pycapcut.segment import Speed
from pycapcut.video_segment import Mask

import capcut_catalog as catalog
import capcut_draft_ops as ops
from naifu_zoom_port import ZoomMoment, build_capcut_curved_kf_list

_KEYFRAME_PROPERTY_MAP: dict[str, str] = {
    "kftypepositionx": "KFTypePositionX",
    "position_x": "KFTypePositionX",
    "pos_x": "KFTypePositionX",
    "x": "KFTypePositionX",
    "kftypepositiony": "KFTypePositionY",
    "position_y": "KFTypePositionY",
    "pos_y": "KFTypePositionY",
    "y": "KFTypePositionY",
    "kftyperotation": "KFTypeRotation",
    "rotation": "KFTypeRotation",
    "rot": "KFTypeRotation",
    "kftypescalex": "KFTypeScaleX",
    "scale_x": "KFTypeScaleX",
    "kftypescaley": "KFTypeScaleY",
    "scale_y": "KFTypeScaleY",
    "uniform_scale": "UNIFORM_SCALE",
    "scale": "UNIFORM_SCALE",
    "kftypealpha": "KFTypeAlpha",
    "alpha": "KFTypeAlpha",
    "opacity": "KFTypeAlpha",
    "kftypesaturation": "KFTypeSaturation",
    "saturation": "KFTypeSaturation",
    "kftypecontrast": "KFTypeContrast",
    "contrast": "KFTypeContrast",
    "kftypebrightness": "KFTypeBrightness",
    "brightness": "KFTypeBrightness",
    "kftypevolume": "KFTypeVolume",
    "volume": "KFTypeVolume",
}


@contextmanager
def _suppress_nested_snapshots(anchor_snap: Path) -> Iterator[None]:
    """Suppress intermediate undo snapshots during a single atomic automation recipe."""
    orig_save_snapshot = ops.save_snapshot

    def _noop_snapshot(_draft_dir: Path, _label: str) -> Path:
        return anchor_snap

    ops.save_snapshot = _noop_snapshot
    try:
        yield
    finally:
        ops.save_snapshot = orig_save_snapshot


def _normalize_property_type(property_type: str | cc.KeyframeProperty) -> str:
    if isinstance(property_type, cc.KeyframeProperty):
        return property_type.value
    raw = str(property_type or "").strip()
    if not raw:
        raise ValueError("property_type cannot be empty.")
    mapped = _KEYFRAME_PROPERTY_MAP.get(raw.lower())
    if mapped is not None:
        return mapped
    if raw.startswith("KFType"):
        return raw
    raise ValueError(f"Unsupported keyframe property_type: {property_type!r}")


def _resolve_track_and_segment(
    data: dict[str, Any],
    track_type: str,
    track_index: int,
    clip_index: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    typed_tracks = [t for t in data.get("tracks", []) if t.get("type") == track_type]
    if not typed_tracks:
        raise ValueError(f"No tracks of type {track_type!r} found in draft.")
    if track_index < 0 or track_index >= len(typed_tracks):
        raise IndexError(f"track_index {track_index} out of range for {track_type!r} tracks (count={len(typed_tracks)}).")
    trk = typed_tracks[track_index]
    segs = trk.get("segments") or []
    if clip_index < 0 or clip_index >= len(segs):
        raise IndexError(f"clip_index {clip_index} out of range for track {trk.get('name', track_index)} (count={len(segs)}).")
    return trk, segs[clip_index]


def _segments_overlap(segs: list[dict[str, Any]], start_us: int, dur_us: int) -> bool:
    end_us = start_us + dur_us
    for seg in segs:
        tr = seg.get("target_timerange") or {}
        s0 = int(tr.get("start", 0))
        e0 = s0 + int(tr.get("duration", 0))
        if start_us < e0 and s0 < end_us:
            return True
    return False


def _find_or_create_track(
    data: dict[str, Any],
    *,
    track_type: str,
    base_name: str,
    start_us: int,
    dur_us: int,
    flag: int = 0,
) -> dict[str, Any]:
    tracks = data.setdefault("tracks", [])
    for trk in tracks:
        if trk.get("type") == track_type and str(trk.get("name", "")).startswith(base_name):
            if not _segments_overlap(trk.get("segments", []), start_us, dur_us):
                return trk
    suffix = sum(1 for t in tracks if t.get("type") == track_type and str(t.get("name", "")).startswith(base_name))
    name = base_name if suffix == 0 else f"{base_name}_{suffix + 1}"
    new_trk: dict[str, Any] = {
        "attribute": 0,
        "flag": flag,
        "id": uuid.uuid4().hex,
        "is_default_name": False,
        "name": name,
        "segments": [],
        "type": track_type,
    }
    tracks.append(new_trk)
    return new_trk


# ---------------------------------------------------------------------------
# Core atomic automation primitives
# ---------------------------------------------------------------------------

def add_filter_to_draft(
    draft_dir: Path,
    filter_name: str,
    start_sec: float,
    end_sec: float,
    intensity: float = 0.65,
) -> dict[str, Any]:
    """Attach a free native CapCut FilterSegment onto a filter track in the draft."""
    filter_enum = catalog.resolve_filter(filter_name)
    s_us = int(round(max(0.0, float(start_sec)) * 1_000_000))
    d_us = int(round(max(0.15, float(end_sec) - float(start_sec)) * 1_000_000))
    raw_int = float(intensity)
    eff_intensity = min(1.0, raw_int / 100.0) if raw_int > 1.0 else max(0.0, min(1.0, raw_int))

    ops.save_snapshot(draft_dir, "before_add_filter")
    data = ops._load_draft_json(draft_dir)

    fseg = cc.FilterSegment(filter_enum, cc.trange(s_us, d_us), eff_intensity)
    mats = data.setdefault("materials", {})
    mats.setdefault("effects", []).append(fseg.material.export_json())
    seg_json = fseg.export_json()
    seg_json["render_index"] = 11000

    trk = _find_or_create_track(
        data,
        track_type="filter",
        base_name="studio_filters",
        start_us=s_us,
        dur_us=d_us,
    )
    trk["segments"].append(seg_json)

    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "filter": filter_enum.value.name,
        "enum_name": filter_enum.name,
        "start_sec": round(s_us / 1_000_000.0, 3),
        "end_sec": round((s_us + d_us) / 1_000_000.0, 3),
        "intensity": round(eff_intensity, 3),
        "track": trk["name"],
    }


def add_mask_to_video_clip(
    draft_dir: Path,
    clip_index: int = 0,
    mask_type_name: str = "线性",
    *,
    center_x: float = 0.0,
    center_y: float = 0.0,
    size: float = 0.5,
    rotation: float = 0.0,
    feather: float = 0.1,
    invert: bool = False,
) -> dict[str, Any]:
    """Attach a CapCut Mask (materials.masks + materials.common_mask) onto a video clip."""
    mask_enum = catalog.resolve_mask(mask_type_name)
    info = ops.get_primary_video_info(draft_dir)

    ops.save_snapshot(draft_dir, "before_add_mask")
    data = ops._load_draft_json(draft_dir)

    v_track = data["tracks"][info["track_index"]]
    segs = v_track.get("segments") or []
    if clip_index < 0 or clip_index >= len(segs):
        raise IndexError(f"clip_index {clip_index} out of range (video clips={len(segs)}).")
    seg = segs[clip_index]

    mats = data.setdefault("materials", {})
    v_mats = {m.get("id"): m for m in mats.get("videos", []) if isinstance(m, dict) and m.get("id")}
    seg_mat = v_mats.get(seg.get("material_id")) or info.get("material") or {}
    mat_w = max(1, int(seg_mat.get("width") or info.get("canvas_width") or 1080))
    mat_h = max(1, int(seg_mat.get("height") or info.get("canvas_height") or 1920))

    cx = float(center_x) / (mat_w / 2.0) if abs(float(center_x)) > 1.5 else float(center_x)
    cy = float(center_y) / (mat_h / 2.0) if abs(float(center_y)) > 1.5 else float(center_y)
    eff_feather = min(1.0, float(feather) / 100.0) if float(feather) > 1.0 else max(0.0, min(1.0, float(feather)))
    eff_size = max(0.01, float(size))
    ratio = float(mask_enum.value.default_aspect_ratio)
    width = eff_size if mask_enum == cc.MaskType.矩形 else (eff_size * mat_h * ratio / mat_w)

    mask_inst = Mask(
        mask_enum.value,
        cx,
        cy,
        w=width,
        h=eff_size,
        ratio=ratio,
        rot=float(rotation),
        inv=bool(invert),
        feather=eff_feather,
        round_corner=0.0,
    )

    # Replace any existing mask referenced by this clip
    existing_mask_ids = {
        m.get("id")
        for m in (mats.get("masks", []) + mats.get("common_mask", []))
        if isinstance(m, dict) and m.get("id")
    }
    refs = [r for r in seg.get("extra_material_refs", []) if r not in existing_mask_ids]
    refs.append(mask_inst.global_id)
    seg["extra_material_refs"] = refs

    used_refs = {
        r
        for trk in data.get("tracks", [])
        for s in trk.get("segments", [])
        for r in s.get("extra_material_refs", [])
    }
    mats["masks"] = [m for m in mats.get("masks", []) if isinstance(m, dict) and m.get("id") in used_refs]
    mats["common_mask"] = [m for m in mats.get("common_mask", []) if isinstance(m, dict) and m.get("id") in used_refs]
    mats["masks"].append(mask_inst.export_json())
    mats["common_mask"].append(mask_inst.export_common_json())

    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "clip_index": clip_index,
        "mask_type": mask_enum.name,
        "mask_id": mask_inst.global_id,
        "center_x": round(cx, 4),
        "center_y": round(cy, 4),
        "size": eff_size,
        "width": round(width, 4),
        "rotation": float(rotation),
        "feather": round(eff_feather, 4),
        "invert": bool(invert),
    }


def set_clip_speed(
    draft_dir: Path,
    clip_index: int = 0,
    speed: float = 1.0,
) -> dict[str, Any]:
    """Set playback speed on a primary-track video clip and ripple subsequent clips cleanly."""
    eff_speed = max(0.1, min(100.0, float(speed)))
    info = ops.get_primary_video_info(draft_dir)

    ops.save_snapshot(draft_dir, "before_set_speed")
    data = ops._load_draft_json(draft_dir)

    segs = data["tracks"][info["track_index"]]["segments"]
    if clip_index < 0 or clip_index >= len(segs):
        raise IndexError(f"clip_index {clip_index} out of range (video clips={len(segs)}).")
    seg = segs[clip_index]

    src_tr = seg.get("source_timerange") or seg.get("target_timerange") or {}
    tgt_tr = seg.setdefault("target_timerange", {"start": 0, "duration": 0})
    src_dur = int(src_tr.get("duration") or tgt_tr.get("duration") or 0)
    old_dur = int(tgt_tr.get("duration") or 0)
    new_dur = max(40_000, int(round(src_dur / eff_speed)))
    delta = new_dur - old_dur

    tgt_tr["duration"] = new_dur
    seg["speed"] = eff_speed

    mats = data.setdefault("materials", {})
    speed_ids = {s.get("id") for s in mats.get("speeds", []) if isinstance(s, dict) and s.get("id")}
    spd_obj = Speed(eff_speed)
    mats.setdefault("speeds", []).append(spd_obj.export_json())
    refs = [r for r in seg.get("extra_material_refs", []) if r not in speed_ids]
    refs.append(spd_obj.global_id)
    seg["extra_material_refs"] = refs

    if delta != 0:
        for nxt in segs[clip_index + 1 :]:
            ntr = nxt.get("target_timerange")
            if isinstance(ntr, dict) and "start" in ntr:
                ntr["start"] = max(0, int(ntr["start"]) + delta)

    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "clip_index": clip_index,
        "speed": eff_speed,
        "old_duration_sec": round(old_dur / 1_000_000.0, 3),
        "new_duration_sec": round(new_dur / 1_000_000.0, 3),
    }


def set_clip_transform_keyframe(
    draft_dir: Path,
    clip_index: int,
    property_type: str,
    points: list[tuple[int, float]],
    curve_profile: str = "Ease In-Out",
    *,
    track_type: str = "video",
    track_index: int = 0,
) -> dict[str, Any]:
    """Attach curved CapCut keyframes (Position/Scale/Rotation/Alpha/etc.) to any clip."""
    if not points:
        raise ValueError("Keyframe points list cannot be empty.")
    canonical_prop = _normalize_property_type(property_type)
    clean_pts = [(int(t), float(v)) for t, v in points]

    ops.save_snapshot(draft_dir, "before_set_keyframe")
    data = ops._load_draft_json(draft_dir)
    trk, seg = _resolve_track_and_segment(data, track_type, track_index, clip_index)

    drop_props = {canonical_prop}
    if canonical_prop == "UNIFORM_SCALE":
        canonical_prop = "KFTypeScaleX"
        drop_props = {"KFTypeScaleX", "KFTypeScaleY"}
        seg["uniform_scale"] = {"on": True, "value": 1.0}
    elif canonical_prop == "KFTypeScaleY":
        seg["uniform_scale"] = {"on": False, "value": 1.0}

    existing = [k for k in seg.get("common_keyframes", []) if k.get("property_type") not in drop_props]
    existing.append(build_capcut_curved_kf_list(canonical_prop, clean_pts, curve_profile))
    seg["common_keyframes"] = existing

    ops._save_draft_json(draft_dir, data)
    return {
        "track_type": track_type,
        "track_index": track_index,
        "track_name": trk.get("name", ""),
        "clip_index": clip_index,
        "property_type": canonical_prop,
        "points": len(clean_pts),
        "curve_profile": curve_profile,
    }


def set_clip_behind_subject(
    draft_dir: Path,
    enable_cutout: bool = True,
    max_width: int = 1080,
) -> dict[str, Any]:
    """Enable or remove the foreground subject_cutout_overlay track (render_index=14500) for layered compositing."""
    ops.save_snapshot(draft_dir, "before_behind_subject")
    data = ops._load_draft_json(draft_dir)

    if not enable_cutout:
        before = len(data.get("tracks", []))
        data["tracks"] = [t for t in data.get("tracks", []) if t.get("name") != "subject_cutout_overlay"]
        removed = before - len(data["tracks"])
        ops._gc_unreferenced_materials(data)
        ops._save_draft_json(draft_dir, data)
        return {"enabled": False, "removed_tracks": removed}

    info = ops.get_primary_video_info(draft_dir)
    cut_path = ops._attach_subject_cutout_to_data(draft_dir, data, info, max_width=int(max_width))
    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "enabled": cut_path is not None,
        "cutout_path": str(cut_path) if cut_path else None,
        "render_index": 14500,
    }


# ---------------------------------------------------------------------------
# Extended native effect helper (supports ALL free catalog effects)
# ---------------------------------------------------------------------------

def _add_any_native_effect(
    draft_dir: Path,
    effect_name: str,
    start_sec: float,
    end_sec: float,
    *,
    track_name: str = "studio_capcut_effects",
    params: list[float | None] | None = None,
) -> dict[str, Any]:
    if effect_name in ops.FREE_CAPCUT_NATIVE_EFFECTS and params is None:
        return ops.add_native_capcut_effect_to_draft(
            draft_dir,
            effect_name,
            start_sec,
            end_sec,
            track_name=track_name,
        )

    kind, eff_enum = catalog.resolve_effect(effect_name)
    s_us = int(round(max(0.0, float(start_sec)) * 1_000_000))
    d_us = int(round(max(0.15, float(end_sec) - float(start_sec)) * 1_000_000))

    ops.save_snapshot(draft_dir, "before_native_fx")
    data = ops._load_draft_json(draft_dir)

    eseg = cc.EffectSegment(eff_enum, cc.trange(s_us, d_us), params=params)
    mats = data.setdefault("materials", {})
    mats.setdefault("video_effects", []).append(eseg.effect_inst.export_json())
    seg_json = eseg.export_json()
    seg_json["render_index"] = 12000

    trk = _find_or_create_track(
        data,
        track_type="effect",
        base_name=track_name,
        start_us=s_us,
        dur_us=d_us,
    )
    trk["segments"].append(seg_json)
    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "effect": eff_enum.value.name,
        "enum_name": eff_enum.name,
        "kind": kind,
        "start_sec": round(s_us / 1_000_000.0, 3),
        "end_sec": round((s_us + d_us) / 1_000_000.0, 3),
        "track": trk["name"],
    }


# ---------------------------------------------------------------------------
# Declarative recipe execution engine
# ---------------------------------------------------------------------------

def _coerce_cues(raw_cues: Any) -> list[ops.SRTCue]:
    out: list[ops.SRTCue] = []
    for idx, item in enumerate(raw_cues, start=1):
        if isinstance(item, ops.SRTCue):
            out.append(item)
        elif isinstance(item, dict):
            out.append(
                ops.SRTCue(
                    index=int(item.get("index", idx)),
                    start_sec=float(item["start_sec"]),
                    end_sec=float(item["end_sec"]),
                    text=str(item["text"]),
                )
            )
    return out


def _coerce_zoom_moments(raw_moments: Any) -> list[ZoomMoment]:
    out: list[ZoomMoment] = []
    for item in raw_moments:
        if isinstance(item, ZoomMoment):
            out.append(item)
        elif isinstance(item, dict):
            out.append(
                ZoomMoment(
                    start=float(item["start"]),
                    end=float(item["end"]),
                    peak_db=float(item.get("peak_db", -12.0)),
                    words=str(item.get("words", "")),
                    move_style=str(item.get("move_style", "whip")),
                    focus_x=item.get("focus_x"),
                    focus_y=item.get("focus_y"),
                    pan_end_x=item.get("pan_end_x"),
                    pan_end_y=item.get("pan_end_y"),
                    target_kind=str(item.get("target_kind", "beat")),
                )
            )
    return out


def _dispatch_recipe_step(draft_dir: Path, step: dict[str, Any], default_dur_sec: float) -> dict[str, Any]:
    action = str(step.get("action") or "").strip().lower()
    if not action:
        raise ValueError("Recipe step missing 'action' field.")

    if action == "add_effect":
        eff_name = step.get("effect_key") or step.get("effect") or step.get("name")
        if not eff_name:
            raise ValueError("add_effect requires 'effect_key' or 'effect'.")
        start = float(step.get("start_sec", 0.0))
        end = float(step.get("end_sec", default_dur_sec if default_dur_sec > start else start + 2.0))
        return _add_any_native_effect(
            draft_dir,
            str(eff_name),
            start,
            end,
            track_name=str(step.get("track_name", "studio_capcut_effects")),
            params=step.get("params"),
        )

    if action == "add_filter":
        flt_name = step.get("filter_name") or step.get("filter") or step.get("name")
        if not flt_name:
            raise ValueError("add_filter requires 'filter_name' or 'filter'.")
        start = float(step.get("start_sec", 0.0))
        end = float(step.get("end_sec", default_dur_sec if default_dur_sec > start else start + 3.0))
        return add_filter_to_draft(
            draft_dir,
            str(flt_name),
            start,
            end,
            intensity=float(step.get("intensity", 0.65)),
        )

    if action == "add_mask":
        m_name = step.get("mask_type_name") or step.get("mask_type") or step.get("mask") or step.get("name") or "线性"
        return add_mask_to_video_clip(
            draft_dir,
            clip_index=int(step.get("clip_index", 0)),
            mask_type_name=str(m_name),
            center_x=float(step.get("center_x", 0.0)),
            center_y=float(step.get("center_y", 0.0)),
            size=float(step.get("size", 0.5)),
            rotation=float(step.get("rotation", 0.0)),
            feather=float(step.get("feather", 0.1)),
            invert=bool(step.get("invert", False)),
        )

    if action in ("add_image_overlay", "add_overlay_image"):
        img_path = step.get("image_path") or step.get("path")
        if not img_path:
            raise ValueError("add_image_overlay requires 'image_path'.")
        start = float(step.get("start_sec", 0.0))
        end = float(step.get("end_sec", start + 3.0))
        return ops.add_overlay_image_to_draft(
            draft_dir,
            Path(img_path),
            start,
            end,
            pos_x=float(step.get("pos_x", 0.0)),
            pos_y=float(step.get("pos_y", 0.28)),
            scale=float(step.get("scale", 0.62)),
            render_index=int(step.get("render_index", 14200)),
            track_name=str(step.get("track_name", "studio_image_overlays")),
        )

    if action == "set_keyframe":
        prop = step.get("property_type") or step.get("property")
        pts = step.get("points")
        if not prop or not pts:
            raise ValueError("set_keyframe requires 'property_type' and 'points'.")
        return set_clip_transform_keyframe(
            draft_dir,
            clip_index=int(step.get("clip_index", 0)),
            property_type=prop,
            points=[(int(p[0]), float(p[1])) for p in pts],
            curve_profile=str(step.get("curve_profile", "Ease In-Out")),
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
        )

    if action == "set_speed":
        return set_clip_speed(
            draft_dir,
            clip_index=int(step.get("clip_index", 0)),
            speed=float(step.get("speed", 1.0)),
        )

    if action == "add_sfx":
        if "cues" in step and step["cues"]:
            cnt = ops.add_sfx_cues_to_draft(
                draft_dir,
                list(step["cues"]),
                replace_existing=bool(step.get("replace_existing", True)),
            )
            return {"sfx_cues": cnt}
        if "sound_id" in step:
            cue = {
                "sound_id": str(step["sound_id"]),
                "moment_sec": float(step.get("moment_sec", 0.0)),
                "volume": float(step.get("volume", 0.85)),
                "rate": float(step.get("rate", 1.0)),
                "fade_in_ms": int(step.get("fade_in_ms", 18)),
                "fade_out_ms": int(step.get("fade_out_ms", 35)),
            }
            cnt = ops.add_sfx_cues_to_draft(
                draft_dir,
                [cue],
                replace_existing=bool(step.get("replace_existing", False)),
            )
            return {"sfx_cues": cnt, "sound_id": cue["sound_id"]}
        tone = str(step.get("tone") or step.get("auto_tone") or "Bold")
        scored = ops.auto_score_sfx_for_draft(draft_dir, tone=tone)
        return {"sfx_cues": len(scored), "tone": tone}

    if action == "apply_captions":
        if "ref_sheet" in step and isinstance(step["ref_sheet"], dict):
            cues = _coerce_cues(step["cues"]) if step.get("cues") else None
            return ops.apply_reference_stylesheet(
                draft_dir,
                step["ref_sheet"],
                cues=cues,
                apply_captions=True,
                apply_sfx=bool(step.get("apply_sfx", False)),
            )
        if step.get("cues"):
            cues = _coerce_cues(step["cues"])
        elif step.get("srt_text"):
            cues = ops.parse_srt_text(str(step["srt_text"]))
        elif step.get("srt_path"):
            cues = ops.parse_srt_file(Path(step["srt_path"]))
        else:
            cues, _ = ops.transcribe_to_srt_cues(
                draft_dir,
                max_words=int(step.get("words_per_line", 3)),
                max_dur_sec=float(step.get("max_dur_sec", 1.8)),
            )
        allowed = {
            "word_by_word",
            "override_size",
            "override_y",
            "override_color_hex",
            "override_font_path",
            "override_kf_anim",
            "override_border_hex",
            "override_border_width",
            "override_bg_hex",
            "override_shadow_alpha",
            "override_enter_ms",
            "override_overshoot",
            "glow_color_hex",
            "glow_diffuse",
            "highlight_keywords",
            "highlight_numbers",
            "highlight_caps",
            "highlight_color_hex",
            "highlight_font_path",
            "word_font_overrides",
            "highlight_scale_mult",
            "inline_word_highlights",
            "body_engagement",
            "native_intro",
            "native_outro",
            "native_loop",
            "replace_existing",
        }
        kwargs = {k: v for k, v in step.items() if k in allowed}
        n_caps = ops.apply_captions_to_draft(
            draft_dir,
            cues,
            str(step.get("preset_name", "TS Pop Bold (White + Black Stroke)")),
            **kwargs,
        )
        return {"captions": n_caps}

    if action in ("behind_subject_cutout", "set_clip_behind_subject"):
        enable = bool(step.get("enable_cutout", step.get("enable", True)))
        return set_clip_behind_subject(
            draft_dir,
            enable_cutout=enable,
            max_width=int(step.get("max_width", 1080)),
        )

    if action == "zoom":
        if step.get("moments"):
            moments = _coerce_zoom_moments(step["moments"])
        else:
            moments = ops.scan_naifu_zooms(
                draft_dir,
                trigger_mode=str(step.get("trigger_mode", "Loudness + Pause")),
                sensitivity=str(step.get("sensitivity", "medium")),
                director_mode=str(step.get("director_mode", "smart")),
                track_face=bool(step.get("track_face", True)),
            )
        applied = ops.apply_naifu_zooms(
            draft_dir,
            moments,
            amount_pct=float(step.get("amount_pct", 115.0)),
            ramp_sec=float(step.get("ramp_sec", 0.45)),
            escalation_pct=float(step.get("escalation_pct", 8.0)),
            style=str(step.get("style", "ramp")),
            curve_profile=str(step.get("curve_profile", "Ease In-Out")),
            axis_mode=str(step.get("axis_mode", "Uniform (X+Y)")),
            focus_x=float(step.get("focus_x", 0.0)),
            focus_y=float(step.get("focus_y", 0.0)),
            camera_pull=bool(step.get("camera_pull", True)),
            director_mode=str(step.get("director_mode", "smart")),
        )
        return {"zoom_events": len(applied), "moments": len(moments)}

    if action == "add_transition":
        t_raw = step.get("transition_name") or step.get("transition") or step.get("name")
        t_enum_name = catalog.resolve_transition(str(t_raw)).name if t_raw else None
        cnt = ops.apply_transitions_to_cuts(
            draft_dir,
            t_enum_name,
            duration_ms=int(step.get("duration_ms", 350)),
            clip_indices=step.get("clip_indices"),
        )
        return {"transitions": cnt, "transition_name": t_enum_name}

    raise ValueError(f"Unsupported automation recipe action: {action!r}")


def execute_automation_recipe(
    draft_dir: Path,
    recipe: list[dict[str, Any]],
    *,
    rollback_on_error: bool = True,
) -> dict[str, Any]:
    """Execute a declarative sequence of CapCut automation actions inside one snapshot-safe workflow."""
    draft_path = Path(draft_dir)
    info = ops.get_primary_video_info(draft_path)
    default_dur_sec = max(0.5, float(info.get("duration_sec", 0.0)))

    snap = ops.save_snapshot(draft_path, "before_automation_recipe")
    steps_log: list[dict[str, Any]] = []

    with _suppress_nested_snapshots(snap):
        for idx, step in enumerate(recipe):
            action = str(step.get("action") or "")
            try:
                result = _dispatch_recipe_step(draft_path, step, default_dur_sec)
                steps_log.append({"step": idx, "action": action, "status": "ok", "result": result})
                # Refresh duration estimate if speed/captions modified timeline length
                if action in ("set_speed", "apply_captions"):
                    try:
                        default_dur_sec = max(0.5, float(ops.get_primary_video_info(draft_path).get("duration_sec", default_dur_sec)))
                    except Exception:
                        pass
            except Exception as exc:
                steps_log.append({"step": idx, "action": action, "status": "error", "error": str(exc)})
                if rollback_on_error:
                    ops.restore_snapshot(draft_path, snap)
                    return {
                        "ok": False,
                        "rolled_back": True,
                        "snapshot": str(snap),
                        "completed_steps": idx,
                        "total_steps": len(recipe),
                        "error": str(exc),
                        "steps": steps_log,
                    }
                return {
                    "ok": False,
                    "rolled_back": False,
                    "snapshot": str(snap),
                    "completed_steps": idx,
                    "total_steps": len(recipe),
                    "error": str(exc),
                    "steps": steps_log,
                }

    return {
        "ok": True,
        "rolled_back": False,
        "snapshot": str(snap),
        "completed_steps": len(steps_log),
        "total_steps": len(recipe),
        "steps": steps_log,
    }


__all__ = [
    "add_filter_to_draft",
    "add_mask_to_video_clip",
    "set_clip_speed",
    "set_clip_transform_keyframe",
    "set_clip_behind_subject",
    "execute_automation_recipe",
]
