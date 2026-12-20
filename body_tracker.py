"""Subject landmark tracking & transparent subject cutout builder for CapCut Studio.

Powers:
  - MediaPipe 468-pt FaceLandmarker (`face_landmarker.task`) -> exact crown (#10),
    eye tilt (#33/#263), & lip aperture (#13/#14), with YuNet/Haar fallback
  - MediaPipe 21-joint HandLandmarker (`hand_landmarker.task`) -> exact index/thumb
    pinch tip (#8/#4), plus 33-joint PoseLandmarker (`pose_landmarker_lite.task`)
    wrist/shoulder fallback & YCrCb skin-motion backup
  - Smooth CapCut-coordinate keyframes for:
      * 'above_head'   -> follows directly above speaker's head
      * 'head_arc'     -> tracked tilted arc above head (pairs with CapCut '上弧' arc)
      * 'mouth_origin' -> shoots/expands cleanly from speaker's mouth to target zone
      * 'hand_origin'  -> springs cleanly out of active hand/gesture fingertip
  - 'behind_subject' transparent RGBA cutout overlay rendering via MediaPipe
    selfie_segmenter.tflite + FFmpeg qtrle .mov for editable layered CapCut tracks.
"""

from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from naifu_zoom_port import build_capcut_curved_kf_list

ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "repos" / "claude-video-effects" / "models"


@dataclass(frozen=True)
class SubjectAnchorSample:
    t_sec: float
    head_cx: float       # CapCut normalized X (-1..1, center=0)
    head_top_y: float    # CapCut normalized Y (-1 bottom .. +1 top)
    head_tilt_deg: float # roll angle between eyes
    mouth_x: float
    mouth_y: float
    hand_x: float
    hand_y: float
    has_face: bool
    mouth_open: float = 0.0
    shoulder_y: float = -0.15
    has_hand: bool = False
    left_shoulder_x: float = -0.34
    right_shoulder_x: float = 0.34
    shoulder_w: float = 0.68
    face_scale_rel: float = 1.0


def _norm_to_capcut_x(nx: float) -> float:
    return round(max(-0.92, min(0.92, float(nx) * 2.0 - 1.0)), 4)


def _norm_to_capcut_y(ny: float) -> float:
    return round(max(-0.92, min(0.92, 1.0 - float(ny) * 2.0)), 4)


def _init_mp_landmarkers() -> tuple[Any, Any, Any, Any]:
    """Initialize MediaPipe Face, Hand, and Pose Task landmarkers when .task models exist."""
    face_lm = hand_lm = pose_lm = mp_mod = None
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mp_py
        from mediapipe.tasks.python import vision

        mp_mod = mp
        fp = MODELS_DIR / "face_landmarker.task"
        if fp.exists():
            face_lm = vision.FaceLandmarker.create_from_options(
                vision.FaceLandmarkerOptions(
                    base_options=mp_py.BaseOptions(model_asset_path=str(fp)),
                    num_faces=1,
                    min_face_detection_confidence=0.45,
                )
            )
        hp = MODELS_DIR / "hand_landmarker.task"
        if hp.exists():
            hand_lm = vision.HandLandmarker.create_from_options(
                vision.HandLandmarkerOptions(
                    base_options=mp_py.BaseOptions(model_asset_path=str(hp)),
                    num_hands=2,
                    min_hand_detection_confidence=0.45,
                )
            )
        pp = MODELS_DIR / "pose_landmarker_lite.task"
        if pp.exists():
            pose_lm = vision.PoseLandmarker.create_from_options(
                vision.PoseLandmarkerOptions(
                    base_options=mp_py.BaseOptions(model_asset_path=str(pp)),
                    num_poses=1,
                    min_pose_detection_confidence=0.45,
                )
            )
    except Exception:
        pass
    return mp_mod, face_lm, hand_lm, pose_lm


def _px_to_capcut_x(px: float, w: float) -> float:
    return round(max(-0.92, min(0.92, (px / max(1.0, w)) * 2.0 - 1.0)), 4)


def _px_to_capcut_y(py: float, h: float) -> float:
    return round(max(-0.92, min(0.92, 1.0 - (py / max(1.0, h)) * 2.0)), 4)


def _detect_hand_point(
    frame_bgr: np.ndarray,
    prev_gray: np.ndarray | None,
    face_px: tuple[float, float, float, float] | None,
) -> tuple[float, float] | None:
    """Estimate active hand/gesture pixel point outside the face box using YCrCb skin + motion energy."""
    fh, fw = frame_bgr.shape[:2]
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    ycrcb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2YCrCb)
    skin = cv2.inRange(ycrcb, np.array([0, 133, 77], dtype=np.uint8), np.array([255, 173, 127], dtype=np.uint8))

    if prev_gray is not None and prev_gray.shape == gray.shape:
        diff = cv2.absdiff(gray, prev_gray)
        _, mot = cv2.threshold(diff, 18, 255, cv2.THRESH_BINARY)
        mask = cv2.bitwise_and(skin, mot)
    else:
        mask = skin

    if face_px is not None:
        fx, fy, fbw, fbh = face_px
        # Mask out head/neck region so face motion isn't mistaken for hand gesture
        x0 = max(0, int(fx - fbw * 0.25))
        x1 = min(fw, int(fx + fbw * 1.25))
        y0 = max(0, int(fy - fbh * 0.35))
        y1 = min(fh, int(fy + fbh * 1.35))
        mask[y0:y1, x0:x1] = 0

    ys, xs = np.where(mask > 0)
    if len(xs) < 25:
        return None
    return float(np.median(xs)), float(np.median(ys))


def track_subject_anchors(
    media_path: Path,
    segments: list[dict[str, Any]],
    *,
    sample_fps: float = 6.0,
    time_window: tuple[float, float] | None = None,
    time_windows: list[tuple[float, float]] | None = None,
) -> list[SubjectAnchorSample]:
    """Sample speaker head, eyes, mouth, and hand-gesture coordinates along active timeline."""
    cap = cv2.VideoCapture(str(media_path))
    if not cap.isOpened():
        return []

    mp_mod, face_lm, hand_lm, pose_lm = _init_mp_landmarkers()
    yunet_path = MODELS_DIR / "yunet.onnx"
    yunet = None
    haar = None
    if face_lm is None and yunet_path.exists():
        try:
            yunet = cv2.FaceDetectorYN.create(str(yunet_path), "", (320, 320), 0.65, 0.3, 5000)
        except Exception:
            yunet = None
    if face_lm is None and yunet is None:
        hp = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        if hp.exists():
            haar = cv2.CascadeClassifier(str(hp))

    # Build timeline -> source mapping
    intervals: list[tuple[float, float, float, float]] = []
    total_tl = 0.0
    for seg in segments:
        tr = seg.get("target_timerange") or {}
        sr = seg.get("source_timerange") or tr
        s0 = int(sr.get("start", 0)) / 1_000_000.0
        sdur = int(sr.get("duration", 0)) / 1_000_000.0
        tl0 = int(tr.get("start", 0)) / 1_000_000.0
        tdur = int(tr.get("duration", 0)) / 1_000_000.0
        if sdur > 0 and tdur > 0:
            intervals.append((s0, s0 + sdur, tl0, sdur / tdur))
            total_tl = max(total_tl, tl0 + tdur)
    if total_tl <= 0.05:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        n_f = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
        total_tl = max(0.5, float(n_f) / max(float(fps), 1.0))
        intervals = [(0.0, total_tl, 0.0, 1.0)]

    dt = 1.0 / max(2.0, min(15.0, sample_fps))
    raw: list[SubjectAnchorSample] = []
    prev_small_gray: np.ndarray | None = None
    last_good = (0.0, 0.42, 0.0, 0.0, 0.15, 0.25, -0.35, 0.0, -0.15, -0.34, 0.34, 1.0)

    try:
        requested_windows = list(time_windows or ([time_window] if time_window else [(0.0, total_tl)]))
        clipped_windows = sorted(
            (max(0.0, float(start)), min(total_tl, float(end)))
            for start, end in requested_windows
            if float(end) > float(start)
        )
        windows: list[tuple[float, float]] = []
        for start, end in clipped_windows:
            if end <= start:
                continue
            if windows and start <= windows[-1][1] + dt:
                windows[-1] = (windows[-1][0], max(windows[-1][1], end))
            else:
                windows.append((start, end))
        if not windows:
            return []
        window_end = windows[-1][1]
        t_tl = math.ceil(windows[0][0] / dt) * dt
        while t_tl <= window_end + 1e-4:
            in_window = False
            for next_start, next_end in windows:
                if t_tl < next_start:
                    t_tl = math.ceil(next_start / dt) * dt
                    prev_small_gray = None
                    break
                if next_start <= t_tl <= next_end + 1e-4:
                    in_window = True
                    break
            else:
                break
            if not in_window:
                continue

            t_src = t_tl
            for s0, s1, tl0, spd in intervals:
                tl1 = tl0 + (s1 - s0) / spd
                if tl0 <= t_tl <= tl1:
                    t_src = min(s1, s0 + (t_tl - tl0) * spd)
                    break

            cap.set(cv2.CAP_PROP_POS_MSEC, t_src * 1000.0)
            ok, frame = cap.read()
            if not ok or frame is None:
                t_tl += dt
                continue

            fh, fw = frame.shape[:2]
            max_w = 480
            sc = max_w / float(fw) if fw > max_w else 1.0
            sdw = max(2, int(round(fw * sc)))
            sdh = max(2, int(round(fh * sc)))
            small = cv2.resize(frame, (sdw, sdh)) if sc != 1.0 else frame
            small_gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

            face_box: tuple[float, float, float, float] | None = None
            head_cx, head_top_y, tilt_deg = last_good[0], last_good[1], last_good[2]
            mouth_x, mouth_y = last_good[3], last_good[4]
            mouth_open, shoulder_y = last_good[7], last_good[8]
            left_sh_x, right_sh_x, face_scale_rel = last_good[9], last_good[10], last_good[11]
            has_face = False
            has_hand = False
            hand_x, hand_y = last_good[5], last_good[6]

            mp_img = None
            if mp_mod is not None and (face_lm is not None or hand_lm is not None or pose_lm is not None):
                rgb_small = np.ascontiguousarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
                mp_img = mp_mod.Image(image_format=mp_mod.ImageFormat.SRGB, data=rgb_small)

            # 1) MediaPipe 468-pt FaceLandmarker
            if face_lm is not None and mp_img is not None:
                try:
                    f_res = face_lm.detect(mp_img)
                    if f_res.face_landmarks:
                        fl = f_res.face_landmarks[0]
                        crown = fl[10]
                        reye = fl[33]
                        leye = fl[263]
                        ulip = fl[13]
                        llip = fl[14]
                        xs = [p.x * sdw for p in fl]
                        ys = [p.y * sdh for p in fl]
                        face_box = (min(xs), min(ys), max(10.0, max(xs) - min(xs)), max(10.0, max(ys) - min(ys)))
                        head_cx = _norm_to_capcut_x(crown.x)
                        head_top_y = round(min(0.92, _norm_to_capcut_y(crown.y) + 0.08), 4)
                        dx_eye = (leye.x - reye.x) * sdw
                        dy_eye = (leye.y - reye.y) * sdh
                        if abs(dx_eye) > 1.0:
                            tilt_deg = round(max(-24.0, min(24.0, math.degrees(math.atan2(dy_eye, dx_eye)))), 2)
                        mouth_x = _norm_to_capcut_x(0.5 * (ulip.x + llip.x))
                        mouth_y = _norm_to_capcut_y(0.5 * (ulip.y + llip.y))
                        mouth_open = round(max(0.0, abs(llip.y - ulip.y) * 10.0), 3)
                        has_face = True
                except Exception:
                    pass

            # YuNet / Haar fallback if FaceLandmarker absent or missed frame
            if not has_face and yunet is not None:
                yunet.setInputSize((sdw, sdh))
                _status, faces = yunet.detect(small)
                if faces is not None and len(faces) > 0:
                    f = max(faces, key=lambda r: float(r[2]) * float(r[3]))
                    fx, fy, fbw, fbh = float(f[0]), float(f[1]), float(f[2]), float(f[3])
                    rx, ry = float(f[4]), float(f[5])
                    lx, ly = float(f[6]), float(f[7])
                    mrx, mry = float(f[10]), float(f[11])
                    mlx, mly = float(f[12]), float(f[13])
                    face_box = (fx, fy, fbw, fbh)
                    head_cx = _px_to_capcut_x(fx + fbw * 0.5, sdw)
                    head_top_y = _px_to_capcut_y(max(4.0, fy - fbh * 0.34), sdh)
                    if abs(lx - rx) > 1.0:
                        tilt_deg = round(max(-20.0, min(20.0, math.degrees(math.atan2(ly - ry, lx - rx)))), 2)
                    mouth_x = _px_to_capcut_x(0.5 * (mrx + mlx), sdw)
                    mouth_y = _px_to_capcut_y(0.5 * (mry + mly), sdh)
                    has_face = True
            elif not has_face and haar is not None:
                faces_h = haar.detectMultiScale(small_gray, 1.15, 4, minSize=(28, 28))
                if len(faces_h) > 0:
                    fx, fy, fbw, fbh = max(faces_h, key=lambda r: int(r[2]) * int(r[3]))
                    face_box = (float(fx), float(fy), float(fbw), float(fbh))
                    head_cx = _px_to_capcut_x(fx + fbw * 0.5, sdw)
                    head_top_y = _px_to_capcut_y(max(4.0, fy - fbh * 0.34), sdh)
                    tilt_deg = 0.0
                    mouth_x = head_cx
                    mouth_y = _px_to_capcut_y(fy + fbh * 0.78, sdh)
                    has_face = True

            # 2) MediaPipe 21-joint HandLandmarker (exact index #8 / thumb #4 pinch origin)
            if hand_lm is not None and mp_img is not None:
                try:
                    h_res = hand_lm.detect(mp_img)
                    if h_res.hand_landmarks:
                        # Prefer the most raised/active hand (lowest image y coordinate on index tip #8)
                        best_h = min(h_res.hand_landmarks, key=lambda hl: hl[8].y)
                        idx_tip = best_h[8]
                        th_tip = best_h[4]
                        hand_x = _norm_to_capcut_x(0.65 * idx_tip.x + 0.35 * th_tip.x)
                        hand_y = _norm_to_capcut_y(0.65 * idx_tip.y + 0.35 * th_tip.y)
                        has_hand = True
                except Exception:
                    pass

            # 3) MediaPipe 33-joint PoseLandmarker (shoulder line + L/R shoulder X + wrist fallback)
            has_pose_shoulders = False
            if pose_lm is not None and mp_img is not None:
                try:
                    p_res = pose_lm.detect(mp_img)
                    if p_res.pose_landmarks:
                        pl = p_res.pose_landmarks[0]
                        if len(pl) > 16:
                            shoulder_y = _norm_to_capcut_y(0.5 * (pl[11].y + pl[12].y))
                            sx_a = _norm_to_capcut_x(pl[11].x)
                            sx_b = _norm_to_capcut_x(pl[12].x)
                            left_sh_x = min(sx_a, sx_b)
                            right_sh_x = max(sx_a, sx_b)
                            has_pose_shoulders = True
                            if not has_hand:
                                lw, rw = pl[15], pl[16]
                                cand = lw if lw.y <= rw.y else rw
                                if getattr(cand, "visibility", 1.0) >= 0.38:
                                    hand_x = _norm_to_capcut_x(cand.x)
                                    hand_y = _norm_to_capcut_y(cand.y)
                                    has_hand = True
                except Exception:
                    pass

            if face_box is not None:
                face_scale_rel = round(max(0.55, min(1.75, float(face_box[2]) / max(1.0, sdw * 0.24))), 3)
            if not has_pose_shoulders and has_face:
                half_sh = 0.34 * face_scale_rel
                left_sh_x = round(max(-0.92, head_cx - half_sh), 4)
                right_sh_x = round(min(0.92, head_cx + half_sh), 4)
            shoulder_w = round(max(0.24, abs(right_sh_x - left_sh_x)), 4)

            # 4) Optical skin-motion fallback if neither Hand nor Pose found hand
            if not has_hand:
                hp = _detect_hand_point(small, prev_small_gray, face_box)
                if hp is not None:
                    hand_x = _px_to_capcut_x(hp[0], sdw)
                    hand_y = _px_to_capcut_y(hp[1], sdh)

            prev_small_gray = small_gray
            last_good = (
                head_cx, head_top_y, tilt_deg, mouth_x, mouth_y,
                hand_x, hand_y, mouth_open, shoulder_y,
                left_sh_x, right_sh_x, face_scale_rel,
            )
            raw.append(
                SubjectAnchorSample(
                    t_sec=round(t_tl, 3),
                    head_cx=head_cx,
                    head_top_y=head_top_y,
                    head_tilt_deg=tilt_deg,
                    mouth_x=mouth_x,
                    mouth_y=mouth_y,
                    hand_x=hand_x,
                    hand_y=hand_y,
                    has_face=has_face,
                    mouth_open=mouth_open,
                    shoulder_y=shoulder_y,
                    has_hand=has_hand,
                    left_shoulder_x=left_sh_x,
                    right_shoulder_x=right_sh_x,
                    shoulder_w=shoulder_w,
                    face_scale_rel=face_scale_rel,
                )
            )
            t_tl += dt
    finally:
        cap.release()
        for lm in (face_lm, hand_lm, pose_lm):
            if lm is not None:
                try:
                    lm.close()
                except Exception:
                    pass

    # Smooth trajectory with lightweight EMA to keep CapCut keyframes butter-smooth
    if len(raw) < 2:
        return raw
    alpha = 0.40
    smoothed: list[SubjectAnchorSample] = [raw[0]]
    for cur in raw[1:]:
        prv = smoothed[-1]
        smoothed.append(
            SubjectAnchorSample(
                t_sec=cur.t_sec,
                head_cx=round(prv.head_cx + (cur.head_cx - prv.head_cx) * alpha, 4),
                head_top_y=round(prv.head_top_y + (cur.head_top_y - prv.head_top_y) * alpha, 4),
                head_tilt_deg=round(prv.head_tilt_deg + (cur.head_tilt_deg - prv.head_tilt_deg) * alpha, 2),
                mouth_x=round(prv.mouth_x + (cur.mouth_x - prv.mouth_x) * alpha, 4),
                mouth_y=round(prv.mouth_y + (cur.mouth_y - prv.mouth_y) * alpha, 4),
                hand_x=round(prv.hand_x + (cur.hand_x - prv.hand_x) * alpha, 4),
                hand_y=round(prv.hand_y + (cur.hand_y - prv.hand_y) * alpha, 4),
                has_face=cur.has_face,
                mouth_open=round(prv.mouth_open + (cur.mouth_open - prv.mouth_open) * alpha, 3),
                shoulder_y=round(prv.shoulder_y + (cur.shoulder_y - prv.shoulder_y) * alpha, 4),
                has_hand=cur.has_hand,
            )
        )
    return smoothed


def _sample_anchor_at(samples: list[SubjectAnchorSample], t_sec: float) -> SubjectAnchorSample:
    if not samples:
        return SubjectAnchorSample(t_sec, 0.0, 0.42, 0.0, 0.0, 0.12, 0.20, -0.35, False)
    if t_sec <= samples[0].t_sec:
        return samples[0]
    if t_sec >= samples[-1].t_sec:
        return samples[-1]
    for a, b in zip(samples, samples[1:]):
        if a.t_sec <= t_sec <= b.t_sec:
            if b.t_sec <= a.t_sec + 1e-6:
                return b
            f = (t_sec - a.t_sec) / (b.t_sec - a.t_sec)
            return SubjectAnchorSample(
                t_sec=t_sec,
                head_cx=round(a.head_cx + (b.head_cx - a.head_cx) * f, 4),
                head_top_y=round(a.head_top_y + (b.head_top_y - a.head_top_y) * f, 4),
                head_tilt_deg=round(a.head_tilt_deg + (b.head_tilt_deg - a.head_tilt_deg) * f, 2),
                mouth_x=round(a.mouth_x + (b.mouth_x - a.mouth_x) * f, 4),
                mouth_y=round(a.mouth_y + (b.mouth_y - a.mouth_y) * f, 4),
                hand_x=round(a.hand_x + (b.hand_x - a.hand_x) * f, 4),
                hand_y=round(a.hand_y + (b.hand_y - a.hand_y) * f, 4),
                has_face=a.has_face or b.has_face,
            )
    return samples[-1]


SPATIAL_MODES: tuple[str, ...] = (
    "standard_overlay",
    "above_head",
    "head_arc",
    "mouth_origin",
    "hand_origin",
    "face_side",
    "chest_torso",
    "empty_space",
    "custom_point",
    "behind_subject",
)


def build_body_tracked_caption_kfs(
    samples: list[SubjectAnchorSample],
    start_sec: float,
    dur_us: int,
    base_y_pos: float,
    mode: str,
    *,
    enter_ms: int = 220,
    overshoot_ratio: float = 1.10,
    fallback_mode: str = "empty_space",
    origin_point: tuple[float, float] | None = None,
    open_space_pos: tuple[float, float] | None = None,
) -> tuple[list[dict[str, Any]], float, float]:
    """Build CapCut native curved keyframe lists anchoring a TextSegment to head/mouth/hand/empty-space/custom point.

    Automatically switches to `fallback_mode` if the primary landmark (e.g., hand or face) is absent in this window.
    Returns `(keyframe_lists, initial_x, initial_y)`.
    """
    dur_sec = dur_us / 1_000_000.0
    end_sec = start_sec + dur_sec
    win_samples = [s for s in samples if start_sec - 0.15 <= s.t_sec <= end_sec + 0.15]
    if not win_samples:
        win_samples = [_sample_anchor_at(samples, start_sec)]
    a0 = _sample_anchor_at(samples, start_sec)

    has_real_face = any(s.has_face for s in win_samples)
    has_real_hand = any(getattr(s, "has_hand", False) for s in win_samples)
    any_video_face = any(s.has_face for s in samples)

    eff_mode = mode
    if fallback_mode != "none":
        if mode == "hand_origin" and not has_real_hand:
            fb = fallback_mode if fallback_mode in SPATIAL_MODES and fallback_mode != "hand_origin" else "empty_space"
            if fb in ("above_head", "head_arc", "mouth_origin", "face_side", "chest_torso") and not has_real_face and any_video_face:
                fb = "empty_space"
            eff_mode = fb
        elif eff_mode in ("above_head", "head_arc", "mouth_origin", "face_side", "chest_torso") and not has_real_face and any_video_face:
            eff_mode = "empty_space" if fallback_mode == "empty_space" else "standard_overlay"

    anim_us = min(dur_us // 2, max(60_000, enter_ms * 1000))

    if eff_mode == "custom_point":
        ox, oy = origin_point if origin_point is not None else (0.0, -0.25)
        ox = round(max(-0.90, min(0.90, float(ox))), 4)
        oy = round(max(-0.90, min(0.90, float(oy))), 4)
        kfs = [
            build_capcut_curved_kf_list("KFTypePositionX", [(0, ox), (anim_us, 0.0)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypePositionY", [(0, oy), (anim_us, base_y_pos)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.25), (anim_us, round(overshoot_ratio, 3)), (min(dur_us, anim_us + 90_000), 1.0)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (max(40_000, anim_us // 2), 1.0)], "Ease In-Out"),
        ]
        return kfs, 0.0, base_y_pos

    if eff_mode == "empty_space":
        if open_space_pos is not None:
            ex, ey = float(open_space_pos[0]), float(open_space_pos[1])
        else:
            ex = -0.36 if a0.head_cx >= 0.0 else 0.36
            ey = base_y_pos
        ex = round(max(-0.78, min(0.78, ex)), 4)
        ey = round(max(-0.82, min(0.82, ey)), 4)
        kfs = [
            build_capcut_curved_kf_list("KFTypePositionX", [(0, ex)], "Ease In-Out"),
            build_capcut_curved_kf_list("KFTypePositionY", [(0, ey + 0.03), (anim_us, ey)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.78), (anim_us // 2, round(overshoot_ratio, 3)), (anim_us, 1.0)], "Snap Out (Smooth Settle)"),
        ]
        return kfs, ex, ey

    if eff_mode == "face_side":
        px_pts: list[tuple[int, float]] = []
        py_pts: list[tuple[int, float]] = []
        step_us = 180_000
        t_us = 0
        while t_us <= dur_us:
            a = _sample_anchor_at(samples, start_sec + t_us / 1_000_000.0)
            side = -0.40 if a.head_cx >= 0.0 else 0.40
            px_pts.append((t_us, round(max(-0.78, min(0.78, a.head_cx + side)), 4)))
            py_pts.append((t_us, round(max(-0.78, min(0.78, a.mouth_y + 0.12)), 4)))
            if t_us == dur_us:
                break
            t_us = min(dur_us, t_us + step_us)
        kfs = [
            build_capcut_curved_kf_list("KFTypePositionX", px_pts, "Ease In-Out"),
            build_capcut_curved_kf_list("KFTypePositionY", py_pts, "Ease In-Out"),
            build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.75), (anim_us // 2, round(overshoot_ratio, 3)), (anim_us, 1.0)], "Snap Out (Smooth Settle)"),
        ]
        return kfs, px_pts[0][1], py_pts[0][1]

    if eff_mode == "chest_torso":
        sy = round(max(-0.82, min(0.50, a0.shoulder_y - 0.16)), 4)
        kfs = [
            build_capcut_curved_kf_list("KFTypePositionX", [(0, round(a0.head_cx * 0.5, 4))], "Ease In-Out"),
            build_capcut_curved_kf_list("KFTypePositionY", [(0, sy - 0.04), (anim_us, sy)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.75), (anim_us // 2, round(overshoot_ratio, 3)), (anim_us, 1.0)], "Snap Out (Smooth Settle)"),
        ]
        return kfs, round(a0.head_cx * 0.5, 4), sy

    if eff_mode in ("above_head", "head_arc"):
        px_pts = []
        py_pts = []
        rot_pts: list[tuple[int, float]] = []
        step_us = 180_000
        t_us = 0
        while t_us <= dur_us:
            a = _sample_anchor_at(samples, start_sec + t_us / 1_000_000.0)
            y_off = min(0.85, max(-0.80, a.head_top_y + 0.08))
            px_pts.append((t_us, a.head_cx))
            py_pts.append((t_us, round(y_off, 4)))
            if eff_mode == "head_arc":
                rot_pts.append((t_us, round(a.head_tilt_deg * 0.65, 2)))
            if t_us == dur_us:
                break
            t_us = min(dur_us, t_us + step_us)

        kfs = [
            build_capcut_curved_kf_list("KFTypePositionX", px_pts, "Ease In-Out"),
            build_capcut_curved_kf_list("KFTypePositionY", py_pts, "Ease In-Out"),
            build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.76), (anim_us // 2, round(overshoot_ratio, 3)), (anim_us, 1.0)], "Snap Out (Smooth Settle)"),
        ]
        if eff_mode == "head_arc" and rot_pts:
            kfs.append(build_capcut_curved_kf_list("KFTypeRotation", rot_pts, "Ease In-Out"))
        return kfs, px_pts[0][1], py_pts[0][1]

    if eff_mode in ("mouth_origin", "hand_origin"):
        orig_x = a0.mouth_x if eff_mode == "mouth_origin" else a0.hand_x
        orig_y = a0.mouth_y if eff_mode == "mouth_origin" else a0.hand_y
        end_x = round(a0.head_cx * 0.25, 4)
        kfs = [
            build_capcut_curved_kf_list("KFTypePositionX", [(0, orig_x), (anim_us, end_x)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypePositionY", [(0, orig_y), (anim_us, base_y_pos)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypeScaleX", [(0, 0.24), (anim_us, round(overshoot_ratio, 3)), (min(dur_us, anim_us + 90_000), 1.0)], "Snap Out (Smooth Settle)"),
            build_capcut_curved_kf_list("KFTypeAlpha", [(0, 0.0), (max(40_000, anim_us // 2), 1.0)], "Ease In-Out"),
        ]
        return kfs, end_x, base_y_pos

    return [], 0.0, base_y_pos


# ---------------------------------------------------------------------------
# Behind-Subject Transparent Cutout Overlay Renderer
# ---------------------------------------------------------------------------

def render_subject_cutout_overlay(
    media_path: Path,
    segments: list[dict[str, Any]],
    out_mov_path: Path,
    *,
    max_width: int = 1080,
    time_window: tuple[float, float] | None = None,
) -> tuple[Path, float]:
    """Render an alpha-transparent foreground subject overlay (.mov qtrle ARGB) for behind-person layers."""
    import mediapipe as mp
    from mediapipe.tasks import python as mp_py
    from mediapipe.tasks.python import vision

    seg_model = MODELS_DIR / "selfie_segmenter.tflite"
    if not seg_model.exists():
        raise FileNotFoundError(f"Missing segmentation model: {seg_model}")

    cap = cv2.VideoCapture(str(media_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open source video: {media_path}")

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1080)
    src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1920)
    if src_w > max_width:
        sc = max_width / float(src_w)
        out_w = max_width - (max_width % 2)
        out_h = max(2, int(round(src_h * sc)) - (int(round(src_h * sc)) % 2))
    else:
        out_w = src_w - (src_w % 2)
        out_h = src_h - (src_h % 2)

    out_mov_path.parent.mkdir(parents=True, exist_ok=True)
    # Build source intervals matching active CapCut video track segments (optionally windowed)
    intervals: list[tuple[float, float, float]] = []
    total_tl_dur = 0.0
    tl_cursor = 0.0
    for seg in segments:
        tr = seg.get("target_timerange") or {}
        sr = seg.get("source_timerange") or tr
        s0 = int(sr.get("start", 0)) / 1_000_000.0
        sdur = int(sr.get("duration", 0)) / 1_000_000.0
        tl_s = int(tr.get("start", round(tl_cursor * 1_000_000))) / 1_000_000.0
        tl_dur = int(tr.get("duration", 0)) / 1_000_000.0
        tl_e = tl_s + tl_dur
        tl_cursor = max(tl_cursor, tl_e)
        if sdur > 0 and tl_dur > 0:
            spd_inv = tl_dur / sdur
            if time_window is not None:
                ws, we = float(time_window[0]), float(time_window[1])
                ov_s = max(tl_s, ws)
                ov_e = min(tl_e, we)
                if ov_e <= ov_s + 0.02:
                    continue
                src_a = s0 + (ov_s - tl_s) / max(spd_inv, 0.05)
                src_b = s0 + (ov_e - tl_s) / max(spd_inv, 0.05)
                intervals.append((src_a, src_b, spd_inv))
                total_tl_dur += (ov_e - ov_s)
            else:
                intervals.append((s0, s0 + sdur, spd_inv))
                total_tl_dur += tl_dur
    if not intervals:
        n_f = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        raw_dur = max(0.2, n_f / fps)
        if time_window is not None:
            ws = max(0.0, float(time_window[0]))
            we = min(raw_dur, max(ws + 0.2, float(time_window[1])))
            total_tl_dur = we - ws
            intervals = [(ws, we, 1.0)]
        else:
            total_tl_dur = raw_dur
            intervals = [(0.0, total_tl_dur, 1.0)]

    opts = vision.ImageSegmenterOptions(
        base_options=mp_py.BaseOptions(model_asset_path=str(seg_model)),
        output_category_mask=False,
        output_confidence_masks=True,
    )
    segmenter = vision.ImageSegmenter.create_from_options(opts)

    ffmpeg_cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "argb", "-s", f"{out_w}x{out_h}", "-r", f"{fps:.3f}", "-i", "pipe:0",
        "-an", "-c:v", "qtrle", "-pix_fmt", "argb", str(out_mov_path),
    ]
    ff = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    dt = 1.0 / fps
    try:
        for s0, s1, spd_inv in intervals:
            seg_tl_dur = (s1 - s0) * spd_inv
            n_frames = max(1, int(round(seg_tl_dur * fps)))
            linear_read = abs(spd_inv - 1.0) < 0.02
            if linear_read:
                cap.set(cv2.CAP_PROP_POS_MSEC, s0 * 1000.0)
            for f_k in range(n_frames):
                if not linear_read:
                    t_src = min(s1, s0 + (f_k * dt) / max(spd_inv, 0.05))
                    cap.set(cv2.CAP_PROP_POS_MSEC, t_src * 1000.0)
                ok, frame = cap.read()
                if not ok or frame is None:
                    break
                if frame.shape[1] != out_w or frame.shape[0] != out_h:
                    frame = cv2.resize(frame, (out_w, out_h))
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                res = segmenter.segment(mp_img)
                conf = res.confidence_masks[0].numpy_view() if res.confidence_masks else np.zeros((out_h, out_w), dtype=np.float32)
                if conf.shape[0] != out_h or conf.shape[1] != out_w:
                    conf = cv2.resize(conf, (out_w, out_h))
                # Soft-edge matte: threshold >= 0.35 with Gaussian feathering for clean edges
                alpha_f = np.clip((conf - 0.35) / 0.35, 0.0, 1.0)
                alpha_u8 = cv2.GaussianBlur((alpha_f * 255.0).astype(np.uint8), (5, 5), 0)
                # FFmpeg ARGB byte order: [A, R, G, B]
                argb = np.empty((out_h, out_w, 4), dtype=np.uint8)
                argb[:, :, 0] = alpha_u8
                argb[:, :, 1] = rgb[:, :, 0]
                argb[:, :, 2] = rgb[:, :, 1]
                argb[:, :, 3] = rgb[:, :, 2]
                if ff.stdin:
                    ff.stdin.write(argb.tobytes())
    finally:
        cap.release()
        segmenter.close()
        if ff.stdin:
            ff.stdin.close()
        err = ff.stderr.read().decode("utf-8", errors="ignore") if ff.stderr else ""
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg cutout encode failed:\n{err}")

    return out_mov_path, round(total_tl_dur, 3)


def resolve_single_frame_anchors(
    video_path: Path,
    segments: list[dict[str, Any]],
    target_tl_sec: float = 0.0,
) -> SubjectAnchorSample:
    """Decode and track ONLY ONE frame near `target_tl_sec` (<50 ms) for 1-frame Effect Maps."""
    t_tl = max(0.0, float(target_tl_sec))
    samples = track_subject_anchors(
        video_path,
        segments,
        sample_fps=2.0,
        time_windows=[(max(0.0, t_tl - 0.05), t_tl + 0.48)],
    )
    if samples:
        return min(samples, key=lambda s: abs(s.t_sec - t_tl))
    return SubjectAnchorSample(
        t_sec=t_tl, head_cx=0.0, head_top_y=0.42, head_tilt_deg=0.0,
        mouth_x=0.0, mouth_y=0.15, hand_x=0.25, hand_y=-0.35, has_face=False,
    )


def render_single_frame_cutout_png(
    video_path: Path,
    segments: list[dict[str, Any]],
    out_png_path: Path,
    target_tl_sec: float = 0.0,
    *,
    max_width: int = 720,
) -> Path:
    """Segment ONE single frame near `target_tl_sec` into a transparent RGBA cutout PNG (~50 ms)."""
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mp_py
        from mediapipe.tasks.python import vision
    except Exception as exc:
        raise RuntimeError(f"mediapipe unavailable for cutout segmentation: {exc}") from exc

    seg_model = MODELS_DIR / "selfie_segmenter.tflite"
    if not seg_model.exists():
        raise FileNotFoundError(f"Missing selfie segmenter model: {seg_model}")

    out_png_path = Path(out_png_path)
    out_png_path.parent.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video for cutout: {video_path}")
    try:
        t_src = max(0.0, float(target_tl_sec))
        for seg in segments or []:
            tr = seg.get("target_timerange") or {}
            sr = seg.get("source_timerange") or tr
            tl0 = int(tr.get("start", 0)) / 1_000_000.0
            tdur = int(tr.get("duration", 0)) / 1_000_000.0
            s0 = int(sr.get("start", 0)) / 1_000_000.0
            sdur = int(sr.get("duration", 0)) / 1_000_000.0
            if tdur > 0 and tl0 <= t_src <= tl0 + tdur:
                t_src = s0 + (t_src - tl0) * (sdur / tdur)
                break
        cap.set(cv2.CAP_PROP_POS_MSEC, t_src * 1000.0)
        ok, frame = cap.read()
        if not ok or frame is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = cap.read()
        if not ok or frame is None:
            raise RuntimeError("Could not decode frame for 1-frame cutout.")

        fh, fw = frame.shape[:2]
        scale = min(1.0, float(max_width) / max(1.0, float(fw)))
        out_w = max(2, int(round(fw * scale)) // 2 * 2)
        out_h = max(2, int(round(fh * scale)) // 2 * 2)
        if frame.shape[1] != out_w or frame.shape[0] != out_h:
            frame = cv2.resize(frame, (out_w, out_h))
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        opts = vision.ImageSegmenterOptions(
            base_options=mp_py.BaseOptions(model_asset_path=str(seg_model)),
            output_category_mask=False,
            output_confidence_masks=True,
        )
        segmenter = vision.ImageSegmenter.create_from_options(opts)
        try:
            res = segmenter.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        finally:
            segmenter.close()
        conf = res.confidence_masks[0].numpy_view() if res.confidence_masks else np.zeros((out_h, out_w), dtype=np.float32)
        if conf.shape[0] != out_h or conf.shape[1] != out_w:
            conf = cv2.resize(conf, (out_w, out_h))
        alpha_f = np.clip((conf - 0.35) / 0.35, 0.0, 1.0)
        alpha_u8 = cv2.GaussianBlur((alpha_f * 255.0).astype(np.uint8), (5, 5), 0)
        bgra = np.dstack([frame[:, :, 0], frame[:, :, 1], frame[:, :, 2], alpha_u8])
        cv2.imwrite(str(out_png_path), bgra)
        return out_png_path
    finally:
        cap.release()


def track_object_roi(
    video_path: Path,
    segments: list[dict[str, Any]],
    *,
    start_sec: float = 0.0,
    end_sec: float | None = None,
    init_norm_xy: tuple[float, float] = (0.0, 0.0),
    box_half_norm: float = 0.14,
    sample_fps: float = 8.0,
) -> list[tuple[float, float, float]]:
    """Track an arbitrary non-person object ROI across [start_sec, end_sec] in CapCut normalized coords."""
    import frame_server as fserv

    src = Path(video_path)
    if not src.exists():
        raise FileNotFoundError(f"Video not found for ROI tracking: {src}")

    srv = fserv.FrameServer(src, max_cache_frames=60)
    try:
        tl_total = max(0.3, float(srv.duration_sec))
        if segments:
            last_tr = segments[-1].get("target_timerange") or {}
            tl_total = max(tl_total, (int(last_tr.get("start", 0)) + int(last_tr.get("duration", 0))) / 1_000_000.0)
        s0 = max(0.0, float(start_sec))
        e0 = min(tl_total, float(end_sec if end_sec is not None else min(tl_total, s0 + 4.0)))
        if e0 <= s0 + 0.08:
            return [(s0, float(init_norm_xy[0]), float(init_norm_xy[1]))]

        def _tl_to_src(t_tl: float) -> float:
            for seg in segments or []:
                tr = seg.get("target_timerange") or {}
                sr = seg.get("source_timerange") or tr
                tl0 = int(tr.get("start", 0)) / 1_000_000.0
                tdur = int(tr.get("duration", 0)) / 1_000_000.0
                if tl0 <= t_tl <= tl0 + tdur + 1e-4:
                    sdur = int(sr.get("duration", 0)) / 1_000_000.0
                    ss = int(sr.get("start", 0)) / 1_000_000.0
                    spd = (sdur / tdur) if tdur > 0 else 1.0
                    return max(0.0, ss + (t_tl - tl0) * spd)
            return t_tl

        f0_rgb, _ = srv.get_frame(_tl_to_src(s0))
        fh, fw = f0_rgb.shape[:2]
        cx_px = ((float(init_norm_xy[0]) + 1.0) * 0.5) * fw
        cy_px = ((1.0 - float(init_norm_xy[1])) * 0.5) * fh
        bw = max(24, int(round(fw * float(box_half_norm) * 2.0)))
        bh = max(24, int(round(fh * float(box_half_norm) * 2.0)))
        bx = max(0, min(fw - bw, int(round(cx_px - bw * 0.5))))
        by = max(0, min(fh - bh, int(round(cy_px - bh * 0.5))))
        bbox = (bx, by, bw, bh)

        bgr0 = cv2.cvtColor(f0_rgb, cv2.COLOR_RGB2BGR)
        tracker = cv2.TrackerCSRT_create() if hasattr(cv2, "TrackerCSRT_create") else None
        ok_init = False
        if tracker is not None:
            try:
                tracker.init(bgr0, bbox)
                ok_init = True
            except Exception:
                tracker = None
                ok_init = False
        tmpl = bgr0[by : by + bh, bx : bx + bw].copy()

        dt = 1.0 / max(2.0, min(15.0, float(sample_fps)))
        n_steps = max(2, int(round((e0 - s0) / dt)) + 1)
        raw_pts: list[tuple[float, float, float]] = []
        for k in range(n_steps):
            tk = min(e0, s0 + k * dt)
            rgb_k, _ = srv.get_frame(_tl_to_src(tk))
            bgr_k = cv2.cvtColor(rgb_k, cv2.COLOR_RGB2BGR)
            cur_box = bbox
            if tracker is not None and ok_init and k > 0:
                ok_u, ubox = tracker.update(bgr_k)
                if ok_u:
                    cur_box = tuple(int(round(v)) for v in ubox)  # type: ignore[assignment]
            elif k > 0 and tmpl.size > 0:
                res = cv2.matchTemplate(bgr_k, tmpl, cv2.TM_CCOEFF_NORMED)
                _, _mx, _, max_loc = cv2.minMaxLoc(res)
                cur_box = (max_loc[0], max_loc[1], bw, bh)
            rcx = (cur_box[0] + cur_box[2] * 0.5) / max(1.0, float(fw))
            rcy = (cur_box[1] + cur_box[3] * 0.5) / max(1.0, float(fh))
            nx = max(-0.98, min(0.98, rcx * 2.0 - 1.0))
            ny = max(-0.98, min(0.98, 1.0 - rcy * 2.0))
            raw_pts.append((round(tk, 3), round(nx, 4), round(ny, 4)))

        # Light 3-tap temporal smoothing
        out: list[tuple[float, float, float]] = []
        for i, (tk, nx, ny) in enumerate(raw_pts):
            w_pts = raw_pts[max(0, i - 1) : min(len(raw_pts), i + 2)]
            sx = sum(p[1] for p in w_pts) / len(w_pts)
            sy = sum(p[2] for p in w_pts) / len(w_pts)
            out.append((tk, round(sx, 4), round(sy, 4)))
        return out
    finally:
        srv.close()


def build_roi_follow_kfs(
    points: list[tuple[float, float, float]],
    seg_start_sec: float,
    dur_us: int,
    *,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
) -> list[dict[str, Any]]:
    """Convert tracked (t_sec, norm_x, norm_y) ROI samples into curved CapCut PosX/PosY keyframes."""
    if not points:
        return []
    px_pts: list[tuple[int, float]] = []
    py_pts: list[tuple[int, float]] = []
    for tk, nx, ny in points:
        off_us = max(0, min(dur_us, int(round((float(tk) - float(seg_start_sec)) * 1_000_000))))
        if px_pts and off_us <= px_pts[-1][0]:
            continue
        px_pts.append((off_us, round(max(-0.98, min(0.98, float(nx) + float(offset_x))), 4)))
        py_pts.append((off_us, round(max(-0.98, min(0.98, float(ny) + float(offset_y))), 4)))
    if len(px_pts) < 2:
        return []
    return [
        build_capcut_curved_kf_list("KFTypePositionX", px_pts, "Ease In-Out"),
        build_capcut_curved_kf_list("KFTypePositionY", py_pts, "Ease In-Out"),
    ]


def analyze_frame_relativity(
    video_path: Path,
    time_sec: float = 0.0,
    target_norm: tuple[float, float] = (0.0, 0.2),
) -> dict[str, Any]:
    """Measure subject face/person proportion at ``time_sec`` for camera-distance relativity scaling.

    Returns proportional scale relative to a canonical talking-head face height ratio (0.34),
    so wide/far shots shrink overlays cleanly while close-ups scale proportionally.
    """
    tx, ty = float(target_norm[0]), float(target_norm[1])
    out: dict[str, Any] = {
        "anchor_x": round(max(-0.95, min(0.95, tx)), 3),
        "anchor_y": round(max(-0.95, min(0.95, ty)), 3),
        "face_ratio": 0.34,
        "relativity_scale": 1.0,
        "distance_tag": "medium",
        "detected": False,
    }
    vp = Path(video_path)
    if not vp.exists():
        return out
    try:
        import frame_server as fs
        srv = fs.FrameServer(vp, max_cache_frames=8)
        try:
            rgb, _ = srv.get_frame(max(0.0, float(time_sec)))
        finally:
            srv.close()
        fh, fw = rgb.shape[:2]
        if fh <= 4 or fw <= 4:
            return out
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        yunet_p = Path(__file__).resolve().parent / "repos" / "claude-video-effects" / "models" / "yunet.onnx"
        face_ratio = 0.0
        if yunet_p.exists():
            det = cv2.FaceDetectorYN.create(str(yunet_p), "", (fw, fh), 0.45, 0.3, 10)
            _ok, faces = det.detect(bgr)
            if faces is not None and len(faces) > 0:
                px_t = (tx + 1.0) * 0.5 * fw
                py_t = (1.0 - ty) * 0.5 * fh
                best = min(
                    faces,
                    key=lambda f: math.hypot((float(f[0]) + float(f[2]) * 0.5) - px_t, (float(f[1]) + float(f[3]) * 0.5) - py_t),
                )
                bx, by, bw, bh = float(best[0]), float(best[1]), float(best[2]), float(best[3])
                face_ratio = max(0.06, min(0.95, bh / float(fh)))
                out["detected"] = True
                if math.hypot((bx + bw * 0.5) - px_t, (by + bh * 0.5) - py_t) < max(fw, fh) * 0.25:
                    out["anchor_x"] = round(max(-0.95, min(0.95, ((bx + bw * 0.5) / fw) * 2.0 - 1.0)), 3)
                    out["anchor_y"] = round(max(-0.95, min(0.95, 1.0 - ((by + bh * 0.5) / fh) * 2.0)), 3)
        if face_ratio <= 0.0:
            return out
        rel_scale = round(max(0.45, min(2.1, face_ratio / 0.34)), 3)
        dist_tag = "far" if rel_scale < 0.78 else ("close" if rel_scale > 1.22 else "medium")
        out["face_ratio"] = round(face_ratio, 4)
        out["relativity_scale"] = rel_scale
        out["distance_tag"] = dist_tag
        return out
    except Exception:
        return out
