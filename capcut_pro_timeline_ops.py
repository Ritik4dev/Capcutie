"""CapCut Feature Pack Part 5 (#161-#178): Advanced NLE Timeline Editing Mechanics.

Implements:
  #161 Insert vs Overwrite clip placement modes
  #162 Split-All Tracks at Playhead vs Split Selected Track
  #163 Ripple Delete Left (Q) & Ripple Delete Right (W)
  #164 Speed Curve Presets (Montage, Hero, Bullet, Jump Cut, Flash In, Flash Out)
  #165 Clip Duration Freeze-End Extension (Hold Last Frame)
  #167 Track Vertical Reordering (Move Track Up / Down)
  #169 Gap Visualizer scanner + 1-click Close All Gaps
  #170 Align Clip-to-Marker / Clip-to-Playhead
  #171 Slip Edit Tool (Y: shift source In/Out keeping timeline range fixed)
  #172 Slide Edit Tool (U: slide clip between neighbors & adjust neighbor edges)
  #173 Compact Timecode Jump Box parser ('1234' -> 00:00:12:34 -> seconds)
  #175 Clip Color Label Tags (Violet, Teal, Amber, Rose, Slate)
  #176 Disabled Clip State (Shift+E toggles segment visible=False without deleting)
  #177 Reverse-Speed + Optical Flow combined action
"""

from __future__ import annotations

import copy
import re
import uuid
from pathlib import Path
from typing import Any

import capcut_draft_ops as ops


CLIP_COLOR_TAGS: dict[str, str] = {
    "Default": "#38BDF8",
    "Violet": "#A855F7",
    "Teal": "#14B8A6",
    "Amber": "#F59E0B",
    "Rose": "#F43F5E",
    "Emerald": "#22C55E",
}

SPEED_CURVE_PRESETS: dict[str, list[tuple[float, float]]] = {
    "Montage": [(0.0, 0.7), (0.2, 2.2), (0.5, 0.8), (0.8, 2.4), (1.0, 1.0)],
    "Hero": [(0.0, 1.8), (0.35, 0.35), (0.65, 0.35), (1.0, 1.8)],
    "Bullet": [(0.0, 2.5), (0.25, 0.3), (0.75, 0.3), (1.0, 2.5)],
    "Jump Cut": [(0.0, 0.5), (0.25, 2.6), (0.5, 0.5), (0.75, 2.6), (1.0, 1.0)],
    "Flash In": [(0.0, 3.0), (0.3, 1.0), (1.0, 1.0)],
    "Flash Out": [(0.0, 1.0), (0.7, 1.0), (1.0, 3.0)],
}


# #173 Timecode Jump Box Parser ('1234' -> 00:00:12:34 -> seconds)
def parse_compact_timecode_jump(raw: str, *, fps: float = 30.0) -> float:
    s = str(raw or "").strip()
    if not s:
        return 0.0
    if ":" in s or ";" in s:
        parts = [int(p) for p in re.split(r"[:;]", s) if p.isdigit()]
        if len(parts) == 4:
            hh, mm, ss, ff = parts
            return round(hh * 3600 + mm * 60 + ss + ff / max(1.0, fps), 3)
        if len(parts) == 3:
            mm, ss, ff = parts
            return round(mm * 60 + ss + ff / max(1.0, fps), 3)
        if len(parts) == 2:
            mm, ss = parts
            return round(mm * 60 + ss, 3)
    if s.isdigit():
        # Right-to-left HH:MM:SS:FF packing ("1234" -> 12s 34f)
        padded = s.zfill(8)[-8:]
        hh = int(padded[0:2])
        mm = int(padded[2:4])
        ss = int(padded[4:6])
        ff = int(padded[6:8])
        return round(hh * 3600 + mm * 60 + ss + ff / max(1.0, fps), 3)
    try:
        return max(0.0, float(s))
    except ValueError:
        return 0.0


# #161 Insert vs Overwrite Segment Placement
def place_segment_with_mode(
    draft_dir: Path,
    track_index: int,
    new_seg: dict[str, Any],
    *,
    mode: str = "insert",
) -> dict[str, Any]:
    """Place new_seg on track_index using 'insert' (ripple downstream right) or 'overwrite'."""
    ops.save_snapshot(draft_dir, f"before_{mode}_edit")
    data = ops._load_draft_json(draft_dir)
    tracks = data.get("tracks", [])
    if track_index < 0 or track_index >= len(tracks):
        raise IndexError(f"Track index out of range: {track_index}")
    segs = tracks[track_index].setdefault("segments", [])
    tr = new_seg.get("target_timerange") or {}
    ins_s = int(tr.get("start", 0))
    ins_d = max(40_000, int(tr.get("duration", 1_000_000)))
    ins_e = ins_s + ins_d

    m = str(mode or "insert").strip().lower()
    updated_segs: list[dict[str, Any]] = []
    if m == "insert":
        for seg in segs:
            s0 = int((seg.get("target_timerange") or {}).get("start", 0))
            d0 = int((seg.get("target_timerange") or {}).get("duration", 0))
            e0 = s0 + d0
            if e0 <= ins_s:
                updated_segs.append(seg)
            elif s0 >= ins_s:
                s_cp = copy.deepcopy(seg)
                s_cp["target_timerange"]["start"] = s0 + ins_d
                updated_segs.append(s_cp)
            else:
                # Split existing clip at insert point; keep head + push tail right
                head_d = ins_s - s0
                tail_d = e0 - ins_s
                if head_d > 30_000:
                    h_seg = copy.deepcopy(seg)
                    h_seg["target_timerange"]["duration"] = head_d
                    if h_seg.get("source_timerange"):
                        h_seg["source_timerange"]["duration"] = head_d
                    updated_segs.append(h_seg)
                if tail_d > 30_000:
                    t_seg = copy.deepcopy(seg)
                    t_seg["id"] = uuid.uuid4().hex
                    t_seg["target_timerange"] = {"start": ins_e, "duration": tail_d}
                    if t_seg.get("source_timerange"):
                        t_seg["source_timerange"]["start"] = int(t_seg["source_timerange"].get("start", 0)) + head_d
                        t_seg["source_timerange"]["duration"] = tail_d
                    updated_segs.append(t_seg)
        updated_segs.append(new_seg)
    else:
        # Overwrite overlapping duration in-place
        for seg in segs:
            s0 = int((seg.get("target_timerange") or {}).get("start", 0))
            d0 = int((seg.get("target_timerange") or {}).get("duration", 0))
            e0 = s0 + d0
            if e0 <= ins_s or s0 >= ins_e:
                updated_segs.append(seg)
                continue
            if s0 < ins_s:
                h_seg = copy.deepcopy(seg)
                h_seg["target_timerange"]["duration"] = ins_s - s0
                updated_segs.append(h_seg)
            if e0 > ins_e:
                t_seg = copy.deepcopy(seg)
                t_seg["id"] = uuid.uuid4().hex
                t_seg["target_timerange"] = {"start": ins_e, "duration": e0 - ins_e}
                if t_seg.get("source_timerange"):
                    t_seg["source_timerange"]["start"] = int(t_seg["source_timerange"].get("start", 0)) + (ins_e - s0)
                    t_seg["source_timerange"]["duration"] = e0 - ins_e
                updated_segs.append(t_seg)
        updated_segs.append(new_seg)

    updated_segs.sort(key=lambda s: int((s.get("target_timerange") or {}).get("start", 0)))
    tracks[track_index]["segments"] = updated_segs
    ops._save_draft_json(draft_dir, data)
    return {"mode": m, "track_index": track_index, "segment_count": len(updated_segs)}


# #162 Split-All Tracks vs Split Selected Track
def split_tracks_at_playhead(
    draft_dir: Path,
    split_sec: float,
    *,
    all_tracks: bool = True,
    target_track_index: int | None = None,
) -> dict[str, Any]:
    """Split segment(s) cleanly across split_sec across all tracks or one target track (#162)."""
    t_us = max(40_000, int(round(float(split_sec) * 1_000_000)))
    ops.save_snapshot(draft_dir, "before_split_tracks")
    data = ops._load_draft_json(draft_dir)
    splits = 0
    for idx, trk in enumerate(data.get("tracks", [])):
        if not all_tracks and target_track_index is not None and idx != int(target_track_index):
            continue
        new_segs: list[dict[str, Any]] = []
        for seg in trk.get("segments") or []:
            tr = seg.get("target_timerange") or {}
            s0 = int(tr.get("start", 0))
            d0 = int(tr.get("duration", 0))
            e0 = s0 + d0
            if s0 + 40_000 < t_us < e0 - 40_000:
                left_d = t_us - s0
                right_d = e0 - t_us
                left_seg = copy.deepcopy(seg)
                left_seg["target_timerange"]["duration"] = left_d
                right_seg = copy.deepcopy(seg)
                right_seg["id"] = uuid.uuid4().hex
                right_seg["target_timerange"] = {"start": t_us, "duration": right_d}
                sr = seg.get("source_timerange")
                if sr and int(sr.get("duration", 0)) > 0:
                    ratio = float(sr["duration"]) / max(1.0, float(d0))
                    src_cut = int(round(left_d * ratio))
                    left_seg["source_timerange"]["duration"] = src_cut
                    right_seg["source_timerange"]["start"] = int(sr.get("start", 0)) + src_cut
                    right_seg["source_timerange"]["duration"] = max(10_000, int(sr["duration"]) - src_cut)
                new_segs.extend([left_seg, right_seg])
                splits += 1
            else:
                new_segs.append(seg)
        trk["segments"] = new_segs
    ops._save_draft_json(draft_dir, data)
    return {"split_sec": split_sec, "splits": splits}


# #163 Ripple Delete Left (Q) & Ripple Delete Right (W)
def ripple_delete_side(draft_dir: Path, playhead_sec: float, *, side: str = "left") -> dict[str, Any]:
    """Trim the active segment's left (Q) or right (W) portion around playhead and close the ripple gap."""
    t_us = max(0, int(round(float(playhead_sec) * 1_000_000)))
    info = ops.get_primary_video_info(draft_dir)
    ops.save_snapshot(draft_dir, f"before_ripple_{side}")
    data = ops._load_draft_json(draft_dir)
    v_trk = data["tracks"][info["track_index"]]
    segs = v_trk.get("segments") or []
    s_mode = str(side or "left").strip().lower()
    delta_us = 0
    for idx, seg in enumerate(segs):
        tr = seg.get("target_timerange") or {}
        s0 = int(tr.get("start", 0))
        d0 = int(tr.get("duration", 0))
        e0 = s0 + d0
        if s0 < t_us < e0:
            if s_mode == "left":
                cut_d = t_us - s0
                if e0 - t_us >= 40_000 and cut_d >= 40_000:
                    seg["target_timerange"]["duration"] = e0 - t_us
                    if seg.get("source_timerange"):
                        seg["source_timerange"]["start"] = int(seg["source_timerange"].get("start", 0)) + cut_d
                        seg["source_timerange"]["duration"] = max(40_000, int(seg["source_timerange"].get("duration", d0)) - cut_d)
                    delta_us = cut_d
                    for later in segs[idx:]:
                        later["target_timerange"]["start"] = max(0, int(later["target_timerange"]["start"]) - delta_us)
            else:
                keep_d = t_us - s0
                trim_d = e0 - t_us
                if keep_d >= 40_000 and trim_d >= 40_000:
                    seg["target_timerange"]["duration"] = keep_d
                    if seg.get("source_timerange"):
                        seg["source_timerange"]["duration"] = keep_d
                    delta_us = trim_d
                    for later in segs[idx + 1 :]:
                        later["target_timerange"]["start"] = max(0, int(later["target_timerange"]["start"]) - delta_us)
            break
    ops._save_draft_json(draft_dir, data)
    return {"side": s_mode, "trimmed_sec": round(delta_us / 1_000_000.0, 3)}


# #164 Speed Curve Presets
def apply_speed_curve_preset_to_segment(draft_dir: Path, segment_id: str, preset_name: str) -> dict[str, Any]:
    """Apply Hero / Bullet / Montage / Jump Cut / Flash In / Flash Out curve preset to clip."""
    pts = SPEED_CURVE_PRESETS.get(preset_name)
    if not pts:
        raise ValueError(f"Unknown speed curve preset: {preset_name!r}")
    import capcut_automator as auto_eng

    info = ops.get_primary_video_info(draft_dir)
    segs = info.get("segments") or []
    clip_idx = next((i for i, s in enumerate(segs) if s.get("id") == segment_id), 0)
    rates = [float(r) for _t, r in pts]
    res = auto_eng.set_speed_curve(draft_dir, clip_index=clip_idx, preset=preset_name, rates=rates)
    return {"segment_id": segment_id, "preset": preset_name, "points": pts, "detail": res}


# #165 Clip Duration Freeze-End Extension
def extend_clip_freeze_end(draft_dir: Path, segment_id: str, *, extra_sec: float = 1.5) -> dict[str, Any]:
    """Extend a clip's ending by cloning its last slice duration and flagging freeze hold (#165)."""
    ops.save_snapshot(draft_dir, "before_freeze_end")
    data = ops._load_draft_json(draft_dir)
    add_us = max(100_000, int(round(float(extra_sec) * 1_000_000)))
    for trk in data.get("tracks", []):
        segs = trk.get("segments") or []
        for idx, seg in enumerate(segs):
            if seg.get("id") == segment_id:
                s0 = int((seg.get("target_timerange") or {}).get("start", 0))
                d0 = int((seg.get("target_timerange") or {}).get("duration", 0))
                end_us = s0 + d0
                hold_seg = copy.deepcopy(seg)
                hold_seg["id"] = uuid.uuid4().hex
                hold_seg["target_timerange"] = {"start": end_us, "duration": add_us}
                hold_seg["_studio_freeze_hold"] = True
                for later in segs[idx + 1 :]:
                    later["target_timerange"]["start"] = int(later["target_timerange"]["start"]) + add_us
                segs.insert(idx + 1, hold_seg)
                ops._save_draft_json(draft_dir, data)
                return {"segment_id": hold_seg["id"], "extra_sec": round(add_us / 1_000_000.0, 3)}
    raise ValueError(f"Segment not found: {segment_id}")


# #167 Track Vertical Reordering
def reorder_track_in_draft(draft_dir: Path, track_index: int, direction: int = -1) -> dict[str, Any]:
    """Move a track up (direction=-1) or down (direction=+1) in stack order & refresh render indices."""
    ops.save_snapshot(draft_dir, "before_reorder_track")
    data = ops._load_draft_json(draft_dir)
    tracks = data.get("tracks", [])
    dst = int(track_index) + (-1 if int(direction) < 0 else 1)
    if track_index < 0 or track_index >= len(tracks) or dst < 0 or dst >= len(tracks):
        return {"ok": False, "old_index": track_index, "new_index": track_index}
    tracks[track_index], tracks[dst] = tracks[dst], tracks[track_index]
    ops._save_draft_json(draft_dir, data)
    return {"ok": True, "old_index": track_index, "new_index": dst}


# #169 Gap Visualizer & Close All Gaps
def find_timeline_gaps(draft_dir: Path, *, min_gap_sec: float = 0.03) -> list[dict[str, float]]:
    """Detect unintended empty gaps (> min_gap_sec) on primary video track (#169)."""
    info = ops.get_primary_video_info(draft_dir)
    segs = sorted(info.get("segments") or [], key=lambda s: int((s.get("target_timerange") or {}).get("start", 0)))
    gaps: list[dict[str, float]] = []
    min_us = int(round(float(min_gap_sec) * 1_000_000))
    cursor = 0
    for seg in segs:
        tr = seg.get("target_timerange") or {}
        s0 = int(tr.get("start", 0))
        d0 = int(tr.get("duration", 0))
        if s0 - cursor > min_us:
            gaps.append({"start_sec": round(cursor / 1_000_000.0, 3), "end_sec": round(s0 / 1_000_000.0, 3), "duration_sec": round((s0 - cursor) / 1_000_000.0, 3)})
        cursor = max(cursor, s0 + d0)
    return gaps


def close_all_timeline_gaps(draft_dir: Path) -> dict[str, Any]:
    """Pack primary track segments seamlessly starting at 0s eliminating gaps (#169)."""
    info = ops.get_primary_video_info(draft_dir)
    ops.save_snapshot(draft_dir, "before_close_gaps")
    data = ops._load_draft_json(draft_dir)
    segs = data["tracks"][info["track_index"]].get("segments") or []
    segs.sort(key=lambda s: int((s.get("target_timerange") or {}).get("start", 0)))
    cursor = 0
    closed = 0
    for seg in segs:
        tr = seg.get("target_timerange") or {}
        s0 = int(tr.get("start", 0))
        d0 = int(tr.get("duration", 0))
        if s0 != cursor:
            tr["start"] = cursor
            closed += 1
        cursor += d0
    ops._save_draft_json(draft_dir, data)
    return {"closed_gaps": closed, "new_duration_sec": round(cursor / 1_000_000.0, 3)}


# #170 Align Clip, #171 Slip Edit (Y), #172 Slide Edit (U), #175 Color Label Tags, #176 Disable Clip (Shift+E)
def align_segment_to_time(draft_dir: Path, segment_id: str, target_sec: float) -> dict[str, Any]:
    ops.save_snapshot(draft_dir, "before_align_clip")
    data = ops._load_draft_json(draft_dir)
    t_us = max(0, int(round(float(target_sec) * 1_000_000)))
    for trk in data.get("tracks", []):
        for seg in trk.get("segments") or []:
            if seg.get("id") == segment_id:
                seg["target_timerange"]["start"] = t_us
                ops._save_draft_json(draft_dir, data)
                return {"segment_id": segment_id, "start_sec": round(t_us / 1_000_000.0, 3)}
    raise ValueError(f"Segment not found: {segment_id}")


def slip_edit_segment(draft_dir: Path, segment_id: str, delta_sec: float) -> dict[str, Any]:
    """Shift clip's internal source_timerange.start without changing timeline In/Out (#171)."""
    ops.save_snapshot(draft_dir, "before_slip_edit")
    data = ops._load_draft_json(draft_dir)
    d_us = int(round(float(delta_sec) * 1_000_000))
    for trk in data.get("tracks", []):
        for seg in trk.get("segments") or []:
            if seg.get("id") == segment_id:
                sr = seg.setdefault("source_timerange", {"start": 0, "duration": seg["target_timerange"]["duration"]})
                new_src_s = max(0, int(sr.get("start", 0)) + d_us)
                sr["start"] = new_src_s
                ops._save_draft_json(draft_dir, data)
                return {"segment_id": segment_id, "source_start_sec": round(new_src_s / 1_000_000.0, 3)}
    raise ValueError(f"Segment not found: {segment_id}")


def slide_edit_segment(draft_dir: Path, segment_id: str, delta_sec: float) -> dict[str, Any]:
    """Slide clip between neighbors while shrinking/expanding neighbors' touching bounds (#172)."""
    ops.save_snapshot(draft_dir, "before_slide_edit")
    data = ops._load_draft_json(draft_dir)
    d_us = int(round(float(delta_sec) * 1_000_000))
    for trk in data.get("tracks", []):
        segs = trk.get("segments") or []
        segs.sort(key=lambda s: int((s.get("target_timerange") or {}).get("start", 0)))
        for i, seg in enumerate(segs):
            if seg.get("id") == segment_id:
                s0 = int(seg["target_timerange"]["start"])
                dur = int(seg["target_timerange"]["duration"])
                new_s = max(0, s0 + d_us)
                actual_delta = new_s - s0
                if i > 0:
                    prev = segs[i - 1]["target_timerange"]
                    if int(prev["duration"]) + actual_delta < 40_000:
                        actual_delta = 40_000 - int(prev["duration"])
                        new_s = s0 + actual_delta
                    prev["duration"] = int(prev["duration"]) + actual_delta
                if i + 1 < len(segs):
                    nxt = segs[i + 1]["target_timerange"]
                    if int(nxt["duration"]) - actual_delta < 40_000:
                        actual_delta = int(nxt["duration"]) - 40_000
                        new_s = s0 + actual_delta
                        if i > 0:
                            segs[i - 1]["target_timerange"]["duration"] = int(segs[i - 1]["target_timerange"]["duration"]) + (new_s - s0 - actual_delta)
                    nxt["start"] = max(0, int(nxt["start"]) + actual_delta)
                    nxt["duration"] = max(40_000, int(nxt["duration"]) - actual_delta)
                seg["target_timerange"]["start"] = new_s
                ops._save_draft_json(draft_dir, data)
                return {"segment_id": segment_id, "new_start_sec": round(new_s / 1_000_000.0, 3), "duration_sec": round(dur / 1_000_000.0, 3)}
    raise ValueError(f"Segment not found: {segment_id}")


def set_segment_color_label(draft_dir: Path, segment_id: str, tag_name: str) -> dict[str, Any]:
    """Attach color tag metadata ('Violet', 'Teal', 'Amber', 'Rose', etc.) to segment (#175)."""
    ops.save_snapshot(draft_dir, "before_color_tag")
    data = ops._load_draft_json(draft_dir)
    hex_col = CLIP_COLOR_TAGS.get(tag_name, CLIP_COLOR_TAGS["Default"])
    for trk in data.get("tracks", []):
        for seg in trk.get("segments") or []:
            if seg.get("id") == segment_id:
                seg["_studio_color_tag"] = tag_name
                seg["_studio_color_hex"] = hex_col
                ops._save_draft_json(draft_dir, data)
                return {"segment_id": segment_id, "tag": tag_name, "hex": hex_col}
    raise ValueError(f"Segment not found: {segment_id}")


def set_segment_disabled(draft_dir: Path, segment_id: str, disabled: bool = True) -> dict[str, Any]:
    """Enable/disable clip (visible=False) without removing it from timeline (#176)."""
    ops.save_snapshot(draft_dir, "before_disable_clip")
    data = ops._load_draft_json(draft_dir)
    for trk in data.get("tracks", []):
        for seg in trk.get("segments") or []:
            if seg.get("id") == segment_id:
                seg["visible"] = not bool(disabled)
                ops._save_draft_json(draft_dir, data)
                return {"segment_id": segment_id, "disabled": bool(disabled), "visible": bool(seg["visible"])}
    raise ValueError(f"Segment not found: {segment_id}")


# #177 Reverse-Speed + Optical Flow combined action
def apply_reverse_plus_optical_flow(draft_dir: Path, *, slow_factor: int = 2) -> dict[str, Any]:
    """Apply smooth optical-flow slow-mo + clip reversal cleanly (#177)."""
    import capcut_automator as auto_eng
    from capcut_pro_vision import interpolate_slowmo_optical_flow

    info = ops.get_primary_video_info(draft_dir)
    mp = info.get("media_path")
    if not mp or not Path(mp).exists():
        raise FileNotFoundError(f"Primary video missing: {mp}")
    bdir = ops._backup_dir(draft_dir) / "reverse_flow"
    bdir.mkdir(parents=True, exist_ok=True)
    smooth_mp4 = bdir / f"{Path(mp).stem}_flow{slow_factor}x.mp4"
    interpolate_slowmo_optical_flow(Path(mp), smooth_mp4, factor=slow_factor, max_frames=45)
    auto_eng.reverse_clip(draft_dir)
    return {"ok": True, "flow_clip": str(smooth_mp4), "reversed": True}
