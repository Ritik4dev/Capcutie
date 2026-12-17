"""DK-2 & DK-4 Outcome-Driven Recipes + Non-Mutating Diff Planner & Guided Shift Background.

Every recipe inspects an existing CapCut draft read-only first (`build_recipe_diff_plan`)
and only executes concrete, capability-backed edits (`apply_recipe_diff_plan`) after
saving a snapshot so a single click in Undo / History reverts the entire pass cleanly.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Callable

import capcut_draft_ops as ops
from effect_capability_map import CAPABILITIES
from naifu_zoom_port import ZoomMoment
from sfx_planner import SFXKitIndex, plan_rules_events_from_draft_actions


GOAL_RECIPES: dict[str, dict[str, Any]] = {
    "clean_talking_head": {
        "id": "clean_talking_head",
        "title": "Clean Talking Head",
        "tagline": "Tighten dead-air pauses, add balanced cadence punch-ins, and layer restrained SFX.",
        "steps": [
            {
                "step_id": "pause_cuts",
                "action": "Trim dead-air speech pauses (>0.34s)",
                "capability": "camera_transform",
                "detail": "Splits long video segments cleanly at speech gaps using split_video_at_pauses.",
            },
            {
                "step_id": "cadence_zooms",
                "action": "Apply balanced 114% Ease In-Out punch-ins",
                "capability": "keyframed_motion",
                "detail": "Adds subtle cadence zooms every ~5s without jarring whip jumps.",
            },
            {
                "step_id": "rules_sfx",
                "action": "Schedule 30-FPS Matrix SFX (-16 to -18 dB)",
                "capability": "asset_input",
                "detail": "Places soft cut/zoom SFX with speech ducking and category trim rules.",
            },
        ],
    },
    "three_beat_explainer": {
        "id": "three_beat_explainer",
        "title": "3-Beat Explainer",
        "tagline": "Place 3 timed structural headline beats, upper-third focus pans, and pop SFX.",
        "steps": [
            {
                "step_id": "three_headlines",
                "action": "Add 3 timed beat headline overlays",
                "capability": "text_layer",
                "detail": "Inserts editable CapCut TextSegments for Setup / Insight / Payoff.",
            },
            {
                "step_id": "beat_focus_zooms",
                "action": "Focus camera gently toward each beat",
                "capability": "keyframed_motion",
                "detail": "Applies Snap Out punch-ins aimed slightly toward the active beat banner.",
            },
            {
                "step_id": "beat_sfx",
                "action": "Add clean beat pop + transition whoosh SFX",
                "capability": "asset_input",
                "detail": "Aligns WAV onset apex with each beat timestamp at reduced loudness.",
            },
        ],
    },
    "reference_paced_reel": {
        "id": "reference_paced_reel",
        "title": "Reference-Paced Reel",
        "tagline": "Snappy 0.25s pause trimming, whip curve camera momentum, and tight SFX accents.",
        "steps": [
            {
                "step_id": "tight_pause_cuts",
                "action": "Tighten pacing with 0.25s pause threshold",
                "capability": "camera_transform",
                "detail": "Maintains fast reel cadence across multi-cut dialogue phrases.",
            },
            {
                "step_id": "whip_zooms",
                "action": "Apply Whip (Steep Snappy) zooms + escalation",
                "capability": "keyframed_motion",
                "detail": "Ramps zoom focal energy smoothly toward climax phrases.",
            },
            {
                "step_id": "whip_sfx",
                "action": "Add whip whooshes & punch impacts from SFX Matrix",
                "capability": "asset_input",
                "detail": "Deduplicates clustered cues within 0.35s priority windows.",
            },
        ],
    },
    "vertical_rescue": {
        "id": "vertical_rescue",
        "title": "Vertical 9:16 Rescue",
        "tagline": "Auto-reframe horizontal footage to 9:16 with face tracking & stabilizing punch-ins.",
        "steps": [
            {
                "step_id": "reframe_9_16",
                "action": "Reframe source track to 9:16 vertical crop",
                "capability": "camera_transform",
                "detail": "Runs isolated reframe engine with talking-head smooth tracking.",
            },
            {
                "step_id": "rescue_zooms",
                "action": "Add gentle 112% stabilizing recovery zooms",
                "capability": "keyframed_motion",
                "detail": "Adds smooth transitions on long talking segments.",
            },
            {
                "step_id": "rescue_sfx",
                "action": "Layer soft cut & camera transition SFX",
                "capability": "asset_input",
                "detail": "Places soft transitions clipped inside the trimmed timeline.",
            },
        ],
    },
}


def _collect_draft_snapshot_metrics(draft_dir: Path) -> dict[str, Any]:
    """Read-only inspection of current draft counts & media availability."""
    data = ops._load_draft_json(draft_dir)
    tracks = data.get("tracks", [])
    duration_sec = round(float(data.get("duration", 0)) / 1_000_000.0, 2)
    video_clips = 0
    captions = 0
    sfx_cues = 0
    overlays = 0
    for tr in tracks:
        ttype = tr.get("type")
        tname = str(tr.get("name") or "")
        segs = tr.get("segments") or []
        if ttype == "video" and not tname.startswith("studio_") and tname != "subject_cutout_overlay":
            video_clips += len(segs)
        elif ttype == "text" and ("caption" in tname or tname == ""):
            captions += len(segs)
        elif ttype == "audio" and tname.startswith("sfx_"):
            sfx_cues += len(segs)
        elif tname.startswith("studio_") or tname == "subject_cutout_overlay":
            overlays += len(segs)

    has_media = False
    media_name = ""
    canvas_w = int((data.get("canvas_config") or {}).get("width", 1080) or 1080)
    canvas_h = int((data.get("canvas_config") or {}).get("height", 1920) or 1920)
    try:
        info = ops.get_primary_video_info(draft_dir)
        mp = info.get("media_path")
        has_media = bool(mp and Path(mp).exists())
        media_name = Path(mp).name if mp else ""
        canvas_w = int(info.get("canvas_width", canvas_w))
        canvas_h = int(info.get("canvas_height", canvas_h))
    except Exception:
        pass

    return {
        "duration_sec": duration_sec,
        "video_clips": video_clips,
        "captions": captions,
        "sfx_cues": sfx_cues,
        "overlays": overlays,
        "has_media": has_media,
        "media_name": media_name,
        "canvas": f"{canvas_w}x{canvas_h}",
    }


def _synthesize_cadence_moments(duration_sec: float, *, count: int = 3, style: str = "punch") -> list[ZoomMoment]:
    dur = max(1.5, float(duration_sec))
    out: list[ZoomMoment] = []
    step = dur / float(max(2, count + 1))
    for i in range(count):
        t0 = round(max(0.4, (i + 1) * step - 0.8), 2)
        t1 = round(min(dur - 0.25, t0 + 1.8), 2)
        if t1 > t0 + 0.3:
            out.append(
                ZoomMoment(
                    start=t0,
                    end=t1,
                    peak_db=-12.0,
                    words=f"Beat {i + 1}",
                    move_style=style,
                    focus_x=0.0,
                    focus_y=0.12 if i == 1 else 0.0,
                    target_kind="beat",
                )
            )
    return out


def build_recipe_diff_plan(draft_dir: Path, recipe_id: str) -> dict[str, Any]:
    """Build a non-mutating before/after recipe execution plan backed by local capability checks."""
    if recipe_id not in GOAL_RECIPES:
        raise ValueError(f"Unknown goal recipe: {recipe_id!r}")
    dd = Path(draft_dir)
    if not dd.exists():
        raise FileNotFoundError(f"Draft directory not found: {dd}")

    spec = GOAL_RECIPES[recipe_id]
    metrics = _collect_draft_snapshot_metrics(dd)
    warnings: list[str] = []
    if not metrics["has_media"]:
        warnings.append("Primary video source file was not found on disk; media-dependent steps will be skipped or require relinking.")
    if (dd / ".locked").exists():
        warnings.append("Draft is currently open in CapCut (.locked). Applying will safely bounce CapCut to Home and reload.")

    reframe_ok = getattr(ops, "VENV_REFRAME", None)
    has_reframe_exe = bool(reframe_ok and Path(reframe_ok).exists())
    has_sfx_kit = bool(getattr(ops, "SFX_KIT_DIR", None) and Path(ops.SFX_KIT_DIR).exists())

    plan_steps: list[dict[str, Any]] = []
    for raw_step in spec["steps"]:
        sid = str(raw_step["step_id"])
        cap_key = str(raw_step["capability"])
        cap_meta = CAPABILITIES.get(cap_key, {})
        support = str(cap_meta.get("support", "conditional"))
        enabled = True
        note = raw_step["detail"]

        if sid in ("pause_cuts", "tight_pause_cuts") and not metrics["has_media"]:
            enabled = False
            note = "Skipped automatically: source video path missing on disk."
        elif sid == "reframe_9_16" and (not metrics["has_media"] or not has_reframe_exe):
            enabled = False
            note = "Skipped automatically: requires local source media & .venv-reframe executable."
        elif sid.endswith("_sfx") and not has_sfx_kit:
            enabled = False
            note = "Skipped automatically: local sfx-kit folder unavailable."

        est_delta = "Timeline safe"
        if sid in ("pause_cuts", "tight_pause_cuts"):
            est_delta = "Splits long clips at pauses"
        elif "zoom" in sid:
            n_m = min(4, max(1, int(round(metrics["duration_sec"] / 5.0))))
            est_delta = f"+{n_m} curved zoom window(s)"
        elif sid == "three_headlines":
            est_delta = "+3 editable TextSegments"
        elif sid.endswith("_sfx"):
            est_delta = "+2..8 SFX cues (category trimmed)"
        elif sid == "reframe_9_16":
            est_delta = "Updates canvas/motion to 9:16"

        plan_steps.append(
            {
                "step_id": sid,
                "action": raw_step["action"],
                "capability": cap_key,
                "capability_support": support,
                "estimated_delta": est_delta,
                "detail": note,
                "enabled": enabled,
            }
        )

    return {
        "recipe_id": recipe_id,
        "title": spec["title"],
        "tagline": spec["tagline"],
        "draft_dir": str(dd),
        "draft_name": dd.name,
        "mutates_draft": False,
        "before": metrics,
        "steps": plan_steps,
        "warnings": warnings,
    }


def apply_recipe_diff_plan(
    draft_dir: Path,
    plan: dict[str, Any],
    *,
    enabled_step_ids: list[str] | None = None,
    progress_cb: Callable[[str], None] | None = None,
    allow_when_locked: bool = False,
) -> dict[str, Any]:
    """Execute checked recipe steps on disk behind one unified Undo snapshot."""
    dd = Path(draft_dir)
    if (dd / ".locked").exists() and not allow_when_locked:
        raise RuntimeError(
            f"Draft '{dd.name}' is currently locked by CapCut (.locked). "
            "Wrap execution with ops.run_with_safe_capcut_reload()."
        )

    rid = str(plan.get("recipe_id") or "")
    wanted = (
        {str(s) for s in enabled_step_ids}
        if enabled_step_ids is not None
        else {str(st["step_id"]) for st in plan.get("steps", []) if st.get("enabled", True)}
    )
    udir, _rdir = ops._history_dirs(dd)
    pre_snaps = {p.name for p in ops._sorted_snaps(udir)}
    snap = ops.save_snapshot(dd, f"recipe_{rid}", f"Before DK-2 recipe {plan.get('title', rid)}")

    applied: list[str] = []
    skipped: list[str] = []
    errors: list[str] = []

    def _log(msg: str) -> None:
        if progress_cb:
            progress_cb(msg)

    metrics = _collect_draft_snapshot_metrics(dd)
    dur_sec = max(2.0, float(metrics["duration_sec"] or 6.0))

    # 1) Optional vertical reframe first
    if "reframe_9_16" in wanted:
        try:
            _log("Running 9:16 vertical reframe...")
            ops.apply_reframe_keyframes(dd, aspect="9:16", preset="talking_head")
            applied.append("reframe_9_16")
        except Exception as exc:
            errors.append(f"reframe_9_16: {exc}")

    # 2) Optional pause splitting
    for pkey, min_c, gap in (("pause_cuts", 4.5, 0.34), ("tight_pause_cuts", 2.6, 0.25)):
        if pkey in wanted:
            try:
                _log(f"Scanning pauses ({gap:.2f}s threshold)...")
                n_splits = ops.split_video_at_pauses(dd, min_clip_sec=min_c, pause_gap_sec=gap)
                applied.append(f"{pkey}({n_splits})")
            except Exception as exc:
                errors.append(f"{pkey}: {exc}")

    # 3) Three Beat Explainer headlines
    if "three_headlines" in wanted:
        try:
            _log("Adding 3 structural beat headlines...")
            labels = ["01 · The Hook", "02 · Key Shift", "03 · Takeaway"]
            span = max(0.8, min(2.2, dur_sec / 4.2))
            for idx, txt in enumerate(labels):
                s0 = round(min(dur_sec - 0.6, 0.3 + idx * (dur_sec / 3.2)), 2)
                e0 = round(min(dur_sec - 0.05, s0 + span), 2)
                if e0 > s0 + 0.2:
                    ops.add_text_overlay_to_draft(
                        dd,
                        txt,
                        s0,
                        e0,
                        pos_x=0.0,
                        pos_y=0.38,
                        size=11.0,
                        color_hex="#F8FAFC",
                        bg_hex="#0E1117",
                        shadow_alpha=0.55,
                        track_name="studio_fx_text",
                        replace_track=(idx == 0),
                    )
            applied.append("three_headlines")
        except Exception as exc:
            errors.append(f"three_headlines: {exc}")

    # 4) Zoom steps
    zoom_map = {
        "cadence_zooms": (114.0, "Ease In-Out", "punch", 0.0),
        "beat_focus_zooms": (116.0, "Snap Out (Smooth Settle)", "punch", 0.0),
        "whip_zooms": (120.0, "Whip (Steep Snappy)", "whip", 8.0),
        "rescue_zooms": (112.0, "Ease In-Out", "creep", 0.0),
    }
    for zkey, (amt, curve, zstyle, esc) in zoom_map.items():
        if zkey in wanted:
            try:
                _log(f"Applying {zstyle} zooms ({curve})...")
                moms = _synthesize_cadence_moments(dur_sec, count=3, style=zstyle)
                ops.apply_naifu_zooms(
                    dd,
                    moms,
                    amount_pct=amt,
                    escalation_pct=esc,
                    style="ramp",
                    curve_profile=curve,
                    camera_pull=False,
                )
                applied.append(zkey)
            except Exception as exc:
                errors.append(f"{zkey}: {exc}")

    # 5) 30-FPS Matrix SFX scheduling
    if any(k in wanted for k in ("rules_sfx", "beat_sfx", "whip_sfx", "rescue_sfx")):
        try:
            _log("Scheduling 30-FPS Matrix SFX cues...")
            data_now = ops._load_draft_json(dd)
            fps = float(data_now.get("fps", 30.0) or 30.0)
            info = ops.get_primary_video_info(dd)
            speech = ops._speech_intervals_for_draft(dd, info) or []
            s_idx = SFXKitIndex(ops.SFX_KIT_DIR)
            raw_actions: list[dict[str, Any]] = []
            segs = info.get("segments") or []
            for seg in segs[1:]:
                t_sec = int((seg.get("target_timerange") or {}).get("start", 0)) / 1_000_000.0
                if t_sec > 0.15:
                    raw_actions.append({"action": "cut", "time_sec": t_sec, "cause_id": f"cut_{t_sec:.2f}"})
            if not raw_actions and dur_sec > 2.0:
                for k in range(1, min(4, int(dur_sec // 3) + 1)):
                    raw_actions.append({"action": "zoom_in", "time_sec": k * 2.5, "cause_id": f"beat_{k}"})
            cues = plan_rules_events_from_draft_actions(
                s_idx,
                raw_actions,
                fps=fps,
                duration_sec=dur_sec,
                speech_intervals=speech,
                max_total_cues=10,
            )
            payload = [
                {
                    "sound_id": c.sound_id,
                    "moment_sec": c.moment_sec,
                    "volume": c.volume_linear,
                    "rate": c.playback_rate,
                    "fade_in_ms": c.fade_in_ms,
                    "fade_out_ms": c.fade_out_ms,
                }
                for c in cues
            ]
            n_sfx = ops.add_sfx_cues_to_draft(dd, payload, replace_existing=False, speech_intervals=speech)
            applied.append(f"sfx({n_sfx})")
        except Exception as exc:
            errors.append(f"sfx: {exc}")

    for st in plan.get("steps", []):
        sid = str(st.get("step_id"))
        if sid not in wanted:
            skipped.append(sid)

    # Collapse sub-operation snapshots so one Ctrl+Z reverts the entire recipe pass
    for sub_snap in ops._sorted_snaps(udir):
        if sub_snap.name not in pre_snaps and sub_snap.name != snap.name:
            shutil.rmtree(sub_snap, ignore_errors=True)

    after = _collect_draft_snapshot_metrics(dd)
    return {
        "ok": len(errors) == 0,
        "recipe_id": rid,
        "snapshot_path": str(snap),
        "applied": applied,
        "skipped": skipped,
        "errors": errors,
        "before": metrics,
        "after": after,
    }


def apply_shift_background_recipe(
    draft_dir: Path,
    *,
    background_image: Path,
    start_sec: float,
    end_sec: float,
    headline_text: str = "",
    headline_color_hex: str = "#F8FAFC",
    max_cutout_width: int = 720,
    allow_when_locked: bool = False,
) -> dict[str, Any]:
    """DK-4 Guided 1-Card 'Shift Background' recipe: background(14200) -> text(14250) -> subject cutout(14500)."""
    dd = Path(draft_dir)
    if (dd / ".locked").exists() and not allow_when_locked:
        raise RuntimeError(
            f"Draft '{dd.name}' is currently locked by CapCut (.locked). "
            "Wrap execution with ops.run_with_safe_capcut_reload()."
        )
    bg_p = Path(background_image)
    if not bg_p.exists():
        raise FileNotFoundError(f"Background image not found: {bg_p}")

    s0 = max(0.0, float(start_sec))
    e0 = max(s0 + 0.5, float(end_sec))
    udir, _rdir = ops._history_dirs(dd)
    pre_snaps = {p.name for p in ops._sorted_snaps(udir)}
    snap = ops.save_snapshot(dd, "shift_background", f"Before Shift Background ({s0:.1f}s-{e0:.1f}s)")

    # 1) Place replacement background card behind subject cutout (render_index=14200)
    bg_res = ops.add_overlay_image_to_draft(
        dd,
        bg_p,
        s0,
        e0,
        pos_x=0.0,
        pos_y=0.0,
        scale=1.0,
        render_index=14200,
        track_name="studio_fx_photo_0_behind",
        replace_track=True,
    )

    # 2) Optional behind-subject headline text (render_index=14250)
    txt_res = None
    if headline_text.strip():
        txt_res = ops.add_text_overlay_to_draft(
            dd,
            headline_text.strip(),
            s0,
            e0,
            pos_x=0.0,
            pos_y=0.22,
            size=14.0,
            color_hex=headline_color_hex,
            render_index=14250,
            track_name="studio_fx_photo_text_0_behind",
            replace_track=True,
        )

    # 3) Render foreground transparent subject cutout (qtrle .mov, render_index=14500)
    info = ops.get_primary_video_info(dd)
    data = ops._load_draft_json(dd)
    cutout_path = ops._attach_subject_cutout_track(
        dd,
        data,
        info,
        max_width=int(max_cutout_width),
        time_window=(s0, e0),
        track_name="subject_cutout_overlay",
    )
    if cutout_path is not None:
        ops._save_draft_json(dd, data)

    for sub_snap in ops._sorted_snaps(udir):
        if sub_snap.name not in pre_snaps and sub_snap.name != snap.name:
            shutil.rmtree(sub_snap, ignore_errors=True)

    return {
        "ok": True,
        "snapshot_path": str(snap),
        "window": [round(s0, 2), round(e0, 2)],
        "background_track": bg_res,
        "headline_track": txt_res,
        "cutout_path": str(cutout_path) if cutout_path else None,
        "cutout_render_index": 14500 if cutout_path else None,
    }
