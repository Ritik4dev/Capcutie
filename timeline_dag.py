"""In-memory NLE Timeline DAG & uniform state evaluator matching CapCut VECreator scene evaluation.

Parses a CapCut draft JSON once into lightweight structures and merges unsaved Coffee
UI overrides (mask sliders, chroma settings, color/curves/HSL, FX shader mode, curved zooms,
captions, overlays) in microseconds per frame without touching disk JSON or spawning FFmpeg.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import capcut_draft_ops as ops

MASK_SHAPE_IDS: dict[str, int] = {
    "none": 0,
    "linear": 1,
    "split": 1,
    "mirror": 2,
    "circle": 3,
    "rectangle": 4,
    "rect": 4,
    "heart": 5,
}

BLEND_MODE_IDS: dict[str, int] = {
    "normal": 0,
    "screen": 1,
    "multiply": 2,
    "overlay": 3,
    "darken": 4,
    "lighten": 5,
    "soft_light": 6,
    "soft light": 6,
    "hard_light": 7,
    "hard light": 7,
    "linear_burn": 8,
    "linear burn": 8,
    "color_dodge": 9,
    "color dodge": 9,
}

FX_MODE_IDS: dict[str, int] = {
    "none": 0,
    "blur": 1,
    "glow": 2,
    "tyndall": 2,
    "spotlight": 2,
    "chromatic": 3,
    "glitch": 4,
    "neon": 5,
    "vignette": 6,
    "mirror": 7,
    "flash": 8,
    "whiteout": 8,
    "grain": 9,
    "noise": 9,
}


def resolve_fx_mode_id(name: str | None) -> tuple[int, str]:
    """Map an arbitrary CapCut/Claude FX name to a live GPU shader FX mode id."""
    raw = str(name or "").strip().lower()
    if not raw or raw == "(none)":
        return 0, "none"
    if any(k in raw for k in ("blur", "模糊", "soft")):
        return 1, "blur"
    if any(k in raw for k in ("glitch", "故障", "shake", "jitter")):
        return 4, "glitch"
    if any(k in raw for k in ("chromat", "色差", "aberration", "rgb")):
        return 3, "chromatic"
    if any(k in raw for k in ("neon", "荧光", "edge")):
        return 5, "neon"
    if any(k in raw for k in ("flash", "whiteout", "swoosh", "impact")):
        return 8, "flash"
    if any(k in raw for k in ("vignette", "暗角", "moody")):
        return 6, "vignette"
    if any(k in raw for k in ("mirror", "镜像")):
        return 7, "mirror"
    if any(k in raw for k in ("grain", "noise", "retro")):
        return 9, "grain"
    if any(k in raw for k in ("glow", "light", "tyndall", "shine", "rays", "spotlight", "光")):
        return 2, "glow"
    return 2, "glow"


def resolve_mask_shape_id(name: str | None) -> tuple[int, str]:
    """Map Chinese/English CapCut mask names to analytical SDF shader shape ids."""
    low = str(name or "").strip().lower()
    if not low or low == "(none)" or low == "none":
        return 0, "none"
    if any(k in low for k in ("mirror", "镜面")):
        return 2, "mirror"
    if any(k in low for k in ("circle", "圆")):
        return 3, "circle"
    if any(k in low for k in ("heart", "心")):
        return 5, "heart"
    if any(k in low for k in ("rect", "矩", "square")):
        return 4, "rectangle"
    if any(k in low for k in ("linear", "split", "line", "线性", "horiz")):
        return 1, "linear"
    return 4, "rectangle"


def _hex_to_unit_rgb(color_hex: str | None, default: tuple[float, float, float] = (0.0, 0.85, 0.0)) -> tuple[float, float, float]:
    s = str(color_hex or "").strip().lstrip("#")
    if len(s) >= 6:
        try:
            r = int(s[0:2], 16) / 255.0
            g = int(s[2:4], 16) / 255.0
            b = int(s[4:6], 16) / 255.0
            return (r, g, b)
        except ValueError:
            pass
    return default


def _eval_cubic_bezier_y(u: float, p1x: float, p1y: float, p2x: float, p2y: float) -> float:
    """Invert parametric cubic Bezier x(s)=u -> y(s) on [0..1] cleanly."""
    t = max(0.0, min(1.0, float(u)))
    lo, hi = 0.0, 1.0
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        mt = 1.0 - mid
        bx = 3.0 * mt * mt * mid * p1x + 3.0 * mt * mid * mid * p2x + mid * mid * mid
        if bx < t:
            lo = mid
        else:
            hi = mid
    s = 0.5 * (lo + hi)
    mt = 1.0 - s
    by = 3.0 * mt * mt * s * p1y + 3.0 * mt * s * s * p2y + s * s * s
    return float(by)


def evaluate_keyframe_list(kf_list: list[dict[str, Any]], seg_local_us: int) -> dict[str, float]:
    """Evaluate CapCut ``common_keyframes`` properties at ``seg_local_us`` inside segment."""
    out: dict[str, float] = {}
    for prop_entry in kf_list:
        if not isinstance(prop_entry, dict):
            continue
        prop = str(prop_entry.get("property_type") or "")
        kfs = sorted(
            [k for k in (prop_entry.get("keyframe_list") or []) if isinstance(k, dict)],
            key=lambda k: int(k.get("time_offset", 0)),
        )
        if not prop or not kfs:
            continue
        vals = kfs[0].get("values") or [0.0]
        if seg_local_us <= int(kfs[0].get("time_offset", 0)) or len(kfs) == 1:
            out[prop] = float(vals[0])
            continue
        last_t = int(kfs[-1].get("time_offset", 0))
        if seg_local_us >= last_t:
            lvals = kfs[-1].get("values") or [0.0]
            out[prop] = float(lvals[0])
            continue
        for idx in range(len(kfs) - 1):
            a, b = kfs[idx], kfs[idx + 1]
            t0 = int(a.get("time_offset", 0))
            t1 = int(b.get("time_offset", 0))
            if t0 <= seg_local_us <= t1:
                v0 = float((a.get("values") or [0.0])[0])
                v1 = float((b.get("values") or [v0])[0])
                span = max(1, t1 - t0)
                u = (seg_local_us - t0) / float(span)
                ctype = str(a.get("curveType") or "Line")
                if ctype != "Line":
                    right = a.get("right_control") or {}
                    left = b.get("left_control") or {}
                    p1x = max(0.0, min(1.0, float(right.get("x", 0.35))))
                    p2x = max(0.0, min(1.0, 1.0 + float(left.get("x", -0.35))))
                    p1y = 0.0 if ctype in ("FreeCurveInOut", "FreeCurveIn") else 0.78
                    p2y = 1.0 if ctype in ("FreeCurveInOut", "FreeCurveOut") else 0.22
                    u = _eval_cubic_bezier_y(u, p1x, p1y, p2x, p2y)
                out[prop] = v0 + (v1 - v0) * u
                break
    return out


@dataclass
class TransformUniforms:
    pos_x: float = 0.0
    pos_y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation_deg: float = 0.0
    alpha: float = 1.0


@dataclass
class ChromaUniforms:
    enabled: bool = False
    color_rgb: tuple[float, float, float] = (0.0, 0.85, 0.0)
    intensity: float = 0.20
    shadow: float = 0.0
    edge_smooth: float = 0.05
    spill: float = 0.10


@dataclass
class MaskUniforms:
    shape_id: int = 0
    shape_name: str = "none"
    center_x: float = 0.0
    center_y: float = 0.0
    width: float = 0.55
    height: float = 0.55
    rotation_deg: float = 0.0
    feather: float = 0.06
    round_corner: float = 0.0
    invert: bool = False


@dataclass
class ColorUniforms:
    brightness: float = 0.0
    contrast: float = 1.0
    saturation: float = 1.0
    temperature: float = 0.0
    tint: float = 0.0
    fade: float = 0.0
    vignette: float = 0.0
    sharpen: float = 0.0


@dataclass
class FxUniforms:
    mode_id: int = 0
    mode_name: str = "none"
    intensity: float = 0.6
    blend_mode_id: int = 0
    blend_mode_name: str = "normal"


@dataclass
class CaptionLayerItem:
    text: str
    start_sec: float
    end_sec: float
    font_path: str = ""
    color_hex: str = "#FFFFFF"
    stroke_hex: str = "#0F0F0F"
    bg_hex: str = ""
    glow_hex: str = ""
    size: float = 8.5
    x_norm: float = 0.0
    y_norm: float = -0.52
    render_index: int = 14000
    alpha: float = 1.0
    scale: float = 1.0
    segment_id: str = ""
    track_index: int = -1
    rotation_deg: float = 0.0


@dataclass
class EvaluatedFrameState:
    tl_sec: float
    src_sec: float
    clip_index: int
    media_path: Path | None
    transform: TransformUniforms
    chroma: ChromaUniforms
    mask: MaskUniforms
    color: ColorUniforms
    fx: FxUniforms
    primary_segment_id: str = ""
    active_captions: list[CaptionLayerItem] = field(default_factory=list)
    active_overlays: list[dict[str, Any]] = field(default_factory=list)
    subject_cutout_path: Path | None = None
    subject_cutout_start_sec: float = 0.0
    cutout_transform: TransformUniforms | None = None
    glass_rects: list[dict[str, Any]] = field(default_factory=list)
    canvas_width: int = 1080
    canvas_height: int = 1920
    active_effect_label: str = ""


_OVERLAY_FRAME_CACHE: dict[tuple[str, int], Any] = {}


def sample_overlay_rgba(path_str: str, local_sec: float) -> Any | None:
    """Sample an RGBA numpy uint8 frame from a video/qtrle overlay (LRU-capped in RAM)."""
    import numpy as np

    p = Path(str(path_str or ""))
    if not p.exists():
        return None
    bucket = max(0, int(round(max(0.0, float(local_sec)) * 15.0)))
    key = (str(p.resolve()), bucket)
    if key in _OVERLAY_FRAME_CACHE:
        return _OVERLAY_FRAME_CACHE[key]
    rgba = None
    if p.suffix.lower() == ".mov":
        try:
            import av

            with av.open(str(p)) as container:
                stream = container.streams.video[0]
                tb = float(stream.time_base or (1.0 / 30.0))
                target_pts = max(0, int(round(max(0.0, float(local_sec)) / max(1e-6, tb))))
                container.seek(target_pts, stream=stream, any_frame=False, backward=True)
                best_frm = None
                for frame in container.decode(video=0):
                    best_frm = frame
                    if frame.pts is not None and (frame.pts * tb) >= max(0.0, float(local_sec)) - 0.02:
                        break
                if best_frm is not None:
                    rgba = best_frm.to_ndarray(format="rgba")
        except Exception:
            rgba = None
    if rgba is None:
        try:
            import cv2

            cap = cv2.VideoCapture(str(p))
            if cap.isOpened():
                cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, float(local_sec) * 1000.0))
                ok, frm = cap.read()
                cap.release()
                if ok and frm is not None:
                    if frm.ndim == 3 and frm.shape[2] == 4:
                        rgba = cv2.cvtColor(frm, cv2.COLOR_BGRA2RGBA)
                    else:
                        rgba = cv2.cvtColor(frm, cv2.COLOR_BGR2RGBA)
        except Exception:
            rgba = None
    if rgba is not None:
        if len(_OVERLAY_FRAME_CACHE) > 48:
            _OVERLAY_FRAME_CACHE.clear()
        _OVERLAY_FRAME_CACHE[key] = np.ascontiguousarray(rgba)
    return rgba


class TimelineScene:
    """In-RAM CapCut timeline DAG + live dock override layer for <1ms frame evaluation."""

    def __init__(
        self,
        *,
        draft_dir: Path | None = None,
        canvas_width: int = 1080,
        canvas_height: int = 1920,
        duration_sec: float = 5.0,
        media_path: Path | None = None,
        primary_segments: list[dict[str, Any]] | None = None,
        masks_by_id: dict[str, dict[str, Any]] | None = None,
        chromas_by_id: dict[str, dict[str, Any]] | None = None,
        filter_segments: list[dict[str, Any]] | None = None,
        effect_segments: list[dict[str, Any]] | None = None,
        captions: list[CaptionLayerItem] | None = None,
        overlays: list[dict[str, Any]] | None = None,
        subject_cutout_path: Path | None = None,
        cutouts: list[dict[str, Any]] | None = None,
    ) -> None:
        self.draft_dir = draft_dir
        self.canvas_width = max(1, int(canvas_width))
        self.canvas_height = max(1, int(canvas_height))
        self.duration_sec = max(0.25, float(duration_sec))
        self.media_path = media_path
        self.primary_segments = list(primary_segments or [])
        self.masks_by_id = dict(masks_by_id or {})
        self.chromas_by_id = dict(chromas_by_id or {})
        self.filter_segments = list(filter_segments or [])
        self.effect_segments = list(effect_segments or [])
        self.captions = list(captions or [])
        self.overlays = list(overlays or [])
        self.subject_cutout_path = subject_cutout_path
        self.cutouts = list(cutouts or [])
        self._overrides: dict[str, Any] = {}
        self._layer_overrides: dict[str, dict[str, Any]] = {}

    @classmethod
    def from_draft(cls, draft_dir: Path) -> "TimelineScene":
        """Build an in-memory TimelineScene from a CapCut draft directory."""
        info = ops.get_primary_video_info(draft_dir)
        data = ops._load_draft_json(draft_dir)
        mats = data.get("materials") or {}

        masks_by_id = {
            str(m["id"]): m
            for m in (mats.get("common_mask") or []) + (mats.get("masks") or [])
            if isinstance(m, dict) and m.get("id")
        }
        chromas_by_id = {
            str(c["id"]): c
            for c in (mats.get("chromas") or [])
            if isinstance(c, dict) and c.get("id")
        }
        effects_by_id = {
            str(e["id"]): e
            for e in (mats.get("video_effects") or []) + (mats.get("effects") or [])
            if isinstance(e, dict) and e.get("id")
        }
        text_mats = {str(t["id"]): t for t in (mats.get("texts") or []) if isinstance(t, dict) and t.get("id")}
        vid_mats = {str(v["id"]): v for v in (mats.get("videos") or []) if isinstance(v, dict) and v.get("id")}

        filter_segs: list[dict[str, Any]] = []
        fx_segs: list[dict[str, Any]] = []
        captions: list[CaptionLayerItem] = []
        overlays: list[dict[str, Any]] = []
        cutouts: list[dict[str, Any]] = []
        cutout_path: Path | None = None

        v_idx = int(info["track_index"])
        for t_i, trk in enumerate(data.get("tracks") or []):
            ttype = str(trk.get("type") or "")
            tname = str(trk.get("name") or "")
            segs = trk.get("segments") or []
            if t_i == v_idx:
                continue
            if ttype == "filter":
                for s in segs:
                    em = effects_by_id.get(str(s.get("material_id") or ""), {})
                    filter_segs.append({"segment": s, "material": em})
            elif ttype == "effect":
                for s in segs:
                    em = effects_by_id.get(str(s.get("material_id") or ""), {})
                    fx_segs.append({"segment": s, "material": em})
            elif ttype == "text":
                for s_idx, s in enumerate(segs):
                    tr = s.get("target_timerange") or {}
                    s0 = int(tr.get("start", 0)) / 1_000_000.0
                    e0 = s0 + int(tr.get("duration", 0)) / 1_000_000.0
                    tm = text_mats.get(str(s.get("material_id") or ""), {})
                    txt = str(tm.get("base_content") or "")
                    if not txt:
                        try:
                            txt = str(json.loads(tm.get("content") or "{}").get("text") or "")
                        except Exception:
                            txt = ""
                    if not txt.strip():
                        continue
                    clip_cfg = s.get("clip") or {}
                    tf = clip_cfg.get("transform") or {}
                    sc = clip_cfg.get("scale") or {}
                    captions.append(
                        CaptionLayerItem(
                            text=txt.strip(),
                            start_sec=s0,
                            end_sec=max(s0 + 0.05, e0),
                            font_path=str(tm.get("font_path") or ""),
                            color_hex=str(tm.get("text_color") or "#FFFFFF"),
                            stroke_hex=str(tm.get("border_color") or "#0F0F0F"),
                            bg_hex=str(tm.get("background_color") or ""),
                            size=float(tm.get("font_size", 8.5)),
                            x_norm=float(tf.get("x", 0.0)),
                            y_norm=float(tf.get("y", -0.52)),
                            render_index=int(s.get("render_index", 14000)),
                            alpha=float(clip_cfg.get("alpha", 1.0)),
                            scale=float(sc.get("x", 1.0)),
                            segment_id=str(s.get("id") or s.get("segment_id") or f"text_{t_i}_{s_idx}"),
                            track_index=t_i,
                            rotation_deg=float(clip_cfg.get("rotation", 0.0)),
                        )
                    )
            elif ttype == "video":
                for s_idx, s in enumerate(segs):
                    vm = vid_mats.get(str(s.get("material_id") or ""), {})
                    vp_str = str(vm.get("path") or "")
                    if not vp_str:
                        continue
                    vp = Path(vp_str)
                    tr = s.get("target_timerange") or {}
                    s0 = int(tr.get("start", 0)) / 1_000_000.0
                    e0 = s0 + int(tr.get("duration", 0)) / 1_000_000.0
                    if (tname in ("subject_cutout_overlay", "studio_fx_subject_cutout") or tname.startswith("studio_fx_subject_cutout")) and vp.exists():
                        cutout_path = vp
                        cutouts.append({
                            "path": vp,
                            "start_sec": s0,
                            "end_sec": max(s0 + 0.1, e0),
                            "keyframes": list(s.get("common_keyframes") or []),
                            "clip": dict(s.get("clip") or {}),
                        })
                        continue
                    clip_cfg = s.get("clip") or {}
                    tf = clip_cfg.get("transform") or {}
                    sc = clip_cfg.get("scale") or {}
                    overlays.append({
                        "segment_id": str(s.get("id") or s.get("segment_id") or f"vid_{t_i}_{s_idx}"),
                        "track_index": t_i,
                        "track_name": tname,
                        "path": vp_str,
                        "is_video": vp.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".avi"),
                        "start_sec": s0,
                        "end_sec": max(s0 + 0.05, e0),
                        "x_norm": float(tf.get("x", 0.0)),
                        "y_norm": float(tf.get("y", 0.0)),
                        "scale_x": float(sc.get("x", 1.0)),
                        "scale_y": float(sc.get("y", 1.0)),
                        "rotation_deg": float(clip_cfg.get("rotation", 0.0)),
                        "alpha": float(clip_cfg.get("alpha", 1.0)),
                        "render_index": int(s.get("render_index", 14200)),
                        "uniform_scale_on": bool((s.get("uniform_scale") or {}).get("on", True)),
                        "keyframes": list(s.get("common_keyframes") or []),
                        "fx_card_spec": copy.deepcopy(s.get("fx_card_spec")) if isinstance(s.get("fx_card_spec"), dict) else None,
                    })

        return cls(
            draft_dir=draft_dir,
            canvas_width=int(info.get("canvas_width") or 1080),
            canvas_height=int(info.get("canvas_height") or 1920),
            duration_sec=max(0.25, float(info.get("duration_sec") or 5.0)),
            media_path=info.get("media_path"),
            primary_segments=info.get("segments") or [],
            masks_by_id=masks_by_id,
            chromas_by_id=chromas_by_id,
            filter_segments=filter_segs,
            effect_segments=fx_segs,
            captions=captions,
            overlays=overlays,
            subject_cutout_path=cutout_path,
            cutouts=cutouts,
        )

    def set_override(self, key: str, value: Any) -> None:
        """Apply a live non-destructive UI override in RAM (<0.05 ms)."""
        self._overrides[str(key)] = copy.deepcopy(value)

    def clear_overrides(self) -> None:
        self._overrides.clear()

    def set_layer_override(self, segment_id: str, patch: dict[str, Any]) -> None:
        """Apply per-segment spatial/style live edits in RAM for instant canvas & inspector feedback."""
        sid = str(segment_id or "").strip()
        if not sid:
            return
        cur = self._layer_overrides.setdefault(sid, {})
        cur.update(copy.deepcopy(patch))

    def clear_layer_overrides(self) -> None:
        self._layer_overrides.clear()

    def _map_primary_segment(self, tl_us: int) -> tuple[int, dict[str, Any] | None, float]:
        segs = self.primary_segments
        for idx, seg in enumerate(segs):
            tr = seg.get("target_timerange") or {}
            tl0 = int(tr.get("start", 0))
            tdur = max(1, int(tr.get("duration", 0)))
            if tl0 <= tl_us <= tl0 + tdur:
                sr_tr = seg.get("source_timerange") or tr
                s0 = int(sr_tr.get("start", 0)) / 1_000_000.0
                sdur = int(sr_tr.get("duration", tdur)) / 1_000_000.0
                spd = sdur / (tdur / 1_000_000.0)
                src_s = max(0.0, s0 + ((tl_us - tl0) / 1_000_000.0) * spd)
                return idx, seg, src_s
        if segs:
            return len(segs) - 1, segs[-1], max(0.0, tl_us / 1_000_000.0)
        return 0, None, max(0.0, tl_us / 1_000_000.0)

    def evaluate_at(self, tl_sec: float) -> EvaluatedFrameState:
        """Evaluate complete GPU shader & layer uniforms at timeline second ``tl_sec``."""
        t = max(0.0, min(self.duration_sec, float(tl_sec)))
        tl_us = int(round(t * 1_000_000.0))
        clip_idx, seg, src_s = self._map_primary_segment(tl_us)

        transform = TransformUniforms()
        chroma = ChromaUniforms()
        mask = MaskUniforms()
        color = ColorUniforms()
        fx = FxUniforms()
        effect_label = ""

        if seg is not None:
            tr = seg.get("target_timerange") or {}
            seg_local_us = max(0, tl_us - int(tr.get("start", 0)))
            clip_cfg = seg.get("clip") or {}
            tf = clip_cfg.get("transform") or {}
            sc = clip_cfg.get("scale") or {}
            transform.pos_x = float(tf.get("x", 0.0))
            transform.pos_y = float(tf.get("y", 0.0))
            transform.scale_x = float(sc.get("x", 1.0))
            transform.scale_y = float(sc.get("y", 1.0))
            transform.rotation_deg = float(clip_cfg.get("rotation", 0.0))
            transform.alpha = float(clip_cfg.get("alpha", 1.0))

            kfs = seg.get("common_keyframes") or []
            if kfs:
                kf_vals = evaluate_keyframe_list(kfs, seg_local_us)
                if "KFTypePositionX" in kf_vals:
                    transform.pos_x = kf_vals["KFTypePositionX"]
                if "KFTypePositionY" in kf_vals:
                    transform.pos_y = kf_vals["KFTypePositionY"]
                if "KFTypeScaleX" in kf_vals:
                    transform.scale_x = kf_vals["KFTypeScaleX"]
                    if (seg.get("uniform_scale") or {}).get("on", True) and "KFTypeScaleY" not in kf_vals:
                        transform.scale_y = kf_vals["KFTypeScaleX"]
                if "KFTypeScaleY" in kf_vals:
                    transform.scale_y = kf_vals["KFTypeScaleY"]
                if "KFTypeRotation" in kf_vals:
                    transform.rotation_deg = kf_vals["KFTypeRotation"]
                if "KFTypeAlpha" in kf_vals:
                    transform.alpha = kf_vals["KFTypeAlpha"]

            for ref_id in seg.get("extra_material_refs") or []:
                m_obj = self.masks_by_id.get(str(ref_id))
                if m_obj:
                    cfg = m_obj.get("config") or m_obj
                    sh_id, sh_nm = resolve_mask_shape_id(m_obj.get("resource_type") or m_obj.get("name"))
                    mask = MaskUniforms(
                        shape_id=sh_id,
                        shape_name=sh_nm,
                        center_x=float(cfg.get("centerX", cfg.get("center_x", 0.0))),
                        center_y=float(cfg.get("centerY", cfg.get("center_y", 0.0))),
                        width=max(0.02, float(cfg.get("width", 0.5))),
                        height=max(0.02, float(cfg.get("height", 0.5))),
                        rotation_deg=float(cfg.get("rotation", 0.0)),
                        feather=max(0.0, min(1.0, float(cfg.get("feather", 0.05)))),
                        round_corner=max(0.0, float(cfg.get("roundCorner", cfg.get("round_corner", 0.0)))),
                        invert=bool(cfg.get("invert", False)),
                    )
                c_obj = self.chromas_by_id.get(str(ref_id))
                if c_obj:
                    chroma = ChromaUniforms(
                        enabled=True,
                        color_rgb=_hex_to_unit_rgb(c_obj.get("color") or "#00FF00"),
                        intensity=max(0.0, min(1.0, float(c_obj.get("intensity", 0.2)))),
                        shadow=max(0.0, min(1.0, float(c_obj.get("shadow", 0.0)))),
                        edge_smooth=max(0.0, min(1.0, float(c_obj.get("edge_smooth", 0.05)))),
                        spill=max(0.0, min(1.0, float(c_obj.get("spill", 0.1)))),
                    )

        for item in self.filter_segments:
            tr = (item["segment"].get("target_timerange") or {})
            s0 = int(tr.get("start", 0))
            d0 = int(tr.get("duration", 0))
            if s0 <= tl_us <= s0 + d0:
                fname = str(item["material"].get("name") or "")
                fl = fname.lower()
                strength = max(0.0, min(1.0, float(item["material"].get("value", 0.65) or 0.65)))
                if any(k in fl for k in ("bw", "mono", "noir", "black", "黑白")):
                    color.saturation = max(0.0, 1.0 - strength)
                elif any(k in fl for k in ("warm", "sunset", "amber", "gold", "暖", "日落")):
                    color.temperature = max(color.temperature, 0.38 * strength)
                elif any(k in fl for k in ("cool", "teal", "cyber", "blue", "冷", "青")):
                    color.temperature = min(color.temperature, -0.38 * strength)
                else:
                    color.contrast = max(color.contrast, 1.0 + 0.18 * strength)
                effect_label = fname

        for item in self.effect_segments:
            tr = (item["segment"].get("target_timerange") or {})
            s0 = int(tr.get("start", 0))
            d0 = int(tr.get("duration", 0))
            if s0 <= tl_us <= s0 + d0:
                ename = str(item["material"].get("name") or "")
                mid, mname = resolve_fx_mode_id(ename)
                fx.mode_id = mid
                fx.mode_name = mname
                effect_label = ename or mname

        # Merge interactive RAM overrides from Coffee sliders / hover previews
        ov_color = self._overrides.get("color")
        if isinstance(ov_color, dict):
            for k, v in ov_color.items():
                if hasattr(color, k):
                    setattr(color, k, float(v))

        ov_mask = self._overrides.get("mask")
        if isinstance(ov_mask, dict):
            sh_name = ov_mask.get("shape_name")
            if sh_name is not None:
                sid, snm = resolve_mask_shape_id(str(sh_name))
                mask.shape_id = sid
                mask.shape_name = snm
            for k in ("center_x", "center_y", "width", "height", "rotation_deg", "feather", "round_corner"):
                if k in ov_mask:
                    setattr(mask, k, float(ov_mask[k]))
            if "invert" in ov_mask:
                mask.invert = bool(ov_mask["invert"])

        ov_chroma = self._overrides.get("chroma")
        if isinstance(ov_chroma, dict):
            if "enabled" in ov_chroma:
                chroma.enabled = bool(ov_chroma["enabled"])
            if "color_hex" in ov_chroma:
                chroma.color_rgb = _hex_to_unit_rgb(str(ov_chroma["color_hex"]))
            for k in ("intensity", "shadow", "edge_smooth", "spill"):
                if k in ov_chroma:
                    setattr(chroma, k, float(ov_chroma[k]))

        ov_fx = self._overrides.get("fx")
        if isinstance(ov_fx, dict):
            if "name" in ov_fx:
                mid, mname = resolve_fx_mode_id(str(ov_fx["name"]))
                fx.mode_id = mid
                fx.mode_name = mname
                effect_label = str(ov_fx["name"])
            if "intensity" in ov_fx:
                fx.intensity = max(0.0, min(1.0, float(ov_fx["intensity"])))
            if "blend_mode" in ov_fx:
                bm = str(ov_fx["blend_mode"]).strip().lower()
                fx.blend_mode_name = bm
                fx.blend_mode_id = BLEND_MODE_IDS.get(bm, 0)

        ov_tf = self._overrides.get("transform")
        if isinstance(ov_tf, dict):
            for k in ("pos_x", "pos_y", "scale_x", "scale_y", "rotation_deg", "alpha"):
                if k in ov_tf:
                    setattr(transform, k, float(ov_tf[k]))

        primary_seg_id = str(seg.get("id") or seg.get("segment_id") or "") if seg is not None else ""
        if primary_seg_id and primary_seg_id in self._layer_overrides:
            pov = self._layer_overrides[primary_seg_id]
            if "x" in pov:
                transform.pos_x = float(pov["x"])
            if "y" in pov:
                transform.pos_y = float(pov["y"])
            if "scale" in pov:
                transform.scale_x = float(pov["scale"])
                transform.scale_y = float(pov["scale"])
            if "scale_x" in pov:
                transform.scale_x = float(pov["scale_x"])
            if "scale_y" in pov:
                transform.scale_y = float(pov["scale_y"])
            if "rotation" in pov:
                transform.rotation_deg = float(pov["rotation"])
            if "alpha" in pov:
                transform.alpha = float(pov["alpha"])

        active_caps: list[CaptionLayerItem] = []
        for c in self.captions:
            ov = self._layer_overrides.get(c.segment_id, {})
            st_s = float(ov.get("start_sec", c.start_sec))
            du_s = ov.get("duration_sec")
            en_s = st_s + float(du_s) if du_s is not None else c.end_sec
            if st_s <= t <= en_s:
                active_caps.append(
                    CaptionLayerItem(
                        text=str(ov.get("text", c.text)),
                        start_sec=st_s,
                        end_sec=en_s,
                        font_path=str(ov.get("font_path", c.font_path)),
                        color_hex=str(ov.get("color_hex", c.color_hex)),
                        stroke_hex=str(ov.get("border_hex", c.stroke_hex)),
                        bg_hex=str(ov.get("bg_hex", c.bg_hex)),
                        glow_hex=str(ov.get("glow_hex", c.glow_hex)),
                        size=float(ov.get("font_size", c.size)),
                        x_norm=float(ov.get("x", c.x_norm)),
                        y_norm=float(ov.get("y", c.y_norm)),
                        render_index=c.render_index,
                        alpha=float(ov.get("alpha", c.alpha)),
                        scale=float(ov.get("scale", c.scale)),
                        segment_id=c.segment_id,
                        track_index=c.track_index,
                        rotation_deg=float(ov.get("rotation", c.rotation_deg)),
                    )
                )

        active_ovs: list[dict[str, Any]] = []
        for ov in self.overlays:
            sid = str(ov.get("segment_id") or "")
            patch = self._layer_overrides.get(sid, {})
            st_s = float(patch.get("start_sec", ov.get("start_sec", 0.0)))
            du_s = patch.get("duration_sec")
            en_s = st_s + float(du_s) if du_s is not None else float(ov.get("end_sec", 0.0))
            if st_s <= t <= en_s:
                merged = dict(ov)
                merged["local_sec"] = max(0.0, t - st_s)
                kfs = ov.get("keyframes") or []
                if kfs:
                    local_us = max(0, int(round((t - st_s) * 1_000_000.0)))
                    kf_vals = evaluate_keyframe_list(kfs, local_us)
                    if "KFTypePositionX" in kf_vals:
                        merged["x_norm"] = kf_vals["KFTypePositionX"]
                    if "KFTypePositionY" in kf_vals:
                        merged["y_norm"] = kf_vals["KFTypePositionY"]
                    if "KFTypeScaleX" in kf_vals:
                        merged["scale_x"] = kf_vals["KFTypeScaleX"]
                        if ov.get("uniform_scale_on", True) and "KFTypeScaleY" not in kf_vals:
                            merged["scale_y"] = kf_vals["KFTypeScaleX"]
                    if "KFTypeScaleY" in kf_vals:
                        merged["scale_y"] = kf_vals["KFTypeScaleY"]
                    if "KFTypeRotation" in kf_vals:
                        merged["rotation_deg"] = kf_vals["KFTypeRotation"]
                    if "KFTypeAlpha" in kf_vals:
                        merged["alpha"] = kf_vals["KFTypeAlpha"]
                if "x" in patch:
                    merged["x_norm"] = float(patch["x"])
                if "y" in patch:
                    merged["y_norm"] = float(patch["y"])
                if "scale" in patch:
                    merged["scale_x"] = float(patch["scale"])
                    merged["scale_y"] = float(patch["scale"])
                if "scale_x" in patch:
                    merged["scale_x"] = float(patch["scale_x"])
                if "scale_y" in patch:
                    merged["scale_y"] = float(patch["scale_y"])
                if "rotation" in patch:
                    merged["rotation_deg"] = float(patch["rotation"])
                if "alpha" in patch:
                    merged["alpha"] = float(patch["alpha"])
                if isinstance(merged.get("fx_card_spec"), dict):
                    import chart_renderer as cr

                    mot = cr.compute_card_layer_motion(merged, t, self.canvas_width, self.canvas_height)
                    merged["x_norm"] = mot["x_norm"]
                    merged["y_norm"] = mot["y_norm"]
                    merged["scale_x"] = mot["scale_x"]
                    merged["scale_y"] = mot["scale_y"]
                    merged["alpha"] = mot["alpha"]
                    merged["dynamic_motion"] = mot
                active_ovs.append(merged)
        active_ovs.sort(key=lambda item: int(item.get("render_index", 14200)))
        glass_rects = [
            ov["dynamic_motion"]["glass_rect"]
            for ov in active_ovs
            if isinstance(ov.get("dynamic_motion"), dict) and "glass_rect" in ov["dynamic_motion"]
        ]

        active_cutout_path: Path | None = None
        active_cutout_start = 0.0
        cutout_tf: TransformUniforms | None = None
        for cu in self.cutouts:
            if float(cu["start_sec"]) <= t <= float(cu["end_sec"]):
                active_cutout_path = Path(cu["path"])
                active_cutout_start = float(cu["start_sec"])
                c_cfg = cu.get("clip") or {}
                c_tf_d = c_cfg.get("transform") or {}
                c_sc_d = c_cfg.get("scale") or {}
                cutout_tf = TransformUniforms(
                    pos_x=float(c_tf_d.get("x", transform.pos_x)),
                    pos_y=float(c_tf_d.get("y", transform.pos_y)),
                    scale_x=float(c_sc_d.get("x", transform.scale_x)),
                    scale_y=float(c_sc_d.get("y", transform.scale_y)),
                    rotation_deg=float(c_cfg.get("rotation", transform.rotation_deg)),
                    alpha=float(c_cfg.get("alpha", 1.0)),
                )
                c_kfs = cu.get("keyframes") or []
                if c_kfs:
                    local_us = max(0, int(round((t - active_cutout_start) * 1_000_000.0)))
                    ck = evaluate_keyframe_list(c_kfs, local_us)
                    if "KFTypePositionX" in ck:
                        cutout_tf.pos_x = ck["KFTypePositionX"]
                    if "KFTypePositionY" in ck:
                        cutout_tf.pos_y = ck["KFTypePositionY"]
                    if "KFTypeScaleX" in ck:
                        cutout_tf.scale_x = ck["KFTypeScaleX"]
                        if "KFTypeScaleY" not in ck:
                            cutout_tf.scale_y = ck["KFTypeScaleX"]
                    if "KFTypeScaleY" in ck:
                        cutout_tf.scale_y = ck["KFTypeScaleY"]
                    if "KFTypeRotation" in ck:
                        cutout_tf.rotation_deg = ck["KFTypeRotation"]
                    if "KFTypeAlpha" in ck:
                        cutout_tf.alpha = ck["KFTypeAlpha"]
                else:
                    cutout_tf = transform
                break
        if active_cutout_path is None and self.subject_cutout_path is not None and not self.cutouts:
            active_cutout_path = self.subject_cutout_path
            cutout_tf = transform

        return EvaluatedFrameState(
            tl_sec=t,
            src_sec=src_s,
            clip_index=clip_idx,
            media_path=self.media_path,
            transform=transform,
            chroma=chroma,
            mask=mask,
            color=color,
            fx=fx,
            primary_segment_id=primary_seg_id,
            active_captions=active_caps,
            active_overlays=active_ovs,
            subject_cutout_path=active_cutout_path,
            subject_cutout_start_sec=active_cutout_start,
            cutout_transform=cutout_tf,
            glass_rects=glass_rects,
            canvas_width=self.canvas_width,
            canvas_height=self.canvas_height,
            active_effect_label=effect_label,
        )
