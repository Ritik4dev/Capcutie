"""Universal CapCut 9.9 Draft Automation Engine built on pycapcut & capcut_draft_ops."""

from __future__ import annotations

import copy
import hashlib
import os
import subprocess
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pycapcut as cc
from pycapcut.segment import Speed
from pycapcut.video_segment import Chroma, Mask, MixMode

import body_tracker as bt
import capcut_catalog as catalog
import capcut_draft_ops as ops
import shape_renderer as shapes
from naifu_zoom_port import (
    ZoomMoment,
    build_capcut_curved_kf_list,
    build_rebound_overshoot_points,
)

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
    if track_type == "video" and track_index == 0:
        primary = next(
            (t for t in typed_tracks if not str(t.get("name") or "").startswith("studio_") and t.get("name") != "subject_cutout_overlay"),
            typed_tracks[0],
        )
        segs = primary.get("segments") or []
        if segs:
            if clip_index < 0 or clip_index >= len(segs):
                raise IndexError(f"clip_index {clip_index} out of range for primary video track (count={len(segs)}).")
            return primary, segs[clip_index]
    if track_index < 0 or track_index >= len(typed_tracks):
        raise IndexError(f"track_index {track_index} out of range for {track_type!r} tracks (count={len(typed_tracks)}).")
    trk = typed_tracks[track_index]
    segs = trk.get("segments") or []
    if clip_index < 0 or clip_index >= len(segs):
        raise IndexError(f"clip_index {clip_index} out of range for track {trk.get('name', track_index)} (count={len(segs)}).")
    return trk, segs[clip_index]


def _resolve_segment_target(
    data: dict[str, Any],
    *,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
    clip_index: int = 0,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Locate a segment either by stable UUID ``layer_id`` or by (track_type, track_index, clip_index)."""
    if layer_id:
        lid = str(layer_id).strip()
        for trk in data.get("tracks") or []:
            for seg in trk.get("segments") or []:
                if str(seg.get("id") or "") == lid:
                    return trk, seg
        raise KeyError(f"Layer id {layer_id!r} not found in draft tracks.")
    return _resolve_track_and_segment(data, track_type, track_index, clip_index)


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
    round_corner: float = 0.0,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
) -> dict[str, Any]:
    """Attach a CapCut Mask (materials.masks + materials.common_mask) onto any clip or overlay layer."""
    mask_enum = catalog.resolve_mask(mask_type_name)
    info = ops.get_primary_video_info(draft_dir)

    ops.save_snapshot(draft_dir, "before_add_mask")
    data = ops._load_draft_json(draft_dir)

    eff_ti = info["track_index"] if (not layer_id and track_type == "video" and track_index == 0) else track_index
    if layer_id:
        trk, seg = _resolve_segment_target(data, layer_id=layer_id)
    else:
        trk = data["tracks"][eff_ti] if (track_type == "video" and track_index == 0) else _resolve_segment_target(
            data, track_type=track_type, track_index=track_index, clip_index=clip_index
        )[0]
        segs = trk.get("segments") or []
        if clip_index < 0 or clip_index >= len(segs):
            raise IndexError(f"clip_index {clip_index} out of range (clips={len(segs)}).")
        seg = segs[clip_index]

    mats = data.setdefault("materials", {})
    v_mats = {m.get("id"): m for m in mats.get("videos", []) if isinstance(m, dict) and m.get("id")}
    seg_mat = v_mats.get(seg.get("material_id")) or info.get("material") or {}
    mat_w = max(1, int(seg_mat.get("width") or info.get("canvas_width") or 1080))
    mat_h = max(1, int(seg_mat.get("height") or info.get("canvas_height") or 1920))

    cx = float(center_x) / (mat_w / 2.0) if abs(float(center_x)) > 1.5 else float(center_x)
    cy = float(center_y) / (mat_h / 2.0) if abs(float(center_y)) > 1.5 else float(center_y)
    eff_feather = min(1.0, float(feather) / 100.0) if float(feather) > 1.0 else max(0.0, min(1.0, float(feather)))
    eff_round = min(1.0, float(round_corner) / 100.0) if float(round_corner) > 1.0 else max(0.0, min(1.0, float(round_corner)))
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
        round_corner=eff_round,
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
    layer_id: str | None = None,
    rebound: bool = False,
    custom_handles: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Attach curved CapCut keyframes (Position/Scale/Rotation/Alpha/etc.) to any clip or layer."""
    if not points:
        raise ValueError("Keyframe points list cannot be empty.")
    canonical_prop = _normalize_property_type(property_type)
    clean_pts = [(int(t), float(v)) for t, v in points]
    eff_curve = curve_profile
    if (rebound or str(curve_profile).strip().lower() == "rebound") and len(clean_pts) == 2:
        clean_pts = build_rebound_overshoot_points(
            clean_pts[0][0], clean_pts[1][0], clean_pts[0][1], clean_pts[1][1]
        )
        eff_curve = "Quad Out"

    ops.save_snapshot(draft_dir, "before_set_keyframe")
    data = ops._load_draft_json(draft_dir)
    trk, seg = _resolve_segment_target(
        data, layer_id=layer_id, track_type=track_type, track_index=track_index, clip_index=clip_index
    )

    drop_props = {canonical_prop}
    if canonical_prop == "UNIFORM_SCALE":
        canonical_prop = "KFTypeScaleX"
        drop_props = {"KFTypeScaleX", "KFTypeScaleY"}
        seg["uniform_scale"] = {"on": True, "value": 1.0}
    elif canonical_prop == "KFTypeScaleY":
        seg["uniform_scale"] = {"on": False, "value": 1.0}

    existing = [k for k in seg.get("common_keyframes", []) if k.get("property_type") not in drop_props]
    existing.append(build_capcut_curved_kf_list(canonical_prop, clean_pts, eff_curve, custom_handles=custom_handles))
    seg["common_keyframes"] = existing

    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": seg.get("id", ""),
        "track_type": trk.get("type", track_type),
        "track_index": track_index,
        "track_name": trk.get("name", ""),
        "clip_index": clip_index,
        "property_type": canonical_prop,
        "points": len(clean_pts),
        "curve_profile": eff_curve,
    }


def _normalize_chroma_hex(color_hex: str) -> str:
    raw = str(color_hex or "#00FF00").strip()
    if not raw.startswith("#"):
        raw = "#" + raw
    hex_body = raw[1:]
    if len(hex_body) == 6:
        raw = "#" + hex_body + "FF"
    elif len(hex_body) == 3:
        raw = "#" + "".join(ch * 2 for ch in hex_body) + "FF"
    return raw.upper()


def set_segment_blend_mode(
    draft_dir: Path,
    blend_mode: str = "screen",
    *,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
    clip_index: int = 0,
) -> dict[str, Any]:
    """Attach native CapCut MixMode blend (Screen, Multiply, Overlay, Soft Light, etc.) to any video/overlay clip."""
    mode_enum = catalog.resolve_mix_mode(blend_mode)
    mix_obj = MixMode(mode_enum.value)

    ops.save_snapshot(draft_dir, "before_set_blend_mode")
    data = ops._load_draft_json(draft_dir)
    trk, seg = _resolve_segment_target(
        data, layer_id=layer_id, track_type=track_type, track_index=track_index, clip_index=clip_index
    )
    mats = data.setdefault("materials", {})
    existing_mix_ids = {
        str(m.get("id")) for m in (mats.get("mix_modes") or []) if isinstance(m, dict) and m.get("id")
    }
    refs = [r for r in (seg.get("extra_material_refs") or []) if str(r) not in existing_mix_ids]
    refs.append(mix_obj.global_id)
    seg["extra_material_refs"] = refs
    mats.setdefault("mix_modes", []).append(mix_obj.export_json())

    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": seg.get("id", ""),
        "blend_mode": mode_enum.name,
        "mix_mode_id": mix_obj.global_id,
        "track": trk.get("name", ""),
    }


def set_segment_chroma_key(
    draft_dir: Path,
    color_hex: str = "#00FF00",
    *,
    intensity: float = 25.0,
    shadow: float = 0.0,
    edge_smooth: float = 5.0,
    spill: float = 10.0,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
    clip_index: int = 0,
) -> dict[str, Any]:
    """Attach native CapCut GPU Chroma Key shader tag (materials.chromas) onto a video/overlay clip."""
    def _unit(v: float) -> float:
        return max(0.0, min(1.0, float(v) / 100.0 if float(v) > 1.0 else float(v)))

    rgba_hex = _normalize_chroma_hex(color_hex)
    chroma_obj = Chroma(rgba_hex, _unit(intensity), _unit(shadow), _unit(edge_smooth), _unit(spill))

    ops.save_snapshot(draft_dir, "before_chroma_key")
    data = ops._load_draft_json(draft_dir)
    trk, seg = _resolve_segment_target(
        data, layer_id=layer_id, track_type=track_type, track_index=track_index, clip_index=clip_index
    )
    mats = data.setdefault("materials", {})
    existing_chroma_ids = {
        str(c.get("id")) for c in (mats.get("chromas") or []) if isinstance(c, dict) and c.get("id")
    }
    refs = [r for r in (seg.get("extra_material_refs") or []) if str(r) not in existing_chroma_ids]
    refs.append(chroma_obj.global_id)
    seg["extra_material_refs"] = refs
    mats.setdefault("chromas", []).append(chroma_obj.export_json())

    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": seg.get("id", ""),
        "chroma_id": chroma_obj.global_id,
        "color": rgba_hex,
        "track": trk.get("name", ""),
    }


def duplicate_layer(
    draft_dir: Path,
    *,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
    clip_index: int = 0,
    time_offset_sec: float = 0.0,
    pos_x: float | None = None,
    pos_y: float | None = None,
    alpha: float | None = None,
    render_index_offset: int = 10,
) -> dict[str, Any]:
    """Deep-clone a video/overlay/text segment with fresh UUIDs, keyframes, and non-overlapping track."""
    ops.save_snapshot(draft_dir, "before_duplicate_layer")
    data = ops._load_draft_json(draft_dir)
    src_trk, src_seg = _resolve_segment_target(
        data, layer_id=layer_id, track_type=track_type, track_index=track_index, clip_index=clip_index
    )
    mats = data.setdefault("materials", {})

    new_seg = copy.deepcopy(src_seg)
    new_seg["id"] = uuid.uuid4().hex.upper()
    new_seg["render_index"] = int(src_seg.get("render_index", 14000)) + int(render_index_offset)

    # Shift timerange cleanly
    tgt_tr = new_seg.setdefault("target_timerange", {"start": 0, "duration": 1_000_000})
    shift_us = int(round(float(time_offset_sec) * 1_000_000))
    tgt_tr["start"] = max(0, int(tgt_tr.get("start", 0)) + shift_us)
    dur_us = max(40_000, int(tgt_tr.get("duration", 1_000_000)))

    # Clone transform/alpha overrides if specified
    clip_cfg = new_seg.setdefault("clip", {})
    tf = clip_cfg.setdefault("transform", {"x": 0.0, "y": 0.0})
    if pos_x is not None:
        tf["x"] = float(pos_x)
    if pos_y is not None:
        tf["y"] = float(pos_y)
    if alpha is not None:
        clip_cfg["alpha"] = max(0.0, min(1.0, float(alpha)))

    # Re-key common_keyframes UUIDs so CapCut never collides them
    for kf_track in new_seg.get("common_keyframes") or []:
        if isinstance(kf_track, dict):
            kf_track["id"] = uuid.uuid4().hex.upper()
            for kf_pt in kf_track.get("keyframe_list") or []:
                if isinstance(kf_pt, dict):
                    kf_pt["id"] = uuid.uuid4().hex.upper()

    # Clone extra_material_refs (speed, mix_mode, chroma, mask, animations) cleanly
    new_refs: list[str] = []
    clone_buckets = ("speeds", "mix_modes", "chromas", "masks", "common_mask", "material_animations", "hsl")
    for ref in src_seg.get("extra_material_refs") or []:
        ref_str = str(ref)
        cloned_id = None
        for bname in clone_buckets:
            blist = mats.get(bname)
            if not isinstance(blist, list):
                continue
            hit = next((m for m in blist if isinstance(m, dict) and str(m.get("id")) == ref_str), None)
            if hit is not None:
                if cloned_id is None:
                    cloned_id = uuid.uuid4().hex.upper()
                dup_m = copy.deepcopy(hit)
                dup_m["id"] = cloned_id
                blist.append(dup_m)
        new_refs.append(cloned_id if cloned_id is not None else ref_str)
    new_seg["extra_material_refs"] = new_refs

    # Clone text material if it's a text segment so edits to clone don't edit original text
    if src_trk.get("type") == "text":
        t_list = mats.get("texts") or []
        src_tmat = next((t for t in t_list if isinstance(t, dict) and str(t.get("id")) == str(src_seg.get("material_id"))), None)
        if src_tmat is not None:
            new_tmat = copy.deepcopy(src_tmat)
            new_tmat["id"] = uuid.uuid4().hex.upper()
            t_list.append(new_tmat)
            new_seg["material_id"] = new_tmat["id"]

    dest_trk = ops._allocate_non_overlapping_track(
        data,
        track_type=str(src_trk.get("type") or "video"),
        base_name=(str(src_trk.get("name") or "studio_dup") + "_dup"),
        start_us=int(tgt_tr["start"]),
        dur_us=dur_us,
        flag=int(src_trk.get("flag", 0)),
    )
    dest_trk["segments"].append(new_seg)
    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": new_seg["id"],
        "source_layer_id": src_seg.get("id", ""),
        "track_type": dest_trk.get("type"),
        "track": dest_trk.get("name", ""),
        "start_sec": round(int(tgt_tr["start"]) / 1_000_000.0, 3),
        "end_sec": round((int(tgt_tr["start"]) + dur_us) / 1_000_000.0, 3),
    }


def create_compound_clip(
    draft_dir: Path,
    layer_ids: list[str],
    *,
    name: str = "Studio Compound",
    render_index: int = 14400,
    track_name: str = "studio_compounds",
) -> dict[str, Any]:
    """Group multiple overlay/text layers into a native CapCut Compound Clip (materials.drafts)."""
    wanted = [str(x).strip() for x in (layer_ids or []) if str(x).strip()]
    if not wanted:
        raise ValueError("create_compound_clip requires at least one layer_id.")

    ops.save_snapshot(draft_dir, "before_create_compound")
    data = ops._load_draft_json(draft_dir)
    info = ops.get_primary_video_info(draft_dir)
    cw = int(info.get("canvas_width") or 1080)
    ch = int(info.get("canvas_height") or 1920)
    mats = data.setdefault("materials", {})

    extracted_by_track: list[tuple[dict[str, Any], dict[str, Any]]] = []
    wanted_set = set(wanted)
    for trk in data.get("tracks") or []:
        rem_segs: list[dict[str, Any]] = []
        for seg in trk.get("segments") or []:
            if str(seg.get("id") or "") in wanted_set:
                extracted_by_track.append((trk, copy.deepcopy(seg)))
            else:
                rem_segs.append(seg)
        trk["segments"] = rem_segs

    if not extracted_by_track:
        raise KeyError(f"None of layer_ids={wanted!r} were found in draft tracks.")

    min_start = min(int((s.get("target_timerange") or {}).get("start", 0)) for _t, s in extracted_by_track)
    max_end = max(
        int((s.get("target_timerange") or {}).get("start", 0)) + int((s.get("target_timerange") or {}).get("duration", 0))
        for _t, s in extracted_by_track
    )
    span_us = max(150_000, max_end - min_start)

    # Re-time extracted segments relative to compound local origin (0)
    sub_tracks_map: dict[str, dict[str, Any]] = {}
    used_sub_ids: set[str] = set()
    for src_trk, seg_cp in extracted_by_track:
        tr = seg_cp.setdefault("target_timerange", {"start": 0, "duration": span_us})
        tr["start"] = max(0, int(tr.get("start", 0)) - min_start)
        if seg_cp.get("material_id"):
            used_sub_ids.add(str(seg_cp["material_id"]))
        for r in seg_cp.get("extra_material_refs") or []:
            used_sub_ids.add(str(r))
        tkey = str(src_trk.get("id") or uuid.uuid4().hex)
        if tkey not in sub_tracks_map:
            sub_tracks_map[tkey] = {
                "attribute": int(src_trk.get("attribute", 0)),
                "flag": int(src_trk.get("flag", 0)),
                "id": uuid.uuid4().hex.upper(),
                "is_default_name": False,
                "name": str(src_trk.get("name") or ""),
                "segments": [],
                "type": str(src_trk.get("type") or "video"),
            }
        sub_tracks_map[tkey]["segments"].append(seg_cp)

    sub_mats: dict[str, Any] = {}
    for bname, items in mats.items():
        if not isinstance(items, list):
            continue
        sub_mats[bname] = [copy.deepcopy(m) for m in items if isinstance(m, dict) and str(m.get("id") or "") in used_sub_ids]

    sub_draft_id = uuid.uuid4().hex.upper()
    comb_id = uuid.uuid4().hex.upper()
    sub_draft_inner = {
        "id": uuid.uuid4().hex.upper(),
        "name": name,
        "duration": span_us,
        "fps": 30.0,
        "canvas_config": {"width": cw, "height": ch, "ratio": "original"},
        "tracks": list(sub_tracks_map.values()),
        "materials": sub_mats,
        "keyframe_graph_list": [],
        "keyframes": {"adjusts": [], "audios": [], "effects": [], "filters": [], "handwrites": [], "stickers": [], "texts": [], "videos": []},
        "type": "",
    }
    mats.setdefault("drafts", []).append({
        "id": sub_draft_id,
        "type": "combination",
        "name": name,
        "category_id": "",
        "category_name": "",
        "formula_id": "",
        "combination_id": comb_id,
        "combination_type": "none",
        "aimusic_mv_template_info": None,
        "precompile_combination": False,
        "draft": sub_draft_inner,
    })

    # Proxy VideoMaterial & parent VideoSegment linking sub_draft_id first in extra_material_refs
    vid_mat_id = uuid.uuid4().hex.upper()
    mats.setdefault("videos", []).append({
        "id": vid_mat_id,
        "type": "video",
        "material_name": name,
        "path": "",
        "duration": span_us,
        "width": cw,
        "height": ch,
        "extra_type_option": 2,
    })
    spd_obj = Speed(1.0)
    mats.setdefault("speeds", []).append(spd_obj.export_json())

    parent_seg = {
        "id": uuid.uuid4().hex.upper(),
        "material_id": vid_mat_id,
        "target_timerange": {"start": min_start, "duration": span_us},
        "source_timerange": {"start": 0, "duration": span_us},
        "extra_material_refs": [sub_draft_id, spd_obj.global_id],
        "common_keyframes": [],
        "render_index": int(render_index),
        "speed": 1.0,
        "volume": 1.0,
        "visible": True,
        "clip": {
            "alpha": 1.0,
            "flip": {"horizontal": False, "vertical": False},
            "rotation": 0.0,
            "scale": {"x": 1.0, "y": 1.0},
            "transform": {"x": 0.0, "y": 0.0},
        },
        "uniform_scale": {"on": True, "value": 1.0},
    }
    # Drop empty parent tracks left behind by grouping
    data["tracks"] = [t for t in (data.get("tracks") or []) if t.get("segments") or t.get("is_default_name")]
    comp_trk = ops._allocate_non_overlapping_track(
        data, track_type="video", base_name=track_name, start_us=min_start, dur_us=span_us, flag=2
    )
    comp_trk["segments"].append(parent_seg)
    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": parent_seg["id"],
        "compound_draft_id": sub_draft_id,
        "material_id": vid_mat_id,
        "children_count": len(extracted_by_track),
        "track": comp_trk.get("name", track_name),
        "start_sec": round(min_start / 1_000_000.0, 3),
        "end_sec": round((min_start + span_us) / 1_000_000.0, 3),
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


def _resolve_step_layer_ref(raw_ref: Any, ctx: dict[str, Any] | None) -> str | None:
    if not raw_ref:
        return None
    s = str(raw_ref).strip()
    if ctx is not None:
        if s == "$prev":
            return ctx.get("last_layer_id")
        if s.startswith("$"):
            return (ctx.get("layers") or {}).get(s[1:]) or s
    return s


def _dispatch_recipe_step(
    draft_dir: Path,
    step: dict[str, Any],
    default_dur_sec: float,
    ctx: dict[str, Any] | None = None,
) -> dict[str, Any]:
    action = str(step.get("action") or "").strip().lower()
    if not action:
        raise ValueError("Recipe step missing 'action' field.")
    resolved_lid = _resolve_step_layer_ref(step.get("layer_id"), ctx)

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
            round_corner=float(step.get("round_corner", 0.0)),
            layer_id=resolved_lid,
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
        )

    if action in ("add_image_overlay", "add_overlay_image", "add_image_layer"):
        img_path = step.get("image_path") or step.get("path")
        if not img_path:
            raise ValueError(f"{action} requires 'image_path'.")
        start = float(step.get("start_sec", 0.0))
        end = float(step.get("end_sec", start + 3.0))
        return ops.add_overlay_image_to_draft(
            draft_dir,
            Path(img_path),
            start,
            end,
            pos_x=float(step.get("pos_x", 0.0)),
            pos_y=float(step.get("pos_y", 0.28 if action != "add_image_layer" else 0.0)),
            scale=float(step.get("scale", 0.62 if action != "add_image_layer" else 1.0)),
            scale_x=float(step["scale_x"]) if step.get("scale_x") is not None else None,
            scale_y=float(step["scale_y"]) if step.get("scale_y") is not None else None,
            rotation=float(step.get("rotation", 0.0)),
            alpha=float(step.get("alpha", 1.0)),
            flip_horizontal=bool(step.get("flip_horizontal", False)),
            flip_vertical=bool(step.get("flip_vertical", False)),
            native_intro=step.get("native_intro"),
            native_outro=step.get("native_outro"),
            render_index=int(step.get("render_index", 14200)),
            track_name=str(step.get("track_name", "studio_image_overlays")),
            replace_track=bool(step.get("replace_track", False)),
        )

    if action == "add_shape":
        shape_out = ops.ROOT / "output" / Path(draft_dir).name / "shapes"
        png_p = shapes.render_shape_png(
            shape_out,
            shape=str(step.get("shape", "rounded_rect")),
            width=int(step.get("width", 512)),
            height=int(step.get("height", 512)),
            fill_hex=step.get("fill_hex", "#FFFFFF"),
            fill_alpha=float(step.get("fill_alpha", 1.0)),
            stroke_hex=step.get("stroke_hex"),
            stroke_width=int(step.get("stroke_width", 8)),
            corner_radius=int(step.get("corner_radius", 44)),
            progress_deg=float(step.get("progress_deg", 360.0)),
            sides=int(step.get("sides", 6)),
            shadow_alpha=float(step.get("shadow_alpha", 0.0)),
            shadow_blur=float(step.get("shadow_blur", 16.0)),
            dashed=bool(step.get("dashed", False)),
        )
        start = float(step.get("start_sec", 0.0))
        end = float(step.get("end_sec", default_dur_sec if default_dur_sec > start else start + 2.5))
        return ops.add_overlay_image_to_draft(
            draft_dir,
            png_p,
            start,
            end,
            pos_x=float(step.get("pos_x", 0.0)),
            pos_y=float(step.get("pos_y", 0.0)),
            scale=float(step.get("scale", 0.65)),
            rotation=float(step.get("rotation", 0.0)),
            alpha=float(step.get("alpha", 1.0)),
            native_intro=step.get("native_intro"),
            native_outro=step.get("native_outro"),
            render_index=int(step.get("render_index", 14250)),
            track_name=str(step.get("track_name", "studio_shapes")),
        )

    if action == "add_text":
        txt_val = step.get("text")
        if not txt_val:
            raise ValueError("add_text requires 'text'.")
        start = float(step.get("start_sec", 0.0))
        end = float(step.get("end_sec", default_dur_sec if default_dur_sec > start else start + 2.5))
        return ops.add_text_overlay_to_draft(
            draft_dir,
            str(txt_val),
            start,
            end,
            pos_x=float(step.get("pos_x", 0.0)),
            pos_y=float(step.get("pos_y", 0.0)),
            scale_x=float(step.get("scale_x", step.get("scale", 1.0))),
            scale_y=float(step.get("scale_y", step.get("scale", 1.0))),
            rotation=float(step.get("rotation", 0.0)),
            alpha=float(step.get("alpha", 1.0)),
            size=float(step.get("size", 10.0)),
            font_path=step.get("font_path"),
            color_hex=str(step.get("color_hex", "#FFFFFF")),
            border_hex=step.get("border_hex"),
            border_width=float(step.get("border_width", 45.0)),
            bg_hex=step.get("bg_hex"),
            shadow_alpha=float(step.get("shadow_alpha", 0.55)),
            glow_color_hex=step.get("glow_color_hex"),
            glow_diffuse=float(step.get("glow_diffuse", 48.0)),
            bold=bool(step.get("bold", True)),
            italic=bool(step.get("italic", False)),
            native_intro=step.get("native_intro"),
            native_outro=step.get("native_outro"),
            native_loop=step.get("native_loop"),
            render_index=int(step.get("render_index", 14900)),
            track_name=str(step.get("track_name", "studio_fx_text")),
        )

    if action == "set_blend_mode":
        bm = step.get("blend_mode") or step.get("mode") or "screen"
        return set_segment_blend_mode(
            draft_dir,
            str(bm),
            layer_id=resolved_lid,
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
            clip_index=int(step.get("clip_index", 0)),
        )

    if action == "set_chroma_key":
        return set_segment_chroma_key(
            draft_dir,
            str(step.get("color_hex", step.get("color", "#00FF00"))),
            intensity=float(step.get("intensity", 25.0)),
            shadow=float(step.get("shadow", 0.0)),
            edge_smooth=float(step.get("edge_smooth", 5.0)),
            spill=float(step.get("spill", 10.0)),
            layer_id=resolved_lid,
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
            clip_index=int(step.get("clip_index", 0)),
        )

    if action == "duplicate_layer":
        return duplicate_layer(
            draft_dir,
            layer_id=resolved_lid,
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
            clip_index=int(step.get("clip_index", 0)),
            time_offset_sec=float(step.get("time_offset_sec", 0.0)),
            pos_x=float(step["pos_x"]) if step.get("pos_x") is not None else None,
            pos_y=float(step["pos_y"]) if step.get("pos_y") is not None else None,
            alpha=float(step["alpha"]) if step.get("alpha") is not None else None,
            render_index_offset=int(step.get("render_index_offset", 10)),
        )

    if action == "create_compound":
        raw_ids = step.get("layer_ids") or []
        resolved_ids = [x for x in (_resolve_step_layer_ref(r, ctx) for r in raw_ids) if x]
        return create_compound_clip(
            draft_dir,
            resolved_ids,
            name=str(step.get("name", "Studio Compound")),
            render_index=int(step.get("render_index", 14400)),
            track_name=str(step.get("track_name", "studio_compounds")),
        )

    if action == "set_keyframe":
        prop = step.get("property_type") or step.get("property")
        pts = step.get("points")
        if not prop or not pts:
            raise ValueError("set_keyframe requires 'property_type' and 'points'.")
        ch = step.get("custom_handles")
        handles_t = (float(ch[0]), float(ch[1])) if isinstance(ch, (list, tuple)) and len(ch) >= 2 else None
        return set_clip_transform_keyframe(
            draft_dir,
            clip_index=int(step.get("clip_index", 0)),
            property_type=prop,
            points=[(int(p[0]), float(p[1])) for p in pts],
            curve_profile=str(step.get("curve_profile", "Ease In-Out")),
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
            layer_id=resolved_lid,
            rebound=bool(step.get("rebound", False)),
            custom_handles=handles_t,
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

    if action == "set_mask_keyframe":
        prop = step.get("property_type") or step.get("property") or "position_x"
        pts = step.get("points")
        if not pts:
            raise ValueError("set_mask_keyframe requires 'points'.")
        return set_mask_keyframe(
            draft_dir,
            property_type=str(prop),
            points=[(int(p[0]), float(p[1])) for p in pts],
            curve_profile=str(step.get("curve_profile", "Linear")),
            layer_id=resolved_lid,
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
            clip_index=int(step.get("clip_index", 0)),
        )

    if action == "set_speed_curve":
        return set_speed_curve(
            draft_dir,
            clip_index=int(step.get("clip_index", 0)),
            preset=str(step.get("preset", "Hero")),
            rates=step.get("rates"),
        )

    if action == "freeze_frame":
        return freeze_frame(
            draft_dir,
            at_sec=float(step.get("at_sec", step.get("start_sec", 0.5))),
            hold_sec=float(step.get("hold_sec", 1.2)),
            clip_index=int(step.get("clip_index", 0)),
        )

    if action == "reverse_clip":
        return reverse_clip(draft_dir, clip_index=int(step.get("clip_index", 0)))

    if action == "add_audio_track":
        ap = step.get("audio_path") or step.get("path")
        if not ap:
            raise ValueError("add_audio_track requires 'audio_path'.")
        return add_audio_track(
            draft_dir,
            Path(str(ap)),
            start_sec=float(step.get("start_sec", 0.0)),
            end_sec=float(step["end_sec"]) if step.get("end_sec") is not None else None,
            volume=float(step.get("volume", 0.65)),
            duck_speech=bool(step.get("duck_speech", True)),
            attach_beats=bool(step.get("attach_beats", True)),
        )

    if action in ("add_hsl", "add_hsl_adjustment"):
        return add_hsl_adjustment(
            draft_dir,
            color_hex=str(step.get("color_hex", "#E64444")),
            hue=int(step.get("hue", 0)),
            saturation=int(step.get("saturation", -100)),
            lightness=int(step.get("lightness", 0)),
            hsl_color_type=int(step.get("hsl_color_type", 1)),
            layer_id=resolved_lid,
            track_type=str(step.get("track_type", "video")),
            track_index=int(step.get("track_index", 0)),
            clip_index=int(step.get("clip_index", 0)),
        )

    if action == "track_object":
        return track_object_to_layer(
            draft_dir,
            layer_id=resolved_lid,
            init_x=float(step.get("init_x", 0.0)),
            init_y=float(step.get("init_y", 0.0)),
            offset_x=float(step.get("offset_x", 0.0)),
            offset_y=float(step.get("offset_y", 0.16)),
            sample_fps=float(step.get("sample_fps", 8.0)),
            track_type=str(step.get("track_type", "text")),
            track_index=int(step.get("track_index", 0)),
            clip_index=int(step.get("clip_index", 0)),
        )

    raise ValueError(f"Unsupported automation recipe action: {action!r}")


_MASK_KEYFRAME_MAP: dict[str, str] = {
    "position_x": "KFTypeCommonMaskPositionX",
    "pos_x": "KFTypeCommonMaskPositionX",
    "center_x": "KFTypeCommonMaskPositionX",
    "x": "KFTypeCommonMaskPositionX",
    "position_y": "KFTypeCommonMaskPositionY",
    "pos_y": "KFTypeCommonMaskPositionY",
    "center_y": "KFTypeCommonMaskPositionY",
    "y": "KFTypeCommonMaskPositionY",
    "rotation": "KFTypeCommonMaskRotation",
    "rot": "KFTypeCommonMaskRotation",
    "width": "KFTypeCommonMaskSizeWidth",
    "size_w": "KFTypeCommonMaskSizeWidth",
    "size": "KFTypeCommonMaskSizeWidth",
    "height": "KFTypeCommonMaskSizeHeight",
    "size_h": "KFTypeCommonMaskSizeHeight",
    "feather": "KFTypeCommonMaskFeather",
    "round_corner": "KFTypeCommonMaskRoundCorner",
    "expansion": "KFTypeCommonMaskExpansion",
}


def set_mask_keyframe(
    draft_dir: Path,
    property_type: str,
    points: list[tuple[int, float]],
    curve_profile: str = "Linear",
    *,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
    clip_index: int = 0,
) -> dict[str, Any]:
    """Attach animated CapCut 9.9 CommonMask keyframes (Center/Size/Rotation/Feather/RoundCorner)."""
    if not points:
        raise ValueError("set_mask_keyframe points cannot be empty.")
    raw = str(property_type or "").strip()
    canonical = raw if raw.startswith("KFType") else _MASK_KEYFRAME_MAP.get(raw.lower(), "")
    if not canonical:
        raise ValueError(f"Unsupported mask keyframe property: {property_type!r}")

    ops.save_snapshot(draft_dir, "before_set_mask_keyframe")
    data = ops._load_draft_json(draft_dir)
    info = ops.get_primary_video_info(draft_dir)
    if layer_id:
        trk, seg = _resolve_segment_target(data, layer_id=layer_id)
    elif track_type == "video" and track_index == 0:
        trk = data["tracks"][info["track_index"]]
        seg = trk["segments"][clip_index]
    else:
        trk, seg = _resolve_segment_target(data, track_type=track_type, track_index=track_index, clip_index=clip_index)

    mats = data.get("materials") or {}
    mask_ids = {str(m.get("id")) for m in (mats.get("common_mask") or []) + (mats.get("masks") or []) if isinstance(m, dict) and m.get("id")}
    attached_mask_id = next((str(r) for r in (seg.get("extra_material_refs") or []) if str(r) in mask_ids), "")
    if not attached_mask_id:
        raise ValueError("Target segment has no Mask attached; call add_mask before set_mask_keyframe.")

    clean_pts = [(int(t), float(v)) for t, v in points]
    kf_entry = build_capcut_curved_kf_list(canonical, clean_pts, curve_profile)
    kf_entry["material_id"] = attached_mask_id

    existing = [
        k for k in (seg.get("common_keyframes") or [])
        if not (isinstance(k, dict) and k.get("property_type") == canonical and k.get("material_id") == attached_mask_id)
    ]
    existing.append(kf_entry)
    seg["common_keyframes"] = existing
    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": seg.get("id", ""),
        "mask_id": attached_mask_id,
        "property_type": canonical,
        "points": len(clean_pts),
        "track": trk.get("name", ""),
    }


SPEED_CURVE_PRESETS: dict[str, list[float]] = {
    "hero": [2.2, 1.4, 0.45, 0.45, 1.5, 2.2],
    "bullet": [0.65, 2.8, 2.8, 0.55, 1.0],
    "montage": [0.55, 1.3, 2.4, 2.4, 0.65],
    "flash in": [2.6, 2.0, 0.85, 1.0],
    "jump cut": [2.4, 0.75, 2.4, 0.75],
}


def set_speed_curve(
    draft_dir: Path,
    clip_index: int = 0,
    preset: str = "Hero",
    *,
    rates: list[float] | None = None,
) -> dict[str, Any]:
    """Apply a smooth velocity ramp by subdividing clip_index into stepped native Speed slices."""
    use_rates = [max(0.2, min(8.0, float(r))) for r in (rates or SPEED_CURVE_PRESETS.get(str(preset).strip().lower(), SPEED_CURVE_PRESETS["hero"]))]
    info = ops.get_primary_video_info(draft_dir)
    ops.save_snapshot(draft_dir, "before_speed_curve")
    data = ops._load_draft_json(draft_dir)
    segs = data["tracks"][info["track_index"]]["segments"]
    if clip_index < 0 or clip_index >= len(segs):
        raise IndexError(f"clip_index {clip_index} out of range (clips={len(segs)}).")

    base_seg = segs[clip_index]
    src_tr = base_seg.get("source_timerange") or base_seg.get("target_timerange") or {}
    tgt_tr = base_seg.get("target_timerange") or {}
    s0 = int(src_tr.get("start", 0))
    sdur = int(src_tr.get("duration") or tgt_tr.get("duration") or 0)
    old_tgt_dur = int(tgt_tr.get("duration") or sdur)
    t_cursor = int(tgt_tr.get("start", 0))
    if sdur < 120_000:
        raise ValueError("Clip too short to subdivide into a speed curve.")

    mats = data.setdefault("materials", {})
    speed_ids = {str(s.get("id")) for s in (mats.get("speeds") or []) if isinstance(s, dict) and s.get("id")}
    n = len(use_rates)
    slice_src = sdur // n
    new_segs: list[dict[str, Any]] = []
    cur_src = s0
    total_new_tgt = 0

    for idx, rate in enumerate(use_rates):
        this_src_dur = (sdur - (cur_src - s0)) if idx == n - 1 else slice_src
        this_tgt_dur = max(40_000, int(round(this_src_dur / rate)))
        seg_cp = copy.deepcopy(base_seg)
        seg_cp["id"] = uuid.uuid4().hex.upper()
        seg_cp["source_timerange"] = {"start": cur_src, "duration": this_src_dur}
        seg_cp["target_timerange"] = {"start": t_cursor, "duration": this_tgt_dur}
        seg_cp["speed"] = rate
        spd_obj = Speed(rate)
        mats.setdefault("speeds", []).append(spd_obj.export_json())
        refs = [r for r in (seg_cp.get("extra_material_refs") or []) if str(r) not in speed_ids]
        refs.append(spd_obj.global_id)
        seg_cp["extra_material_refs"] = refs
        new_segs.append(seg_cp)
        cur_src += this_src_dur
        t_cursor += this_tgt_dur
        total_new_tgt += this_tgt_dur

    delta = total_new_tgt - old_tgt_dur
    for nxt in segs[clip_index + 1 :]:
        ntr = nxt.get("target_timerange")
        if isinstance(ntr, dict) and "start" in ntr:
            ntr["start"] = max(0, int(ntr["start"]) + delta)

    data["tracks"][info["track_index"]]["segments"] = segs[:clip_index] + new_segs + segs[clip_index + 1 :]
    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {
        "preset": preset,
        "sub_segments": len(new_segs),
        "old_duration_sec": round(old_tgt_dur / 1_000_000.0, 3),
        "new_duration_sec": round(total_new_tgt / 1_000_000.0, 3),
    }


def freeze_frame(
    draft_dir: Path,
    at_sec: float = 0.5,
    hold_sec: float = 1.2,
    *,
    clip_index: int = 0,
) -> dict[str, Any]:
    """Capture a crisp frame PNG at ``at_sec`` and insert a freeze-frame hold overlay + optional pause cut."""
    import frame_server as fserv
    from PIL import Image

    info = ops.get_primary_video_info(draft_dir)
    media = info.get("media_path")
    if not media or not Path(media).exists():
        raise FileNotFoundError(f"Primary draft media not found: {media}")

    t_freeze = max(0.0, float(at_sec))
    hold = max(0.2, float(hold_sec))
    segs = info.get("segments") or []
    src_sec = t_freeze
    for seg in segs:
        tr = seg.get("target_timerange") or {}
        sr = seg.get("source_timerange") or tr
        tl0 = int(tr.get("start", 0)) / 1_000_000.0
        td = int(tr.get("duration", 0)) / 1_000_000.0
        if tl0 <= t_freeze <= tl0 + td:
            spd = (int(sr.get("duration", 0)) / 1_000_000.0) / max(0.01, td)
            src_sec = max(0.0, int(sr.get("start", 0)) / 1_000_000.0 + (t_freeze - tl0) * spd)
            break

    srv = fserv.FrameServer(Path(media), max_cache_frames=16)
    try:
        rgb, _ = srv.get_frame(src_sec)
    finally:
        srv.close()

    freeze_dir = ops.ROOT / "output" / Path(draft_dir).name / "freeze_frames"
    freeze_dir.mkdir(parents=True, exist_ok=True)
    png_p = freeze_dir / f"freeze_{int(round(t_freeze * 1000))}.png"
    Image.fromarray(rgb).save(png_p, format="PNG")
    res = ops.add_overlay_image_to_draft(
        draft_dir,
        png_p,
        t_freeze,
        t_freeze + hold,
        pos_x=0.0,
        pos_y=0.0,
        scale=1.0,
        render_index=14180,
        track_name="studio_freeze_frames",
    )
    res["freeze_at_sec"] = round(t_freeze, 3)
    res["hold_sec"] = round(hold, 3)
    return res


def reverse_clip(draft_dir: Path, clip_index: int = 0) -> dict[str, Any]:
    """Render cached reversed MP4 via FFmpeg (-vf reverse) and bind it onto primary clip ``clip_index``."""
    info = ops.get_primary_video_info(draft_dir)
    segs = info.get("segments") or []
    if clip_index < 0 or clip_index >= len(segs):
        raise IndexError(f"clip_index {clip_index} out of range (clips={len(segs)}).")

    media = info.get("media_path")
    if not media or not Path(media).exists():
        raise FileNotFoundError(f"Primary video missing for reverse_clip: {media}")
    src_p = Path(media)
    st = src_p.stat()
    hkey = hashlib.sha1(f"{src_p.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode("utf-8")).hexdigest()[:12]
    rev_dir = ops.ROOT / "output" / Path(draft_dir).name / "reversed"
    rev_dir.mkdir(parents=True, exist_ok=True)
    rev_mp4 = rev_dir / f"{src_p.stem}_{hkey}_rev.mp4"

    if not rev_mp4.exists() or rev_mp4.stat().st_size < 1024:
        tmp_mp4 = rev_mp4.with_name(f".{rev_mp4.stem}.tmp.mp4")
        proc = subprocess.run(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src_p),
                "-vf", "reverse", "-af", "areverse",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", str(tmp_mp4),
            ],
            capture_output=True,
            text=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
        if proc.returncode != 0 or not tmp_mp4.exists():
            # Fallback if video has no audio stream
            proc2 = subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(src_p),
                    "-vf", "reverse", "-an",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    str(tmp_mp4),
                ],
                capture_output=True,
                text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=False,
            )
            if proc2.returncode != 0 or not tmp_mp4.exists():
                raise RuntimeError(f"reverse_clip failed:\n{proc2.stderr or proc.stderr}")
        os.replace(tmp_mp4, rev_mp4)

    ops.save_snapshot(draft_dir, "before_reverse_clip")
    data = ops._load_draft_json(draft_dir)
    v_trk = data["tracks"][info["track_index"]]
    seg = v_trk["segments"][clip_index]
    vmat = cc.VideoMaterial(str(rev_mp4))
    data.setdefault("materials", {}).setdefault("videos", []).append(vmat.export_json())
    seg["material_id"] = vmat.material_id
    ops._gc_unreferenced_materials(data)
    ops._save_draft_json(draft_dir, data)
    return {"clip_index": clip_index, "reversed_path": str(rev_mp4), "material_id": vmat.material_id}


def add_audio_track(
    draft_dir: Path,
    audio_path: Path,
    *,
    start_sec: float = 0.0,
    end_sec: float | None = None,
    volume: float = 0.65,
    duck_speech: bool = True,
    attach_beats: bool = True,
    track_name: str = "studio_music_bed",
) -> dict[str, Any]:
    """Attach music/voice audio track with speech-aware volume ducking keyframes & CapCut beat markers."""
    ap = Path(audio_path)
    if not ap.exists():
        raise FileNotFoundError(f"Audio file not found: {ap}")

    info = ops.get_primary_video_info(draft_dir)
    tl_dur = max(0.5, float(info.get("duration_sec") or 5.0))
    s0 = max(0.0, float(start_sec))
    e0 = min(tl_dur, float(end_sec)) if end_sec is not None else tl_dur
    dur_s = max(0.2, e0 - s0)
    s_us = int(round(s0 * 1_000_000))
    d_us = int(round(dur_s * 1_000_000))

    ops.save_snapshot(draft_dir, "before_add_audio_track")
    data = ops._load_draft_json(draft_dir)
    mats = data.setdefault("materials", {})

    amat = cc.AudioMaterial(str(ap))
    max_avail_us = max(40_000, int(amat.duration))
    eff_d_us = min(d_us, max_avail_us)
    aseg = cc.AudioSegment(amat, cc.trange(s_us, eff_d_us), source_timerange=cc.trange(0, eff_d_us), volume=float(volume))
    mats.setdefault("audios", []).append(amat.export_json())
    mats.setdefault("speeds", []).append(aseg.speed.export_json())
    seg_json = aseg.export_json()

    # Optional speech-ducking keyframes (KFTypeVolume)
    speech_wins: list[tuple[float, float]] = []
    if duck_speech:
        try:
            speech_wins = ops._speech_intervals_for_draft(draft_dir)
        except Exception:
            speech_wins = []
    if speech_wins:
        vpts: list[tuple[int, float]] = [(0, float(volume))]
        duck_v = round(max(0.08, float(volume) * 0.35), 3)
        for ws, we in speech_wins:
            if we <= s0 or ws >= s0 + dur_s:
                continue
            ls_us = max(40_000, int(round((max(s0, ws) - s0) * 1_000_000)))
            le_us = min(eff_d_us - 40_000, int(round((min(s0 + dur_s, we) - s0) * 1_000_000)))
            if le_us > ls_us + 80_000 and ls_us > vpts[-1][0] + 40_000:
                vpts.append((ls_us - 35_000, float(volume)))
                vpts.append((ls_us + 25_000, duck_v))
                vpts.append((le_us - 25_000, duck_v))
                vpts.append((le_us + 35_000, float(volume)))
        if len(vpts) >= 2:
            seg_json["common_keyframes"] = [build_capcut_curved_kf_list("KFTypeVolume", vpts, "Ease In-Out")]

    beat_count = 0
    if attach_beats:
        try:
            import reference_analyzer as ref_ana
            beats_s = ref_ana._detect_audio_transients(ap, max_sec=min(60.0, dur_s))
            beat_id = uuid.uuid4().hex.upper()
            mats.setdefault("beats", []).append({
                "id": beat_id,
                "type": "beats",
                "enable_ai_beats": False,
                "gear": 404,
                "gear_count": 0,
                "mode": 404,
                "user_beats": [{"time_us": int(round(b * 1_000_000)), "type": 1} for b in beats_s],
                "user_delete_ai_beats": None,
                "ai_beats": {"melody_url": "", "melody_path": "", "beats_url": "", "beats_path": "", "melody_percents": [0.0], "beat_speed_infos": []},
            })
            seg_json.setdefault("extra_material_refs", []).append(beat_id)
            beat_count = len(beats_s)
        except Exception:
            beat_count = 0

    trk = ops._allocate_non_overlapping_track(
        data, track_type="audio", base_name=track_name, start_us=s_us, dur_us=eff_d_us, flag=0
    )
    trk["segments"].append(seg_json)
    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": seg_json["id"],
        "audio": ap.name,
        "track": trk["name"],
        "beats_detected": beat_count,
        "duck_windows": len(speech_wins),
    }


def add_hsl_adjustment(
    draft_dir: Path,
    *,
    color_hex: str = "#E64444",
    hue: int = 0,
    saturation: int = -100,
    lightness: int = 0,
    hsl_color_type: int = 1,
    layer_id: str | None = None,
    track_type: str = "video",
    track_index: int = 0,
    clip_index: int = 0,
) -> dict[str, Any]:
    """Attach native CapCut 9.9 HSL adjustment entry (materials.hsl[], verified against draft 1204)."""
    ops.save_snapshot(draft_dir, "before_add_hsl")
    data = ops._load_draft_json(draft_dir)
    info = ops.get_primary_video_info(draft_dir)
    if layer_id:
        trk, seg = _resolve_segment_target(data, layer_id=layer_id)
    elif track_type == "video" and track_index == 0:
        trk = data["tracks"][info["track_index"]]
        seg = trk["segments"][clip_index]
    else:
        trk, seg = _resolve_segment_target(data, track_type=track_type, track_index=track_index, clip_index=clip_index)

    # Locate CapCut local HSL resource bundle when installed on this Windows PC
    hsl_res_path = ""
    cache_root = Path(os.environ.get("LOCALAPPDATA", "")) / "CapCut" / "User Data" / "Cache" / "effect"
    cache_eff = cache_root / "7501974767453474064" / "6821a294141131e7c561ff73480449f7"
    if cache_eff.exists():
        hsl_res_path = str(cache_eff).replace("\\", "/")
    elif cache_root.exists():
        for cand in sorted(cache_root.glob("*/*")):
            if cand.is_dir() and any(cand.glob("*")):
                hsl_res_path = str(cand).replace("\\", "/")
                break

    hsl_id = uuid.uuid4().hex.upper()
    c_hex = str(color_hex or "#E64444").strip().lstrip("#")
    if len(c_hex) == 6:
        c_hex = f"#FF{c_hex.upper()}"
    else:
        c_hex = "#" + c_hex.upper()

    hsl_obj: dict[str, Any] = {
        "id": hsl_id,
        "constant_material_id": uuid.uuid4().hex.upper(),
        "hsl_color_type": int(hsl_color_type),
        "hue": int(hue),
        "saturation": int(saturation),
        "lightness": int(lightness),
        "interacting": True,
        "version": "1",
        "path": hsl_res_path,
        "lumi_hub_path": (hsl_res_path + "/lumi_hub_path") if hsl_res_path else "",
        "type": "hsl",
        "custom_color": c_hex,
        "resource_id": "",
        "source_platform": 0,
    }
    data.setdefault("materials", {}).setdefault("hsl", []).append(hsl_obj)
    seg.setdefault("extra_material_refs", []).append(hsl_id)
    ops._save_draft_json(draft_dir, data)
    return {
        "layer_id": seg.get("id", ""),
        "hsl_id": hsl_id,
        "hsl_color_type": int(hsl_color_type),
        "hue": int(hue),
        "saturation": int(saturation),
        "lightness": int(lightness),
        "track": trk.get("name", ""),
    }


def track_object_to_layer(
    draft_dir: Path,
    *,
    layer_id: str | None = None,
    init_x: float = 0.0,
    init_y: float = 0.0,
    offset_x: float = 0.0,
    offset_y: float = 0.16,
    sample_fps: float = 8.0,
    track_type: str = "text",
    track_index: int = 0,
    clip_index: int = 0,
) -> dict[str, Any]:
    """Track an arbitrary object ROI across a layer's time window and write follow PosX/PosY keyframes."""
    info = ops.get_primary_video_info(draft_dir)
    media = info.get("media_path")
    if not media or not Path(media).exists():
        raise FileNotFoundError(f"Primary video missing for object tracking: {media}")

    data = ops._load_draft_json(draft_dir)
    trk, seg = _resolve_segment_target(
        data, layer_id=layer_id, track_type=track_type, track_index=track_index, clip_index=clip_index
    )
    tr = seg.get("target_timerange") or {}
    s_us = int(tr.get("start", 0))
    d_us = max(100_000, int(tr.get("duration", 1_000_000)))
    s_sec = s_us / 1_000_000.0
    e_sec = (s_us + d_us) / 1_000_000.0

    pts = bt.track_object_roi(
        Path(media),
        info.get("segments") or [],
        start_sec=s_sec,
        end_sec=e_sec,
        init_norm_xy=(float(init_x), float(init_y)),
        sample_fps=float(sample_fps),
    )
    kfs = bt.build_roi_follow_kfs(pts, s_sec, d_us, offset_x=offset_x, offset_y=offset_y)
    if not kfs:
        return {"layer_id": seg.get("id", ""), "tracked_samples": len(pts), "keyframes_added": 0}

    ops.save_snapshot(draft_dir, "before_track_object")
    data2 = ops._load_draft_json(draft_dir)
    trk2, seg2 = _resolve_segment_target(
        data2, layer_id=str(seg.get("id")), track_type=track_type, track_index=track_index, clip_index=clip_index
    )
    existing = [k for k in (seg2.get("common_keyframes") or []) if k.get("property_type") not in ("KFTypePositionX", "KFTypePositionY")]
    existing.extend(kfs)
    seg2["common_keyframes"] = existing
    ops._save_draft_json(draft_dir, data2)
    return {
        "layer_id": seg2.get("id", ""),
        "track": trk2.get("name", ""),
        "tracked_samples": len(pts),
        "keyframes_added": len(kfs),
    }


def preflight_automation_recipe(draft_dir: Path, recipe: list[dict[str, Any]]) -> dict[str, Any]:
    """Decam D1 non-mutating preflight diff reporting actions, missing files, and audit summary."""
    audit = ops.audit_draft_dependencies(draft_dir)
    planned_ops: list[dict[str, Any]] = []
    missing_inputs: list[str] = [m["path"] for m in audit["missing"]]
    target_tracks: set[str] = set()

    for idx, step in enumerate(recipe):
        act = str(step.get("action") or "").strip().lower()
        planned_ops.append({"step": idx, "action": act, "save_as": step.get("save_as", "")})
        if act in ("add_text",):
            target_tracks.add(str(step.get("track_name", "studio_fx_text")))
        elif act in ("add_shape",):
            target_tracks.add(str(step.get("track_name", "studio_shapes")))
        elif act in ("add_image_overlay", "add_overlay_image", "add_image_layer"):
            target_tracks.add(str(step.get("track_name", "studio_image_overlays")))
            p = step.get("image_path") or step.get("path")
            if p and not Path(str(p)).exists():
                missing_inputs.append(str(p))
        elif act == "add_audio_track":
            target_tracks.add(str(step.get("track_name", "studio_music_bed")))
            p = step.get("audio_path") or step.get("path")
            if p and not Path(str(p)).exists():
                missing_inputs.append(str(p))
        elif act == "add_effect":
            target_tracks.add(str(step.get("track_name", "studio_capcut_effects")))
        elif act == "add_filter":
            target_tracks.add("studio_filters")
        elif act == "create_compound":
            target_tracks.add(str(step.get("track_name", "studio_compounds")))

    return {
        "ok": len(missing_inputs) == 0,
        "steps_count": len(planned_ops),
        "operations": planned_ops,
        "target_tracks": sorted(target_tracks),
        "missing_files": sorted(set(missing_inputs)),
        "external_dependencies": len(audit["external"]),
    }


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
    ctx: dict[str, Any] = {"last_layer_id": None, "layers": {}}

    with _suppress_nested_snapshots(snap):
        for idx, step in enumerate(recipe):
            action = str(step.get("action") or "")
            try:
                result = _dispatch_recipe_step(draft_path, step, default_dur_sec, ctx=ctx)
                if isinstance(result, dict) and result.get("layer_id"):
                    lid = str(result["layer_id"])
                    ctx["last_layer_id"] = lid
                    if step.get("save_as"):
                        ctx["layers"][str(step["save_as"])] = lid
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
    "set_mask_keyframe",
    "set_clip_speed",
    "set_speed_curve",
    "freeze_frame",
    "reverse_clip",
    "add_audio_track",
    "add_hsl_adjustment",
    "track_object_to_layer",
    "set_clip_transform_keyframe",
    "set_clip_behind_subject",
    "set_segment_blend_mode",
    "set_segment_chroma_key",
    "duplicate_layer",
    "create_compound_clip",
    "preflight_automation_recipe",
    "execute_automation_recipe",
]
