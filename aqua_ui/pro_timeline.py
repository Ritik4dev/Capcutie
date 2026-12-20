"""AQUA PRO Multi-Track Pro Timeline — full interactive NLE editing canvas.

Implements Benchmark Items #49-#71, #81, #92-#95 cleanly:
  - Dynamic non-prescriptive tracks + Lock / Hide / Mute track toggles + Height presets
  - Select (V) vs Razor Cut (C) modes with live dotted razor line preview
  - Clip drag-move across time/tracks + Left/Right edge trim handles with live delta badge
  - Magnet snapping (S) with vertical cyan snap guides
  - Marquee multi-clip selection + Link/Unlink (Ctrl+L) + Compound Clip (Ctrl+G)
  - Timeline Markers (M), In/Out loop bar (I/O), Right-click context menu, Ripple Delete (Backspace)
  - Audio ducking gain envelope curve + real filmstrip frame strip + Overview Navigator strip
  - OS media file drop + Left Browser MIME card drop onto exact timestamp/track
"""

from __future__ import annotations

import json
import math
from typing import Any

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from aqua_ui import AQUA_CYAN, WAVEFORM_CYAN, format_smpte_timecode, load_aqua_svg_icon


class _ProTimelineCanvas(QWidget):
    """Interactive multi-track NLE timeline canvas."""

    playheadMoved = Signal(float)
    segmentSelected = Signal(str, str, float)              # kind, segment_id, start_sec
    multiSegmentSelected = Signal(object)                 # list[str]
    captionDoubleClicked = Signal(str, str)               # segment_id, text
    segmentEdited = Signal(str, float, float, str)        # segment_id, start_sec, end_sec, track_code
    clipActionRequested = Signal(str, str, float)         # action, segment_id, time_sec
    mediaDroppedAt = Signal(object, float, str)           # payload_dict, time_sec, track_code
    trackStateChanged = Signal(str, object)               # track_code, state dict
    trackReordered = Signal(str, int)                     # track_name_or_code, delta (-1 up, +1 down)
    compoundDoubleClicked = Signal(str)                   # compound_fx_id

    _GUTTER = 176.0
    _RULER_H = 26.0

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(460, 260)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)

        self._row_h = 38.0
        self._duration = 30.0
        self._zoom = 1.0
        self._playhead = 0.0
        self._snap_enabled = True
        self._tool_mode = "select"  # 'select' | 'razor'
        self._selected_seg_id = ""
        self._selected_seg_ids: list[str] = []
        self._linked_groups: dict[str, set[str]] = {}
        self._markers: list[tuple[float, str]] = []
        self._in_sec: float | None = None
        self._out_sec: float | None = None

        self._audio_peaks: list[float] = []
        self._filmstrip_frames: list[QPixmap] = []
        self._tracks: list[dict[str, Any]] = self._default_placeholder_tracks()

        # Interaction state
        self._drag_mode: str = ""  # 'scrub' | 'move' | 'trim_l' | 'trim_r' | 'marquee'
        self._drag_seg: dict[str, Any] | None = None
        self._drag_row: int = -1
        self._drag_orig_start: float = 0.0
        self._drag_orig_end: float = 0.0
        self._drag_press_t: float = 0.0
        self._marquee_start: QPointF | None = None
        self._marquee_cur: QPointF | None = None
        self._hover_pos: QPointF | None = None
        self._snap_guide_t: float | None = None
        self._delta_badge_txt: str = ""
        self._compounds: list[dict[str, Any]] = []
        self._breakdown_compound_id: str | None = None
        self._breakdown_offset_sec: float = 0.0
        self._last_draft_data: dict[str, Any] | None = None

    def _default_placeholder_tracks(self) -> list[dict[str, Any]]:
        return [
            {"code": "V1", "name": "Track V1", "kind": "video", "segments": [], "active": True, "locked": False, "hidden": False, "muted": False},
            {"code": "A1", "name": "Track A1", "kind": "audio", "segments": [], "locked": False, "hidden": False, "muted": False},
        ]

    def set_tool_mode(self, mode: str) -> None:
        self._tool_mode = "razor" if mode == "razor" else "select"
        self.setCursor(Qt.CursorShape.SplitHCursor if self._tool_mode == "razor" else Qt.CursorShape.ArrowCursor)
        self.update()

    def set_snap_enabled(self, enabled: bool) -> None:
        self._snap_enabled = bool(enabled)

    def set_row_height(self, px: float) -> None:
        self._row_h = max(28.0, min(64.0, float(px)))
        self.setMinimumHeight(int(self._RULER_H + len(self._tracks) * self._row_h + 12))
        self.update()

    def add_blank_track(self, kind: str = "video") -> None:
        existing_codes = {str(t.get("code") or "") for t in self._tracks}
        prefix = "A" if kind == "audio" else ("T" if kind == "caption" else "V")
        idx = 1
        while f"{prefix}{idx}" in existing_codes:
            idx += 1
        code = f"{prefix}{idx}"
        entry = {"code": code, "name": f"Track {code}", "kind": kind, "segments": [], "locked": False, "hidden": False, "muted": False}
        if kind == "audio":
            self._tracks.append(entry)
        else:
            self._tracks.insert(0, entry)
        self.setMinimumHeight(int(self._RULER_H + len(self._tracks) * self._row_h + 12))
        self.update()

    def add_marker(self, sec: float | None = None, label: str = "Marker") -> None:
        t = self._playhead if sec is None else max(0.0, min(self._duration, float(sec)))
        self._markers.append((t, label))
        self.update()

    def set_in_out_range(self, in_sec: float | None, out_sec: float | None) -> None:
        self._in_sec = in_sec
        self._out_sec = out_sec
        self.update()

    def set_audio_peaks(self, peaks: list[float] | None) -> None:
        self._audio_peaks = list(peaks or [])
        self.update()

    def set_video_thumbnails(self, pixmaps: list[QPixmap] | None) -> None:
        self._filmstrip_frames = [pm for pm in (pixmaps or []) if not pm.isNull()]
        self.update()

    def _viewport_span_w(self) -> float:
        p = self.parentWidget()
        while p is not None and not isinstance(p, QScrollArea):
            p = p.parentWidget()
        vp_w = float(p.viewport().width()) if isinstance(p, QScrollArea) and p.viewport() else float(self.width())
        return max(320.0, vp_w - self._GUTTER - 16.0)

    def set_zoom(self, zoom_factor: float) -> None:
        self._zoom = max(0.5, min(8.0, float(zoom_factor)))
        span_w = self._viewport_span_w() * self._zoom
        self.setMinimumWidth(int(round(self._GUTTER + span_w + 18.0)))
        self.updateGeometry()
        self.update()

    def set_playhead(self, sec: float) -> None:
        local_sec = float(sec) - self._breakdown_offset_sec
        self._playhead = max(0.0, min(self._duration, local_sec))
        self.update()

    def set_selected_segment(self, segment_id: str) -> None:
        self._selected_seg_id = str(segment_id or "")
        self._selected_seg_ids = [self._selected_seg_id] if self._selected_seg_id else []
        self.update()

    def enter_compound_breakdown(self, compound_id: str) -> dict[str, Any] | None:
        cid = str(compound_id or "").strip()
        target = next((c for c in self._compounds if str(c.get("id") or "") == cid), None)
        if not target:
            return None
        self._breakdown_compound_id = cid
        self.load_from_draft_json(self._last_draft_data, compounds=self._compounds)
        return target

    def exit_compound_breakdown(self) -> None:
        self._breakdown_compound_id = None
        self.load_from_draft_json(self._last_draft_data, compounds=self._compounds)

    def active_compound_descriptor(self) -> dict[str, Any] | None:
        if not self._breakdown_compound_id:
            return None
        return next((c for c in self._compounds if str(c.get("id") or "") == self._breakdown_compound_id), None)

    def load_from_draft_json(
        self,
        data: dict[str, Any] | None,
        compounds: list[dict[str, Any]] | None = None,
    ) -> None:
        self._last_draft_data = data
        if compounds is not None:
            self._compounds = [dict(c) for c in compounds if isinstance(c, dict)]
        if not data:
            self._tracks = self._default_placeholder_tracks()
            self._duration = 15.0
            self.update()
            return

        dur_s = max(1.0, float(data.get("duration", 0)) / 1_000_000.0)
        self._duration = dur_s
        text_mats = {str(m["id"]): m for m in (data.get("materials") or {}).get("texts") or [] if isinstance(m, dict) and m.get("id")}

        active_cmp = self.active_compound_descriptor()
        if self._breakdown_compound_id and active_cmp is None:
            self._breakdown_compound_id = None

        member_to_cmp: dict[str, str] = {}
        for cmp_d in self._compounds:
            cid = str(cmp_d.get("id") or "")
            for mid in cmp_d.get("member_ids") or []:
                member_to_cmp[str(mid)] = cid

        cc_segs: list[dict[str, Any]] = []
        v_main: list[dict[str, Any]] = []
        v_overlay_tracks: list[tuple[str, list[dict[str, Any]]]] = []
        a_tracks: list[tuple[str, list[dict[str, Any]]]] = []
        present_cmp_ids: set[str] = set()

        # Breakdown Sub-Timeline mode: left-aligned to 0:00 local reference for clean precision editing
        if active_cmp is not None:
            allowed_ids = {str(m) for m in (active_cmp.get("member_ids") or [])}
            c_s = max(0.0, float(active_cmp.get("start", 0.0)))
            c_e = max(c_s + 0.5, float(active_cmp.get("end", c_s + 3.2)))
            self._breakdown_offset_sec = c_s
            self._duration = max(0.5, c_e - c_s)
            self._playhead = max(0.0, min(self._duration, self._playhead))

            def _extract_kfs_in_window(seg_dict: dict[str, Any], s_off_base: float, win_s: float, win_e: float) -> list[float]:
                seg_s_tl = float((seg_dict.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0
                pts: set[float] = set()
                for kf_t in seg_dict.get("common_keyframes") or []:
                    for pt in kf_t.get("keyframe_list") or []:
                        abs_t = seg_s_tl + float(pt.get("time_offset", 0)) / 1_000_000.0
                        if win_s - 0.02 <= abs_t <= win_e + 0.02:
                            pts.add(round(abs_t - s_off_base, 3))
                return sorted(pts)

            bd_tracks: list[dict[str, Any]] = []
            if isinstance(active_cmp.get("camera_rig"), dict):
                cam_kfs: list[float] = []
                prim_ids = {str(pid) for pid in (active_cmp.get("primary_ids") or [])}
                for trk_v in data.get("tracks") or []:
                    if trk_v.get("type") != "video":
                        continue
                    for seg_v in trk_v.get("segments") or []:
                        if not prim_ids or str(seg_v.get("id") or "") in prim_ids:
                            cam_kfs.extend(_extract_kfs_in_window(seg_v, c_s, c_s, c_e))
                cam_kfs = sorted({round(k, 3) for k in cam_kfs})
                bd_tracks.append({
                    "code": "CAM",
                    "name": "Camera Rig (Zoom)",
                    "raw_name": "camera_rig",
                    "kind": "overlay",
                    "segments": [{
                        "id": f"{active_cmp['id']}::camera_rig",
                        "start": 0.0,
                        "end": round(c_e - c_s, 3),
                        "label": f"Camera Rig ({len(cam_kfs)} KFs)",
                        "kind": "overlay",
                        "_studio_color_hex": "#22C55E",
                        "kf_times": cam_kfs,
                    }],
                    "locked": False,
                    "hidden": False,
                    "muted": False,
                })
            pretty_names = {
                "studio_fx_subject_cutout": "Speaker Depth",
                "studio_fx_ots_card1": "Card 1 · Line Stat",
                "studio_fx_ots_card2": "Card 2 · Bars Stat",
                "studio_fx_ots_sfx": "Motion SFX",
            }
            for idx_t, trk in enumerate(data.get("tracks") or []):
                ttype = str(trk.get("type") or "")
                tname = str(trk.get("name") or f"Layer {idx_t + 1}")
                segs_out: list[dict[str, Any]] = []
                for idx_s, seg in enumerate(trk.get("segments") or []):
                    sid = str(seg.get("id") or seg.get("segment_id") or "")
                    if sid not in allowed_ids:
                        continue
                    tr = seg.get("target_timerange") or {}
                    s0_abs = float(tr.get("start", 0)) / 1_000_000.0
                    e0_abs = s0_abs + max(0.08, float(tr.get("duration", 0)) / 1_000_000.0)
                    s0 = max(0.0, s0_abs - c_s)
                    e0 = max(s0 + 0.08, e0_abs - c_s)
                    if e0 > self._duration:
                        self._duration = e0
                    if ttype == "text":
                        tm = text_mats.get(str(seg.get("material_id") or ""), {})
                        lbl = str(seg.get("name") or tm.get("base_content") or tname or f"Text {idx_s + 1}").strip()
                        kind = "caption"
                    elif ttype in ("effect", "filter"):
                        lbl = str(seg.get("name") or tname or ("FX" if ttype == "effect" else "Filter"))
                        kind = "overlay"
                    elif ttype == "audio":
                        lbl = str(seg.get("name") or tname)
                        kind = "audio"
                    else:
                        lbl = str(seg.get("name") or pretty_names.get(tname) or tname.replace("studio_fx_", "").replace("_", " ").title())
                        kind = "overlay"
                    segs_out.append({
                        "id": sid,
                        "start": s0,
                        "end": e0,
                        "label": lbl,
                        "kind": kind,
                        "_studio_color_hex": "#A855F7" if "cutout" in tname else "#38BDF8",
                        "kf_times": _extract_kfs_in_window(seg, c_s, c_s, c_e),
                    })
                if segs_out:
                    disp_name = pretty_names.get(tname, tname.replace("studio_fx_", "").replace("studio_", "")[:16])
                    bd_tracks.append({
                        "code": f"L{len(bd_tracks) + 1}",
                        "name": disp_name[:18],
                        "raw_name": tname,
                        "kind": "caption" if ttype == "text" else ("audio" if ttype == "audio" else "overlay"),
                        "segments": segs_out,
                        "locked": False,
                        "hidden": False,
                        "muted": False,
                    })
            self._tracks = bd_tracks or [{"code": "L1", "name": "Empty FX", "kind": "overlay", "segments": [], "locked": False, "hidden": False, "muted": False}]
            self.setMinimumHeight(int(self._RULER_H + len(self._tracks) * self._row_h + 12))
            self.set_zoom(self._zoom)
            return

        self._breakdown_offset_sec = 0.0

        for trk in data.get("tracks") or []:
            ttype = str(trk.get("type") or "")
            tname = str(trk.get("name") or "")
            segs_raw = trk.get("segments") or []
            if not segs_raw:
                continue
            ov_bucket: list[dict[str, Any]] = []
            au_bucket: list[dict[str, Any]] = []
            for idx_s, seg in enumerate(segs_raw):
                tr = seg.get("target_timerange") or {}
                s0 = float(tr.get("start", 0)) / 1_000_000.0
                e0 = s0 + max(0.08, float(tr.get("duration", 0)) / 1_000_000.0)
                sid = str(seg.get("id") or seg.get("segment_id") or f"{tname}_{idx_s}")
                if e0 > self._duration:
                    self._duration = e0
                if sid in member_to_cmp:
                    present_cmp_ids.add(member_to_cmp[sid])
                    continue
                extra_tr = str(seg.get("transition") or "")
                words = [w.get("text", "") for w in (seg.get("word_timings") or []) if isinstance(w, dict)]
                if ttype == "text":
                    tm = text_mats.get(str(seg.get("material_id") or ""), {})
                    lbl = str(tm.get("base_content") or seg.get("name") or f"Text {idx_s + 1}").strip()
                    cc_segs.append({"id": sid, "start": s0, "end": e0, "label": lbl, "kind": "caption", "words": words})
                elif ttype == "video":
                    is_primary = not tname.startswith("studio_") and tname != "subject_cutout_overlay"
                    seg_kfs = sorted({
                        round(s0 + float(pt.get("time_offset", 0)) / 1_000_000.0, 3)
                        for kft in (seg.get("common_keyframes") or [])
                        for pt in (kft.get("keyframe_list") or [])
                    })
                    item = {
                        "id": sid,
                        "start": s0,
                        "end": e0,
                        "label": str(seg.get("name") or tname or f"Clip {idx_s + 1}"),
                        "kind": "video" if is_primary else "overlay",
                        "transition": extra_tr,
                        "kf_times": seg_kfs,
                    }
                    if is_primary:
                        v_main.append(item)
                    else:
                        ov_bucket.append(item)
                elif ttype in ("effect", "filter"):
                    fx_label = str(seg.get("name") or tname or ("FX" if ttype == "effect" else "Filter"))
                    ov_bucket.append({
                        "id": sid,
                        "start": s0,
                        "end": e0,
                        "label": fx_label,
                        "kind": "overlay",
                        "_studio_color_hex": "#38BDF8" if ttype == "effect" else "#F59E0B",
                    })
                elif ttype == "audio":
                    au_bucket.append({
                        "id": sid,
                        "start": s0,
                        "end": e0,
                        "label": str(seg.get("name") or tname or f"Audio {idx_s + 1}"),
                        "kind": "audio",
                        "ducked": bool("music" in tname.lower() or seg.get("ducked")),
                    })
            if ov_bucket:
                v_overlay_tracks.append((tname, ov_bucket))
            if au_bucket:
                a_tracks.append((tname, au_bucket))

        dyn_tracks: list[dict[str, Any]] = []
        if cc_segs:
            dyn_tracks.append({"code": "CC", "name": f"Track T1 ({len(cc_segs)})", "raw_name": "studio_captions", "kind": "caption", "segments": cc_segs, "locked": False, "hidden": False, "muted": False})

        cmp_segs: list[dict[str, Any]] = []
        for cmp_d in self._compounds:
            cid = str(cmp_d.get("id") or "")
            if cid in present_cmp_ids:
                cs = max(0.0, float(cmp_d.get("start", 0.0)))
                ce = max(cs + 0.25, float(cmp_d.get("end", cs + 2.0)))
                mcnt = len(cmp_d.get("member_ids") or [])
                cname = str(cmp_d.get("name") or cmp_d.get("fx") or "Effect")
                cmp_segs.append({
                    "id": cid,
                    "compound_fx_id": cid,
                    "start": cs,
                    "end": ce,
                    "label": f"⚡ {cname} ({mcnt} layers)",
                    "kind": "compound_fx",
                    "_studio_color_hex": "#A855F7",
                })
        if cmp_segs:
            dyn_tracks.append({"code": "FX", "name": "Compound FX", "raw_name": "studio_compound_fx", "kind": "overlay", "segments": cmp_segs, "locked": False, "hidden": False, "muted": False})

        for ov_i, (ov_raw, ov_segs) in enumerate(reversed(v_overlay_tracks), start=2):
            dyn_tracks.append({"code": f"V{ov_i}", "name": f"Track V{ov_i}", "raw_name": ov_raw, "kind": "overlay", "segments": ov_segs, "locked": False, "hidden": False, "muted": False})
        dyn_tracks.append({"code": "V1", "name": "Track V1", "raw_name": "main", "kind": "video", "segments": v_main, "active": True, "locked": False, "hidden": False, "muted": False})
        if a_tracks:
            for a_i, (au_raw, au_segs) in enumerate(a_tracks, start=1):
                dyn_tracks.append({"code": f"A{a_i}", "name": f"Track A{a_i}", "raw_name": au_raw, "kind": "audio", "segments": au_segs, "locked": False, "hidden": False, "muted": False})
        else:
            dyn_tracks.append({"code": "A1", "name": "Track A1", "raw_name": "audio", "kind": "audio", "segments": [], "locked": False, "hidden": False, "muted": False})

        self._tracks = dyn_tracks
        self.setMinimumHeight(int(self._RULER_H + len(self._tracks) * self._row_h + 12))
        self.set_zoom(self._zoom)

    def _time_to_x(self, sec: float) -> float:
        span_w = self._viewport_span_w() * self._zoom
        return self._GUTTER + (max(0.0, float(sec)) / max(0.1, self._duration)) * span_w

    def _x_to_time(self, x: float) -> float:
        span_w = self._viewport_span_w() * self._zoom
        return max(0.0, min(self._duration, ((x - self._GUTTER) / max(1.0, span_w)) * self._duration))

    def _snap_time(self, sec: float, ignore_id: str = "") -> float:
        if not self._snap_enabled:
            self._snap_guide_t = None
            return sec
        thresh_sec = max(0.08, self._duration * 0.014 / self._zoom)
        candidates = [0.0, self._playhead] + [m[0] for m in self._markers]
        for trk in self._tracks:
            for s in trk["segments"]:
                if s["id"] != ignore_id:
                    candidates.extend([float(s["start"]), float(s["end"])])
        best_t = sec
        best_d = thresh_sec
        snapped: float | None = None
        for c in candidates:
            d = abs(sec - c)
            if d < best_d:
                best_d = d
                best_t = c
                snapped = c
        self._snap_guide_t = snapped
        return best_t

    def _hit_segment(self, pos: QPointF) -> tuple[int, dict[str, Any] | None, str]:
        row = int((pos.y() - self._RULER_H) // self._row_h)
        if not (0 <= row < len(self._tracks)):
            return -1, None, ""
        trk = self._tracks[row]
        for seg in trk["segments"]:
            x0 = self._time_to_x(float(seg["start"]))
            x1 = self._time_to_x(float(seg["end"]))
            if x0 - 4.0 <= pos.x() <= x1 + 4.0:
                if abs(pos.x() - x0) <= 6.0 and (x1 - x0) > 14.0:
                    return row, seg, "trim_l"
                if abs(pos.x() - x1) <= 6.0 and (x1 - x0) > 14.0:
                    return row, seg, "trim_r"
                return row, seg, "move"
        return row, None, ""

    def mousePressEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        # 1. Track Gutter interactive toggles (Lock / Hide / Mute) + Vertical Reorder
        if pos.x() < self._GUTTER:
            row = int((pos.y() - self._RULER_H) // self._row_h)
            if 0 <= row < len(self._tracks):
                trk = self._tracks[row]
                if event.button() == Qt.MouseButton.RightButton:
                    menu = QMenu(self)
                    up_a = menu.addAction("▲ Move Layer Up")
                    up_a.setEnabled(row > 0)
                    up_a.triggered.connect(lambda: self._emit_track_move(row, -1))
                    dn_a = menu.addAction("▼ Move Layer Down")
                    dn_a.setEnabled(row < len(self._tracks) - 1)
                    dn_a.triggered.connect(lambda: self._emit_track_move(row, 1))
                    menu.exec(event.globalPosition().toPoint())
                    event.accept()
                    return
                if event.button() == Qt.MouseButton.LeftButton:
                    if 126.0 <= pos.x() <= 148.0:
                        trk["locked"] = not trk.get("locked", False)
                        self.trackStateChanged.emit(str(trk["code"]), {"locked": trk["locked"], "hidden": trk["hidden"], "muted": trk["muted"]})
                    elif 149.0 <= pos.x() <= 172.0:
                        if trk["kind"] == "audio":
                            trk["muted"] = not trk.get("muted", False)
                        else:
                            trk["hidden"] = not trk.get("hidden", False)
                        self.trackStateChanged.emit(str(trk["code"]), {"locked": trk["locked"], "hidden": trk["hidden"], "muted": trk["muted"]})
                    else:
                        self._drag_mode = "reorder_track"
                        self._drag_row = row
                    self.update()
                    event.accept()
                    return
            return super().mousePressEvent(event)

        t = self._x_to_time(pos.x())

        # 2. Right-click Clip Context Menu (#64)
        if event.button() == Qt.MouseButton.RightButton:
            row, seg, _ = self._hit_segment(pos)
            if seg is not None:
                self._selected_seg_id = str(seg["id"])
                self.update()
                self._show_clip_context_menu(seg, t, event.globalPosition().toPoint())
                event.accept()
                return
            # Right-click ruler -> Add marker
            if pos.y() <= self._RULER_H:
                self.add_marker(t)
                event.accept()
                return

        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)

        # 2b. Playhead stick grab ANYWHERE along full height (ruler handle or cyan vertical stick)
        ph_x = self._time_to_x(self._playhead)
        if abs(pos.x() - ph_x) <= 8.0 or pos.y() <= self._RULER_H:
            self._drag_mode = "scrub"
            self._playhead = t
            self.update()
            self.playheadMoved.emit(t + self._breakdown_offset_sec)
            event.accept()
            return

        # 4. Clip hit test (Razor split vs Trim vs Move) — selecting a clip does NOT teleport playhead!
        row, seg, hit_kind = self._hit_segment(pos)
        if seg is not None:
            sid = str(seg["id"])
            if self._tool_mode == "razor":
                self.clipActionRequested.emit("split_at", sid, t + self._breakdown_offset_sec)
                event.accept()
                return
            self._selected_seg_id = sid
            self._selected_seg_ids = [sid]
            self.segmentSelected.emit(str(seg["kind"]), sid, float(seg["start"]) + self._breakdown_offset_sec)
            if not self._tracks[row].get("locked", False):
                self._drag_mode = hit_kind
                self._drag_seg = seg
                self._drag_row = row
                self._drag_orig_start = float(seg["start"])
                self._drag_orig_end = float(seg["end"])
                self._drag_press_t = t
            self.update()
            event.accept()
            return

        # 5. Shift+Drag -> Marquee box selection; Plain click/drag on empty timeline -> Move & Scrub Playhead
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self._drag_mode = "marquee"
            self._marquee_start = pos
            self._marquee_cur = pos
        else:
            self._drag_mode = "scrub"
        self._playhead = t
        self.playheadMoved.emit(t + self._breakdown_offset_sec)
        self.update()
        event.accept()

    def _emit_track_move(self, row: int, delta: int) -> None:
        nxt = row + delta
        if not (0 <= row < len(self._tracks) and 0 <= nxt < len(self._tracks)):
            return
        trk = self._tracks[row]
        self._tracks[row], self._tracks[nxt] = self._tracks[nxt], self._tracks[row]
        self.trackReordered.emit(str(trk.get("raw_name") or trk.get("name") or trk.get("code") or ""), delta)
        self.update()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        if pos.x() >= self._GUTTER:
            if pos.y() <= self._RULER_H:
                self.add_marker(self._x_to_time(pos.x()))
                return
            _r, seg, _ = self._hit_segment(pos)
            if seg is not None:
                if seg.get("compound_fx_id"):
                    self.compoundDoubleClicked.emit(str(seg["compound_fx_id"]))
                    return
                if seg.get("kind") == "caption":
                    self.captionDoubleClicked.emit(str(seg["id"]), str(seg.get("label") or ""))
                    return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        self._hover_pos = pos
        if self._drag_mode == "reorder_track" and (event.buttons() & Qt.MouseButton.LeftButton):
            target_row = max(0, min(len(self._tracks) - 1, int((pos.y() - self._RULER_H) // self._row_h)))
            if target_row != self._drag_row and 0 <= self._drag_row < len(self._tracks):
                delta = 1 if target_row > self._drag_row else -1
                self._emit_track_move(self._drag_row, delta)
                self._drag_row = self._drag_row + delta
            return
        if self._drag_mode == "scrub" and (event.buttons() & Qt.MouseButton.LeftButton):
            t = self._x_to_time(pos.x())
            self._playhead = t
            self.update()
            self.playheadMoved.emit(t + self._breakdown_offset_sec)
            return

        if self._drag_mode in ("move", "trim_l", "trim_r") and self._drag_seg is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            t = self._x_to_time(pos.x())
            dt = t - self._drag_press_t
            seg = self._drag_seg
            if self._drag_mode == "move":
                dur = self._drag_orig_end - self._drag_orig_start
                ns = self._snap_time(max(0.0, self._drag_orig_start + dt), ignore_id=str(seg["id"]))
                seg["start"] = ns
                seg["end"] = ns + dur
                self._delta_badge_txt = f"{ns - self._drag_orig_start:+.2f}s"
                # Cross-track move if same general group or non-locked target track
                new_row = int((pos.y() - self._RULER_H) // self._row_h)
                if 0 <= new_row < len(self._tracks) and new_row != self._drag_row and not self._tracks[new_row].get("locked", False):
                    old_t = self._tracks[self._drag_row]
                    new_t = self._tracks[new_row]
                    if (old_t["kind"] == "audio") == (new_t["kind"] == "audio"):
                        old_t["segments"] = [s for s in old_t["segments"] if s["id"] != seg["id"]]
                        new_t["segments"].append(seg)
                        self._drag_row = new_row
            elif self._drag_mode == "trim_l":
                ns = min(self._drag_orig_end - 0.1, max(0.0, self._snap_time(self._drag_orig_start + dt, ignore_id=str(seg["id"]))))
                seg["start"] = ns
                self._delta_badge_txt = f"In {ns - self._drag_orig_start:+.2f}s"
            elif self._drag_mode == "trim_r":
                ne = max(self._drag_orig_start + 0.1, self._snap_time(self._drag_orig_end + dt, ignore_id=str(seg["id"])))
                seg["end"] = ne
                self._delta_badge_txt = f"Out {ne - self._drag_orig_end:+.2f}s"
            self.update()
            return

        if self._drag_mode == "marquee" and self._marquee_start is not None:
            self._marquee_cur = pos
            box = QRectF(self._marquee_start, pos).normalized()
            hits: list[str] = []
            for row, trk in enumerate(self._tracks):
                y0 = self._RULER_H + row * self._row_h
                y1 = y0 + self._row_h
                for seg in trk["segments"]:
                    sr = QRectF(self._time_to_x(float(seg["start"])), y0 + 4.0, max(6.0, self._time_to_x(float(seg["end"])) - self._time_to_x(float(seg["start"]))), y1 - y0 - 8.0)
                    if box.intersects(sr):
                        hits.append(str(seg["id"]))
            self._selected_seg_ids = hits
            if hits:
                self._selected_seg_id = hits[0]
            self.update()
            return

        # Hover cursor affordance for playhead stick, trim handles & razor mode
        ph_x = self._time_to_x(self._playhead)
        if self._tool_mode == "razor":
            self.setCursor(Qt.CursorShape.SplitHCursor)
            self.update()
        elif pos.x() >= self._GUTTER and abs(pos.x() - ph_x) <= 8.0:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        else:
            _r, _s, kind = self._hit_segment(pos)
            if kind in ("trim_l", "trim_r"):
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif kind == "move":
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag_mode in ("move", "trim_l", "trim_r") and self._drag_seg is not None:
            trk_code = str(self._tracks[self._drag_row]["code"]) if 0 <= self._drag_row < len(self._tracks) else "V1"
            self.segmentEdited.emit(
                str(self._drag_seg["id"]),
                float(self._drag_seg["start"]) + self._breakdown_offset_sec,
                float(self._drag_seg["end"]) + self._breakdown_offset_sec,
                trk_code,
            )
        elif self._drag_mode == "marquee" and len(self._selected_seg_ids) > 1:
            self.multiSegmentSelected.emit(list(self._selected_seg_ids))
        self._drag_mode = ""
        self._drag_seg = None
        self._marquee_start = None
        self._marquee_cur = None
        self._snap_guide_t = None
        self._delta_badge_txt = ""
        self.update()
        super().mouseReleaseEvent(event)

    def _show_clip_context_menu(self, seg: dict[str, Any], t: float, global_pt: Any) -> None:
        sid = str(seg["id"])
        kind = str(seg.get("kind") or "")
        menu = QMenu(self)
        actions: list[tuple[str, str]] = [
            ("split_at", "Split at Cursor"),
            ("ripple_delete", "Ripple Delete (Close Gap)"),
        ]
        if kind in ("video", ""):
            actions.append(("detach_audio", "Detach Audio to Audio Track"))
        actions.extend([
            ("freeze_frame", "Insert Freeze Frame"),
            ("reverse", "Reverse Clip"),
            ("compound", "Compound / Group Selection"),
            ("link_toggle", "Link / Unlink Group"),
            ("copy_attrs", "Copy Clip Attributes"),
            ("paste_attrs", "Paste Clip Attributes..."),
        ])
        for act_id, lbl in actions:
            a = menu.addAction(lbl)
            a.triggered.connect(lambda _c=False, aid=act_id: self.clipActionRequested.emit(aid, sid, t))
        menu.exec(global_pt)

    # Drag-and-drop OS media files (#81) & Left browser items (#71)
    def dragEnterEvent(self, event: Any) -> None:
        md = event.mimeData()
        if md.hasUrls() or md.hasFormat("application/x-coffee-item"):
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dropEvent(self, event: Any) -> None:
        pos = event.position()
        drop_t = self._x_to_time(pos.x())
        row = max(0, min(len(self._tracks) - 1, int((pos.y() - self._RULER_H) // self._row_h)))
        trk_code = str(self._tracks[row]["code"]) if self._tracks else "V1"
        md = event.mimeData()
        if md.hasFormat("application/x-coffee-item"):
            try:
                payload = json.loads(bytes(md.data("application/x-coffee-item")).decode("utf-8"))
                self.mediaDroppedAt.emit(payload, drop_t, trk_code)
                event.acceptProposedAction()
                return
            except Exception:
                pass
        if md.hasUrls():
            paths = [u.toLocalFile() for u in md.urls() if u.isLocalFile()]
            if paths:
                self.mediaDroppedAt.emit({"drop_kind": "os_files", "paths": paths}, drop_t, trk_code)
                event.acceptProposedAction()
                return
        super().dropEvent(event)

    def event(self, ev: QEvent) -> bool:
        if ev.type() == QEvent.Type.NativeGesture:
            try:
                if ev.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:
                    factor = 1.0 + float(ev.value())
                    if factor > 0.2:
                        self.set_zoom(self._zoom * factor)
                        parent_tl = self.parentWidget()
                        while parent_tl is not None and not isinstance(parent_tl, MultiTrackProTimelineWidget):
                            parent_tl = parent_tl.parentWidget()
                        if parent_tl is not None:
                            parent_tl.zoom_slider.blockSignals(True)
                            parent_tl.zoom_slider.setValue(int(round(self._zoom * 100)))
                            parent_tl.zoom_slider.blockSignals(False)
                    ev.accept()
                    return True
            except Exception:
                pass
        return super().event(ev)

    def wheelEvent(self, event: Any) -> None:
        mods = event.modifiers() if hasattr(event, "modifiers") else Qt.KeyboardModifier.NoModifier
        px = event.pixelDelta() if hasattr(event, "pixelDelta") else None
        ang = event.angleDelta() if hasattr(event, "angleDelta") else None
        dy = float(px.y()) if (px and px.y() != 0) else (float(ang.y()) * 0.4 if ang else 0.0)
        dx = float(px.x()) if (px and px.x() != 0) else (float(ang.x()) * 0.4 if ang else 0.0)

        if mods & Qt.KeyboardModifier.ControlModifier:
            step = dy if dy != 0 else dx
            if step != 0:
                factor = 1.0 + (0.0028 * step)
                self.set_zoom(self._zoom * max(0.7, min(1.3, factor)))
                parent_tl = self.parentWidget()
                while parent_tl is not None and not isinstance(parent_tl, MultiTrackProTimelineWidget):
                    parent_tl = parent_tl.parentWidget()
                if parent_tl is not None:
                    parent_tl.zoom_slider.blockSignals(True)
                    parent_tl.zoom_slider.setValue(int(round(self._zoom * 100)))
                    parent_tl.zoom_slider.blockSignals(False)
                event.accept()
                return

        scroll_parent = self.parentWidget()
        while scroll_parent is not None and not isinstance(scroll_parent, QScrollArea):
            scroll_parent = scroll_parent.parentWidget()
        if scroll_parent is not None:
            hbar = scroll_parent.horizontalScrollBar()
            vbar = scroll_parent.verticalScrollBar()
            if mods & Qt.KeyboardModifier.ShiftModifier and dx == 0.0:
                dx, dy = dy, 0.0
            if dx != 0.0 and hbar.maximum() > 0:
                hbar.setValue(hbar.value() - int(round(dx)))
            if dy != 0.0 and vbar.maximum() > 0:
                vbar.setValue(vbar.value() - int(round(dy)))
            elif dy != 0.0 and hbar.maximum() > 0 and dx == 0.0:
                hbar.setValue(hbar.value() - int(round(dy)))
            event.accept()
            return
        super().wheelEvent(event)

    def paintEvent(self, _ev: Any) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = float(self.width()), float(self.height())
        p.fillRect(self.rect(), QColor(12, 16, 24, 230))

        # Left Gutter
        p.fillRect(QRectF(0, 0, self._GUTTER, h), QColor(16, 22, 33, 240))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1.0))
        p.drawLine(QPointF(self._GUTTER, 0), QPointF(self._GUTTER, h))

        # Timecode Ruler
        p.fillRect(QRectF(self._GUTTER, 0, w - self._GUTTER, self._RULER_H), QColor(15, 20, 30, 235))
        if self._in_sec is not None and self._out_sec is not None and self._out_sec > self._in_sec:
            ix, ox = self._time_to_x(self._in_sec), self._time_to_x(self._out_sec)
            p.fillRect(QRectF(ix, self._RULER_H - 5.0, max(4.0, ox - ix), 5.0), QColor(56, 189, 248, 175))

        p.setFont(QFont("JetBrains Mono", 7))
        ticks = max(4, min(14, int(self._duration / 2.5) + 1))
        for i in range(ticks + 1):
            sec = self._duration * i / ticks
            x = self._time_to_x(sec)
            if x > w:
                break
            p.setPen(QPen(QColor(255, 255, 255, 26), 1.0))
            p.drawLine(QPointF(x, 16), QPointF(x, h))
            p.setPen(QColor("#64748B"))
            p.drawText(QRectF(x - 24, 2, 48, 16), Qt.AlignmentFlag.AlignCenter, f"{int(sec // 60):02d}:{int(sec % 60):02d}:{int((sec % 1)*30):02d}")

        # Timeline Markers (M)
        for m_t, _m_lbl in self._markers:
            mx = self._time_to_x(m_t)
            if mx >= self._GUTTER:
                p.setBrush(QColor("#22C55E"))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(mx, 12.0), 4.0, 4.0)

        # Tracks & Clips
        font_hdr = QFont("Inter", 8, QFont.Weight.DemiBold)
        font_clip = QFont("Inter", 7, QFont.Weight.Medium)
        for row, trk in enumerate(self._tracks):
            y = self._RULER_H + row * self._row_h
            is_v1 = trk["code"] == "V1"
            locked = bool(trk.get("locked", False))
            hidden = bool(trk.get("hidden", False))
            muted = bool(trk.get("muted", False))
            p.fillRect(QRectF(0, y, w, self._row_h - 1.0), QColor(20, 36, 56, 130) if is_v1 else QColor(16, 21, 31, 140))
            p.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
            p.drawLine(QPointF(0, y + self._ROW_H if hasattr(self, "_ROW_H") else y + self._row_h - 1.0), QPointF(w, y + self._row_h - 1.0))

            badge_r = QRectF(8.0, y + 8.0, 28.0, 20.0)
            p.setBrush(QColor("#1E3A5F" if is_v1 else "#1E293B"))
            p.setPen(QPen(QColor(AQUA_CYAN if is_v1 else "#475569"), 1.0))
            p.drawRoundedRect(badge_r, 4.0, 4.0)
            p.setFont(QFont("JetBrains Mono", 7, QFont.Weight.Bold))
            p.setPen(QColor("#F8FAFC" if is_v1 else "#CBD5E1"))
            p.drawText(badge_r, Qt.AlignmentFlag.AlignCenter, str(trk["code"]))

            p.setFont(font_hdr)
            p.setPen(QColor("#E2E8F0" if is_v1 else "#94A3B8"))
            p.drawText(QRectF(42.0, y + 2.0, 82.0, self._row_h - 4.0), Qt.AlignmentFlag.AlignVCenter, str(trk["name"]))

            p.setFont(QFont("Segoe UI", 8))
            p.setPen(QColor("#F59E0B" if locked else "#64748B"))
            p.drawText(QRectF(126.0, y + 2.0, 22.0, self._row_h - 4.0), Qt.AlignmentFlag.AlignCenter, "🔒" if locked else "🔓")
            p.setPen(QColor("#EF4444" if (muted or hidden) else "#94A3B8"))
            ic_s = ("🔇" if muted else "🔊") if trk["kind"] == "audio" else ("🚫" if hidden else "👁")
            p.drawText(QRectF(149.0, y + 2.0, 22.0, self._row_h - 4.0), Qt.AlignmentFlag.AlignCenter, ic_s)

            for idx_s, seg in enumerate(trk["segments"]):
                x0 = max(self._GUTTER + 1.0, self._time_to_x(float(seg["start"])))
                x1 = self._time_to_x(float(seg["end"]))
                cw = max(8.0, x1 - x0)
                cr = QRectF(x0, y + 4.0, cw, self._row_h - 9.0)
                sel = (str(seg["id"]) == self._selected_seg_id) or (str(seg["id"]) in self._selected_seg_ids)

                if trk["kind"] == "caption":
                    p.setBrush(QColor(22, 46, 74, 215) if sel else QColor(20, 32, 48, 190))
                    p.setPen(QPen(QColor("#7DD3FC" if sel else AQUA_CYAN), 1.5 if sel else 0.9))
                    p.drawRoundedRect(cr, 5.0, 5.0)
                    lbl = f"[{int(seg['start']//60):02d}:{int(seg['start']%60):02d}] \"{seg['label']}\""
                elif trk["kind"] == "audio":
                    p.setBrush(QColor(15, 36, 52, 215) if sel else QColor(14, 28, 42, 180))
                    p.setPen(QPen(QColor(WAVEFORM_CYAN if sel else "#2563EB"), 1.4 if sel else 0.9))
                    p.drawRoundedRect(cr, 4.0, 4.0)
                    cy_a = cr.center().y()
                    if self._audio_peaks:
                        n_bars = max(6, int(cw // 3.5))
                        p.setPen(QPen(QColor(WAVEFORM_CYAN), 1.2))
                        for b in range(n_bars):
                            bx = cr.left() + 3.0 + b * (cw - 6.0) / max(1, n_bars)
                            pk_idx = min(len(self._audio_peaks) - 1, int(b * len(self._audio_peaks) / max(1, n_bars)))
                            amp = max(0.08, float(self._audio_peaks[pk_idx]))
                            bh = amp * (cr.height() * 0.42)
                            p.drawLine(QPointF(bx, cy_a - bh), QPointF(bx, cy_a + bh))
                    else:
                        p.setPen(QPen(QColor(WAVEFORM_CYAN), 1.0))
                        p.drawLine(QPointF(cr.left() + 4.0, cy_a), QPointF(cr.right() - 4.0, cy_a))
                    # Audio Ducking Envelope Line (#94)
                    if seg.get("ducked"):
                        p.setPen(QPen(QColor("#F59E0B"), 1.3))
                        p.drawLine(QPointF(cr.left() + 4.0, cr.top() + 5.0), QPointF(cr.left() + cw * 0.25, cy_a + 4.0))
                        p.drawLine(QPointF(cr.left() + cw * 0.25, cy_a + 4.0), QPointF(cr.right() - cw * 0.25, cy_a + 4.0))
                        p.drawLine(QPointF(cr.right() - cw * 0.25, cy_a + 4.0), QPointF(cr.right() - 4.0, cr.top() + 5.0))
                    lbl = str(seg["label"])
                elif seg.get("kind") == "compound_fx":
                    grad = QLinearGradient(cr.topLeft(), cr.bottomRight())
                    grad.setColorAt(0.0, QColor("#3B1F6E"))
                    grad.setColorAt(1.0, QColor("#173B59"))
                    p.setBrush(grad)
                    p.setPen(QPen(QColor("#C084FC" if sel else "#A855F7"), 1.6 if sel else 1.2))
                    p.drawRoundedRect(cr, 5.0, 5.0)
                    lbl = str(seg["label"])
                else:
                    grad = QLinearGradient(cr.topLeft(), cr.bottomRight())
                    grad.setColorAt(0.0, QColor("#1D4E73" if is_v1 else "#1E293B"))
                    grad.setColorAt(1.0, QColor("#12263E" if is_v1 else "#151D2B"))
                    p.setBrush(grad)
                    tag_col = str(seg.get("_studio_color_hex") or "")
                    border_col = "#7DD3FC" if sel else (tag_col if tag_col else (AQUA_CYAN if is_v1 else "#475569"))
                    p.setPen(QPen(QColor(border_col), 1.6 if sel else (1.5 if tag_col else 1.0)))
                    p.drawRoundedRect(cr, 5.0, 5.0)
                    if not bool(seg.get("visible", True)):
                        p.fillRect(cr.adjusted(1.0, 1.0, -1.0, -1.0), QColor(10, 14, 22, 165))
                    if is_v1 and self._filmstrip_frames and cw > 48.0:
                        fx = cr.left() + 2.0
                        fi = 0
                        thumb_h = max(14.0, cr.height() - 4.0)
                        while fx + 28.0 < cr.right() and fi < len(self._filmstrip_frames):
                            p.drawPixmap(QRectF(fx, cr.top() + 2.0, 26.0, thumb_h), self._filmstrip_frames[fi % len(self._filmstrip_frames)], QRectF(self._filmstrip_frames[0].rect()))
                            fx += 28.0
                            fi += 1
                    lbl = str(seg["label"])

                if cw > 38.0 and trk["kind"] != "audio":
                    p.setFont(font_clip)
                    p.setPen(QColor("#F8FAFC"))
                    elided = QFontMetrics(font_clip).elidedText(lbl, Qt.TextElideMode.ElideRight, int(cw - 10.0))
                    p.drawText(cr.adjusted(6.0, 0, -4.0, 0), Qt.AlignmentFlag.AlignVCenter, elided)

                # Visible CapCut-style diamond keyframe markers on V1 / CAM / Overlay bars
                kf_times = seg.get("kf_times") or []
                if kf_times and cw > 14.0:
                    ky = cr.bottom() - 6.0
                    p.setBrush(QColor("#FBBF24"))
                    p.setPen(QPen(QColor("#0F172A"), 0.8))
                    for kft in kf_times:
                        kx = self._time_to_x(float(kft))
                        if cr.left() + 2.0 <= kx <= cr.right() - 2.0:
                            dia = QPainterPath()
                            dia.moveTo(kx, ky - 4.0)
                            dia.lineTo(kx + 4.0, ky)
                            dia.lineTo(kx, ky + 4.0)
                            dia.lineTo(kx - 4.0, ky)
                            dia.closeSubpath()
                            p.drawPath(dia)

                if is_v1 and idx_s < len(trk["segments"]) - 1:
                    next_s = trk["segments"][idx_s + 1]
                    tr_name = str(next_s.get("transition") or seg.get("transition") or "").strip()
                    if tr_name and abs(float(next_s["start"]) - float(seg["end"])) <= 0.12:
                        tx = self._time_to_x(float(seg["end"]))
                        badge = QRectF(tx - 34.0, cr.center().y() - 9.0, 68.0, 18.0)
                        p.setBrush(QColor(15, 23, 42, 235))
                        p.setPen(QPen(QColor("#38BDF8"), 1.0))
                        p.drawRoundedRect(badge, 4.0, 4.0)
                        p.setFont(QFont("Inter", 6, QFont.Weight.Bold))
                        p.setPen(QColor("#E0F2FE"))
                        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, tr_name[:14])

        # Magnet Snap Guide (#55)
        if self._snap_guide_t is not None:
            sx = self._time_to_x(self._snap_guide_t)
            p.setPen(QPen(QColor("#22D3EE"), 1.2, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(sx, self._RULER_H), QPointF(sx, h))

        # Razor Hover Cut Line (#70)
        if self._tool_mode == "razor" and self._hover_pos is not None and self._hover_pos.x() >= self._GUTTER:
            p.setPen(QPen(QColor("#F59E0B"), 1.3, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(self._hover_pos.x(), self._RULER_H), QPointF(self._hover_pos.x(), h))

        # Marquee Selection Box (#66)
        if self._marquee_start is not None and self._marquee_cur is not None:
            box = QRectF(self._marquee_start, self._marquee_cur).normalized()
            p.setBrush(QColor(56, 189, 248, 38))
            p.setPen(QPen(QColor("#38BDF8"), 1.0))
            p.drawRect(box)

        # Drag / Trim Delta Badge (#54)
        if self._delta_badge_txt and self._hover_pos is not None:
            br = QRectF(self._hover_pos.x() + 8.0, self._hover_pos.y() - 22.0, 74.0, 18.0)
            p.setBrush(QColor("#0F172A"))
            p.setPen(QPen(QColor("#38BDF8"), 1.0))
            p.drawRoundedRect(br, 4.0, 4.0)
            p.setPen(QColor("#F8FAFC"))
            p.drawText(br, Qt.AlignmentFlag.AlignCenter, self._delta_badge_txt)

        # Global Playhead Line
        px = self._time_to_x(self._playhead)
        if px >= self._GUTTER:
            p.setPen(QPen(QColor(AQUA_CYAN), 1.8))
            p.drawLine(QPointF(px, 6.0), QPointF(px, h))
            head = QPainterPath()
            head.moveTo(px - 6.0, 2.0)
            head.lineTo(px + 6.0, 2.0)
            head.lineTo(px, 11.0)
            head.closeSubpath()
            p.setBrush(QColor(AQUA_CYAN))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawPath(head)
        p.end()


class _TimelineOverviewBar(QWidget):
    """Compact mini timeline navigator bar (#69)."""

    def __init__(self, scroll_area: QScrollArea, canvas: _ProTimelineCanvas, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._scroll = scroll_area
        self._canvas = canvas
        self.setFixedHeight(10)

    def paintEvent(self, _ev: Any) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(11, 15, 23))
        w = max(1, self.width())
        cw = max(1, self._canvas.width())
        hbar = self._scroll.horizontalScrollBar()
        span = max(1, hbar.maximum() + hbar.pageStep())
        x0 = (hbar.value() / span) * w
        vw = max(18.0, (hbar.pageStep() / span) * w)
        p.fillRect(QRectF(x0, 2, vw, 6), QColor(56, 189, 248, 120))
        p.end()


class MultiTrackProTimelineWidget(QFrame):
    """Bottom Multi-Track Pro Timeline panel."""

    undoRequested = Signal()
    redoRequested = Signal()
    reverseRequested = Signal()
    splitRequested = Signal()
    cutSilencesRequested = Signal()
    deleteLayerRequested = Signal()
    playheadChanged = Signal(float)
    segmentSelected = Signal(str, str, float)
    multiSegmentSelected = Signal(object)
    captionDoubleClicked = Signal(str, str)
    segmentEdited = Signal(str, float, float, str)
    clipActionRequested = Signal(str, str, float)
    mediaDroppedAt = Signal(object, float, str)
    trackStateChanged = Signal(str, object)
    trackReordered = Signal(str, int)
    compoundDoubleClicked = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AquaGlassPanel")
        self._snap_enabled = True
        self._follow_playhead = True

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        hdr = QFrame(self)
        hdr.setObjectName("AquaPanelHeader")
        hdr.setFixedHeight(32)
        hlay = QHBoxLayout(hdr)
        hlay.setContentsMargins(10, 0, 10, 0)
        hlay.setSpacing(5)

        def _tbtn(text: str, tip: str, slot, *, icon_name: str = "", checked: bool = False, checkable: bool = False) -> QPushButton:
            b = QPushButton(text)
            b.setObjectName("AquaToolBtn")
            b.setFixedHeight(23)
            b.setToolTip(tip)
            b.setCheckable(checkable)
            if checked:
                b.setChecked(True)
            if icon_name:
                b.setIcon(load_aqua_svg_icon(icon_name, 14))
            b.clicked.connect(slot)
            return b

        self.razor_mode_btn = _tbtn("Razor (C)", "Toggle Razor cut tool (C) vs Select tool (V)", self._toggle_razor_mode, checkable=True)
        self.rev_btn = _tbtn("Reverse", "Reverse active clip", self.reverseRequested.emit)
        self.split_btn = _tbtn("Split", "Split clip at playhead", self.splitRequested.emit, icon_name="razor-cut")
        self.detach_btn = _tbtn("Detach Audio", "Extract audio from selected video clip onto A-track", lambda: self.clipActionRequested.emit("detach_audio", self.canvas._selected_seg_id, self.canvas._playhead))
        self.snap_btn = _tbtn("Snap (S)", "Toggle magnet snapping", self._toggle_snap, icon_name="magnet-snap", checkable=True, checked=True)
        self.cut_btn = _tbtn("Silence Cut", "Cut silent pauses", self.cutSilencesRequested.emit)
        self.marker_btn = _tbtn("Marker (M)", "Add marker at playhead (M)", lambda: self.canvas.add_marker())
        self.add_trk_btn = _tbtn("+ Track", "Add blank video/audio track", lambda: self.canvas.add_blank_track("video"))
        self.gaps_btn = _tbtn("Close Gaps", "Detect & close accidental black gaps (#169)", lambda: self.clipActionRequested.emit("close_gaps", self.canvas._selected_seg_id, self.canvas._playhead))
        self.del_btn = _tbtn("Delete", "Delete selected clip/layer", self.deleteLayerRequested.emit)
        self.follow_btn = _tbtn("Follow", "Auto-scroll timeline to follow playhead", lambda: setattr(self, "_follow_playhead", self.follow_btn.isChecked()), checkable=True, checked=True)

        for b in (self.razor_mode_btn, self.split_btn, self.detach_btn, self.snap_btn, self.rev_btn, self.cut_btn, self.marker_btn, self.add_trk_btn, self.gaps_btn, self.del_btn, self.follow_btn):
            hlay.addWidget(b)

        self.tc_jump_edit = QLineEdit()
        self.tc_jump_edit.setFixedWidth(74)
        self.tc_jump_edit.setFixedHeight(22)
        self.tc_jump_edit.setPlaceholderText("TC 00:00")
        self.tc_jump_edit.setToolTip("Jump Timecode (e.g. '1234' -> 00:00:12:34, #173)")
        self.tc_jump_edit.returnPressed.connect(self._on_timecode_jump_entered)
        hlay.addWidget(self.tc_jump_edit)
        hlay.addStretch(1)

        zoom_out_b = _tbtn("−", "Zoom out timeline", lambda: self.zoom_slider.setValue(max(50, self.zoom_slider.value() - 35)))
        zoom_in_b = _tbtn("+", "Zoom in timeline", lambda: self.zoom_slider.setValue(min(800, self.zoom_slider.value() + 35)))
        zoom_out_b.setFixedWidth(24)
        zoom_in_b.setFixedWidth(24)
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setRange(50, 800)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setFixedWidth(88)
        self.zoom_slider.setToolTip("Timeline horizontal zoom (Ctrl+Scroll or Pinch)")
        hlay.addWidget(zoom_out_b)
        hlay.addWidget(self.zoom_slider)
        hlay.addWidget(zoom_in_b)
        root.addWidget(hdr)

        self.breakdown_bar = QFrame(self)
        self.breakdown_bar.setFixedHeight(26)
        self.breakdown_bar.setStyleSheet("QFrame { background: rgba(168, 85, 247, 0.14); border-bottom: 1px solid rgba(168, 85, 247, 0.35); }")
        bd_lay = QHBoxLayout(self.breakdown_bar)
        bd_lay.setContentsMargins(10, 0, 10, 0)
        bd_lay.setSpacing(8)
        self.breakdown_back_btn = QPushButton("← Back to Main Timeline")
        self.breakdown_back_btn.setObjectName("AquaToolBtn")
        self.breakdown_back_btn.setFixedHeight(20)
        self.breakdown_back_btn.clicked.connect(self.exit_compound_breakdown)
        bd_lay.addWidget(self.breakdown_back_btn)
        self.breakdown_lbl = QLabel("Effect Breakdown View")
        self.breakdown_lbl.setStyleSheet("color: #E9D5FF; font-weight: 600; font-size: 11px;")
        bd_lay.addWidget(self.breakdown_lbl, 1)
        self.breakdown_bar.hide()
        root.addWidget(self.breakdown_bar)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.canvas = _ProTimelineCanvas(self.scroll)
        self.canvas.playheadMoved.connect(self.playheadChanged.emit)
        self.canvas.segmentSelected.connect(self.segmentSelected.emit)
        self.canvas.multiSegmentSelected.connect(self.multiSegmentSelected.emit)
        self.canvas.captionDoubleClicked.connect(self.captionDoubleClicked.emit)
        self.canvas.segmentEdited.connect(self.segmentEdited.emit)
        self.canvas.clipActionRequested.connect(self.clipActionRequested.emit)
        self.canvas.mediaDroppedAt.connect(self.mediaDroppedAt.emit)
        self.canvas.trackStateChanged.connect(self.trackStateChanged.emit)
        self.canvas.trackReordered.connect(self.trackReordered.emit)
        self.canvas.compoundDoubleClicked.connect(self._on_canvas_compound_double_clicked)
        self.zoom_slider.valueChanged.connect(lambda v: (self.canvas.set_zoom(v / 100.0), self._overview.update()))
        self.scroll.horizontalScrollBar().valueChanged.connect(lambda _v: self._overview.update())
        self.scroll.setWidget(self.canvas)
        root.addWidget(self.scroll, 1)

        self._overview = _TimelineOverviewBar(self.scroll, self.canvas, self)
        root.addWidget(self._overview)

    def _toggle_razor_mode(self) -> None:
        self.canvas.set_tool_mode("razor" if self.razor_mode_btn.isChecked() else "select")

    def _toggle_snap(self) -> None:
        self._snap_enabled = self.snap_btn.isChecked()
        self.canvas.set_snap_enabled(self._snap_enabled)

    def _on_timecode_jump_entered(self) -> None:
        from capcut_pro_timeline_ops import parse_compact_timecode_jump

        t_sec = parse_compact_timecode_jump(self.tc_jump_edit.text(), fps=30.0)
        self.canvas.set_playhead(t_sec)
        self.playheadChanged.emit(t_sec)
        self.tc_jump_edit.clearFocus()

    def _on_canvas_compound_double_clicked(self, compound_id: str) -> None:
        self.enter_compound_breakdown(compound_id)
        self.compoundDoubleClicked.emit(compound_id)

    def enter_compound_breakdown(self, compound_id: str) -> None:
        cmp_d = self.canvas.enter_compound_breakdown(compound_id)
        if cmp_d:
            self.breakdown_lbl.setText(f"Breakdown: {cmp_d.get('name', 'Compound FX')} · {len(cmp_d.get('member_ids') or [])} internal layers")
            self.breakdown_bar.show()
        self._overview.update()

    def exit_compound_breakdown(self) -> None:
        self.canvas.exit_compound_breakdown()
        self.breakdown_bar.hide()
        self._overview.update()

    def load_draft_data(
        self,
        data: dict[str, Any] | None,
        compounds: list[dict[str, Any]] | None = None,
    ) -> None:
        self.canvas.load_from_draft_json(data, compounds=compounds)
        active = self.canvas.active_compound_descriptor()
        if active:
            self.breakdown_lbl.setText(f"Breakdown: {active.get('name', 'Compound FX')} · {len(active.get('member_ids') or [])} internal layers")
            self.breakdown_bar.show()
        else:
            self.breakdown_bar.hide()
        self._overview.update()

    def set_playhead(self, sec: float) -> None:
        self.canvas.set_playhead(sec)
        if self._follow_playhead and self.canvas._zoom > 1.1:
            px = int(self.canvas._time_to_x(sec))
            self.scroll.ensureVisible(px, 20, 80, 20)

    def set_selected_segment(self, segment_id: str) -> None:
        self.canvas.set_selected_segment(segment_id)
