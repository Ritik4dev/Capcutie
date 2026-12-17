"""Port of harishwtf/naifu punch-in zoom & camera-pull logic with CapCut native speed curves."""

from __future__ import annotations

import math
import re
import subprocess
import uuid
from dataclasses import dataclass
from typing import Any, Iterable

import numpy as np


SENSITIVITY_PRESETS: dict[str, tuple[float, float]] = {
    # (margin_db above mean RMS, default_min_gap_sec)
    "high": (2.0, 3.0),
    "medium": (4.0, 5.0),
    "low": (6.0, 8.0),
}

# Maps friendly curve names to CapCut 9.9 curveType + normalized Bezier handle ratios.
CURVE_PROFILES: dict[str, tuple[str, float, float]] = {
    # name: (capcut_curveType, out_handle_ratio, in_handle_ratio)
    "Ease In-Out": ("FreeCurveInOut", 0.35, 0.35),
    "Snap Out (Smooth Settle)": ("FreeCurveOut", 0.05, 0.55),
    "Slow Start (Whip In)": ("FreeCurveIn", 0.55, 0.05),
    "Whip (Steep Snappy)": ("FreeCurveInOut", 0.60, 0.60),
    "Cubic Out": ("FreeCurveOut", 0.05, 0.72),
    "Quad Out": ("FreeCurveOut", 0.08, 0.52),
    "Circular Ease": ("FreeCurveInOut", 0.78, 0.78),
    "Linear": ("Line", 0.0, 0.0),
}


def build_rebound_overshoot_points(
    t0_us: int,
    t1_us: int,
    start_val: float,
    end_val: float,
    overshoot_frac: float = 0.09,
) -> list[tuple[int, float]]:
    """Build 3-key CapCut Rebound overshoot keyframe points cleanly."""
    span = max(30_000, int(t1_us) - int(t0_us))
    t_peak = int(t0_us + round(span * 0.76))
    delta = float(end_val) - float(start_val)
    peak_val = float(end_val) + delta * float(overshoot_frac)
    return [(int(t0_us), float(start_val)), (t_peak, round(peak_val, 4)), (int(t1_us), float(end_val))]


@dataclass(frozen=True)
class ZoomMoment:
    """Detected or user-defined zoom window with optional target anchor, pan sweep & speed style."""

    start: float
    end: float
    peak_db: float
    words: str = ""
    move_style: str = "whip"  # 'whip' | 'creep' | 'punch' | 'stair' | 'pan_sweep'
    focus_x: float | None = None
    focus_y: float | None = None
    pan_end_x: float | None = None
    pan_end_y: float | None = None
    target_kind: str = "beat"  # 'beat' | 'caption' | 'graphic' | 'face'


@dataclass(frozen=True)
class ZoomKeyframe:
    """Transform keyframe for CapCut Motion with native curve profile."""

    time_sec: float
    scale_x: float
    scale_y: float
    pos_x: float = 0.0
    pos_y: float = 0.0
    curve_profile: str = "Ease In-Out"
    event_kind: str | None = None  # 'zoom_in', 'zoom_out', 'camera_pull', or None

    @property
    def scale(self) -> float:
        return self.scale_x


def compute_rms_from_pcm(samples: np.ndarray, window_sec: float = 0.2, sr: int = 16000) -> tuple[list[tuple[float, float]], float]:
    """Compute dBFS RMS series directly from a float32 [-1, 1] mono PCM buffer."""
    if samples.size == 0:
        return [], 0.0
    duration_sec = float(len(samples)) / float(sr)
    win_samples = max(1, int(round(window_sec * sr)))
    series: list[tuple[float, float]] = []
    for i in range(0, len(samples), win_samples):
        chunk = samples[i : i + win_samples]
        if len(chunk) < win_samples // 4:
            continue
        rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))
        db = max(-80.0, 20.0 * math.log10(rms))
        series.append((round(i / sr, 3), db))
    return series, duration_sec


def compute_rms_series(video_path: str, window_sec: float = 0.2) -> tuple[list[tuple[float, float]], float]:
    """Extract mono 16 kHz audio via FFmpeg and compute dBFS RMS per window."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        video_path,
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "s16le",
        "pipe:1",
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout:
        return [], 0.0

    samples = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return compute_rms_from_pcm(samples, window_sec=window_sec, sr=16000)


def _sentence_release(
    words: list[dict],
    start: float,
    min_zoom_sec: float = 2.5,
    pause_gap_sec: float = 0.35,
) -> float | None:
    if not words:
        return None
    earliest = start + min_zoom_sec
    for idx in range(len(words) - 1):
        w_end = float(words[idx]["e"])
        next_start = float(words[idx + 1]["s"])
        if w_end >= earliest and (next_start - w_end) >= pause_gap_sec:
            return w_end
    return None


def _words_in_range(words: Iterable[dict], start: float, end: float, limit: int = 8) -> str:
    picked = [w["w"] for w in words if float(w["e"]) >= start and float(w["s"]) <= end]
    return " ".join(picked[:limit])


_HOOK_WORDS = {
    "but", "never", "always", "stop", "secret", "wait", "listen", "truth",
    "only", "why", "how", "free", "mistake", "wrong", "viral", "fast",
    "every", "literally", "actually", "problem", "solution", "best", "worst",
}


def _choose_move_style(words_txt: str, dur: float, index: int, director_mode: str = "smart") -> str:
    if director_mode in ("whip", "creep", "punch", "stair"):
        return director_mode
    tokens = re.findall(r"[A-Za-z0-9$%!?]+", words_txt)
    has_num = any(any(ch.isdigit() for ch in t) or "$" in t or "%" in t for t in tokens)
    has_hook = any(t.lower() in _HOOK_WORDS for t in tokens)
    if has_num or "?" in words_txt or "!" in words_txt:
        return "whip"
    if has_hook and dur >= 4.0:
        return "stair"
    if dur >= 4.8 and index % 2 == 1:
        return "creep"
    return "whip" if index % 2 == 0 else "punch"


def detect_zoom_moments(
    video_path: str,
    words: list[dict] | None = None,
    *,
    sensitivity: str = "medium",
    max_sec: float = 10.0,
    min_gap_sec: float | None = None,
    hold_until_pause: bool = True,
    skip_intro_sec: float = 2.5,
    pcm_samples: np.ndarray | None = None,
    director_mode: str = "smart",
) -> tuple[list[ZoomMoment], float]:
    """Scan audio + transcript for emphasis, contrast hooks & pauses with varied cinematic moves."""
    words = words or []
    window_sec = 0.2
    margin_db, default_gap = SENSITIVITY_PRESETS.get(sensitivity, SENSITIVITY_PRESETS["medium"])
    min_gap = default_gap if min_gap_sec is None else float(min_gap_sec)
    min_zoom_sec = 2.0
    lead = 0.15
    pause_drop = 7.0
    pause_windows = max(1, round(0.4 / window_sec))

    if pcm_samples is not None:
        series, duration_sec = compute_rms_from_pcm(pcm_samples, window_sec=window_sec, sr=16000)
    else:
        series, duration_sec = compute_rms_series(video_path, window_sec=window_sec)
    if not series:
        return [], duration_sec

    active_vals = [db for _, db in series if db > -65.0]
    mean_db = sum(active_vals) / len(active_vals) if active_vals else (sum(db for _, db in series) / len(series))
    emp_thresh = mean_db + margin_db
    pause_thresh = mean_db - pause_drop

    hook_times: list[float] = []
    for w in words:
        wt = str(w.get("w", "")).strip()
        clean = wt.lower().strip(".,!?\"'")
        if clean in _HOOK_WORDS or any(ch.isdigit() for ch in wt) or "%" in wt or "$" in wt:
            hook_times.append(float(w["s"]))

    moments: list[ZoomMoment] = []
    last_end = -1e9
    j = 0

    while j < len(series):
        t_j, rms_j = series[j]
        near_hook = any(abs(ht - t_j) <= 0.25 for ht in hook_times) and rms_j >= (mean_db + margin_db * 0.35)
        if t_j < skip_intro_sec or (rms_j < emp_thresh and not near_hook) or t_j < last_end + min_gap:
            j += 1
            continue

        start = max(skip_intro_sec, t_j - lead)
        cand = None
        if hold_until_pause:
            cand = _sentence_release(words, start, min_zoom_sec=min_zoom_sec, pause_gap_sec=0.35)
            if cand is None:
                run = 0
                for k in range(j + 1, len(series)):
                    if series[k][1] < pause_thresh:
                        run += 1
                        if run >= pause_windows:
                            c0 = series[k - run + 1][0]
                            if c0 >= start + min_zoom_sec:
                                cand = c0
                                break
                            run = 0
                    else:
                        run = 0

        headroom = max(6.0, max_sec * 0.5) if hold_until_pause else 0.0
        end = cand if (cand is not None and cand <= start + max_sec + headroom) else (start + max_sec)
        end = min(end, duration_sec - 0.1)

        if end - start >= min_zoom_sec - 0.2:
            wtxt = _words_in_range(words, start, end)
            mstyle = _choose_move_style(wtxt, end - start, len(moments), director_mode=director_mode)
            moments.append(
                ZoomMoment(
                    start=round(start, 3),
                    end=round(end, 3),
                    peak_db=round(rms_j, 1),
                    words=wtxt,
                    move_style=mstyle,
                )
            )
            last_end = end
            while j < len(series) and series[j][0] < end:
                j += 1
        else:
            j += 1

    return moments, duration_sec


def detect_caption_zoom_moments(
    cues: list[Any],
    *,
    keywords: list[str] | None = None,
    match_numbers: bool = True,
    match_uppercase: bool = True,
    min_gap_sec: float = 2.0,
    min_dur_sec: float = 1.2,
    max_dur_sec: float = 4.5,
) -> list[ZoomMoment]:
    """Create zoom-in/out moments aligned directly to SRT caption cues or keywords."""
    kw_set = {k.strip().lower() for k in (keywords or []) if k.strip()}
    moments: list[ZoomMoment] = []
    last_end = -1e9

    for cue in cues:
        s_sec = float(getattr(cue, "start_sec", cue["start_sec"] if isinstance(cue, dict) else 0.0))
        e_sec = float(getattr(cue, "end_sec", cue["end_sec"] if isinstance(cue, dict) else 0.0))
        txt = str(getattr(cue, "text", cue["text"] if isinstance(cue, dict) else "")).strip()
        if not txt or s_sec < last_end + min_gap_sec:
            continue

        tokens = re.findall(r"[A-Za-z0-9$%]+", txt)
        low_txt = txt.lower()
        hit = False
        if not kw_set and not match_numbers and not match_uppercase:
            hit = True  # zoom on every spaced caption cue if no filter given
        else:
            if kw_set and any(k in low_txt for k in kw_set):
                hit = True
            if match_numbers and any(any(ch.isdigit() for ch in t) for t in tokens):
                hit = True
            if match_uppercase and any(len(t) >= 2 and t.isupper() and t.isalpha() for t in tokens):
                hit = True

        if not hit:
            continue
        end = min(s_sec + max_dur_sec, max(s_sec + min_dur_sec, e_sec))
        mstyle = _choose_move_style(txt, end - s_sec, len(moments), director_mode="smart")
        moments.append(ZoomMoment(round(s_sec, 3), round(end, 3), 0.0, txt[:45], move_style=mstyle))
        last_end = end

    return moments


def _axis_scales(
    scale: float,
    axis_mode: str,
    focus_x: float,
    focus_y: float,
    has_face_focus: bool = False,
) -> tuple[float, float, float, float]:
    """Map uniform/horizontal/vertical/pan+zoom into (scale_x, scale_y, pos_x, pos_y)."""
    delta = scale - 1.0
    if axis_mode == "Horizontal (X only)":
        return round(scale, 4), 1.0, round(focus_x * delta, 4), 0.0
    if axis_mode == "Vertical (Y only)":
        return 1.0, round(scale, 4), 0.0, round(focus_y * delta, 4)
    if axis_mode == "Pan + Zoom (Focus X/Y)" or has_face_focus:
        return round(scale, 4), round(scale, 4), round(focus_x * delta, 4), round(focus_y * delta, 4)
    return round(scale, 4), round(scale, 4), 0.0, 0.0


def build_capcut_zoom_keyframes(
    moments: list[ZoomMoment],
    duration_sec: float,
    *,
    amount_pct: float = 115.0,
    ramp_sec: float = 0.45,
    merge_gap_sec: float = 1.5,
    escalation_pct: float = 8.0,
    style: str = "ramp",
    curve_profile: str = "Ease In-Out",
    axis_mode: str = "Uniform (X+Y)",
    focus_x: float = 0.0,
    focus_y: float = 0.0,
    camera_pull: bool = True,
    camera_pull_peak_pct: float = 128.0,
    camera_pull_sec: float = 2.2,
    director_mode: str = "smart",
    sudden_peak_ratio: float | None = None,
) -> list[ZoomKeyframe]:
    """Generate expressive, face/caption/graphic-aware CapCut keyframes with speed curves & pan sweeps."""
    raw: list[ZoomKeyframe] = []

    def _emit(
        t: float,
        pct: float,
        kind: str | None = None,
        fx_override: float | None = None,
        fy_override: float | None = None,
        curve_override: str | None = None,
        force_pan: bool = False,
    ) -> float:
        t_r = round(max(0.0, t), 3)
        use_fx = focus_x if fx_override is None else fx_override
        use_fy = focus_y if fy_override is None else fy_override
        has_face = force_pan or ((fx_override is not None or fy_override is not None) and axis_mode == "Uniform (X+Y)")
        sx, sy, px, py = _axis_scales(pct / 100.0, axis_mode, use_fx, use_fy, has_face_focus=has_face)
        raw.append(ZoomKeyframe(t_r, sx, sy, px, py, curve_override or curve_profile, kind))
        return t_r

    ordered = sorted(moments, key=lambda m: m.start) if moments else []
    pull_end_limit = ordered[0].start - 0.1 if ordered else duration_sec
    eff_pull_sec = min(camera_pull_sec, pull_end_limit)
    if camera_pull and duration_sec > 0.8 and eff_pull_sec >= 0.4:
        first_fx = ordered[0].focus_x if ordered else None
        first_fy = ordered[0].focus_y if ordered else None
        _emit(0.0, camera_pull_peak_pct, "camera_pull", first_fx, first_fy, "Snap Out (Smooth Settle)")
        _emit(eff_pull_sec, 100.0, None, first_fx, first_fy, "Ease In-Out")

    is_ramp = style != "static"
    if ordered:
        runs: list[list[ZoomMoment]] = [[ordered[0]]]
        for m in ordered[1:]:
            run_end = max(x.end for x in runs[-1])
            if m.start - run_end < merge_gap_sec:
                runs[-1].append(m)
            else:
                runs.append([m])

        esc_cap = min(180.0, amount_pct + 35.0)
        for run in runs:
            r_start = max(0.0, run[0].start)
            r_end = max(m.end for m in run)
            dur_r = r_end - r_start
            if dur_r <= 0.08:
                continue

            lead_m = run[0]
            m_style = director_mode if director_mode in ("whip", "creep", "punch", "stair") else getattr(lead_m, "move_style", "whip")
            m_fx, m_fy = getattr(lead_m, "focus_x", None), getattr(lead_m, "focus_y", None)
            p_ex, p_ey = getattr(lead_m, "pan_end_x", None), getattr(lead_m, "pan_end_y", None)
            has_pan_sweep = (p_ex is not None or p_ey is not None) and dur_r >= 0.45
            eff_ramp = max(0.05, min(ramp_sec, dur_r / 2.4))
            if sudden_peak_ratio is not None:
                eff_ramp = max(0.08, min(dur_r * 0.65, dur_r * max(0.08, min(0.85, float(sudden_peak_ratio)))))
            ramp = eff_ramp
            level = amount_pct

            if has_pan_sweep:
                # 4-phase choreography: Zoom into target (fx, fy) -> Pan smoothly across to (pan_end_x, pan_end_y) -> Ease out to 100%
                sfx = 0.0 if m_fx is None else float(m_fx)
                sfy = 0.0 if m_fy is None else float(m_fy)
                efx = sfx if p_ex is None else float(p_ex)
                efy = sfy if p_ey is None else float(p_ey)
                in_t = max(r_start + 0.12, min(r_start + ramp, r_start + dur_r * 0.30))
                pan_end_t = max(in_t + 0.12, min(r_end - ramp, r_end - max(0.15, dur_r * 0.25)))
                prev_t = _emit(r_start, 100.0, "zoom_in", sfx, sfy, curve_profile, force_pan=True)
                prev_t = _emit(max(prev_t + 0.02, in_t), level, None, sfx, sfy, "Ease In-Out", force_pan=True)
                prev_t = _emit(max(prev_t + 0.02, pan_end_t), level, "zoom_out", efx, efy, "Snap Out (Smooth Settle)", force_pan=True)
                _emit(max(prev_t + 0.02, r_end), 100.0, None, efx, efy, "Snap Out (Smooth Settle)", force_pan=True)
                continue

            if not is_ramp:
                prev_t = _emit(max(0.0, r_start - 0.02), 100.0, None, m_fx, m_fy)
                prev_t = _emit(max(prev_t + 0.02, r_start), level, "zoom_in", m_fx, m_fy)
            elif m_style == "creep":
                creep_end = max(r_start + ramp + 0.2, r_end - ramp)
                prev_t = _emit(r_start, 100.0, "zoom_in", m_fx, m_fy, "Ease In-Out")
                prev_t = _emit(max(prev_t + 0.05, creep_end), level, "zoom_out", m_fx, m_fy, "Ease In-Out")
                _emit(max(prev_t + 0.02, r_end), 100.0, None, m_fx, m_fy, "Snap Out (Smooth Settle)")
                continue
            elif m_style == "whip":
                whip_t = max(0.14, min(0.28, ramp * 0.7))
                settle_t = whip_t + 0.22
                overshoot = min(esc_cap, level + 3.5)
                prev_t = _emit(r_start, 100.0, "zoom_in", m_fx, m_fy, "Whip (Steep Snappy)")
                prev_t = _emit(max(prev_t + 0.02, r_start + whip_t), overshoot, None, m_fx, m_fy, "Snap Out (Smooth Settle)")
                if r_start + settle_t < r_end - ramp - 0.08:
                    prev_t = _emit(max(prev_t + 0.02, r_start + settle_t), level, None, m_fx, m_fy, "Ease In-Out")
            elif m_style == "stair" and dur_r >= 2.2:
                step1 = min(esc_cap, 100.0 + (level - 100.0) * 0.58)
                mid_t = r_start + dur_r * 0.42
                prev_t = _emit(r_start, 100.0, "zoom_in", m_fx, m_fy, "Snap Out (Smooth Settle)")
                prev_t = _emit(max(prev_t + 0.02, r_start + ramp), step1, None, m_fx, m_fy, "Ease In-Out")
                if mid_t > prev_t + 0.08 and mid_t < r_end - ramp - 0.08:
                    prev_t = _emit(mid_t - 0.12, step1, None, m_fx, m_fy, "Whip (Steep Snappy)")
                    prev_t = _emit(max(prev_t + 0.02, mid_t + 0.14), min(esc_cap, level + 4.0), "zoom_in", m_fx, m_fy, "Snap Out (Smooth Settle)")
            else:
                prev_t = _emit(r_start, 100.0, "zoom_in", m_fx, m_fy)
                prev_t = _emit(max(prev_t + 0.02, r_start + ramp), level, None, m_fx, m_fy)

            for beat in run[1:]:
                if beat.start <= prev_t + 0.04 or beat.start >= r_end - 0.04:
                    continue
                b_fx = getattr(beat, "focus_x", m_fx)
                b_fy = getattr(beat, "focus_y", m_fy)
                if is_ramp:
                    hold_t = max(prev_t + 0.02, beat.start - ramp)
                    prev_t = _emit(hold_t, level, None, b_fx, b_fy)
                    level = min(esc_cap, level + escalation_pct)
                    prev_t = _emit(max(prev_t + 0.02, beat.start), level, "zoom_in", b_fx, b_fy)
                else:
                    prev_t = _emit(max(prev_t + 0.02, beat.start - 0.02), level, None, b_fx, b_fy)
                    level = min(esc_cap, level + escalation_pct)
                    prev_t = _emit(max(prev_t + 0.02, beat.start), level, "zoom_in", b_fx, b_fy)

            if is_ramp:
                out_t = max(prev_t + 0.02, r_end - ramp)
                prev_t = _emit(out_t, level, "zoom_out", m_fx, m_fy, "Snap Out (Smooth Settle)")
                _emit(max(prev_t + 0.02, r_end), 100.0, None, m_fx, m_fy, "Snap Out (Smooth Settle)")
            else:
                out_t = max(prev_t + 0.02, r_end - 0.02)
                prev_t = _emit(out_t, level, "zoom_out", m_fx, m_fy)
                _emit(max(prev_t + 0.02, r_end), 100.0, None, m_fx, m_fy)

    cleaned: list[ZoomKeyframe] = []
    last_t = -1.0
    for kf in raw:
        t = kf.time_sec if kf.time_sec > last_t + 0.015 else round(last_t + 0.02, 3)
        if t <= duration_sec:
            cleaned.append(
                ZoomKeyframe(t, kf.scale_x, kf.scale_y, kf.pos_x, kf.pos_y, kf.curve_profile, kf.event_kind)
            )
            last_t = t

    return cleaned


def build_capcut_curved_kf_list(
    property_type: str,
    points: list[tuple[int, float]],
    curve_profile: str = "Ease In-Out",
    custom_handles: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Build a CapCut common_keyframes dict with native FreeCurveIn/Out/InOut Bezier handles."""
    ctype, out_r, in_r = CURVE_PROFILES.get(curve_profile, CURVE_PROFILES["Ease In-Out"])
    if custom_handles is not None:
        out_r = max(0.0, min(0.95, float(custom_handles[0])))
        in_r = max(0.0, min(0.95, float(custom_handles[1])))
        if ctype == "Line" and (out_r > 0.01 or in_r > 0.01):
            ctype = "FreeCurveInOut"
    pts = sorted(points, key=lambda x: x[0])
    kf_list: list[dict[str, Any]] = []

    for i, (t_us, val) in enumerate(pts):
        prev_dt = (t_us - pts[i - 1][0]) if i > 0 else 0
        next_dt = (pts[i + 1][0] - t_us) if i < len(pts) - 1 else 0

        left_x = -round(prev_dt * in_r, 1) if (i > 0 and ctype != "Line") else 0.0
        right_x = round(next_dt * out_r, 1) if (i < len(pts) - 1 and ctype != "Line") else 0.0

        kf_list.append(
            {
                "id": uuid.uuid4().hex.upper(),
                "curveType": ctype,
                "graphID": "",
                "left_control": {"x": left_x, "y": 0.0},
                "right_control": {"x": right_x, "y": 0.0},
                "time_offset": int(t_us),
                "values": [float(val)],
                "string_value": "",
            }
        )

    return {
        "id": uuid.uuid4().hex.upper(),
        "material_id": "",
        "property_type": property_type,
        "keyframe_list": kf_list,
    }


# ---------------------------------------------------------------------------
# Phase DK-4: Camera Keyframe Simplifier & Cross-Cut Momentum Smoother
# ---------------------------------------------------------------------------


def _perpendicular_error(pt: ZoomKeyframe, a: ZoomKeyframe, b: ZoomKeyframe) -> float:
    """Measure normalized transform deviation of pt from chord a->b across scale & XY pan."""
    dt = float(b.time_sec) - float(a.time_sec)
    if dt <= 1e-6:
        return 0.0
    u = (float(pt.time_sec) - float(a.time_sec)) / dt
    lerp_sx = float(a.scale_x) + u * (float(b.scale_x) - float(a.scale_x))
    lerp_sy = float(a.scale_y) + u * (float(b.scale_y) - float(a.scale_y))
    lerp_px = float(a.pos_x) + u * (float(b.pos_x) - float(a.pos_x))
    lerp_py = float(a.pos_y) + u * (float(b.pos_y) - float(a.pos_y))
    return (
        abs(float(pt.scale_x) - lerp_sx)
        + abs(float(pt.scale_y) - lerp_sy)
        + 1.5 * abs(float(pt.pos_x) - lerp_px)
        + 1.5 * abs(float(pt.pos_y) - lerp_py)
    )


def simplify_camera_path_keyframes(
    samples: list[ZoomKeyframe],
    *,
    max_keys: int = 8,
    min_error: float = 0.015,
) -> list[ZoomKeyframe]:
    """Compress dense per-frame camera samples down to <= max_keys Bezier anchor keys while keeping peaks."""
    if not samples:
        return []
    ordered = sorted(samples, key=lambda k: float(k.time_sec))
    cap = max(2, int(max_keys))
    if len(ordered) <= cap:
        return ordered

    kept: list[ZoomKeyframe] = list(ordered)
    while len(kept) > cap:
        best_idx = -1
        best_err = float("inf")
        for idx in range(1, len(kept) - 1):
            # Never prune explicit action boundaries if we still have non-event points to drop
            is_event = kept[idx].event_kind is not None
            err = _perpendicular_error(kept[idx], kept[idx - 1], kept[idx + 1]) + (0.25 if is_event else 0.0)
            if err < best_err:
                best_err = err
                best_idx = idx
        if best_idx <= 0:
            break
        if best_err > float(min_error) and len(kept) <= cap:
            break
        kept.pop(best_idx)

    # Upgrade surviving interior segments to Ease In-Out when simplified from dense linear samples
    out: list[ZoomKeyframe] = []
    for i, kf in enumerate(kept):
        prof = kf.curve_profile if kf.curve_profile != "Linear" or i in (0, len(kept) - 1) else "Ease In-Out"
        out.append(
            ZoomKeyframe(
                time_sec=round(float(kf.time_sec), 3),
                scale_x=round(float(kf.scale_x), 4),
                scale_y=round(float(kf.scale_y), 4),
                pos_x=round(float(kf.pos_x), 4),
                pos_y=round(float(kf.pos_y), 4),
                curve_profile=prof,
                event_kind=kf.event_kind,
            )
        )
    return out


def smooth_cross_cut_momentum(
    keyframes: list[ZoomKeyframe],
    cut_times_sec: Iterable[float],
    *,
    boundary_guard_sec: float = 0.08,
) -> list[ZoomKeyframe]:
    """Avoid jarring scale/pan jumps straddling hard cuts by damping keyframes near cut boundaries."""
    if not keyframes:
        return []
    cuts = sorted(float(t) for t in cut_times_sec if float(t) > 0.05)
    if not cuts:
        return list(keyframes)

    ordered = sorted(keyframes, key=lambda k: float(k.time_sec))
    guard = max(0.02, float(boundary_guard_sec))
    smoothed: list[ZoomKeyframe] = []
    for idx, kf in enumerate(ordered):
        t = float(kf.time_sec)
        near_cut = any(abs(t - c) <= guard for c in cuts)
        if near_cut and 0 < idx < len(ordered) - 1:
            prev_k = ordered[idx - 1]
            next_k = ordered[idx + 1]
            w_sx = round(0.25 * prev_k.scale_x + 0.5 * kf.scale_x + 0.25 * next_k.scale_x, 4)
            w_sy = round(0.25 * prev_k.scale_y + 0.5 * kf.scale_y + 0.25 * next_k.scale_y, 4)
            w_px = round(0.25 * prev_k.pos_x + 0.5 * kf.pos_x + 0.25 * next_k.pos_x, 4)
            w_py = round(0.25 * prev_k.pos_y + 0.5 * kf.pos_y + 0.25 * next_k.pos_y, 4)
            smoothed.append(
                ZoomKeyframe(
                    time_sec=kf.time_sec,
                    scale_x=w_sx,
                    scale_y=w_sy,
                    pos_x=w_px,
                    pos_y=w_py,
                    curve_profile="Snap Out (Smooth Settle)",
                    event_kind=kf.event_kind,
                )
            )
        else:
            smoothed.append(kf)
    return smoothed
